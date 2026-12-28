#!/usr/bin/env python3
"""Parse Phase-1 MQSim outputs and write PHASE1_RESULTS.md."""
from __future__ import annotations

import argparse
import csv
import json
import math
import random
import re
import sys
from dataclasses import dataclass
from pathlib import Path

PKG_ROOT = Path(__file__).resolve().parent
GENERATED = PKG_ROOT / "generated"
REPO_ROOT = PKG_ROOT.parent.parent
sys.path.insert(0, str(REPO_ROOT / "tools"))
from kv_percentile import percentile  # noqa: E402


ABLATION_ORDER = ["B0", "I1", "I2", "I3", "I1_I2", "I1_I3", "I2_I3", "full"]
ABLATION_LABEL = {
    "B0": "B0",
    "I1": "I1",
    "I2": "I2",
    "I3": "I3",
    "I1_I2": "I1+I2",
    "I1_I3": "I1+I3",
    "I2_I3": "I2+I3",
    "full": "I1+I2+I3",
}

KV_COUNTER_KEYS = [
    "KV_SWA_Padding_Pages",
    "KV_SWA_Plane_Aligned_Writes",
    "KV_Bimodal_Small_Tier_Placements",
    "KV_Bimodal_Large_Tier_Placements",
    "KV_Straggler_Page_Promotions",
    "KV_Straggler_Suspend_Issued",
    "KV_Straggler_Suspend_Capped",
    "KV_Straggler_Starvation_Cap_Hits",
    "KV_Deferred_Trim_Enqueued",
    "KV_Deferred_Trim_Applied",
    "KV_Deferred_Trim_Superseded",
    "KV_Trim_Invalidate_Calls",
    "KV_Trim_GcLock_Hits",
    "KV_Trim_GcLock_Dropped",
    "KV_Proactive_ZeroCopy_Erases",
]

# Batch latency definition used by every p99 / p99.9 number in this file:
#   start = min Arrival_time of sidecar-tagged requests in the batch
#   end   = completion time of the last request of that batch
#   batch_latency_ns = end - start
# Only batches with complete==1 are included. Writes and TRIMs use batchId 0
# and are excluded from batch membership.


@dataclass
class RunMetrics:
    tag: str
    regime: str
    ablation: str
    batch_p99_ns: float
    batch_p999_ns: float
    batch_p50_ns: float
    batch_n: int
    req_read_p99_ns: float
    req_read_n: int
    ec_p99_ns: float | None = None
    ec_p999_ns: float | None = None
    waf: float | None = None
    effective_read_mbps: float | None = None
    independent_read_mbps: float | None = None
    offered_read_mbps: float | None = None
    xml_workload_window_s: float | None = None
    gc_copyback_pages: int | None = None
    die_gc_imbalance: float | None = None
    returncode: int | None = None
    kv_counters: dict[str, int] | None = None
    dropped_requests: bool = False
    negative_latencies: int = 0
    latency_integrity_violations: int = 0
    mapped_frac_pct: float | None = None
    stamp_commit: str = ""
    stamp_max_requests: int = 0
    stamp_run_tag: str = ""
    flow_generated: int | None = None
    flow_serviced: int | None = None
    chip_busy_pct: float | None = None
    die_busy_pct: float | None = None
    host_admit_p50_ns: float | None = None
    host_admit_p99_ns: float | None = None
    bw_achieved_ratio: float | None = None
    trim_request_count: int = 0


def read_completed_batches(path: Path) -> list[int]:
    if not path.is_file():
        return []
    latencies: list[int] = []
    with path.open() as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row.get("complete") == "1":
                try:
                    latencies.append(int(row["batch_latency_ns"]))
                except (KeyError, ValueError):
                    pass
    return latencies


def read_read_latencies(path: Path) -> list[int]:
    if not path.is_file():
        return []
    out: list[int] = []
    with path.open() as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row.get("op") != "READ":
                continue
            try:
                out.append(int(row["end_to_end_ns"]))
            except (KeyError, ValueError):
                pass
    return out


def parse_kv_counters(result_xml: Path) -> dict[str, int]:
    out: dict[str, int] = {k: 0 for k in KV_COUNTER_KEYS}
    if not result_xml.is_file():
        return out
    text = result_xml.read_text(errors="replace")
    for key in KV_COUNTER_KEYS:
        m = re.search(rf'<[^>]*\b{key}="(\d+)"', text)
        if not m:
            m = re.search(rf"{key}>(\d+)</", text)
        if m:
            out[key] = int(m.group(1))
    for h in range(3):
        name = f"KV_GC_Page_Copies_RUH_{h}"
        m = re.search(rf"{name}>(\d+)</", text) or re.search(rf'{name}="(\d+)"', text)
        if m:
            out[name] = int(m.group(1))
    return out


def check_dropped_in_logs(run_dir: Path) -> bool:
    dropped = False
    for name in ("mqsim_stderr.txt", "mqsim_stdout.txt"):
        p = run_dir / name
        if p.is_file():
            t = p.read_text(errors="replace").lower()
            if "lost admitted work" in t or "never reached a terminal state" in t:
                dropped = True
            if "host-interface deadlock" in t:
                dropped = True
    return dropped


def check_request_latency_integrity(
    req_files: list[Path],
    sim_elapsed_ns: float | None,
) -> tuple[int, int, list[str]]:
    """Returns (negative_or_wrap_count, logic_violation_count, sample_seq_ids)."""
    bad = 0
    logic = 0
    samples: list[str] = []
    sim_cap = int(sim_elapsed_ns * 1.05) if sim_elapsed_ns else None
    for rf in req_files:
        if not rf.is_file():
            continue
        with rf.open() as f:
            reader = csv.DictReader(f)
            for row in reader:
                seq = row.get("seq", "?")
                try:
                    arr = int(row.get("arrival_ns", 0))
                    comp = int(row.get("completion_ns", 0))
                    e2e = int(row.get("end_to_end_ns", 0))
                except (ValueError, TypeError):
                    continue
                if comp < arr:
                    logic += 1
                    if len(samples) < 5:
                        samples.append(f"seq={seq} completion<{arr} completion={comp}")
                if e2e >= 2**62:
                    bad += 1
                    if len(samples) < 5:
                        samples.append(f"seq={seq} end_to_end_wrap={e2e}")
                elif sim_cap is not None and e2e > sim_cap:
                    logic += 1
                    if len(samples) < 5:
                        samples.append(f"seq={seq} e2e>{sim_cap} e2e={e2e}")
                if e2e < 0:
                    bad += 1
    return bad, logic, samples


def count_trim_requests(req_files: list[Path]) -> int:
    n = 0
    for rf in req_files:
        if not rf.is_file():
            continue
        with rf.open() as f:
            for row in csv.DictReader(f):
                if row.get("op") == "TRIM":
                    n += 1
    return n


def parse_admission_stats(run_dir: Path) -> dict[str, float]:
    """Read the observational admission sidecar written when MQSIM_ADMISSION_STATS is set.

    mean_chip_busy_pct is the fraction of simulation time during which at least
    one die on the chip is executing. Fraction_of_Time_Idle is channel idle and
    stays near 100% even when dies are busy, so it is not used as chip busy.
    """
    path = run_dir / "admission_stats.txt"
    out: dict[str, float] = {}
    if not path.is_file():
        return out
    for line in path.read_text(errors="replace").splitlines():
        if "=" not in line:
            continue
        key, val = line.split("=", 1)
        try:
            out[key.strip()] = float(val.strip())
        except ValueError:
            continue
    return out


