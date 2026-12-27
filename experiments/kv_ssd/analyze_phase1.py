#!/usr/bin/env python3
"""Parse Phase-1 MQSim outputs and write PHASE1_RESULTS.md."""
from __future__ import annotations

import argparse
import csv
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
    "KV_Proactive_ZeroCopy_Erases",
]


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
    mapped_frac_pct: float | None = None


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


def check_integrity(run_dir: Path, req_files: list[Path]) -> tuple[bool, int]:
    """Returns (dropped_requests, negative_latency_count)."""
    dropped = False
    for name in ("mqsim_stderr.txt", "mqsim_stdout.txt"):
        p = run_dir / name
        if p.is_file():
            t = p.read_text(errors="replace").lower()
            if "lost admitted work" in t or "never reached a terminal state" in t:
                dropped = True
            if "error:" in t and "simulation" in t:
                dropped = True
    neg = 0
    for rf in req_files:
        if not rf.is_file():
            continue
        with rf.open() as f:
            reader = csv.DictReader(f)
            for row in reader:
                for col in ("end_to_end_ns", "batch_latency_ns", "device_response_ns"):
                    if col not in row:
                        continue
                    try:
                        v = int(row[col])
                        if v < 0:
                            neg += 1
                    except (ValueError, TypeError):
                        pass
    return dropped, neg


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


def offered_read_mbps_from_batch_meta(regime: str) -> float | None:
    """Offered read load implied by trace conversion at regime time_scale."""
    mode = "ec" if regime == "ec" else "non_ec"
    meta_path = GENERATED / f"p1_{mode}" / "batch_meta.csv"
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


def load_batch_meta(regime: str) -> dict[int, dict]:
    mode = "ec" if regime == "ec" else "non_ec"
    path = GENERATED / f"p1_{mode}" / "batch_meta.csv"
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


def k_of_kplus1_sample(sorted_samples: list[int], k: int) -> int:
    """k-th order statistic (1-based) from k+1 i.i.d. samples."""
    draw = sorted(random.choice(sorted_samples) for _ in range(k + 1))
    return draw[k - 1]


def ec_request_latency_mc(
    shard_read_samples: list[int],
    batch_meta: dict[int, dict],
    k: int,
    *,
    reps: int = 2000,
) -> list[int]:
    if not shard_read_samples:
        return []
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
        stripes = random.choice(candidates)
        stripe_times: list[int] = []
        for _s in range(max(1, stripes)):
            stripe_times.append(k_of_kplus1_sample(shard_read_samples, k))
        out.append(max(stripe_times))
    return out


def analyze_run(run_dir: Path) -> RunMetrics | None:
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
    indep_bw = independent_read_mbps_from_requests(req_files[0]) if req_files else None
    offered_bw = offered_read_mbps_from_batch_meta(regime)
    gc_pages = parse_gc_copyback_pages(result_xml)
    die_imb = parse_die_gc_imbalance(result_xml)
    mapped_pct = parse_mapped_frac(run_dir / "mqsim_stdout.txt")

    ec_p99 = ec_p999 = None
    if regime == "ec" and read_lat:
        meta = load_batch_meta(regime)
        ec_lat = ec_request_latency_mc(read_lat, meta, k=10)
        if ec_lat:
            ec_lat.sort()
            ec_p99 = percentile(ec_lat, 99)
            ec_p999 = percentile(ec_lat, 99.9)

    dropped, neg_lat = check_integrity(run_dir, req_files)
    kv = parse_kv_counters(result_xml)
    rc = 0
    stderr = run_dir / "mqsim_stderr.txt"
    if stderr.is_file() and "error" in stderr.read_text(encoding="utf-8", errors="replace").lower():
        rc = 1
    if dropped:
        rc = 1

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
        effective_read_mbps=bw,
        independent_read_mbps=indep_bw,
        offered_read_mbps=offered_bw,
        xml_workload_window_s=win_s,
        gc_copyback_pages=gc_pages,
        die_gc_imbalance=die_imb,
        mapped_frac_pct=mapped_pct,
        returncode=rc,
        kv_counters=kv,
        dropped_requests=dropped,
        negative_latencies=neg_lat,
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
        if m.negative_latencies > 0:
            reasons.append(f"{tag}: negative_latencies={m.negative_latencies}")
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
        if m.effective_read_mbps is None or m.effective_read_mbps <= 100.0:
            reasons.append(f"{tag}: Read_BW={m.effective_read_mbps} MB/s <= 100")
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


def load_manifest_rc() -> dict[str, int]:
    path = GENERATED / "phase1_manifest.json"
    out: dict[str, int] = {}
    if not path.is_file():
        return out
    import json

    for row in json.loads(path.read_text()):
        tag = f"{row.get('regime', '')}_{row.get('ablation', '')}"
        out[tag] = int(row.get("returncode", 1))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs-dir", type=Path, default=GENERATED / "runs")
    ap.add_argument("--output", type=Path, default=PKG_ROOT / "PHASE1_RESULTS.md")
    ap.add_argument("--asan-status", type=str, default="", help="PASS/FAIL line for ASAN smoke")
    ap.add_argument("--b0-parity-status", type=str, default="UNVERIFIED")
    args = ap.parse_args()

    manifest_rc = load_manifest_rc()
    metrics: list[RunMetrics] = []
    if args.runs_dir.is_dir():
        for d in sorted(args.runs_dir.iterdir()):
            if d.is_dir():
                m = analyze_run(d)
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
        "i.i.d. shard-0 READ distribution).",
        "",
        "## Verification checklist",
        "",
        "| Check | Status |",
        "|---|---|",
    ]

    all_ok = all(not m.dropped_requests and m.negative_latencies == 0 for m in metrics) if metrics else False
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
    run_status = (
        f"**PASS** ({n_ok}/{n_manifest})"
        if n_manifest == 16 and n_ok == 16
        else f"PENDING ({n_ok}/{n_manifest})"
        if n_manifest
        else "PENDING"
    )
    lines.append(f"| All 16 MQSim runs (`phase1_manifest.json`) | {run_status} |")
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

    if not metrics:
        lines.append("_No runs found under `generated/runs/` — execute `run_phase1.py` first._")
        lines.append("")

    harness_status, harness_reasons = validate_harness(metrics, manifest_rc)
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
    if b0_ne and full_ne and not math.isnan(b0_ne.batch_p99_ns):
        imp = (b0_ne.batch_p99_ns - full_ne.batch_p99_ns) / b0_ne.batch_p99_ns * 100
        lines.append(
            f"NE full vs B0 batch p99 delta: **{imp:+.1f}%** "
            f"(positive = improvement)."
        )
        lines.append("")

    args.output.write_text("\n".join(lines) + "\n")
    print(f"Wrote {args.output} ({len(metrics)} runs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())