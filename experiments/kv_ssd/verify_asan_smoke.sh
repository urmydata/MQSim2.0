#!/usr/bin/env bash
# ASAN/UBSAN smoke: tiny trace slice through MQSim (sidecar + batch logging).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
make clean >/dev/null 2>&1 || true
CXXFLAGS='-std=c++17 -Wall -Wextra -Wpedantic -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer' \
  LDFLAGS='-fsanitize=address,undefined' make -j"$(nproc)" MQSim
TRACE_JSON="${TRACE_JSON:-/home/ubuntu/.cursor/projects/workspace/uploads/toolagent_trace.jsonl}"
GEN="$ROOT/experiments/kv_ssd/generated/asan_smoke"
python3 "$ROOT/experiments/kv_ssd/convert_mooncake_trace.py" \
  --input "$TRACE_JSON" --output-dir "$GEN/p1_ec" --mode ec --max-requests 200
RUN="$GEN/run"
mkdir -p "$RUN"
python3 "$ROOT/experiments/kv_ssd/run_phase1.py" --mqsim "$ROOT/MQSim" --only ec_B0 \
  --max-requests 200 --input "$TRACE_JSON" --dry-run >/dev/null
# Re-use phase1 render with 40% occupancy template
python3 - <<'PY'
from pathlib import Path
import sys
sys.path.insert(0, str(Path("experiments/kv_ssd")))
from run_phase1 import run_one, ABLATIONS, REGIMES
from run_phase1 import DEFAULT_MQSIM, GENERATED
run_one(DEFAULT_MQSIM, "ec", next(a for a in ABLATIONS if a.name == "B0"), dry_run=False, timeout=600)
PY
ASAN_RUN="$ROOT/experiments/kv_ssd/generated/runs/ec_B0"
cd "$ASAN_RUN"
ASAN_OPTIONS=detect_leaks=0:abort_on_error=1 UBSAN_OPTIONS=abort_on_error=1 \
  "$ROOT/MQSim" -i ssdconfig.xml -w workload.xml
echo "ASAN smoke completed OK"