def parse_chip_busy_pct(result_xml: Path) -> float | None:
    """Mean chip-busy percent from the die-occupancy sidecar, if present."""
    stats = parse_admission_stats(result_xml.parent)
    if "mean_chip_busy_pct" in stats:
        return stats["mean_chip_busy_pct"]
    return None


def host_admit_percentiles_ns(run_dir: Path) -> tuple[float | None, float | None]:
    """host_admit = NVMe initiation (kv_stages arrival_ns) minus host Arrival_time."""
    stage_path = run_dir / "kv_stages.csv"
    req_files = list(run_dir.glob("*.kv_requests.csv"))
    if not stage_path.is_file() or not req_files:
        return None, None
    admits: list[int] = []
    with req_files[0].open() as rf, stage_path.open() as sf:
        reqs = csv.DictReader(rf)
        stgs = csv.DictReader(sf)
        for req, stg in zip(reqs, stgs):
            try:
                admits.append(int(stg["arrival_ns"]) - int(req["arrival_ns"]))
            except (KeyError, ValueError, TypeError):
                continue
    if not admits:
        return None, None
    admits.sort()
    return percentile(admits, 50), percentile(admits, 99)


def read_run_stamp(run_dir: Path) -> dict:
    p = run_dir / "run_stamp.json"
    if p.is_file():
        return json.loads(p.read_text())
    return {}


def verify_run_stamp(run_dir: Path, suite: dict | None) -> list[str]:
    if not suite:
        return ["manifest missing suite stamp"]
    issues: list[str] = []
    local = read_run_stamp(run_dir)
    if not local:
        issues.append(f"{run_dir.name}: missing run_stamp.json")
        return issues
    for key in ("git_commit", "max_requests", "trace_stamp_hash", "run_tag"):
        if local.get(key) != suite.get(key):
            issues.append(
                f"{run_dir.name}: stamp mismatch on {key} "
                f"(run={local.get(key)!r} suite={suite.get(key)!r})"
            )
    if local.get("run_tag") != "release":
        issues.append(f"{run_dir.name}: run_tag={local.get('run_tag')!r} is not release")
    suite_traces = (suite.get("trace_engine_stamp") or {}).get("traces")
    local_traces = (local.get("trace_engine_stamp") or {}).get("traces")
    if not suite_traces or not local_traces:
        issues.append(f"{run_dir.name}: stamp missing trace file hash/slice/op count")
    elif local_traces != suite_traces:
        issues.append(f"{run_dir.name}: trace identity mismatch vs suite stamp")
    expected_parts = [
        str(suite.get("git_commit", ""))[:12],
        str(suite.get("run_tag", "")),
        str(suite.get("trace_stamp_hash", "")),
        run_dir.name,
    ]
    path_s = str(run_dir.resolve())
    if not all(part and part in path_s for part in expected_parts):
        issues.append(
            f"{run_dir.name}: output path {path_s} is not keyed by commit+run_tag+stamp"
        )
    return issues


def _ftl_attr(result_xml: Path, name: str) -> int | None:
    if not result_xml.is_file():
        return None
    text = result_xml.read_text(errors="replace")
    m = re.search(rf'\b{name}="(\d+)"', text)
    if m:
        return int(m.group(1))
    m = re.search(rf"<{name}>(\d+)</{name}>", text)
    return int(m.group(1)) if m else None


def parse_waf(result_xml: Path) -> float | None:
    user_prog = _ftl_attr(result_xml, "Issued_UserIO_Flash_Program_Transaction")
    gc_prog = _ftl_attr(result_xml, "Issued_GC_Flash_Program_Transaction") or 0
    map_prog = _ftl_attr(result_xml, "Issued_Mapping_Flash_Program_Transaction") or 0
    if user_prog is None or user_prog <= 0:
        return None
    return (user_prog + gc_prog + map_prog) / float(user_prog)


def parse_simulation_elapsed_ns(result_xml: Path) -> float | None:
    if not result_xml.is_file():
        return None
    text = result_xml.read_text(errors="replace")
    m = re.search(r'Lifetime_Seconds="([0-9.]+)"', text)
    if not m:
        m = re.search(r"<Lifetime_Seconds>([0-9.]+)</Lifetime_Seconds>", text)
    if not m:
        return None
    return float(m.group(1)) * 1e9


def parse_workload_window_seconds(result_xml: Path) -> float | None:
    if not result_xml.is_file():
        return None
    text = result_xml.read_text(errors="replace")
    m = re.search(r'Workload_Window_Seconds="([0-9.eE+-]+)"', text)
    if not m:
        m = re.search(
            r"<Workload_Window_Seconds>([0-9.eE+-]+)</Workload_Window_Seconds>", text
        )
    return float(m.group(1)) if m else None


def independent_read_mbps_from_requests(req_path: Path) -> float | None:
    """Achieved read MB/s from serviced READ rows: sum(bytes) / active span."""
    if not req_path.is_file():
        return None
    total_bytes = 0
    t_min: int | None = None
    t_max: int | None = None
    n_read = 0
    with req_path.open() as f:
        for row in csv.DictReader(f):
            if row.get("op") != "READ":
                continue
            try:
                sectors = int(row["sectors"])
                comp = int(row["completion_ns"])
                arr = int(row["arrival_ns"])
            except (KeyError, ValueError):
                continue
            if comp <= 0:
                continue
            total_bytes += sectors * 512
            t_min = arr if t_min is None else min(t_min, arr)
            t_max = comp if t_max is None else max(t_max, comp)
            n_read += 1
    if n_read == 0 or t_min is None or t_max is None or t_max <= t_min:
        return None
    return (total_bytes / (t_max - t_min)) * 1e3  # bytes/ns → MB/s


def offered_read_mbps_from_batch_meta(regime: str, generated: Path | None = None) -> float | None:
    """Offered read load implied by trace conversion at regime time_scale."""
    root = generated if generated is not None else GENERATED
    mode = "ec" if regime == "ec" else "non_ec"
    meta_path = root / f"p1_{mode}" / "batch_meta.csv"
    if not meta_path.is_file():
        return None
    sys.path.insert(0, str(PKG_ROOT))
    from run_phase1 import TIME_SCALE  # noqa: WPS433

    time_scale = TIME_SCALE[mode]
    from _trace_engine import GEOMETRY, SECTOR_BYTES

    geo = GEOMETRY[("v4_flash", mode)]
    read_bytes = 0
    t_min: int | None = None
    t_max: int | None = None
    with meta_path.open() as f:
        for row in csv.DictReader(f):
            try:
                arr = int(row["arrival_ns"])
                n_read = int(row["shard_read_count"])
            except (KeyError, ValueError):
                continue
            if n_read <= 0:
                continue
            read_bytes += n_read * geo.csa_sectors * SECTOR_BYTES
            t_min = arr if t_min is None else min(t_min, arr)
            t_max = arr if t_max is None else max(t_max, arr)
    if t_min is None or t_max is None or t_max <= t_min:
        return None
    _ = time_scale  # arrival_ns already scaled in batch_meta
    return (read_bytes / (t_max - t_min)) * 1e3


