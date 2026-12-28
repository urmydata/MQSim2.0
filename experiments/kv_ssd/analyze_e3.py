#!/usr/bin/env python3
"""Metrics for the E3 Mooncake sweep. Does not change the official Phase-1 verdict."""
from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

PKG_ROOT = Path(__file__).resolve().parent
REPO_ROOT = PKG_ROOT.parent.parent
sys.path.insert(0, str(PKG_ROOT))
sys.path.insert(0, str(REPO_ROOT / "tools"))

from analyze_phase1 import (  # noqa: E402
    ec_request_latency_mc,
    independent_read_mbps_from_requests,
    load_batch_meta,
    offered_read_mbps_from_batch_meta,
    parse_admission_stats,
    parse_kv_counters,
    parse_mapped_frac,
    parse_waf,
    read_completed_batches,
    read_read_latencies,
)
from kv_percentile import percentile  # noqa: E402

STAGING_BYTES = 1073741824
EXPECTED_OPS = {"ne": 157690, "ec": 241650}
CEILING_MBPS = 25600.0


def host_span_metrics(req_path: Path) -> dict[str, float | None]:
    """Write MB/s and host IOPS over the host-log completion-minus-arrival span."""
    if not req_path.is_file():
        return {"write_MBps": None, "host_IOPS": None, "host_ops": 0}
    write_bytes = 0
    n = 0
    t_min: int | None = None
    t_max: int | None = None
    with req_path.open() as f:
        for row in csv.DictReader(f):
            try:
                arr = int(row["arrival_ns"])
                comp = int(row["completion_ns"])
                sectors = int(row["sectors"])
            except (KeyError, ValueError):
                continue
            if comp <= 0:
                continue
            n += 1
            t_min = arr if t_min is None else min(t_min, arr)
            t_max = comp if t_max is None else max(t_max, comp)
            if row.get("op") == "WRITE":
                write_bytes += sectors * 512
    if n == 0 or t_min is None or t_max is None or t_max <= t_min:
        return {"write_MBps": None, "host_IOPS": None, "host_ops": n}
    span_ns = t_max - t_min
    return {
        "write_MBps": (write_bytes / span_ns) * 1e3,
        "host_IOPS": n / (span_ns / 1e9),
        "host_ops": n,
    }


def analyze_run(run_dir: Path) -> dict:
    stamp = {}
    stamp_path = run_dir / "run_stamp.json"
    if stamp_path.is_file():
        stamp = json.loads(stamp_path.read_text())
    regime = stamp.get("regime") or run_dir.name.split("_", 1)[0]
    ablation = stamp.get("ablation") or run_dir.name.split("_", 1)[1]
    generated = Path(stamp.get("generated_root", ""))
    req_files = list(run_dir.glob("*.kv_requests.csv"))
    batch_files = list(run_dir.glob("*.kv_batches.csv"))
    req_path = req_files[0] if req_files else run_dir / "missing.csv"
    batch_lat = sorted(read_completed_batches(batch_files[0])) if batch_files else []
    read_lat = sorted(read_read_latencies(req_path))
    achieved = independent_read_mbps_from_requests(req_path)
    offered = offered_read_mbps_from_batch_meta(regime, generated if generated.is_dir() else None)
    ratio = None
    if achieved is not None and offered:
        ratio = achieved / offered
    stats = parse_admission_stats(run_dir)
    host = host_span_metrics(req_path)
    stdout = (run_dir / "mqsim_stdout.txt").read_text(errors="replace") if (run_dir / "mqsim_stdout.txt").is_file() else ""
    generated_ops = serviced_ops = None
    import re

    m = re.search(r"total requests generated:\s*(\d+)\s+total requests serviced:\s*(\d+)", stdout)
    if m:
        generated_ops, serviced_ops = int(m.group(1)), int(m.group(2))
    xml = run_dir / "workload_scenario_1.xml"
    kv = parse_kv_counters(xml)
    ec_p99 = ec_p999 = None
    if regime == "ec" and read_lat:
        meta = load_batch_meta(regime, generated if generated.is_dir() else None)
        ec_lat = ec_request_latency_mc(read_lat, meta, k=10, seed=f"e3-ec:{run_dir.name}")
        if ec_lat:
            ec_lat.sort()
            ec_p99 = percentile(ec_lat, 99)
            ec_p999 = percentile(ec_lat, 99.9)
    cache_reject = stats.get("cache_reject")
    staging_peak = stats.get("staging_peak_bytes")
    overflow = bool(
        (cache_reject is not None and cache_reject > 0)
        or (staging_peak is not None and staging_peak >= STAGING_BYTES)
    )
    expected = EXPECTED_OPS.get(regime)
    complete = (
        generated_ops == expected
        and serviced_ops == expected
        and (run_dir / "workload_scenario_1.xml").is_file()
    )
    sustainable = bool(
        complete
        and not overflow
        and ratio is not None
        and ratio >= 0.95
    )
    scales = (stamp.get("trace_engine_stamp") or {}).get("time_scale") or {}
    return {
        "tag": run_dir.name,
        "regime": regime,
        "ablation": ablation,
        "commit": stamp.get("git_commit"),
        "trace_stamp": stamp.get("trace_stamp_hash"),
        "occupancy": stamp.get("occupancy"),
        "time_scale": scales.get("non_ec" if regime == "ne" else "ec"),
        "mapped_frac_pct": parse_mapped_frac(run_dir / "mqsim_stdout.txt"),
        "generated": generated_ops,
        "serviced": serviced_ops,
        "batch_n": len(batch_lat),
        "batch_p99_ms": (percentile(batch_lat, 99) / 1e6) if batch_lat else None,
        "batch_p999_ms": (percentile(batch_lat, 99.9) / 1e6) if batch_lat else None,
        "read_p99_ms": (percentile(read_lat, 99) / 1e6) if read_lat else None,
        "ec_k_p99_ms": (ec_p99 / 1e6) if ec_p99 is not None else None,
        "ec_k_p999_ms": (ec_p999 / 1e6) if ec_p999 is not None else None,
        "achieved_read_MBps": achieved,
        "offered_read_MBps": offered,
        "achieved_over_offered": ratio,
        "pct_of_ceiling": (achieved / CEILING_MBPS * 100.0) if achieved is not None else None,
        "write_MBps": host["write_MBps"],
        "host_IOPS": host["host_IOPS"],
        "waf": parse_waf(xml),
        "gc_programs": None,
        "padding_pages": kv.get("KV_SWA_Padding_Pages"),
        "plane_aligned_writes": kv.get("KV_SWA_Plane_Aligned_Writes"),
        "chip_busy_pct": stats.get("mean_chip_busy_pct"),
        "die_busy_pct": stats.get("mean_die_busy_pct"),
        "urgent_gc_pct": stats.get("mean_urgent_gc_pct"),
        "cache_reject": cache_reject,
        "staging_peak_bytes": staging_peak,
        "overflow": overflow,
        "complete": complete,
        "sustainable": sustainable,
        "run_dir": str(run_dir),
    }


def main() -> int:
    rows = [analyze_run(Path(p)) for p in sys.argv[1:]]
    json.dump(rows, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
