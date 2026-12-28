#!/usr/bin/env python3
"""Time-scale sweep for B0 and full ablations (NE + EC). Reports measured chip-busy %.

Trace conversion uses t_ns = delta_ms * 1e6 / time_scale, so a larger time_scale
compresses arrivals and raises offered load.

Chip busy is mean die-occupancy chip busy from admission_stats.txt
(mean_chip_busy_pct): the fraction of time at least one die on the chip is
executing. The older 1 - Fraction_of_Time_Idle figure is channel idle and is
not used. Sweep points are filled in after the admission-cap fix so the
measured busy fractions land near 10%, 40%, and 70%.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

PKG_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PKG_ROOT))
from analyze_phase1 import (  # noqa: E402
    host_admit_percentiles_ns,
    parse_admission_stats,
    parse_chip_busy_pct,
)

# B0 mapping after the admission-cap fix, with write staging at the
# 32-bit maximum (4294967295). Chip busy is mean_chip_busy_pct.
#   NE 0.62 / EC 2.0  -> ~10.5% / ~10.3%
#   NE 2.5  / EC 8.0  -> ~40.1% / ~40.3%
#   NE 5.0  / EC 16.0 -> ~68.5% / ~69.0%
# 1 GiB staging still capped NE above ~40% chip busy; 3 GiB capped NE
# at time_scale 5.0 (host_admit p99 600 ms). The 32-bit maximum held
# the NE 5.0 peak of 3683398144 bytes with cache_reject=0.
SWEEP_POINTS = [
    ("busy_10", 0.62, 2.0),
    ("busy_40", 2.5, 8.0),
    ("busy_70", 5.0, 16.0),
]

CONFIGS = ("ne_B0", "ne_full", "ec_B0", "ec_full")


def run_one(gen: Path, only: str, ts_ne: float, ts_ec: float) -> dict:
    cmd = [
        sys.executable,
        str(PKG_ROOT / "run_phase1.py"),
        "--generated",
        str(gen),
        "--only",
        only,
        "--max-requests",
        "3000",
        "--run-tag",
        "release",
        "--time-scale-ne",
        str(ts_ne),
        "--time-scale-ec",
        str(ts_ec),
        "--timeout",
        "14400",
    ]
    print(" ".join(cmd), flush=True)
    suite_rc = subprocess.call(cmd)
    run_dir = None
    manifest = gen / "phase1_manifest.json"
    busy = None
    serviced = None
    stats: dict = {}
    admit_p50 = None
    admit_p99 = None
    rc = suite_rc
    if manifest.is_file():
        data = json.loads(manifest.read_text())
        for row in data.get("runs", []):
            tag = f"{row.get('regime', '')}_{row.get('ablation', '')}"
            if tag == only:
                run_dir = Path(row["run_dir"])
                serviced = row.get("serviced")
                busy = parse_chip_busy_pct(run_dir / "workload_scenario_1.xml")
                stats = parse_admission_stats(run_dir)
                admit_p50, admit_p99 = host_admit_percentiles_ns(run_dir)
                # --only merges earlier rows; suite exit code is not this run.
                if row.get("returncode") is not None:
                    rc = int(row["returncode"])
    return {
        "only": only,
        "returncode": rc,
        "generated": str(gen),
        "run_dir": str(run_dir) if run_dir else None,
        "chip_busy_pct": busy,
        "die_busy_pct": stats.get("mean_die_busy_pct") if run_dir else None,
        "host_admit_p50_ns": admit_p50 if run_dir else None,
        "host_admit_p99_ns": admit_p99 if run_dir else None,
        "serviced": serviced,
    }


def main() -> int:
    out_json = PKG_ROOT / "generated" / "sweep_manifest.json"
    out_md = PKG_ROOT / "generated" / "sweep_results.md"
    results: list[dict] = []
    for label, ts_ne, ts_ec in SWEEP_POINTS:
        gen = PKG_ROOT / "generated" / f"sweep_{label}"
        gen.mkdir(parents=True, exist_ok=True)
        for only in CONFIGS:
            row = run_one(gen, only, ts_ne, ts_ec)
            row["label"] = label
            row["time_scale_ne"] = ts_ne
            row["time_scale_ec"] = ts_ec
            results.append(row)
            print(
                f"=== sweep {label} {only} rc={row['returncode']} "
                f"svc={row['serviced']} busy={row['chip_busy_pct']} ===",
                flush=True,
            )
    out_json.write_text(json.dumps(results, indent=2) + "\n")
    lines = [
        "# Phase-1 time_scale sweep",
        "",
        "Chip busy % is mean_chip_busy_pct from admission_stats.txt:",
        "the fraction of simulation time during which at least one die on the chip is executing.",
        "Larger `time_scale` compresses trace arrivals (`t_ns = delta_ms * 1e6 / time_scale`).",
        "host_admit is NVMe initiation minus host arrival.",
        "",
        "| Point | time_scale NE/EC | Config | rc | serviced | chip busy % | die busy % | host_admit p50 ms | host_admit p99 ms |",
        "|---|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for r in results:
        busy = f"{r['chip_busy_pct']:.3f}" if r["chip_busy_pct"] is not None else "—"
        die = f"{r['die_busy_pct']:.3f}" if r.get("die_busy_pct") is not None else "—"
        p50 = f"{r['host_admit_p50_ns']/1e6:.4f}" if r.get("host_admit_p50_ns") is not None else "—"
        p99 = f"{r['host_admit_p99_ns']/1e6:.4f}" if r.get("host_admit_p99_ns") is not None else "—"
        svc = r["serviced"] if r["serviced"] is not None else "—"
        lines.append(
            f"| {r['label']} | {r['time_scale_ne']}/{r['time_scale_ec']} | "
            f"{r['only']} | {r['returncode']} | {svc} | {busy} | {die} | {p50} | {p99} |"
        )
    out_md.write_text("\n".join(lines) + "\n")
    print(f"Wrote {out_json} and {out_md}")
    return 0 if all(r["returncode"] == 0 for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
