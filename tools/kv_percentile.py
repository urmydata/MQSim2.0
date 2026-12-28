#!/usr/bin/env python3
"""Compute P50/P99/P99.9 from a one-column CSV of integers (e.g. batch_latency_ns)."""
import argparse
import sys


def percentile(sorted_vals, p):
    if not sorted_vals:
        return float("nan")
    if len(sorted_vals) == 1:
        return float(sorted_vals[0])
    k = (len(sorted_vals) - 1) * (p / 100.0)
    f = int(k)
    c = min(f + 1, len(sorted_vals) - 1)
    if f == c:
        return float(sorted_vals[f])
    return sorted_vals[f] + (sorted_vals[c] - sorted_vals[f]) * (k - f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--column", type=int, default=0, help="0-based column index")
    ap.add_argument("--skip-header", action="store_true")
    args = ap.parse_args()
    vals = []
    with open(args.path) as f:
        for i, line in enumerate(f):
            if args.skip_header and i == 0:
                continue
            line = line.strip()
            if not line:
                continue
            parts = line.split(",")
            if args.column >= len(parts):
                continue
            try:
                vals.append(int(parts[args.column]))
            except ValueError:
                continue
    vals.sort()
    for p in (50, 99, 99.9):
        print(f"p{p}\t{percentile(vals, p):.0f}")


if __name__ == "__main__":
    main()