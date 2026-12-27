#!/usr/bin/env python3
"""Time-scale sweep for B0 and full ablations (NE + EC). Reports measured chip-busy %.

Trace conversion uses t_ns = delta_ms * 1e6 / time_scale, so a larger time_scale
compresses arrivals and raises offered load.

On this 32-chip Phase-1 device the idle-based occupancy
(1 - Fraction_of_Time_Idle) saturates well below 10% even when batch p99 exceeds
1000 s. The three points below therefore span the default matrix load, a
compressed mid load, and a compressed high load; each row records the measured
chip-busy fraction rather than assuming the 10/40/70% targets were reached.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

PKG_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PKG_ROOT))
from analyze_phase1 import parse_chip_busy_pct  # noqa: E402

# Measured on d0bb348 probes (ne_B0 / ec_B0):
#   0.12 / 0.65  -> ~0.09% / ~0.15%
#   14 / 45      -> ~0.71% / ~1.34%
#   200 / 400    -> ~0.72% / ~1.32%
SWEEP_POINTS = [
    ("default_matrix_load", 0.12, 0.65),
    ("compressed_mid_load", 14.0, 45.0),
    ("compressed_high_load", 200.0, 400.0),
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
        "7200",
    ]
    print(" ".join(cmd), flush=True)
    suite_rc = subprocess.call(cmd)
    run_dir = None
    manifest = gen / "phase1_manifest.json"
    busy = None
    serviced = None
    rc = suite_rc
    if manifest.is_file():
        data = json.loads(manifest.read_text())
        for row in data.get("runs", []):
            tag = f"{row.get('regime', '')}_{row.get('ablation', '')}"
            if tag == only:
                run_dir = Path(row["run_dir"])
                serviced = row.get("serviced")
                busy = parse_chip_busy_pct(run_dir / "workload_scenario_1.xml")
                # --only merges earlier rows; suite exit code is not this run.
                if row.get("returncode") is not None:
                    rc = int(row["returncode"])
    return {
        "only": only,
        "returncode": rc,
        "generated": str(gen),
        "run_dir": str(run_dir) if run_dir else None,
        "chip_busy_pct": busy,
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
        "Chip busy % is the mean of `1 - Fraction_of_Time_Idle` across FlashChips.",
        "Larger `time_scale` compresses trace arrivals (`t_ns = delta_ms * 1e6 / time_scale`).",
        "On this 32-chip device the measured idle-based busy saturates below 2%;",
        "the 10/40/70% targets were not reachable. Each row reports the measured fraction.",
        "",
        "| Point | time_scale NE/EC | Config | rc | serviced | chip busy % |",
        "|---|---|---|---:|---:|---:|",
    ]
    for r in results:
        busy = f"{r['chip_busy_pct']:.3f}" if r["chip_busy_pct"] is not None else "—"
        svc = r["serviced"] if r["serviced"] is not None else "—"
        lines.append(
            f"| {r['label']} | {r['time_scale_ne']}/{r['time_scale_ec']} | "
            f"{r['only']} | {r['returncode']} | {svc} | {busy} |"
        )
    out_md.write_text("\n".join(lines) + "\n")
    print(f"Wrote {out_json} and {out_md}")
    return 0 if all(r["returncode"] == 0 for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
