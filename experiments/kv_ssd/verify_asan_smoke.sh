#!/usr/bin/env bash
# ASAN/UBSAN smoke: tiny trace slice through MQSim (sidecar + batch logging).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
make clean >/dev/null 2>&1 || true
OPTFLAGS='-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer' \
  LDFLAGS='-fsanitize=address,undefined' make -j"$(nproc)" MQSim
GEN="$ROOT/experiments/kv_ssd/generated/asan_smoke"
rm -rf "$GEN"
INPUT_ARGS=()
if [[ -n "${TRACE_JSON:-}" ]]; then
  INPUT_ARGS=(--input "$TRACE_JSON")
fi
python3 "$ROOT/experiments/kv_ssd/run_phase1.py" --mqsim "$ROOT/MQSim" \
  --generated "$GEN" --only ne_B0 --max-requests 50 \
  --run-tag smoke --timeout 1800 "${INPUT_ARGS[@]}"
# Re-run the produced config under sanitizer abort-on-error to catch late reports.
RUN_DIR="$(python3 - <<PY
import json
from pathlib import Path
m=json.loads(Path("$GEN/phase1_manifest.json").read_text())
print(m["runs"][0]["run_dir"])
PY
)"
cd "$RUN_DIR"
ASAN_OPTIONS=detect_leaks=0:abort_on_error=1 UBSAN_OPTIONS=halt_on_error=1:print_stacktrace=1 \
  "$ROOT/MQSim" -i ssdconfig.xml -w workload.xml </dev/null >/tmp/asan_smoke_stdout.txt 2>/tmp/asan_smoke_stderr.txt
if grep -E -q "ERROR: AddressSanitizer|runtime error:" /tmp/asan_smoke_stderr.txt /tmp/asan_smoke_stdout.txt; then
  echo "ASAN smoke FAILED sanitizer report" >&2
  cat /tmp/asan_smoke_stderr.txt >&2
  exit 1
fi
if ! grep -q "total requests generated: 4444 total requests serviced:4444" /tmp/asan_smoke_stdout.txt; then
  echo "ASAN smoke FAILED: expected 4444/4444 serviced" >&2
  tail -20 /tmp/asan_smoke_stdout.txt >&2
  exit 1
fi
echo "ASAN smoke completed OK"
