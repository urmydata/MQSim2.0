#!/usr/bin/env python3
"""Time-scale sweep for B0 and full ablations (NE + EC). Reports measured chip-busy %."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

PKG_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PKG_ROOT))
from analyze_phase1 import parse_chip_busy_pct  # noqa: E402

# Starting points; lower time_scale => denser arrivals => higher chip busy.
# After each point the measured chip-busy fraction is recorded. Targets are
# approximately 10% / 40% / 70%.
SWEEP_POINTS = [
    ("low_load_~10pct_busy", 2.0, 3.5),
    ("mid_load_~40pct_busy", 0.35, 1.2),
    ("high_load_~70pct_busy", 0.10, 0.55),
]


def main() -> int:
    out_json = PKG_ROOT / "generated" / "sweep_manifest.json"
    out_md = PKG_ROOT / "generated" / "sweep_results.md"
    results: list[dict] = []
    for label, ts_ne, ts_ec in SWEEP_POINTS:
        gen = PKG_ROOT / "generated" / f"sweep_{label}"
        gen.mkdir(parents=True, exist_ok=True)
        for only in ("ne_B0", "ne_full", "ec_B0", "ec_full"):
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
            rc = subprocess.call(cmd)
            run_dir = None
            manifest = gen / "phase1_manifest.json"
            busy = None
            if manifest.is_file():
                data = json.loads(manifest.read_text())
                for row in data.get("runs", []):
                    tag = f"{row.get('regime', '')}_{row.get('ablation', '')}"
                    if tag == only:
                        run_dir = Path(row["run_dir"])
                        busy = parse_chip_busy_pct(run_dir / "workload_scenario_1.xml")
            results.append(
                {
                    "label": label,
                    "time_scale_ne": ts_ne,
                    "time_scale_ec": ts_ec,
                    "only": only,
                    "returncode": rc,
                    "generated": str(gen),
                    "run_dir": str(run_dir) if run_dir else None,
                    "chip_busy_pct": busy,
                }
            )
    out_json.write_text(json.dumps(results, indent=2) + "\n")
    lines = [
        "# Phase-1 time_scale sweep",
        "",
        "Chip busy % is the mean of `1 - Fraction_of_Time_Idle` across FlashChips.",
        "",
        "| Point | time_scale NE/EC | Config | rc | chip busy % |",
        "|---|---|---|---:|---:|",
    ]
    for r in results:
        busy = f"{r['chip_busy_pct']:.2f}" if r["chip_busy_pct"] is not None else "—"
        lines.append(
            f"| {r['label']} | {r['time_scale_ne']}/{r['time_scale_ec']} | "
            f"{r['only']} | {r['returncode']} | {busy} |"
        )
    out_md.write_text("\n".join(lines) + "\n")
    print(f"Wrote {out_json} and {out_md}")
    return 0 if all(r["returncode"] == 0 for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