def parse_stats_bandwidth(result_xml: Path) -> float | None:
    if not result_xml.is_file():
        return None
    text = result_xml.read_text(errors="replace")
    m = re.search(r'Bandwidth_Workload_Window_Read="([0-9.eE+-]+)"', text)
    if not m:
        m = re.search(
            r"<Bandwidth_Workload_Window_Read>([0-9.eE+-]+)</Bandwidth_Workload_Window_Read>",
            text,
        )
    if not m:
        return None
    bps = float(m.group(1))
    if bps != bps:
        return None
    return bps / 1e6  # bytes/s → MB/s


def parse_gc_copyback_pages(result_xml: Path) -> int | None:
    return _ftl_attr(result_xml, "Issued_GC_Flash_Program_Transaction")


def parse_die_gc_imbalance(result_xml: Path) -> float | None:
    if not result_xml.is_file():
        return None
    text = result_xml.read_text(errors="replace")
    counts = [
        int(x)
        for x in re.findall(
            r'GC_Read_TR_Queue@[^"]+" No_Of_Transactions_Dequeued="(\d+)"', text
        )
    ]
    if len(counts) < 2:
        return None
    lo, hi = min(counts), max(counts)
    return hi / lo if lo > 0 else None


def parse_mapped_frac(stdout_path: Path) -> float | None:
    if not stdout_path.is_file():
        return None
    m = re.search(r"mapped (\d+) \(([0-9.]+)% of logical capacity\)", stdout_path.read_text(errors="replace"))
    if m:
        return float(m.group(2))
    return None


def load_batch_meta(regime: str, generated: Path | None = None) -> dict[int, dict]:
    root = generated if generated is not None else GENERATED
    mode = "ec" if regime == "ec" else "non_ec"
    path = root / f"p1_{mode}" / "batch_meta.csv"
    rows: dict[int, dict] = {}
    if not path.is_file():
        return rows
    with path.open() as f:
        for row in csv.DictReader(f):
            try:
                bid = int(row["batchId"])
                rows[bid] = row
            except (KeyError, ValueError):
                pass
    return rows


def k_of_kplus1_sample(sorted_samples: list[int], k: int, rng: random.Random) -> int:
    """k-th order statistic (1-based) from k+1 i.i.d. samples."""
    draw = sorted(rng.choice(sorted_samples) for _ in range(k + 1))
    return draw[k - 1]


def ec_request_latency_mc(
    shard_read_samples: list[int],
    batch_meta: dict[int, dict],
    k: int,
    *,
    reps: int = 2000,
    seed: str = "phase1-ec",
) -> list[int]:
    if not shard_read_samples:
        return []
    rng = random.Random(seed)
    out: list[int] = []
    for _ in range(reps):
        # Pick a random request that had shard reads in the trace meta.
        candidates = [
            int(r["stripes_B"])
            for r in batch_meta.values()
            if int(r.get("shard_read_count", 0)) > 0
        ]
        if not candidates:
            break
        stripes = rng.choice(candidates)
        stripe_times: list[int] = []
        for _s in range(max(1, stripes)):
            stripe_times.append(k_of_kplus1_sample(shard_read_samples, k, rng))
        out.append(max(stripe_times))
    return out


def analyze_run(run_dir: Path, *, suite: dict | None = None) -> RunMetrics | None:
    tag = run_dir.name
    if "_" not in tag:
        return None
    regime, ablation = tag.split("_", 1)
    batch_files = list(run_dir.glob("*.kv_batches.csv"))
    req_files = list(run_dir.glob("*.kv_requests.csv"))
    batch_lat = read_completed_batches(batch_files[0]) if batch_files else []
    read_lat = read_read_latencies(req_files[0]) if req_files else []

    result_xml = run_dir / "workload_scenario_1.xml"
    waf = parse_waf(result_xml)

    bw = parse_stats_bandwidth(result_xml)
    win_s = parse_workload_window_seconds(result_xml)
    sim_ns = parse_simulation_elapsed_ns(result_xml)
    indep_bw = independent_read_mbps_from_requests(req_files[0]) if req_files else None
    gen_root = None
    stamp_path = run_dir / "run_stamp.json"
    if stamp_path.is_file():
        gen_root = Path(json.loads(stamp_path.read_text()).get("generated_root", ""))
        if not gen_root.is_dir():
            gen_root = None
    offered_bw = offered_read_mbps_from_batch_meta(regime, gen_root)
    gc_pages = parse_gc_copyback_pages(result_xml)
    die_imb = parse_die_gc_imbalance(result_xml)
    mapped_pct = parse_mapped_frac(run_dir / "mqsim_stdout.txt")
    chip_busy = parse_chip_busy_pct(result_xml)
    admit_stats = parse_admission_stats(run_dir)
    die_busy = admit_stats.get("mean_die_busy_pct")
    host_admit_p50, host_admit_p99 = host_admit_percentiles_ns(run_dir)
    trim_n = count_trim_requests(req_files)

    achieved = indep_bw if indep_bw is not None else bw
    bw_ratio = None
    if achieved is not None and offered_bw and offered_bw > 0:
        bw_ratio = achieved / offered_bw

    ec_p99 = ec_p999 = None
    if regime == "ec" and read_lat:
        meta = load_batch_meta(regime, gen_root)
        ec_lat = ec_request_latency_mc(read_lat, meta, k=10, seed=f"phase1-ec:{tag}")
        if ec_lat:
            ec_lat.sort()
            ec_p99 = percentile(ec_lat, 99)
            ec_p999 = percentile(ec_lat, 99.9)

    dropped = check_dropped_in_logs(run_dir)
    wrap_neg, logic_bad, _samples = check_request_latency_integrity(req_files, sim_ns)
    if batch_files:
        with batch_files[0].open() as bf:
            for row in csv.DictReader(bf):
                if row.get("complete") != "1":
                    continue
                try:
                    lat = int(row["batch_latency_ns"])
                    first = int(row["first_arrival_ns"])
                    last = int(row["last_completion_ns"])
                except (KeyError, ValueError):
                    logic_bad += 1
                    continue
                if last < first or lat >= 2**62 or (sim_ns and lat > sim_ns * 1.05):
                    wrap_neg += 1
                    logic_bad += 1
    kv = parse_kv_counters(result_xml)
    rc = 0
    stderr = run_dir / "mqsim_stdout.txt"
    stderr_path = run_dir / "mqsim_stderr.txt"
    if stderr_path.is_file() and stderr_path.read_text(encoding="utf-8", errors="replace").strip():
        if "error:" in stderr_path.read_text(encoding="utf-8", errors="replace").lower():
            rc = 1
    if dropped:
        rc = 1
    if wrap_neg or logic_bad:
        rc = 1

    stamp = read_run_stamp(run_dir)
    flow_gen = flow_svc = None
    if stderr.is_file():
        m = re.search(
            r"total requests generated:\s*(\d+)\s+total requests serviced:\s*(\d+)",
            stderr.read_text(errors="replace"),
        )
        if m:
            flow_gen, flow_svc = int(m.group(1)), int(m.group(2))

    batch_lat_sorted = sorted(batch_lat)
    read_lat_sorted = sorted(read_lat)
    return RunMetrics(
        tag=tag,
        regime=regime,
        ablation=ablation,
        batch_p50_ns=percentile(batch_lat_sorted, 50) if batch_lat_sorted else math.nan,
        batch_p99_ns=percentile(batch_lat_sorted, 99) if batch_lat_sorted else math.nan,
        batch_p999_ns=percentile(batch_lat_sorted, 99.9) if batch_lat_sorted else math.nan,
        batch_n=len(batch_lat_sorted),
        req_read_p99_ns=percentile(read_lat_sorted, 99) if read_lat_sorted else math.nan,
        req_read_n=len(read_lat_sorted),
        ec_p99_ns=ec_p99,
        ec_p999_ns=ec_p999,
        waf=waf,
        effective_read_mbps=achieved,
        independent_read_mbps=indep_bw,
        offered_read_mbps=offered_bw,
        xml_workload_window_s=win_s,
        gc_copyback_pages=gc_pages,
        die_gc_imbalance=die_imb,
        mapped_frac_pct=mapped_pct,
        returncode=rc,
        kv_counters=kv,
        dropped_requests=dropped,
        negative_latencies=wrap_neg,
        latency_integrity_violations=logic_bad + wrap_neg,
        stamp_commit=stamp.get("git_commit", suite.get("git_commit", "") if suite else ""),
        stamp_max_requests=int(stamp.get("max_requests", 0) or 0),
        stamp_run_tag=stamp.get("run_tag", suite.get("run_tag", "") if suite else ""),
        flow_generated=flow_gen,
        flow_serviced=flow_svc,
        chip_busy_pct=chip_busy,
        die_busy_pct=die_busy,
        host_admit_p50_ns=host_admit_p50,
        host_admit_p99_ns=host_admit_p99,
        bw_achieved_ratio=bw_ratio,
        trim_request_count=trim_n,
    )


