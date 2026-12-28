#!/usr/bin/env python3
"""Convert Mooncake JSONL to MQSim KV trace + sidecar (Phase 1 defaults)."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

PKG_ROOT = Path(__file__).resolve().parent
if str(PKG_ROOT) not in sys.path:
    sys.path.insert(0, str(PKG_ROOT))

from _trace_engine import convert_trace  # noqa: E402

DEFAULT_INPUT = Path(
    "/home/ubuntu/.cursor/projects/workspace/uploads/toolagent_trace.jsonl"
)
FALLBACK_INPUT = Path(
    "/home/ubuntu/.cursor/projects/workspace/uploads/toolagent_trace_eb19.jsonl"
)
DEFAULT_OUT = PKG_ROOT / "generated"


def resolve_input(path: Path) -> Path:
    if path.is_file():
        return path
    if path == DEFAULT_INPUT and FALLBACK_INPUT.is_file():
        return FALLBACK_INPUT
    raise FileNotFoundError(path)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    ap.add_argument("--output-dir", type=Path, default=None)
    ap.add_argument("--mode", choices=("non_ec", "ec"), required=True)
    ap.add_argument("--max-requests", type=int, default=3000)
    ap.add_argument("--watermark", type=float, default=0.95)
    ap.add_argument("--trim", dest="trim", action="store_true", default=True)
    ap.add_argument("--no-trim", dest="trim", action="store_false")
    ap.add_argument("--time-scale", type=float, default=1.0)
    ap.add_argument("--shard-id", type=int, default=0)
    args = ap.parse_args()

    try:
        inp = resolve_input(args.input)
    except FileNotFoundError as e:
        print(f"error: input trace not found: {e}", file=sys.stderr)
        return 2

    out_dir = args.output_dir or (DEFAULT_OUT / f"p1_{args.mode}")
    result = convert_trace(
        inp,
        out_dir,
        mode=args.mode,
        shard_id=args.shard_id,
        watermark_frac=args.watermark,
        trim_on=args.trim,
        time_scale=args.time_scale,
        max_requests=args.max_requests,
    )

    meta = {
        "input": str(inp),
        "input_sha256": sha256_file(inp),
        "max_requests": args.max_requests,
        "mode": args.mode,
        "watermark": args.watermark,
        "trim_on": args.trim,
        "time_scale": args.time_scale,
        "working_set_sectors": result.stats.working_set_sectors,
        "trace_io_lines": result.stats.trace_lines,
        "requests": result.stats.requests,
        "shard_reads": result.stats.shard_reads,
        "shard_writes": result.stats.shard_writes,
        "shard_trims": result.stats.shard_trims,
    }
    (out_dir / "convert_meta.json").write_text(json.dumps(meta, indent=2) + "\n")

    print(f"Wrote {result.trace_path} ({result.stats.trace_lines} I/O lines)")
    print(f"Wrote {result.sidecar_path}")
    print(f"Wrote {result.batch_meta_path}")
    print(f"Wrote {result.preconditioning_path} ({len(result.preconditioning_path.read_text().splitlines())} rows)")
    print(
        f"shard0 READ/WRITE/TRIM: {result.stats.shard_reads}/"
        f"{result.stats.shard_writes}/{result.stats.shard_trims}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())