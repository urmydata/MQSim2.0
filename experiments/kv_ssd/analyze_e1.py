#!/usr/bin/env python3
"""Summarize one E1 B0 run: bandwidth, tail, multiplane use, die collisions."""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
from kv_percentile import percentile  # noqa: E402

CEILING_MBPS = 25600.0  # 16 channels * 1600 MT/s * 1 byte


def xml_text(run: Path) -> str:
    return (run / "workload_scenario_1.xml").read_text(errors="replace")


def xml_num(text: str, key: str) -> float | None:
    m = re.search(rf"<{key}>([^<]+)</{key}>", text) or re.search(rf'{key}="([^"]+)"', text)
    if not m or m.group(1) == "N/A":
        return None
    return float(m.group(1))


def request_latencies_ns(run: Path) -> list[int]:
    files = list(run.glob("*.requests.csv"))
    if not files:
        return []
    out = []
    with files[0].open() as f:
        for row in csv.DictReader(f):
            if row.get("type") == "READ" or row.get("type") == "0":
                out.append(int(row["device_response_ns"]))
            elif row.get("type", "").upper() == "READ":
                out.append(int(row["device_response_ns"]))
    if not out:
        with files[0].open() as f:
            for row in csv.DictReader(f):
                if row.get("type", "").upper().startswith("R") or row.get("type") == "READ":
                    out.append(int(row["device_response_ns"]))
    return out


def die_metrics(path: Path) -> dict:
    """Die collision: a host read whose issued pages touch one die more than once.

    Multiplane use is counted from the result XML. This function uses the die
    log, where host reads carry a nonzero request id.
    """
    pages: dict[str, list[tuple[str, str, str]]] = defaultdict(list)
    commands: dict[tuple[str, str, str, str], int] = defaultdict(int)
    if not path.is_file():
        return {}
    with path.open() as f:
        for row in csv.DictReader(f):
            if row["event"] != "issue" or row["type"] != "READ" or row["source"] != "USERIO":
                continue
            if row["request_id"] == "0":
                continue
            pages[row["request_id"]].append((row["channel"], row["chip"], row["die"]))
            commands[(row["time_ns"], row["channel"], row["chip"], row["die"])] += 1
    if not pages:
        return {"die_log_requests": 0}
    collided = 0
    page_n = 0
    die_n = 0
    for dies in pages.values():
        page_n += len(dies)
        distinct = len(set(dies))
        die_n += distinct
        if distinct < len(dies):
            collided += 1
    return {
        "die_log_requests": len(pages),
        "die_collision_request_frac": collided / len(pages),
        "mean_pages_per_request": page_n / len(pages),
        "mean_distinct_dies_per_request": die_n / len(pages),
        "mean_planes_per_read_cmd": (sum(commands.values()) / len(commands)) if commands else None,
    }


def summarize(run: Path) -> dict:
    stamp = json.loads((run / "run_stamp.json").read_text())
    text = xml_text(run)
    read_bw = xml_num(text, "Bandwidth_Workload_Window_Read")
    if read_bw is None:
        read_bw = xml_num(text, "Bandwidth_Read")
    read_mbps = None if read_bw is None else read_bw / 1e6
    write_bw = xml_num(text, "Bandwidth_Workload_Window_Write")
    if write_bw is None:
        write_bw = xml_num(text, "Bandwidth_Write")
    write_mbps = None if write_bw is None else write_bw / 1e6
    trim_n = 0
    write_n = 0
    read_n = 0
    req_files = list(run.glob("*.requests.csv"))
    if req_files:
        with req_files[0].open() as f:
            for row in csv.DictReader(f):
                kind = row.get("type", "").upper()
                if kind == "TRIM":
                    trim_n += 1
                elif kind == "WRITE":
                    write_n += 1
                elif kind == "READ":
                    read_n += 1
    single = xml_num(text, "Issued_Single_Flash_Read_CMD") or 0
    multi = xml_num(text, "Issued_Flash_Multiplane_Read_CMD") or 0
    lats = sorted(request_latencies_ns(run))
    out = {
        "run": str(run),
        "commit": stamp.get("git_commit"),
        "ablation": stamp.get("ablation"),
        "size": stamp.get("size"),
        "qd": stamp.get("qd"),
        "occupancy": stamp.get("occupancy"),
        "read_pct": stamp.get("read_pct"),
        "working_set": stamp.get("working_set"),
        "generated": stamp.get("generated"),
        "serviced": stamp.get("serviced"),
        "mapped_pct": stamp.get("mapped_pct"),
        "read_MBps": read_mbps,
        "write_MBps": write_mbps,
        "ceiling_MBps": CEILING_MBPS,
        "pct_of_ceiling": None if read_mbps is None else 100.0 * read_mbps / CEILING_MBPS,
        "read_iops": xml_num(text, "IOPS_Workload_Window_Read") or xml_num(text, "IOPS_Read"),
        "write_iops": xml_num(text, "IOPS_Workload_Window_Write") or xml_num(text, "IOPS_Write"),
        "logged_reads": read_n,
        "logged_writes": write_n,
        "logged_trims": trim_n,
        "user_read_pages": xml_num(text, "Issued_UserIO_Flash_Read_Transaction"),
        "user_programs": xml_num(text, "Issued_UserIO_Flash_Program_Transaction"),
        "gc_programs": xml_num(text, "Issued_GC_Flash_Program_Transaction"),
        "gc_executions": xml_num(text, "Total_GC_Executions"),
        "single_read_cmds": single,
        "multiplane_read_cmds": multi,
        "multiplane_cmd_frac": None if (single + multi) == 0 else multi / (single + multi),
        "read_p50_us": None if not lats else percentile(lats, 50) / 1e3,
        "read_p99_us": None if not lats else percentile(lats, 99) / 1e3,
        "read_p999_us": None if not lats else percentile(lats, 99.9) / 1e3,
        "read_samples": len(lats),
    }
    out.update(die_metrics(run / "die.csv"))
    adm = run / "admission_stats.txt"
    if adm.is_file():
        stats = {}
        for line in adm.read_text().splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                stats[k] = v
        out["chip_busy_pct"] = float(stats["mean_chip_busy_pct"]) if "mean_chip_busy_pct" in stats else None
        out["die_busy_pct"] = float(stats["mean_die_busy_pct"]) if "mean_die_busy_pct" in stats else None
        out["cache_reject"] = int(float(stats["cache_reject"])) if "cache_reject" in stats else None
        out["staging_peak"] = int(float(stats["staging_peak_bytes"])) if "staging_peak_bytes" in stats else None
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+", type=Path)
    args = ap.parse_args()
    rows = [summarize(run) for run in args.runs]
    print(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
