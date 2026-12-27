#!/usr/bin/env python3
"""Time-scale sweep for B0 and full ablations (NE + EC). Reports chip-busy % per point."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

PKG_ROOT = Path(__file__).resolve().parent

# Target labels; time_scale values are starting points (lower => denser => higher chip busy).
SWEEP_POINTS = [
    ("low_load_~10pct_busy", 2.0, 3.5),
    ("mid_load_~40pct_busy", 0.35, 1.2),
    ("high_load_~70pct_busy", 0.10, 0.55),
]


def main() -> int:
    out_dir = PKG_ROOT / "generated" / "sweep_manifest.json"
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
            results.append(
                {
                    "label": label,
                    "time_scale_ne": ts_ne,
                    "time_scale_ec": ts_ec,
                    "only": only,
                    "returncode": rc,
                    "generated": str(gen),
                }
            )
        env = os.environ.copy()
        env["PYTHONPATH"] = str(PKG_ROOT)
    out_dir.write_text(json.dumps(results, indent=2) + "\n")
    print(f"Wrote {out_dir}")
    return 0 if all(r["returncode"] == 0 for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())