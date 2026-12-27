#!/usr/bin/env python3
"""Run Phase-1 factorial (8 ablations × NE/EC) through MQSim."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

PKG_ROOT = Path(__file__).resolve().parent
if str(PKG_ROOT) not in sys.path:
    sys.path.insert(0, str(PKG_ROOT))

from _trace_engine import convert_trace  # noqa: E402
from convert_mooncake_trace import DEFAULT_INPUT, resolve_input  # noqa: E402

REPO_ROOT = PKG_ROOT.parent.parent
DEFAULT_MQSIM = REPO_ROOT / "MQSim"
CONFIGS = PKG_ROOT / "configs"

TRACE_GEOMETRY_VERSION = "p1-256plane-v1"
# Arrival timestamps use ts_ms*1e6/time_scale. Lower => denser load (higher Read BW).
TIME_SCALE = {"non_ec": 0.12, "ec": 0.65}

# Layout file seeds ~95% watermark occupancy (§2.2); workload XML carries the same target.
INITIAL_OCCUPANCY_BY_REGIME = {"ne": "90", "ec": "90"}
MIN_MAPPED_FRAC_PCT = 90.0


@dataclass(frozen=True)
class Ablation:
    name: str
    bimodal: bool = False
    batch_straggler: bool = False
    idea3: bool = False


ABLATIONS: list[Ablation] = [
    Ablation("B0"),
    Ablation("I1", bimodal=True),
    Ablation("I2", batch_straggler=True),
    Ablation("I3", idea3=True),
    Ablation("I1_I2", bimodal=True, batch_straggler=True),
    Ablation("I1_I3", bimodal=True, idea3=True),
    Ablation("I2_I3", batch_straggler=True, idea3=True),
    Ablation("full", bimodal=True, batch_straggler=True, idea3=True),
]

REGIMES = {
    "ne": ("non_ec", "ssdconfig_p1_ne.xml"),
    "ec": ("ec", "ssdconfig_p1_ec.xml"),
}


def bool_xml(v: bool) -> str:
    return "true" if v else "false"


def render_template(text: str, mapping: dict[str, str]) -> str:
    out = text
    for k, v in mapping.items():
        out = out.replace("{{" + k + "}}", v)
    return out


def trace_engine_stamp(
    input_path: Path,
    *,
    max_requests: int,
    watermark_frac: float,
    trim_on: bool,
) -> str:
    digest = hashlib.sha256(input_path.read_bytes()).hexdigest()
    payload = {
        "input_sha256": digest,
        "max_requests": max_requests,
        "watermark_frac": watermark_frac,
        "trim_on": trim_on,
        "time_scale": TIME_SCALE,
        "geometry_version": TRACE_GEOMETRY_VERSION,
    }
    return json.dumps(payload, sort_keys=True) + "\n"


def ensure_traces(
    generated: Path,
    input_path: Path,
    max_requests: int,
    *,
    watermark_frac: float = 0.70,
    trim_on: bool = True,
) -> None:
    import shutil

    stamp = generated / ".trace_engine_stamp"
    desired = trace_engine_stamp(
        input_path,
        max_requests=max_requests,
        watermark_frac=watermark_frac,
        trim_on=trim_on,
    )
    if not stamp.is_file() or stamp.read_text() != desired:
        for mode in ("non_ec", "ec"):
            d = generated / f"p1_{mode}"
            if d.is_dir():
                shutil.rmtree(d)
        stamp.write_text(desired)
    for mode in ("non_ec", "ec"):
        out = generated / f"p1_{mode}"
        trace = out / "kv.trace"
        if trace.is_file():
            continue
        convert_trace(
            input_path,
            out,
            mode=mode,
            max_requests=max_requests,
            trim_on=trim_on,
            watermark_frac=watermark_frac,
            time_scale=TIME_SCALE[mode],
        )


def run_one(
    mqsim: Path,
    regime_key: str,
    ablation: Ablation,
    *,
    generated: Path,
    dry_run: bool,
    timeout: int,
    cmd_suspension: str | None = None,
) -> dict:
    mode, ssd_tpl_name = REGIMES[regime_key]
    trace_dir = generated / f"p1_{mode}"
    run_dir = generated / "runs" / f"{regime_key}_{ablation.name}"
    run_dir.mkdir(parents=True, exist_ok=True)

    layout = trace_dir / "preconditioning_layout.txt"
    ssd_tpl = (CONFIGS / ssd_tpl_name).read_text()
    wl_tpl = (CONFIGS / "workload_trace.xml").read_text()
    precond = True
    use_layout_file = True
    if not layout.is_file():
        raise FileNotFoundError(f"preconditioning layout required: {layout}")
    ssd_xml = render_template(
        ssd_tpl,
        {
            "ENABLE_BIMODAL_PLACEMENT": bool_xml(ablation.bimodal),
            "ENABLE_BATCH_STRAGGLER_TSU": bool_xml(ablation.batch_straggler),
            "ENABLE_PERSISTENT_FDP": bool_xml(ablation.idea3),
            "ENABLE_DEFERRED_TRIM": bool_xml(ablation.idea3),
            "ENABLE_PROACTIVE_ZEROCOPY_ERASE": bool_xml(ablation.idea3),
            "ENABLED_PRECONDITIONING": bool_xml(precond),
            "PRECONDITIONING_LAYOUT_FILE": str(layout.resolve()) if use_layout_file else "",
        },
    )
    wl_xml = render_template(
        wl_tpl,
        {
            "TRACE_FILE": str((trace_dir / "kv.trace").resolve()),
            "SIDECAR_FILE": str((trace_dir / "kv.trace.sidecar").resolve()),
            "BATCH_LOG_PREFIX": str((run_dir / "kv").resolve()),
            "INITIAL_OCCUPANCY_PERCENTAGE": INITIAL_OCCUPANCY_BY_REGIME[regime_key],
        },
    )
    if cmd_suspension is not None:
        ssd_xml = re.sub(
            r"<CMD_Suspension_Support>[A-Z_]*</CMD_Suspension_Support>",
            f"<CMD_Suspension_Support>{cmd_suspension}</CMD_Suspension_Support>",
            ssd_xml,
        )
    (run_dir / "ssdconfig.xml").write_text(ssd_xml)
    (run_dir / "workload.xml").write_text(wl_xml)

    meta = {
        "regime": regime_key,
        "ablation": ablation.name,
        "mode": mode,
        "flags": {
            "bimodal": ablation.bimodal,
            "batch_straggler": ablation.batch_straggler,
            "idea3": ablation.idea3,
        },
    }

    if dry_run:
        meta["status"] = "dry_run"
        return meta

    t0 = time.time()
    mqsim = Path(mqsim).resolve()
    run_env = os.environ.copy()
    run_env["MQSIM_PHASE1_RESULTS_MD"] = str(PKG_ROOT / "PHASE1_RESULTS.md")
    proc = subprocess.run(
        [str(mqsim), "-i", "ssdconfig.xml", "-w", "workload.xml"],
        cwd=run_dir,
        capture_output=True,
        text=True,
        timeout=timeout,
        stdin=subprocess.DEVNULL,
        env=run_env,
    )
    meta["returncode"] = proc.returncode
    meta["wall_seconds"] = round(time.time() - t0, 2)
    mapped_pct: float | None = None
    m = re.search(
        r"mapped (\d+) \(([0-9.]+)% of logical capacity\)",
        proc.stdout,
    )
    if m:
        mapped_pct = float(m.group(2))
    meta["mapped_frac_pct"] = mapped_pct
    ok = proc.returncode == 0
    if ok and mapped_pct is not None and mapped_pct < MIN_MAPPED_FRAC_PCT:
        ok = False
        meta["mapped_frac_fail"] = True
    meta["status"] = "ok" if ok else "failed"
    (run_dir / "mqsim_stdout.txt").write_text(proc.stdout)
    (run_dir / "mqsim_stderr.txt").write_text(proc.stderr)
    return meta


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--mqsim", type=Path, default=DEFAULT_MQSIM)
    ap.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    ap.add_argument("--generated", type=Path, default=PKG_ROOT / "generated")
    ap.add_argument("--max-requests", type=int, default=3000)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only", help="Run one config: e.g. ne_B0 or ec_full")
    ap.add_argument("--timeout", type=int, default=7200)
    ap.add_argument(
        "--cmd-suspension",
        choices=("PROGRAM_ERASE", "ERASE", "NONE", "PROGRAM"),
        default=None,
        help="Override <CMD_Suspension_Support> in generated ssdconfig.xml",
    )
    args = ap.parse_args()

    generated = args.generated.resolve()
    generated.mkdir(parents=True, exist_ok=True)

    try:
        inp = resolve_input(args.input)
    except FileNotFoundError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    if not args.dry_run and not args.mqsim.is_file():
        print(f"error: MQSim binary not found: {args.mqsim}", file=sys.stderr)
        return 2

    ensure_traces(generated, inp, args.max_requests)

    manifest: list[dict] = []
    for regime_key in REGIMES:
        for ab in ABLATIONS:
            tag = f"{regime_key}_{ab.name}"
            if args.only and args.only != tag:
                continue
            print(f"=== {tag} ===", flush=True)
            manifest.append(
                run_one(
                    args.mqsim,
                    regime_key,
                    ab,
                    generated=generated,
                    dry_run=args.dry_run,
                    timeout=args.timeout,
                    cmd_suspension=args.cmd_suspension,
                )
            )

    manifest_path = generated / "phase1_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Wrote {manifest_path} ({len(manifest)} configs)")
    failed = [m for m in manifest if m.get("status") == "failed"]
    if failed:
        print(f"PHASE1_DONE failed ({len(failed)} of {len(manifest)} runs)", flush=True)
        return 1
    print(f"PHASE1_DONE ok ({len(manifest)} runs)", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())