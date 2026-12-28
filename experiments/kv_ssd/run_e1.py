#!/usr/bin/env python3
"""E1 motivation runs on B0: closed-loop random reads at KV and SWA sizes.

Each run uses the Phase-1 NE B0 device config: preemptible GC, stock GC
thresholds, 1 GiB write staging, Queue_Fetch_Size 4096. The device is
preconditioned from the stamped NE layout. Results go under --out.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import time
from pathlib import Path

PKG = Path(__file__).resolve().parent
REPO = PKG.parent.parent
CONFIG = PKG / "configs" / "ssdconfig_p1_ne.xml"
DEFAULT_LAYOUT = Path("/tmp/gc40_ne_B0/p1_non_ec/preconditioning_layout.txt")
DEFAULT_MQSIM = REPO / "MQSim"

# Request size is in 512-byte sectors. Page size is 16 KiB = 32 sectors.
SIZES = {
    "128k": 256,
    "256k": 512,
    "512k": 1024,
    "640k": 1280,
    "2m": 4096,
    "4m": 8192,
}


ABLATIONS = {
    "B0": (False, False, False, False, False),
    "I1": (True, False, False, False, False),
    "I2": (False, True, False, False, False),
    "I3": (False, False, True, False, False),
    "I4a": (False, False, False, True, False),
    "I4a+I4b": (False, False, False, True, True),
    "full": (True, True, True, False, False),
}


def render_ssd(layout: Path, per_request: bool, ablation: str) -> str:
    bimodal, straggler, idea3, plane_aligned, die_interleaved = ABLATIONS[ablation]
    text = CONFIG.read_text()
    repl = {
        "{{ENABLE_BIMODAL_PLACEMENT}}": "true" if bimodal else "false",
        "{{ENABLE_BATCH_STRAGGLER_TSU}}": "true" if straggler else "false",
        "{{ENABLE_DEFERRED_TRIM}}": "true" if idea3 else "false",
        "{{ENABLE_PROACTIVE_ZEROCOPY_ERASE}}": "true" if idea3 else "false",
        "{{ENABLE_PERSISTENT_FDP}}": "true" if idea3 else "false",
        "{{ENABLE_PLANE_ALIGNED_KV}}": "true" if plane_aligned else "false",
        "{{ENABLE_DIE_INTERLEAVED_READ}}": "true" if die_interleaved else "false",
        "{{ENABLED_PRECONDITIONING}}": "true",
        "{{PRECONDITIONING_LAYOUT_FILE}}": str(layout.resolve()),
    }
    for key, value in repl.items():
        text = text.replace(key, value)
    if "{{" in text:
        raise SystemExit("unresolved ssdconfig placeholder")
    if per_request:
        text = text.replace(
            "<Enable_PerRequest_Logging>false</Enable_PerRequest_Logging>",
            "<Enable_PerRequest_Logging>true</Enable_PerRequest_Logging>",
        )
    return text


def render_workload(sectors: int, qd: int, reads: int, occupancy: int, read_pct: int, working_set: int) -> str:
    return f"""<?xml version="1.0" encoding="us-ascii"?>
<MQSim_IO_Scenarios>
	<IO_Scenario>
		<IO_Flow_Parameter_Set_Synthetic>
			<Priority_Class>HIGH</Priority_Class>
			<Stream_Details>
				<Device_Level_Data_Caching_Mode>TURNED_OFF</Device_Level_Data_Caching_Mode>
				<Channel_IDs>0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15</Channel_IDs>
				<Chip_IDs>0,1</Chip_IDs>
				<Die_IDs>0,1</Die_IDs>
				<Plane_IDs>0,1,2,3</Plane_IDs>
				<Initial_Occupancy_Percentage>{occupancy}</Initial_Occupancy_Percentage>
				<Host_Completion_Check_Mode>INTERRUPT</Host_Completion_Check_Mode>
				<Host_Completion_Check_Delay>3000</Host_Completion_Check_Delay>
				<Host_Request_Submission_Delay>1000</Host_Request_Submission_Delay>
			</Stream_Details>
			<Working_Set_Percentage>{working_set}</Working_Set_Percentage>
			<Synthetic_Generator_Type>QUEUE_DEPTH</Synthetic_Generator_Type>
			<Read_Percentage>{read_pct}</Read_Percentage>
			<Address_Distribution>RANDOM_UNIFORM</Address_Distribution>
			<Percentage_of_Hot_Region>0</Percentage_of_Hot_Region>
			<Generated_Aligned_Addresses>true</Generated_Aligned_Addresses>
			<Address_Alignment_Unit>{sectors}</Address_Alignment_Unit>
			<Request_Size_Distribution>FIXED</Request_Size_Distribution>
			<Average_Request_Size>{sectors}</Average_Request_Size>
			<Variance_Request_Size>0</Variance_Request_Size>
			<Seed>321</Seed>
			<Average_No_of_Reqs_in_Queue>{qd}</Average_No_of_Reqs_in_Queue>
			<Intensity>32768</Intensity>
			<Stop_Time>0</Stop_Time>
			<Total_Requests_To_Generate>{reads}</Total_Requests_To_Generate>
			<FDPReclaimGroupIdentifier>0</FDPReclaimGroupIdentifier>
			<FDPPlacementHandle>0</FDPPlacementHandle>
		</IO_Flow_Parameter_Set_Synthetic>
	</IO_Scenario>
