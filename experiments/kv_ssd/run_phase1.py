#!/usr/bin/env python3
"""Run Phase-1 factorial (8 ablations × NE/EC) through MQSim."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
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
REGISTRY_PATH = PKG_ROOT / "generated" / ".run_registry.json"
LEGACY_RUNS = PKG_ROOT / "generated" / "runs"

TRACE_GEOMETRY_VERSION = "p1-256plane-v1"
TIME_SCALE = {"non_ec": 0.12, "ec": 0.65}
RELAY_COUNT = 2

INITIAL_OCCUPANCY_BY_REGIME = {"ne": "90", "ec": "90"}
MIN_MAPPED_FRAC_PCT = 90.0
RELEASE_MAX_REQUESTS = 3000


@dataclass(frozen=True)
class Ablation:
    name: str
    bimodal: bool = False
    batch_straggler: bool = False
    idea3: bool = False
    plane_aligned: bool = False
    die_interleaved: bool = False


# Old I1 small-tier scatter is not in this set. I4a is the placement idea.
ABLATIONS: list[Ablation] = [
    Ablation("B0"),
    Ablation("I4a", plane_aligned=True),
    Ablation("I2", batch_straggler=True),
    Ablation("I3", idea3=True),
    Ablation("I4a_I2", plane_aligned=True, batch_straggler=True),
    Ablation("I4a_I3", plane_aligned=True, idea3=True),
    Ablation("I2_I3", batch_straggler=True, idea3=True),
    Ablation("full", plane_aligned=True, batch_straggler=True, idea3=True),
    Ablation("I4a_I4b", plane_aligned=True, die_interleaved=True),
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


def git_commit_sha() -> str:
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=REPO_ROOT,
            text=True,
        ).strip()
        return out if out else "unknown"
    except (subprocess.CalledProcessError, FileNotFoundError):
        return "unknown"


def input_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def count_lines(path: Path) -> int:
    with path.open() as f:
        return sum(1 for _ in f)


def sidecar_read_batch_count(path: Path) -> int:
    ids: set[int] = set()
    with path.open() as f:
        for line in f:
            cols = line.split()
            if len(cols) < 1:
                continue
            try:
                bid = int(cols[0])
            except ValueError:
                continue
            if bid != 0:
                ids.add(bid)
    return len(ids)


def trace_file_identity(generated: Path) -> dict:
    out: dict = {}
    for mode in ("non_ec", "ec"):
        d = generated / f"p1_{mode}"
        trace = d / "kv.trace"
        sidecar = d / "kv.trace.sidecar"
        if not trace.is_file() or not sidecar.is_file():
            raise FileNotFoundError(f"missing trace or sidecar under {d}")
        lines = count_lines(trace)
        out[mode] = {
            "trace_sha256": input_sha256(trace),
            "sidecar_sha256": input_sha256(sidecar),
            "trace_lines": lines,
            "expected_ops": lines * RELAY_COUNT,
            "expected_read_batches": sidecar_read_batch_count(sidecar) * RELAY_COUNT,
        }
    return out


def trace_engine_stamp_payload(
    input_path: Path,
    *,
    max_requests: int,
    watermark_frac: float,
    trim_on: bool,
    time_scale: dict[str, float] | None = None,
    generated: Path | None = None,
) -> dict:
    payload = {
        "input_sha256": input_sha256(input_path),
        "max_requests": max_requests,
        "slice": f"toolagent[:{max_requests}]",
        "watermark_frac": watermark_frac,
        "trim_on": trim_on,
        "time_scale": time_scale if time_scale is not None else TIME_SCALE,
        "geometry_version": TRACE_GEOMETRY_VERSION,
        "relay_count": RELAY_COUNT,
    }
    if generated is not None:
        payload["traces"] = trace_file_identity(generated)
    return payload


def trace_stamp_hash(payload: dict) -> str:
    blob = json.dumps(payload, sort_keys=True).encode()
    return hashlib.sha256(blob).hexdigest()[:12]


def classify_run_tag(*, max_requests: int, reproducer: bool, explicit: str | None) -> str:
    if reproducer:
        if explicit and explicit != "reproducer":
            raise SystemExit("error: reproducer env requires run_tag=reproducer")
        return "reproducer"
    if max_requests < RELEASE_MAX_REQUESTS:
        if explicit == "release":
            raise SystemExit(
                "error: refuse run_tag=release for a non-release slice "
                f"(max_requests={max_requests} < {RELEASE_MAX_REQUESTS})"
            )
        return explicit or "smoke"
    if explicit and explicit != "release":
        return explicit
    return "release"


def load_registry() -> list[dict]:
    if not REGISTRY_PATH.is_file():
        return []
    return json.loads(REGISTRY_PATH.read_text())


def save_registry(entries: list[dict]) -> None:
    REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)
    REGISTRY_PATH.write_text(json.dumps(entries, indent=2) + "\n")


def register_run_root(path: Path, *, commit: str, run_tag: str, stamp_hash: str) -> None:
    entries = [e for e in load_registry() if e.get("path") != str(path)]
    entries.append(
        {
            "path": str(path),
            "git_commit": commit,
            "run_tag": run_tag,
            "trace_stamp_hash": stamp_hash,
        }
    )
    save_registry(entries)


def assert_release_lane_clean(commit: str, stamp_hash: str, run_tag: str) -> None:
    if run_tag != "release":
        return
    for e in load_registry():
        if e.get("git_commit") != commit or e.get("trace_stamp_hash") != stamp_hash:
            continue
        if e.get("run_tag") in ("smoke", "reproducer"):
            raise SystemExit(
                f"error: refuse release runs — directory lane was used for "
                f"{e.get('run_tag')} at {e.get('path')}. "
                "Use a fresh generated root or remove registry entry."
            )


def runs_suite_root(
    generated: Path,
    *,
    commit: str,
    run_tag: str,
    stamp_hash: str,
) -> Path:
    return generated / "runs" / commit[:12] / run_tag / stamp_hash


def retire_legacy_runs() -> None:
    if LEGACY_RUNS.is_dir():
        legacy = LEGACY_RUNS.parent / "runs_legacy_mixed"
        if legacy.exists():
            shutil.rmtree(legacy)
        LEGACY_RUNS.rename(legacy)


def ensure_traces(
    generated: Path,
    input_path: Path,
    max_requests: int,
    *,
    watermark_frac: float = 0.70,
    trim_on: bool = True,
    time_scale: dict[str, float] | None = None,
) -> dict:
    scales = time_scale if time_scale is not None else TIME_SCALE
    stamp = generated / ".trace_engine_stamp"
    payload = trace_engine_stamp_payload(
        input_path,
        max_requests=max_requests,
        watermark_frac=watermark_frac,
        trim_on=trim_on,
        time_scale=scales,
    )
    desired_engine = json.dumps(payload, sort_keys=True) + "\n"
    if not stamp.is_file() or stamp.read_text() != desired_engine:
        for mode in ("non_ec", "ec"):
            d = generated / f"p1_{mode}"
            if d.is_dir():
                shutil.rmtree(d)
        stamp.write_text(desired_engine)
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
            time_scale=scales[mode],
        )
    return trace_engine_stamp_payload(
        input_path,
        max_requests=max_requests,
        watermark_frac=watermark_frac,
        trim_on=trim_on,
        time_scale=scales,
        generated=generated,
    )


def parse_flow_counts(stdout: str) -> dict[str, int | None]:
    gen = svc = None
    m = re.search(r"total requests generated:\s*(\d+)\s+total requests serviced:\s*(\d+)", stdout)
    if m:
        gen, svc = int(m.group(1)), int(m.group(2))
    return {"generated": gen, "serviced": svc}


def run_one(
    mqsim: Path,
    regime_key: str,
    ablation: Ablation,
    *,
    suite_root: Path,
    suite_meta: dict,
    dry_run: bool,
    timeout: int,
    cmd_suspension: str | None = None,
) -> dict:
    mode, ssd_tpl_name = REGIMES[regime_key]
    trace_dir = Path(suite_meta["generated_root"]) / f"p1_{mode}"
    run_dir = suite_root / f"{regime_key}_{ablation.name}"
    run_dir.mkdir(parents=True, exist_ok=True)

    layout = trace_dir / "preconditioning_layout.txt"
    if not layout.is_file():
        raise FileNotFoundError(f"preconditioning layout required: {layout}")

    ssd_tpl = (CONFIGS / ssd_tpl_name).read_text()
    wl_tpl = (CONFIGS / "workload_trace.xml").read_text()
    ssd_xml = render_template(
        ssd_tpl,
        {
            "ENABLE_BIMODAL_PLACEMENT": bool_xml(ablation.bimodal),
            "ENABLE_PLANE_ALIGNED_KV": bool_xml(ablation.plane_aligned),
            "ENABLE_DIE_INTERLEAVED_READ": bool_xml(ablation.die_interleaved),
            "ENABLE_BATCH_STRAGGLER_TSU": bool_xml(ablation.batch_straggler),
            "ENABLE_DEFERRED_TRIM": bool_xml(ablation.idea3),
            "ENABLE_PROACTIVE_ZEROCOPY_ERASE": bool_xml(ablation.idea3),
            "ENABLE_PERSISTENT_FDP": bool_xml(ablation.idea3),
            "ENABLED_PRECONDITIONING": bool_xml(True),
            "PRECONDITIONING_LAYOUT_FILE": str(layout.resolve()),
        },
    )
    wl_xml = render_template(
        wl_tpl,
        {
            "TRACE_FILE": str((trace_dir / "kv.trace").resolve()),
            "SIDECAR_FILE": str((trace_dir / "kv.trace.sidecar").resolve()),
            "BATCH_LOG_PREFIX": str((run_dir / "kv").resolve()),
            "INITIAL_OCCUPANCY_PERCENTAGE": str(
                suite_meta.get("occupancy", INITIAL_OCCUPANCY_BY_REGIME[regime_key])
            ),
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
    (run_dir / "run_stamp.json").write_text(json.dumps({**suite_meta, "regime": regime_key, "ablation": ablation.name}, indent=2) + "\n")

    meta = {
        "regime": regime_key,
        "ablation": ablation.name,
        "mode": mode,
        "run_dir": str(run_dir),
        "stamp": suite_meta,
        "flags": {
            "bimodal": ablation.bimodal,
            "batch_straggler": ablation.batch_straggler,
            "idea3": ablation.idea3,
            "plane_aligned": ablation.plane_aligned,
            "die_interleaved": ablation.die_interleaved,
        },
    }

    if dry_run:
        meta["status"] = "dry_run"
        return meta

    t0 = time.time()
    mqsim = Path(mqsim).resolve()
    run_env = os.environ.copy()
    run_env["MQSIM_PHASE1_RESULTS_MD"] = str(PKG_ROOT / "PHASE1_RESULTS.md")
    run_env["MQSIM_KV_STAGE_LOG"] = str((run_dir / "kv_stages.csv").resolve())
    run_env["MQSIM_ADMISSION_STATS"] = str((run_dir / "admission_stats.txt").resolve())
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
    meta.update(parse_flow_counts(proc.stdout))
    ok = proc.returncode == 0
    required_mapped = float(suite_meta.get("occupancy", MIN_MAPPED_FRAC_PCT))
    if ok and mapped_pct is not None and mapped_pct + 0.05 < required_mapped:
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
    ap.add_argument("--max-requests", type=int, default=RELEASE_MAX_REQUESTS)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--only", help="Run one config: e.g. ne_B0 or ec_full")
    ap.add_argument("--timeout", type=int, default=7200)
    ap.add_argument(
        "--run-tag",
        choices=("release", "smoke", "reproducer"),
        default=None,
        help="Lane tag (default: infer from max-requests and GARBAGE env)",
    )
    ap.add_argument(
        "--cmd-suspension",
        choices=("PROGRAM_ERASE", "ERASE", "NONE", "PROGRAM"),
        default=None,
    )
    ap.add_argument(
        "--retire-legacy-runs",
        action="store_true",
        help="Move generated/runs to runs_legacy_mixed before running",
    )
    ap.add_argument("--time-scale-ne", type=float, default=None)
    ap.add_argument("--time-scale-ec", type=float, default=None)
    ap.add_argument(
        "--occupancy",
        type=int,
        default=None,
        help="Initial occupancy percent. Default is the Phase-1 90.",
    )
    ap.add_argument(
        "--jobs",
        type=int,
        default=1,
        help="Run this many MQSim configs concurrently (each writes its own run dir)",
    )
    args = ap.parse_args()

    generated = args.generated.resolve()
    generated.mkdir(parents=True, exist_ok=True)
    if args.retire_legacy_runs:
        retire_legacy_runs()

    try:
        inp = resolve_input(args.input)
    except FileNotFoundError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2

    if not args.dry_run and not args.mqsim.is_file():
        print(f"error: MQSim binary not found: {args.mqsim}", file=sys.stderr)
        return 2

    reproducer = bool(os.environ.get("MQSIM_KV_SEED_MAPPED_GARBAGE_ALL"))
    run_tag = classify_run_tag(
        max_requests=args.max_requests,
        reproducer=reproducer,
        explicit=args.run_tag,
    )
    commit = git_commit_sha()
    ts_override = None
    if args.time_scale_ne is not None or args.time_scale_ec is not None:
        ts_override = {
            "non_ec": args.time_scale_ne if args.time_scale_ne is not None else TIME_SCALE["non_ec"],
            "ec": args.time_scale_ec if args.time_scale_ec is not None else TIME_SCALE["ec"],
        }
    stamp_payload = ensure_traces(
        generated, inp, args.max_requests, time_scale=ts_override
    )
    stamp_hash = trace_stamp_hash(stamp_payload)

    assert_release_lane_clean(commit, stamp_hash, run_tag)

    suite_root = runs_suite_root(
        generated, commit=commit, run_tag=run_tag, stamp_hash=stamp_hash
    )
    if args.only:
        # Never wipe the rest of a suite for a single-config rerun.
        only_dir = suite_root / args.only
        if only_dir.exists():
            shutil.rmtree(only_dir)
    elif run_tag == "release" and suite_root.exists():
        shutil.rmtree(suite_root)
    suite_root.mkdir(parents=True, exist_ok=True)
    register_run_root(suite_root, commit=commit, run_tag=run_tag, stamp_hash=stamp_hash)

    suite_meta = {
        "git_commit": commit,
        "run_tag": run_tag,
        "max_requests": args.max_requests,
        "trace_engine_stamp": stamp_payload,
        "trace_stamp_hash": stamp_hash,
        "generated_root": str(generated),
        "reproducer_env": reproducer,
        "cmd_suspension_override": args.cmd_suspension,
        "occupancy": args.occupancy if args.occupancy is not None else int(INITIAL_OCCUPANCY_BY_REGIME["ne"]),
    }
    (suite_root / "suite_stamp.json").write_text(json.dumps(suite_meta, indent=2) + "\n")

    jobs: list[tuple[str, str, Ablation]] = []
    for regime_key in REGIMES:
        for ab in ABLATIONS:
            tag = f"{regime_key}_{ab.name}"
            if args.only and args.only != tag:
                continue
            jobs.append((tag, regime_key, ab))

    manifest_runs: list[dict] = []
    workers = max(1, args.jobs)
    if workers == 1 or len(jobs) <= 1:
        for tag, regime_key, ab in jobs:
            print(f"=== {tag} ===", flush=True)
            manifest_runs.append(
                run_one(
                    args.mqsim,
                    regime_key,
                    ab,
                    suite_root=suite_root,
                    suite_meta=suite_meta,
                    dry_run=args.dry_run,
                    timeout=args.timeout,
                    cmd_suspension=args.cmd_suspension,
                )
            )
    else:
        from concurrent.futures import ThreadPoolExecutor, as_completed

        print(f"Running {len(jobs)} configs with --jobs {workers}", flush=True)
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futs = {}
            for tag, regime_key, ab in jobs:
                print(f"=== submit {tag} ===", flush=True)
                futs[
                    pool.submit(
                        run_one,
                        args.mqsim,
                        regime_key,
                        ab,
                        suite_root=suite_root,
                        suite_meta=suite_meta,
                        dry_run=args.dry_run,
                        timeout=args.timeout,
                        cmd_suspension=args.cmd_suspension,
                    )
                ] = tag
            by_tag: dict[str, dict] = {}
            for fut in as_completed(futs):
                tag = futs[fut]
                meta = fut.result()
                by_tag[tag] = meta
                print(
                    f"=== done {tag} status={meta.get('status')} "
                    f"svc={meta.get('serviced')} wall={meta.get('wall_seconds')} ===",
                    flush=True,
                )
            manifest_runs = [by_tag[tag] for tag, _, _ in jobs]

    manifest_path = generated / "phase1_manifest.json"
    if args.only and manifest_path.is_file():
        try:
            prev = json.loads(manifest_path.read_text())
        except json.JSONDecodeError:
            prev = {}
        prev_suite = prev.get("suite") if isinstance(prev, dict) else None
        same_suite = (
            isinstance(prev_suite, dict)
            and prev_suite.get("git_commit") == commit
            and prev_suite.get("run_tag") == run_tag
            and prev_suite.get("trace_stamp_hash") == stamp_hash
            and prev.get("runs_root") == str(suite_root)
        )
        if same_suite:
            kept = [
                row
                for row in prev.get("runs", [])
                if f"{row.get('regime', '')}_{row.get('ablation', '')}" != args.only
            ]
            manifest_runs = kept + manifest_runs
    manifest = {
        "suite": suite_meta,
        "runs_root": str(suite_root),
        "runs": manifest_runs,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Wrote {manifest_path} ({len(manifest_runs)} configs) -> {suite_root}")
    failed = [m for m in manifest_runs if m.get("status") == "failed"]
    if failed:
        print(f"PHASE1_DONE failed ({len(failed)} of {len(manifest_runs)} runs)", flush=True)
        return 1
    print(f"PHASE1_DONE ok ({len(manifest_runs)} runs)", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())