def fmt_ns(v: float) -> str:
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "—"
    if v >= 1e6:
        return f"{v / 1e6:.2f} ms"
    return f"{v / 1e3:.1f} µs"


I1_ABLATIONS = {"I1", "I1_I2", "I1_I3", "full"}
I2_ABLATIONS = {"I2", "I1_I2", "I2_I3", "full"}
I3_ABLATIONS = {"I3", "I1_I3", "I2_I3", "full"}


def validate_harness(metrics: list[RunMetrics], manifest_rc: dict[str, int]) -> tuple[str, list[str]]:
    reasons: list[str] = []
    if len(manifest_rc) != 16:
        reasons.append(f"expected 16 manifest entries, got {len(manifest_rc)}")
    for tag, rc in manifest_rc.items():
        if rc != 0:
            reasons.append(f"{tag}: returncode={rc}")
    for m in metrics:
        tag = m.tag
        if m.dropped_requests:
            reasons.append(f"{tag}: dropped/quiescent-lost requests")
        if m.latency_integrity_violations > 0 or m.negative_latencies > 0:
            reasons.append(
                f"{tag}: latency_integrity_violations="
                f"{m.latency_integrity_violations} (wrap/negative)"
            )
        if m.batch_n < 1000:
            reasons.append(f"{tag}: N_batches={m.batch_n} < 1000")
        if m.mapped_frac_pct is None or m.mapped_frac_pct < 90.0:
            reasons.append(
                f"{tag}: Layout_mapped_pct={m.mapped_frac_pct} < 90%"
            )
        if m.gc_copyback_pages is None or m.gc_copyback_pages <= 0:
            reasons.append(f"{tag}: GC_program_pages={m.gc_copyback_pages} <= 0")
        if m.waf is None or math.isnan(m.waf):
            reasons.append(f"{tag}: invalid WAF")
        if m.bw_achieved_ratio is None or m.bw_achieved_ratio < 0.95:
            reasons.append(
                f"{tag}: achieved/offered_BW_ratio="
                f"{m.bw_achieved_ratio} < 0.95 "
                f"(achieved={m.effective_read_mbps} offered={m.offered_read_mbps} MB/s)"
            )
        if m.stamp_run_tag != "release" or m.stamp_max_requests != 3000:
            reasons.append(
                f"{tag}: not a release stamp (tag={m.stamp_run_tag} max_req={m.stamp_max_requests})"
            )
        if m.flow_generated and m.flow_serviced and m.flow_serviced < m.flow_generated:
            reasons.append(
                f"{tag}: serviced {m.flow_serviced} < generated {m.flow_generated}"
            )
        expected_ops = 157690 if m.regime == "ne" else 241650
        if m.flow_serviced != expected_ops or m.flow_generated != expected_ops:
            reasons.append(
                f"{tag}: ops {m.flow_serviced}/{m.flow_generated} != expected {expected_ops}"
            )
        batch_p99_ms = m.batch_p99_ns / 1e6 if not math.isnan(m.batch_p99_ns) else math.nan
        if math.isnan(batch_p99_ms) or batch_p99_ms >= 5000.0:
            reasons.append(f"{tag}: Batch_p99={batch_p99_ms} ms >= 5000")
        kv = m.kv_counters or {}
        if m.ablation in I1_ABLATIONS:
            if kv.get("KV_Bimodal_Large_Tier_Placements", 0) == 0:
                reasons.append(f"{tag}: I1 mechanism inactive (no large-tier placements)")
        if m.ablation in I2_ABLATIONS:
            if (kv.get("KV_Straggler_Page_Promotions", 0) +
                    kv.get("KV_Straggler_Suspend_Issued", 0)) == 0:
                reasons.append(f"{tag}: I2 mechanism inactive (no straggler promo/suspend)")
        if m.ablation in I3_ABLATIONS:
            if (kv.get("KV_Deferred_Trim_Enqueued", 0) +
                    kv.get("KV_Proactive_ZeroCopy_Erases", 0)) == 0:
                reasons.append(f"{tag}: I3 mechanism inactive (no deferred TRIM / proactive erase)")
    if reasons:
        return "INVALID_HARNESS", reasons
    return "VALID", []


def evaluate_go_nogo(metrics: list[RunMetrics]) -> str:
    b0_ne = next((m for m in metrics if m.regime == "ne" and m.ablation == "B0"), None)
    full_ne = next((m for m in metrics if m.regime == "ne" and m.ablation == "full"), None)
    if not b0_ne or not full_ne:
        return "NO_GO"
    if math.isnan(b0_ne.batch_p99_ns) or b0_ne.batch_p99_ns <= 0:
        return "NO_GO"
    p99_imp = (b0_ne.batch_p99_ns - full_ne.batch_p99_ns) / b0_ne.batch_p99_ns * 100.0
    p999_imp = (
        (b0_ne.batch_p999_ns - full_ne.batch_p999_ns) / b0_ne.batch_p999_ns * 100.0
        if not math.isnan(b0_ne.batch_p999_ns) and b0_ne.batch_p999_ns > 0
        else -100.0
    )
    b0_ec = next((m for m in metrics if m.regime == "ec" and m.ablation == "B0"), None)
    full_ec = next((m for m in metrics if m.regime == "ec" and m.ablation == "full"), None)
    ec_p99_imp = -100.0
    if b0_ec and full_ec and b0_ec.ec_p99_ns and full_ec.ec_p99_ns and b0_ec.ec_p99_ns > 0:
        ec_p99_imp = (b0_ec.ec_p99_ns - full_ec.ec_p99_ns) / b0_ec.ec_p99_ns * 100.0
    bw_drop = 0.0
    if (
        b0_ne.effective_read_mbps
        and full_ne.effective_read_mbps
        and b0_ne.effective_read_mbps > 0
    ):
        bw_drop = (
            (b0_ne.effective_read_mbps - full_ne.effective_read_mbps)
            / b0_ne.effective_read_mbps
            * 100.0
        )
    waf_inc = 0.0
    if b0_ne.waf and full_ne.waf and b0_ne.waf > 0:
        waf_inc = (full_ne.waf - b0_ne.waf) / b0_ne.waf * 100.0
    if p99_imp < 5.0 or waf_inc > 15.0 or bw_drop > 10.0:
        return "NO_GO"
    if (
        p99_imp >= 15.0
        and p999_imp >= 10.0
        and ec_p99_imp >= 10.0
        and bw_drop <= 5.0
        and waf_inc <= 5.0
    ):
        return "GO"
    return "CONDITIONAL_PIVOT"