</MQSim_IO_Scenarios>
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--layout", type=Path, default=DEFAULT_LAYOUT)
    ap.add_argument("--mqsim", type=Path, default=DEFAULT_MQSIM)
    ap.add_argument("--size", choices=sorted(SIZES), required=True)
    ap.add_argument("--qd", type=int, default=128)
    ap.add_argument("--requests", type=int, default=4000)
    ap.add_argument("--occupancy", type=int, default=90)
    ap.add_argument("--read-pct", type=int, default=100)
    ap.add_argument("--working-set", type=int, default=30,
                    help="Percent of the device address range. 30 stays inside mapped CSA LPAs.")
    ap.add_argument("--ablation", choices=sorted(ABLATIONS), default="B0")
    ap.add_argument("--die-log", action="store_true")
    ap.add_argument("--timeout", type=int, default=7200)
    args = ap.parse_args()

    if not args.layout.is_file():
        raise SystemExit(f"missing layout {args.layout}")
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "ssdconfig.xml").write_text(render_ssd(args.layout, per_request=True, ablation=args.ablation))
    (args.out / "workload.xml").write_text(
        render_workload(SIZES[args.size], args.qd, args.requests, args.occupancy, args.read_pct, args.working_set)
    )
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO, text=True).strip()
    stamp = {
        "git_commit": commit,
        "size": args.size,
        "sectors": SIZES[args.size],
        "qd": args.qd,
        "requests": args.requests,
        "occupancy": args.occupancy,
        "read_pct": args.read_pct,
        "working_set": args.working_set,
        "layout": str(args.layout.resolve()),
        "ablation": args.ablation,
        "regime": "ne",
    }
    (args.out / "run_stamp.json").write_text(json.dumps(stamp, indent=2) + "\n")

    env = os.environ.copy()
    env["MQSIM_ADMISSION_STATS"] = str((args.out / "admission_stats.txt").resolve())
    if args.die_log:
        env["MQSIM_KV_DIE_LOG"] = str((args.out / "die.csv").resolve())
    else:
        env.pop("MQSIM_KV_DIE_LOG", None)
    t0 = time.time()
    proc = subprocess.run(
        [str(args.mqsim.resolve()), "-i", "ssdconfig.xml", "-w", "workload.xml"],
        cwd=args.out,
        capture_output=True,
        text=True,
        timeout=args.timeout,
        stdin=subprocess.DEVNULL,
        env=env,
    )
    (args.out / "mqsim_stdout.txt").write_text(proc.stdout)
    (args.out / "mqsim_stderr.txt").write_text(proc.stderr)
    stamp["returncode"] = proc.returncode
    stamp["wall_seconds"] = round(time.time() - t0, 2)
    mapped = re.search(r"mapped (\d+) \(([0-9.]+)% of logical capacity\)", proc.stdout)
    if mapped:
        stamp["mapped_pages"] = int(mapped.group(1))
        stamp["mapped_pct"] = float(mapped.group(2))
    serviced = re.search(r"total requests generated:\s*(\d+)\s+total requests serviced:\s*(\d+)", proc.stdout)
    if serviced:
        stamp["generated"] = int(serviced.group(1))
        stamp["serviced"] = int(serviced.group(2))
    (args.out / "run_stamp.json").write_text(json.dumps(stamp, indent=2) + "\n")
    if proc.returncode != 0:
        raise SystemExit(proc.returncode)


if __name__ == "__main__":
    main()
