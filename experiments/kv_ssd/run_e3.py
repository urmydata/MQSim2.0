#!/usr/bin/env python3
"""E3 Mooncake load sweep. Each job uses its own generated root and occupancy."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

PKG_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PKG_ROOT))
from analyze_e3 import analyze_run  # noqa: E402

OCCUPANCY = {"ne": 73, "ec": 85}
ABLATIONS = ["B0", "I4a", "I2", "I3", "I4a_I2", "I4a_I3", "I2_I3", "full", "I4a_I4b"]


def job_dir(root: Path, regime: str, ablation: str, scale: float) -> Path:
    label = f"{scale:.4f}".rstrip("0").rstrip(".")
    return root / f"{regime}_{ablation}_ts{label}"


def run_job(root: Path, regime: str, ablation: str, scale: float, timeout: int) -> dict:
    gen = job_dir(root, regime, ablation, scale)
    gen.mkdir(parents=True, exist_ok=True)
    only = f"{regime}_{ablation}"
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
        "--occupancy",
        str(OCCUPANCY[regime]),
        "--timeout",
        str(timeout),
        "--time-scale-ne",
        str(scale if regime == "ne" else 0.62),
        "--time-scale-ec",
        str(scale if regime == "ec" else 2.0),
    ]
    print("RUN", " ".join(cmd), flush=True)
    rc = subprocess.call(cmd)
    manifest = gen / "phase1_manifest.json"
    row = {
        "regime": regime,
        "ablation": ablation,
        "time_scale": scale,
        "returncode": rc,
        "generated": str(gen),
    }
    if manifest.is_file():
        data = json.loads(manifest.read_text())
        runs = data.get("runs") or []
        if runs:
            run_dir = Path(runs[-1]["run_dir"])
            row["run_dir"] = str(run_dir)
            row["status"] = runs[-1].get("status")
            row["wall_seconds"] = runs[-1].get("wall_seconds")
            if (run_dir / "mqsim_stdout.txt").is_file():
                row.update(analyze_run(run_dir))
    print(
        f"DONE {only} ts={scale} sustainable={row.get('sustainable')} "
        f"ratio={row.get('achieved_over_offered')} reject={row.get('cache_reject')} "
        f"achieved={row.get('achieved_read_MBps')} batch_p99={row.get('batch_p99_ms')}",
        flush=True,
    )
    return row


def append_result(path: Path, row: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        f.write(json.dumps(row) + "\n")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=Path("/tmp/e3"))
    ap.add_argument("--results", type=Path, default=Path("/tmp/e3/results.jsonl"))
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--timeout", type=int, default=14400)
    ap.add_argument(
        "--job",
        action="append",
        default=[],
        help="regime:ablation:time_scale",
    )
    args = ap.parse_args()
    specs = []
    for item in args.job:
        regime, ablation, scale = item.split(":")
        specs.append((regime, ablation, float(scale)))
    if not specs:
        print("no --job given", file=sys.stderr)
        return 2
    failed = 0
    with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
        futs = [
            pool.submit(run_job, args.root, regime, ablation, scale, args.timeout)
            for regime, ablation, scale in specs
        ]
        for fut in as_completed(futs):
            row = fut.result()
            append_result(args.results, row)
            if row.get("returncode") not in (0, None) and not row.get("complete"):
                failed += 1
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