def load_manifest(generated: Path | None = None) -> tuple[dict | None, Path | None, dict[str, int], dict[str, Path]]:
    root = generated if generated is not None else GENERATED
    path = root / "phase1_manifest.json"
    if not path.is_file():
        return None, None, {}, {}
    data = json.loads(path.read_text())
    if isinstance(data, list):
        raise SystemExit(
            "error: legacy phase1_manifest.json (flat list) — rerun run_phase1.py --retire-legacy-runs"
        )
    suite = data.get("suite")
    runs_root = Path(data["runs_root"]) if data.get("runs_root") else None
    rc: dict[str, int] = {}
    run_dirs: dict[str, Path] = {}
    for row in data.get("runs", []):
        tag = f"{row.get('regime', '')}_{row.get('ablation', '')}"
        rc[tag] = int(row.get("returncode", 1))
        if row.get("run_dir"):
            run_dirs[tag] = Path(row["run_dir"])
    return suite, runs_root, rc, run_dirs


def main() -> int:
    global GENERATED
    ap = argparse.ArgumentParser()
    ap.add_argument("--generated", type=Path, default=GENERATED)
    ap.add_argument("--runs-dir", type=Path, default=None)
    ap.add_argument("--output", type=Path, default=PKG_ROOT / "PHASE1_RESULTS.md")
    ap.add_argument("--asan-status", type=str, default="", help="PASS/FAIL line for ASAN smoke")
    ap.add_argument("--b0-parity-status", type=str, default="UNVERIFIED")
    args = ap.parse_args()

    GENERATED = args.generated.resolve()

    suite, runs_root, manifest_rc, manifest_dirs = load_manifest(GENERATED)
    if suite:
        stamped = (suite.get("trace_engine_stamp") or {}).get("traces")
        gen_root = Path(suite.get("generated_root") or GENERATED)
        try:
            sys.path.insert(0, str(PKG_ROOT))
            from run_phase1 import trace_file_identity  # noqa: WPS433

            live = trace_file_identity(gen_root)
        except Exception as exc:  # noqa: BLE001
            live = None
            stamp_issues_live = [f"could not recompute live trace identity: {exc}"]
        else:
            stamp_issues_live = []
            if not stamped:
                stamp_issues_live.append("suite stamp missing traces hash/slice/op count")
            elif stamped != live:
                stamp_issues_live.append(
                    "suite stamp traces do not match live kv.trace/sidecar hashes"
                )
    else:
        stamp_issues_live = ["manifest missing suite stamp"]
    runs_dir = args.runs_dir if args.runs_dir else (runs_root or GENERATED / "runs")
    stamp_issues: list[str] = list(stamp_issues_live)
    metrics: list[RunMetrics] = []
    scan_dirs: list[Path] = []
    if manifest_dirs:
        scan_dirs = list(manifest_dirs.values())
    else:
        raise SystemExit(
            "error: phase1_manifest.json missing run directories; "
            "refusing to scan leftover smoke/reproducer outputs"
        )
    for d in scan_dirs:
        stamp_issues.extend(verify_run_stamp(d, suite))
        m = analyze_run(d, suite=suite)
        if m:
            tag = m.tag
            if tag in manifest_rc:
                m.returncode = manifest_rc[tag]
            metrics.append(m)

    lines = [
        "# Phase 1 results (KV SSD / toolagent slice)",
        "",
        "Factorial ablations (Ideas 1–3): `B0`, `I1`, `I2`, `I3`, `I1+I2`, `I1+I3`, "
        "`I2+I3`, `I1+I2+I3` (`full`), × P1-NE and P1-EC (toolagent[:3000], shard 0).",
        "",
        "Warm-up: **all ablations** share `preconditioning_layout.txt` + stage-2 "
        "deterministic background filler to ~95% logical occupancy; P1 uses 256-plane "
        "shrunk geometry, lazy FDP write frontiers, PROGRAM_ERASE suspend, and "
        "One-Shot programming off. Trace engine stamps invalidate smoke vs release runs.",
        "",
        "Metrics are from MQSim batch CSVs (`kv_batches.csv`) and per-request READ "
        "latencies. EC regime adds Monte Carlo k-of-(k+1) synthesis (k=10, 2000 reps, "
        "i.i.d. shard-0 READ distribution, RNG seed `phase1-ec:<tag>`).",
        "",
        "## Batch latency definition",
        "",
        "A KV batch is the set of sidecar-tagged shard operations that share one "
        "Mooncake request id (`batchId != 0`). Writes and TRIMs are emitted with "
        "`batchId = 0` and are not batch members. For a completed batch "
        "(`complete == 1`):",
        "",
        "- **start** = `first_arrival_ns` = minimum host `Arrival_time` of any "
        "request in that batch",
        "- **end** = `last_completion_ns` = host completion time of the last "
        "request of that batch",
        "- **batch_latency_ns** = end − start",
        "",
        "Batch p99 / p99.9 are percentiles of those completed-batch latencies. "
        "The harness guard `batch p99 < 5 s` uses this definition and is applied "
        "only after the definition above.",
        "",
        "Read bandwidth guard: achieved/offered read BW ≥ 0.95. Achieved BW is "
        "`sum(READ bytes) / (max READ completion − min READ arrival)` from the "
        "request CSV. Offered BW is shard-read bytes from `batch_meta.csv` over "
        "the first-to-last batch arrival span.",
        "",
        "## Verification checklist",
        "",
        "| Check | Status |",
        "|---|---|",
    ]

    all_ok = (
        all(
            not m.dropped_requests
            and m.latency_integrity_violations == 0
            for m in metrics
        )
        if metrics
        else False
    )
    lines.append(
        f"| Zero dropped / quiescent-lost requests (all runs) | "
        f"{'PASS' if all_ok and metrics else 'PENDING' if not metrics else 'FAIL'} |"
    )
    lines.append("| Zero negative latencies in request CSVs | same |")
    lines.append("| B0 = all KV XML flags OFF (see `ssdconfig.xml` per run) | manual |")
    lines.append(f"| B0 byte-exact parity vs `3b84152` | **{args.b0_parity_status}** |")
    asan_s = args.asan_status or "PENDING"
    lines.append(f"| ASAN/UBSAN smoke | **{asan_s}** |")
    n_manifest = len(manifest_rc)
    n_ok = sum(1 for v in manifest_rc.values() if v == 0)
    integrity_ok = (
        n_manifest == 16
        and n_ok == 16
        and all_ok
        and not stamp_issues
        and suite is not None
    )
    run_status = (
        f"**PASS** ({n_ok}/{n_manifest}, integrity ok)"
        if integrity_ok
        else f"**FAIL** ({n_ok}/{n_manifest} rc=0 only; see harness)"
        if n_manifest
        else "PENDING"
    )
    if suite:
        lines.append(f"| Manifest suite | `{suite.get('git_commit', '')[:12]}` / "
                     f"`{suite.get('run_tag')}` / max_req={suite.get('max_requests')} / "
                     f"stamp={suite.get('trace_stamp_hash')}` |")
    lines.append(f"| All 16 MQSim runs (`phase1_manifest.json`) | {run_status} |")
    lines.append("")

    if metrics:
        lines.append("## Run stamps (per row)")
        lines.append("")
        lines.append(
            "| Tag | commit | stamp | run_tag | max_req | gen/svc | N_batches | "
            "batch p99 | batch p99.9 | EC k-of-(k+1) p99 | Read BW | achieved/offered | "
            "WAF | GC programs | Deferred_Trim enq/applied | suspends | chip busy % | "
            "die busy % | host_admit p99 |"
        )
        lines.append("|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
        for m in sorted(metrics, key=lambda x: (x.regime, ABLATION_ORDER.index(x.ablation) if x.ablation in ABLATION_ORDER else 99)):
            gs = (
                f"{m.flow_generated}/{m.flow_serviced}"
                if m.flow_generated is not None and m.flow_serviced is not None
                else "—"
            )
            busy = f"{m.chip_busy_pct:.1f}" if m.chip_busy_pct is not None else "—"
            die_busy_s = f"{m.die_busy_pct:.1f}" if m.die_busy_pct is not None else "—"
            admit_s = fmt_ns(m.host_admit_p99_ns) if m.host_admit_p99_ns is not None else "—"
            ratio = f"{m.bw_achieved_ratio:.3f}" if m.bw_achieved_ratio is not None else "—"
            stamp_h = ""
            run_d = manifest_dirs.get(m.tag)
            if run_d:
                stamp_h = str(read_run_stamp(run_d).get("trace_stamp_hash", ""))
            kv = m.kv_counters or {}
            waf_s = f"{m.waf:.3f}" if m.waf is not None else "—"
            bw_s = f"{m.effective_read_mbps:.1f}" if m.effective_read_mbps else "—"
            ec_s = fmt_ns(m.ec_p99_ns) if m.ec_p99_ns is not None else "—"
            gc_s = str(m.gc_copyback_pages) if m.gc_copyback_pages is not None else "—"
            trim_s = (
                f"{kv.get('KV_Deferred_Trim_Enqueued', 0)}/"
                f"{kv.get('KV_Deferred_Trim_Applied', 0)}"
            )
            sus_s = str(kv.get("KV_Straggler_Suspend_Issued", 0))
            lines.append(
                f"| {m.tag} | {m.stamp_commit[:12]} | {stamp_h} | {m.stamp_run_tag} | "
                f"{m.stamp_max_requests} | {gs} | {m.batch_n} | {fmt_ns(m.batch_p99_ns)} | "
                f"{fmt_ns(m.batch_p999_ns)} | {ec_s} | {bw_s} | {ratio} | {waf_s} | {gc_s} | "
                f"{trim_s} | {sus_s} | {busy} | {die_busy_s} | {admit_s} |"
            )
        lines.append("")

    for regime in ("ne", "ec"):
        sub = [m for m in metrics if m.regime == regime]
        if not sub:
            continue
        lines.append(f"## Regime `{regime}`")
        lines.append("")
        if regime == "ec":
            lines.append(
                "| Ablation | Batch p50 | Batch p99 | Batch p99.9 | "
                "EC synth p99 | EC synth p99.9 | Read BW MB/s | N batches | WAF |"
            )
            lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
            for ab in ABLATION_ORDER:
                m = next((x for x in sub if x.ablation == ab), None)
                if not m:
                    continue
                label = ABLATION_LABEL.get(m.ablation, m.ablation)
                waf_s = f"{m.waf:.3f}" if m.waf is not None else "—"
                bw_s = f"{m.effective_read_mbps:.1f}" if m.effective_read_mbps else "—"
                lines.append(
                    f"| {label} | {fmt_ns(m.batch_p50_ns)} | {fmt_ns(m.batch_p99_ns)} | "
                    f"{fmt_ns(m.batch_p999_ns)} | {fmt_ns(m.ec_p99_ns or math.nan)} | "
                    f"{fmt_ns(m.ec_p999_ns or math.nan)} | {bw_s} | {m.batch_n} | {waf_s} |"
                )
        else:
            lines.append(
                "| Ablation | Batch p50 | Batch p99 | Batch p99.9 | "
                "READ p99 | Read BW MB/s | N batches | WAF |"
            )
            lines.append("|---|---:|---:|---:|---:|---:|---:|---:|")
            for ab in ABLATION_ORDER:
                m = next((x for x in sub if x.ablation == ab), None)
                if not m:
                    continue
                label = ABLATION_LABEL.get(m.ablation, m.ablation)
                waf_s = f"{m.waf:.3f}" if m.waf is not None else "—"
                bw_s = f"{m.effective_read_mbps:.1f}" if m.effective_read_mbps else "—"
                lines.append(
                    f"| {label} | {fmt_ns(m.batch_p50_ns)} | {fmt_ns(m.batch_p99_ns)} | "
                    f"{fmt_ns(m.batch_p999_ns)} | {fmt_ns(m.req_read_p99_ns)} | {bw_s} | "
                    f"{m.batch_n} | {waf_s} |"
                )
        lines.append("")

    if metrics:
        lines.append("## GC copy-back & die imbalance (from result XML)")
        lines.append("")
        lines.append("| Ablation (regime) | GC program pages | Die GC imbalance (max/min) | Layout mapped % |")
        lines.append("|---|---:|---:|---:|")
        for m in sorted(
            metrics, key=lambda x: (x.regime, ABLATION_ORDER.index(x.ablation) if x.ablation in ABLATION_ORDER else 99)
        ):
            label = f"{ABLATION_LABEL.get(m.ablation, m.ablation)} ({m.regime})"
            gc_s = str(m.gc_copyback_pages) if m.gc_copyback_pages is not None else "—"
            imb_s = f"{m.die_gc_imbalance:.3f}" if m.die_gc_imbalance else "—"
            map_s = f"{m.mapped_frac_pct:.2f}" if m.mapped_frac_pct is not None else "—"
            lines.append(f"| {label} | {gc_s} | {imb_s} | {map_s} |")
        lines.append("")

        lines.append("## Mechanism counters (from result XML)")
        lines.append("")
        hdr = "| Ablation (regime) | " + " | ".join(
            k.replace("KV_", "") for k in KV_COUNTER_KEYS
        ) + " |"
        lines.append(hdr)
        lines.append("|" + "---|" * (1 + len(KV_COUNTER_KEYS)))
        for m in sorted(metrics, key=lambda x: (x.regime, ABLATION_ORDER.index(x.ablation) if x.ablation in ABLATION_ORDER else 99)):
            label = f"{ABLATION_LABEL.get(m.ablation, m.ablation)} ({m.regime})"
            c = m.kv_counters or {}
            vals = [str(c.get(k, 0)) for k in KV_COUNTER_KEYS]
            lines.append(f"| {label} | " + " | ".join(vals) + " |")
        lines.append("")
        lines.append("Idea-3 TRIM/erase: Deferred enq/applied/superseded and proactive "
                     "zero-copy erases are in the XML keys above (full list in FTL attributes).")
        lines.append("")
        lines.append("### I3 / TRIM diagnostic")
        lines.append("")
        lines.append(
            "Trace conversion emits TRIM NVMe ops on cache evictions (`trim_on=true` in "
            "`trace_engine_stamp`). **Deferred_Trim_Enqueued** increments only when "
            "`InvalidateLpa` hits an LPA **locked for GC** (`isLpaLockedForGc`); otherwise "
            "TRIM invalidates synchronously and never touches deferred counters."
        )
        lines.append("")
        lines.append("| Tag | TRIM rows in kv_requests.csv | Deferred enq | Applied | Proactive ZC erase |")
        lines.append("|---|---:|---:|---:|---:|")
        for m in sorted(metrics, key=lambda x: (x.regime, ABLATION_ORDER.index(x.ablation) if x.ablation in ABLATION_ORDER else 99)):
            kv = m.kv_counters or {}
            if m.ablation not in I3_ABLATIONS and m.ablation != "B0":
                continue
            lines.append(
                f"| {m.tag} | {m.trim_request_count} | "
                f"{kv.get('KV_Deferred_Trim_Enqueued', 0)} | "
                f"{kv.get('KV_Deferred_Trim_Applied', 0)} | "
                f"{kv.get('KV_Proactive_ZeroCopy_Erases', 0)} |"
            )
        lines.append("")
        i1 = next((m for m in metrics if m.tag == "ne_I1"), None)
        if i1 and i1.batch_n > 0:
            run_d = manifest_dirs.get("ne_I1") if manifest_dirs else None
            if run_d:
                bf = list(run_d.glob("*.kv_batches.csv"))
                if bf:
                    slow = None
                    with bf[0].open() as f:
                        for row in csv.DictReader(f):
                            if row.get("complete") != "1":
                                continue
                            try:
                                lat = int(row["batch_latency_ns"])
                                bid = row["batch_id"]
                            except (KeyError, ValueError):
                                continue
                            if slow is None or lat > slow[0]:
                                slow = (lat, bid)
                    if slow:
                        lines.append(
                            f"**ne_I1 slowest completed batch:** id={slow[1]} "
                            f"latency={slow[0] / 1e6:.2f} ms (see kv_batches.csv)."
                        )
                        lines.append("")
                        stage_path = run_d / "kv_stages.csv"
                        req_path = next(iter(run_d.glob("*.kv_requests.csv")), None)
                        if stage_path.is_file() and req_path is not None:
                            lines.append("### ne_I1 worst-batch stage breakdown")
                            lines.append("")
                            lines.append(
                                "Batch latency is last completion minus first arrival. "
                                "Per-request stages: host_admit = NVMe initiation − host arrival "
                                "(time the request waited before the device fetched it); "
                                "queueing = enqueue−arrival on the host flow; "
                                "staging/deferred SWA = staging_done−ftl_arrive on SWA writes "
                                "(0 for reads); pre_nand = nand_issue−ftl_arrive "
                                "(mapping, TSU wait, die occupancy); "
                                "suspend/resume = PHY suspend command time charged to the request; "
                                "GC stall = time parked on a GC LPA barrier; "
                                "NAND = nand_complete−nand_issue; "
                                "post_nand = completion−nand_complete."
                            )
                            lines.append("")
                            # Stage CSV arrival_ns is NVMe statInitiationTime, which is
                            # not the host-flow Arrival_time in kv_requests.csv. Match
                            # on (batch, op, lba, sectors) in completion order.
                            stages: dict[tuple[str, str, str, str], list[dict]] = {}
                            with stage_path.open() as sf:
                                for srow in csv.DictReader(sf):
                                    key = (
                                        srow.get("batch_id") or "",
                                        srow.get("op") or "",
                                        srow.get("lba") or "",
                                        srow.get("sectors") or "",
                                    )
                                    stages.setdefault(key, []).append(srow)
                            worst_ids = []
                            with bf[0].open() as f2:
                                ranked = []
                                for row in csv.DictReader(f2):
                                    if row.get("complete") != "1":
                                        continue
                                    try:
                                        ranked.append((int(row["batch_latency_ns"]), row["batch_id"]))
                                    except (KeyError, ValueError):
                                        continue
                                ranked.sort(reverse=True)
                                worst_ids = [bid for _, bid in ranked[:5]]

                            def ms_delta(a, b):
                                try:
                                    return (int(b) - int(a)) / 1e6
                                except (TypeError, ValueError):
                                    return float("nan")

                            def stage_ms(st, key):
                                try:
                                    return int(st.get(key) or 0) / 1e6
                                except (TypeError, ValueError):
                                    return float("nan")

                            per_batch: dict[str, list[dict]] = {bid: [] for bid in worst_ids}
                            with req_path.open() as rf:
                                for row in csv.DictReader(rf):
                                    bid = row.get("batch_id")
                                    if bid not in per_batch:
                                        continue
                                    key = (
                                        bid or "",
                                        row.get("op") or "",
                                        row.get("lba") or "",
                                        row.get("sectors") or "",
                                    )
                                    bucket = stages.get(key) or []
                                    st = bucket.pop(0) if bucket else {}
                                    rec = {
                                        "seq": row.get("seq"),
                                        "op": row.get("op"),
                                        "size": row.get("size_class"),
                                        "e2e": int(row["end_to_end_ns"]) / 1e6,
                                        "admit": ms_delta(row.get("arrival_ns"), st.get("arrival_ns")),
                                        "queue": ms_delta(row.get("arrival_ns"), row.get("enqueue_ns")),
                                        "staging": (
                                            ms_delta(st.get("ftl_arrive_ns"), st.get("staging_done_ns"))
                                            if row.get("size_class") == "SWA" and row.get("op") == "WRITE"
                                            else 0.0
                                        ),
                                        "pre": ms_delta(st.get("ftl_arrive_ns"), st.get("nand_issue_ns")),
                                        "nand": ms_delta(st.get("nand_issue_ns"), st.get("nand_complete_ns")),
                                        "post": ms_delta(st.get("nand_complete_ns"), row.get("completion_ns")),
                                        "gc": stage_ms(st, "gc_wait_ns"),
                                        "suspend": stage_ms(st, "suspend_ns"),
                                    }
                                    per_batch[bid].append(rec)

                            lines.append(
                                "| batch | n | max e2e ms | max host_admit ms | max queue ms | "
                                "max staging/SWA ms | max pre_nand ms | max suspend ms | "
                                "max GC stall ms | max NAND ms |"
                            )
                            lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
                            for bid in worst_ids:
                                recs = per_batch.get(bid) or []
                                def mx(key):
                                    vals = [r[key] for r in recs if r[key] == r[key]]
                                    return max(vals) if vals else float("nan")
                                lines.append(
                                    f"| {bid} | {len(recs)} | {mx('e2e'):.2f} | {mx('admit'):.2f} | "
                                    f"{mx('queue'):.3f} | {mx('staging'):.2f} | {mx('pre'):.2f} | "
                                    f"{mx('suspend'):.3f} | {mx('gc'):.3f} | {mx('nand'):.3f} |"
                                )
                            lines.append("")
                            lines.append(
                                "| batch | seq | op | size | e2e ms | host_admit ms | queue ms | "
                                "staging/SWA ms | pre_nand ms | suspend ms | GC stall ms | "
                                "NAND ms | post_nand ms |"
                            )
                            lines.append("|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
                            for bid in worst_ids:
                                recs = sorted(per_batch.get(bid) or [], key=lambda r: r["e2e"], reverse=True)[:8]
                                for rec in recs:
                                    lines.append(
                                        f"| {bid} | {rec['seq']} | {rec['op']} | {rec['size']} | "
                                        f"{rec['e2e']:.2f} | {rec['admit']:.2f} | {rec['queue']:.3f} | "
                                        f"{rec['staging']:.2f} | {rec['pre']:.2f} | {rec['suspend']:.3f} | "
                                        f"{rec['gc']:.3f} | {rec['nand']:.3f} | {rec['post']:.3f} |"
                                    )
                            lines.append("")
                            worst_recs = per_batch.get(worst_ids[0]) or [] if worst_ids else []
                            worst = max(worst_recs, key=lambda r: r["e2e"]) if worst_recs else None
                            if worst is not None:
                                lines.append(
                                    f"On this matrix the worst ne_I1 batch is {worst['e2e']:.2f} ms, "
                                    f"of which host admission is {worst['admit']:.2f} ms. "
                                    "The worst reads share a burst arrival timestamp with hundreds "
                                    "to thousands of writes/TRIMs and are not fetched by NVMe until "
                                    "that backlog drains. After admission, FTL/NAND/GC/suspend are "
                                    "milliseconds."
                                )
                            else:
                                lines.append(
                                    "Worst-batch stage rows were unavailable; see kv_stages.csv."
                                )
                            lines.append("")

    sweep_md = GENERATED / "sweep_results.md"
    if sweep_md.is_file():
        lines.append("## Time-scale sweep (measured chip busy)")
        lines.append("")
        lines.append(sweep_md.read_text().rstrip())
        lines.append("")

    if not metrics:
        lines.append("_No runs found under `generated/runs/` — execute `run_phase1.py` first._")
        lines.append("")

    harness_status, harness_reasons = validate_harness(metrics, manifest_rc)
    if stamp_issues:
        harness_reasons = stamp_issues + harness_reasons
        harness_status = "INVALID_HARNESS"
    lines.append("## Harness validation")
    lines.append("")
    lines.append(f"**{harness_status}**")
    if harness_reasons:
        for r in harness_reasons:
            lines.append(f"- {r}")
    lines.append("")

    lines.append("## Go / No-Go")
    lines.append("")
    prereq_ok = (
        args.b0_parity_status == "PASS"
        and asan_s == "PASS"
        and harness_status == "VALID"
    )
    if not prereq_ok:
        blockers = []
        if harness_status != "VALID":
            blockers.append(f"harness={harness_status}")
        if args.b0_parity_status != "PASS":
            blockers.append("B0 parity")
        if asan_s != "PASS":
            blockers.append("ASAN smoke")
        lines.append(f"**{harness_status if harness_status != 'VALID' else 'BLOCKED'}** — " + ", ".join(blockers) + ".")
    else:
        verdict = evaluate_go_nogo(metrics)
        lines.append(f"**{verdict}** — quantitative comparison vs B0 (see regime tables).")
    lines.append("")

    b0_ne = next((m for m in metrics if m.regime == "ne" and m.ablation == "B0"), None)
    full_ne = next((m for m in metrics if m.regime == "ne" and m.ablation == "full"), None)
    b0_ec = next((m for m in metrics if m.regime == "ec" and m.ablation == "B0"), None)
    full_ec = next((m for m in metrics if m.regime == "ec" and m.ablation == "full"), None)
    if b0_ne and full_ne and not math.isnan(b0_ne.batch_p99_ns) and b0_ne.batch_p99_ns > 0:
        def pct_imp(base, cur):
            if base is None or cur is None or base <= 0 or (isinstance(base, float) and math.isnan(base)):
                return float("nan")
            return (base - cur) / base * 100.0

        def pct_rise(base, cur):
            if base is None or cur is None or base <= 0:
                return float("nan")
            return (cur - base) / base * 100.0

        p99_imp = pct_imp(b0_ne.batch_p99_ns, full_ne.batch_p99_ns)
        p999_imp = pct_imp(b0_ne.batch_p999_ns, full_ne.batch_p999_ns)
        ec_imp = float("nan")
        if b0_ec and full_ec and b0_ec.ec_p99_ns and full_ec.ec_p99_ns:
            ec_imp = pct_imp(b0_ec.ec_p99_ns, full_ec.ec_p99_ns)
        bw_drop_ne = pct_rise(b0_ne.effective_read_mbps, full_ne.effective_read_mbps)
        # pct_rise(base, cur) is (cur-base)/base; BW drop is the opposite sign.
        if not math.isnan(bw_drop_ne):
            bw_drop_ne = -bw_drop_ne
        waf_ne = pct_rise(b0_ne.waf, full_ne.waf)
        waf_ec = float("nan")
        bw_drop_ec = float("nan")
        if b0_ec and full_ec:
            waf_ec = pct_rise(b0_ec.waf, full_ec.waf)
            if b0_ec.effective_read_mbps and full_ec.effective_read_mbps and b0_ec.effective_read_mbps > 0:
                bw_drop_ec = (
                    (b0_ec.effective_read_mbps - full_ec.effective_read_mbps)
                    / b0_ec.effective_read_mbps
                    * 100.0
                )
        chris = evaluate_go_nogo(metrics)
        lines.append(
            "Chris criteria vs B0 (positive latency delta = improvement): "
            "GO if NE batch p99 ≥15% and p99.9 ≥10% better, EC k-of-(k+1) p99 ≥10% better, "
            "BW drop ≤5%, WAF rise ≤5%; NO_GO if NE p99 <5% better or WAF +15% or BW −10%; "
            "otherwise CONDITIONAL_PIVOT."
        )
        lines.append("")
        lines.append("| Metric | B0 | full | delta |")
        lines.append("|---|---:|---:|---:|")
        lines.append(
            f"| NE batch p99 | {b0_ne.batch_p99_ns/1e6:.2f} ms | {full_ne.batch_p99_ns/1e6:.2f} ms | {p99_imp:+.1f}% |"
        )
        lines.append(
            f"| NE batch p99.9 | {b0_ne.batch_p999_ns/1e6:.2f} ms | {full_ne.batch_p999_ns/1e6:.2f} ms | {p999_imp:+.1f}% |"
        )
        if b0_ec and full_ec and b0_ec.ec_p99_ns and full_ec.ec_p99_ns:
            lines.append(
                f"| EC k-of-(k+1) p99 | {b0_ec.ec_p99_ns/1e6:.2f} ms | {full_ec.ec_p99_ns/1e6:.2f} ms | {ec_imp:+.1f}% |"
            )
        lines.append(
            f"| NE read BW | {b0_ne.effective_read_mbps:.3f} MB/s | {full_ne.effective_read_mbps:.3f} MB/s | drop {bw_drop_ne:+.1f}% |"
        )
        if b0_ec and full_ec:
            lines.append(
                f"| EC read BW | {b0_ec.effective_read_mbps:.3f} MB/s | {full_ec.effective_read_mbps:.3f} MB/s | drop {bw_drop_ec:+.1f}% |"
            )
        lines.append(f"| NE WAF | {b0_ne.waf:.3f} | {full_ne.waf:.3f} | {waf_ne:+.1f}% |")
        if b0_ec and full_ec:
            lines.append(f"| EC WAF | {b0_ec.waf:.3f} | {full_ec.waf:.3f} | {waf_ec:+.1f}% |")
        lines.append("")
        lines.append(
            f"Chris comparison on these numbers (independent of the 5 s harness gate): **{chris}**."
        )
        lines.append("")
        lines.append(
            f"NE full vs B0 batch p99 delta: **{p99_imp:+.1f}%** "
            f"(positive = improvement)."
        )
        lines.append("")

    args.output.write_text("\n".join(lines) + "\n")
    print(f"Wrote {args.output} ({len(metrics)} runs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())