#!/usr/bin/env python3
"""E2 closed-loop microbenchmark: B0 versus full, and a stock parity row.

Read-only runs are 100% reads. Mix runs set Read_Percentage to 86 and
MQSIM_KV_EVICT_TRIM=1, which splits the remaining 14% into writes and TRIMs
(about one write and one TRIM per twelve reads). Reads stay in the lower half
of the working set. Occupancy is 95%. Queue depths are 32, 64, and 128.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

PKG = Path(__file__).resolve().parent
sys.path.insert(0, str(PKG))
import run_e1  # noqa: E402

SIZES = ("128k", "256k", "512k", "640k", "2m", "4m")
QDS = (32, 64, 128)
STOCK_MQSIM = Path("/tmp/mqsim-stock-3b84152/MQSim")


def requests_for(size: str) -> int:
    return 2000 if size in ("2m", "4m") else 4000


def run_one(job: dict) -> dict:
    out = Path(job["out"])
    cmd = [
        sys.executable, str(PKG / "run_e1.py"),
        "--out", str(out),
        "--size", job["size"],
        "--qd", str(job["qd"]),
        "--requests", str(job["requests"]),
        "--occupancy", str(job["occupancy"]),
        "--read-pct", str(job["read_pct"]),
        "--working-set", "30",
        "--ablation", job["ablation"],
        "--mqsim", job["mqsim"],
    ]
    if job.get("layout"):
        cmd.extend(["--layout", job["layout"]])
    if job.get("die_log"):
        cmd.append("--die-log")
    env = os.environ.copy()
    if job.get("evict_trim"):
        env["MQSIM_KV_EVICT_TRIM"] = "1"
    else:
        env.pop("MQSIM_KV_EVICT_TRIM", None)
    proc = subprocess.run(cmd, env=env, capture_output=True, text=True)
    stamp_path = out / "run_stamp.json"
    stamp = json.loads(stamp_path.read_text()) if stamp_path.is_file() else {}
    stamp["e2_mode"] = job["mode"]
    stamp["evict_trim"] = bool(job.get("evict_trim"))
    stamp["mqsim"] = job["mqsim"]
    if stamp_path.is_file():
        stamp_path.write_text(json.dumps(stamp, indent=2) + "\n")
    return {
        "out": str(out),
        "returncode": proc.returncode,
        "stderr": proc.stderr[-500:],
        "stamp": stamp,
    }


# Stock-parity B0 cannot precondition 95% once lazy FDP frontiers are off.
# 84% is the highest dense layout fill that places. See INTERIM_E2_I4.md.
E2_OCCUPANCY = 84
E2_LAYOUT_PAGES = 3025385
SIZE_PAGES = {"128k": 8, "256k": 16, "512k": 32, "640k": 40, "2m": 128, "4m": 256}


def write_size_layout(path: Path, size: str) -> None:
    pages = SIZE_PAGES[size]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w") as f:
        start = 0
        while start < E2_LAYOUT_PAGES:
            last = min(start + pages, E2_LAYOUT_PAGES) - 1
            f.write(f"{start} {last} CSA 0\n")
            start += pages


def build_jobs(root: Path, ablations: list[str], modes: list[str], sizes: list[str] | None = None) -> list[dict]:
    jobs = []
    sizes = sizes or list(SIZES)
    for size in sizes:
        write_size_layout(root / "layouts" / f"{size}.txt", size)
    for ablation in ablations:
        for mode in modes:
            for size in sizes:
                for qd in QDS:
                    name = f"{ablation}_{mode}_{size}_qd{qd}"
                    jobs.append({
                        "out": str(root / name),
                        "size": size,
                        "qd": qd,
                        "requests": requests_for(size),
                        "occupancy": E2_OCCUPANCY,
                        "read_pct": 100 if mode == "read" else 86,
                        "ablation": ablation,
                        "mode": mode,
                        "evict_trim": mode == "mix",
                        "mqsim": str(run_e1.DEFAULT_MQSIM),
                        "layout": str(root / "layouts" / f"{size}.txt"),
                        "die_log": True,
                    })
    return jobs


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=Path("/tmp/e2_matrix"))
    ap.add_argument("--ablation", action="append", choices=("B0", "I4a", "I4a+I4b", "full"))
    ap.add_argument("--size", action="append", choices=SIZES)
    ap.add_argument("--mode", action="append", choices=("read", "mix"))
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--stock-parity", action="store_true")
    args = ap.parse_args()
    ablations = args.ablation or ["B0", "I4a"]
    modes = args.mode or ["read", "mix"]
    args.root.mkdir(parents=True, exist_ok=True)

    jobs = []
    if args.stock_parity:
        # Same synthetic read, no KV layout. Stock ignores the layout tag and
        # cannot place the CSA map. B0 is rerun with an empty layout so the
        # two binaries see the same preconditioning path.
        for label, binary in (("stock", STOCK_MQSIM), ("b0_nolayout", run_e1.DEFAULT_MQSIM)):
            jobs.append({
                "out": str(args.root / f"parity_{label}_128k_qd128"),
                "size": "128k",
                "qd": 128,
                "requests": 4000,
                "occupancy": 95,
                "read_pct": 100,
                "ablation": "B0",
                "mode": "parity",
                "evict_trim": False,
                "mqsim": str(binary),
                "layout": "",
            })
    jobs.extend(build_jobs(args.root, ablations, modes, args.size))

    # run_e1 requires the layout file to exist. An empty layout path is the
    # parity case: write the config with an empty Preconditioning_Layout_File.
    results = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = [pool.submit(run_parity_or_job, job) for job in jobs]
        for fut in as_completed(futs):
            row = fut.result()
            results.append(row)
            print(json.dumps({"out": row["out"], "returncode": row["returncode"]}), flush=True)
            if row["returncode"] != 0:
                print(row["stderr"], file=sys.stderr)
    (args.root / "matrix_status.json").write_text(json.dumps(results, indent=2) + "\n")
    if any(r["returncode"] != 0 for r in results):
        raise SystemExit(1)


def run_parity_or_job(job: dict) -> dict:
    if job.get("layout"):
        return run_one(job)
    return run_nolayout(job)


def run_nolayout(job: dict) -> dict:
    """Parity run: precondition without the KV layout file."""
    out = Path(job["out"])
    out.mkdir(parents=True, exist_ok=True)
    text = run_e1.CONFIG.read_text()
    repl = {
        "{{ENABLE_BIMODAL_PLACEMENT}}": "false",
        "{{ENABLE_PLANE_ALIGNED_KV}}": "false",
        "{{ENABLE_DIE_INTERLEAVED_READ}}": "false",
        "{{ENABLE_BATCH_STRAGGLER_TSU}}": "false",
        "{{ENABLE_DEFERRED_TRIM}}": "false",
        "{{ENABLE_PROACTIVE_ZEROCOPY_ERASE}}": "false",
        "{{ENABLE_PERSISTENT_FDP}}": "false",
        "{{ENABLED_PRECONDITIONING}}": "true",
        "{{PRECONDITIONING_LAYOUT_FILE}}": "",
    }
    for key, value in repl.items():
        text = text.replace(key, value)
    text = text.replace(
        "<Enable_PerRequest_Logging>false</Enable_PerRequest_Logging>",
        "<Enable_PerRequest_Logging>true</Enable_PerRequest_Logging>",
    )
    (out / "ssdconfig.xml").write_text(text)
    (out / "workload.xml").write_text(
        run_e1.render_workload(
            run_e1.SIZES[job["size"]], job["qd"], job["requests"],
            job["occupancy"], job["read_pct"], 30,
        )
    )
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=run_e1.REPO, text=True).strip()
    stamp = {
        "git_commit": commit,
        "size": job["size"],
        "qd": job["qd"],
        "requests": job["requests"],
        "occupancy": job["occupancy"],
        "read_pct": job["read_pct"],
        "working_set": 30,
        "layout": "",
        "ablation": "B0",
        "e2_mode": "parity",
        "mqsim": job["mqsim"],
    }
    (out / "run_stamp.json").write_text(json.dumps(stamp, indent=2) + "\n")
    env = os.environ.copy()
    env.pop("MQSIM_KV_EVICT_TRIM", None)
    env["MQSIM_ADMISSION_STATS"] = str((out / "admission_stats.txt").resolve())
    proc = subprocess.run(
        [job["mqsim"], "-i", "ssdconfig.xml", "-w", "workload.xml"],
        cwd=out, capture_output=True, text=True, stdin=subprocess.DEVNULL, env=env,
    )
    (out / "mqsim_stdout.txt").write_text(proc.stdout)
    (out / "mqsim_stderr.txt").write_text(proc.stderr)
    stamp["returncode"] = proc.returncode
    (out / "run_stamp.json").write_text(json.dumps(stamp, indent=2) + "\n")
    return {"out": str(out), "returncode": proc.returncode, "stderr": (proc.stderr or proc.stdout)[-800:], "stamp": stamp}


if __name__ == "__main__":
    main()
