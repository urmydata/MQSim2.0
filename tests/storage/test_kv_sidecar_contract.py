"""Smoke tests for Mooncake trace converter sidecar contract."""
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CONVERTER = REPO / "experiments" / "kv_ssd" / "convert_mooncake_trace.py"
INPUT = Path("/home/ubuntu/.cursor/projects/workspace/uploads/toolagent_trace.jsonl")
OUT = REPO / "experiments" / "kv_ssd" / "generated" / "pytest_non_ec"


def test_convert_small_slice_line_counts_match():
    if not INPUT.is_file():
        return
    if OUT.exists():
        import shutil

        shutil.rmtree(OUT)
    subprocess.check_call(
        [
            sys.executable,
            str(CONVERTER),
            "--input",
            str(INPUT),
            "--output-dir",
            str(OUT),
            "--mode",
            "non_ec",
            "--max-requests",
            "50",
            "--trim-on",
        ]
    )
    trace_lines = (OUT / "kv.trace").read_text().strip().splitlines()
    side_lines = [ln for ln in (OUT / "kv.trace.sidecar").read_text().splitlines() if ln.strip() and not ln.startswith("#")]
    assert len(trace_lines) == len(side_lines)
    for tln, sln in zip(trace_lines, side_lines):
        parts = sln.split()
        assert len(parts) >= 3
        assert parts[1] in {"CSA", "SWA", "OTHER"}