#!/usr/bin/env bash
# B0 parity gate: KV feature flags default OFF must not change FTL behavior on stock
# example geometry (examples/05-fdp). Byte-exact compare of the full MQSim result
# document against upstream baseline commit 3b84152.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
EX="$ROOT/examples/05-fdp"
WL="$EX/workload_shared.xml"
if [[ ! -f "$WL" ]]; then
  echo "Missing $WL" >&2
  exit 1
fi
pick_result_xml() {
  for cand in workload_shared_scenario_1.xml workload_scenario_1.xml workload_distinct_scenario_1.xml; do
    if [[ -f "$EX/$cand" ]]; then
      echo "$EX/$cand"
      return
    fi
  done
  echo "No result XML in $EX after MQSim run" >&2
  ls -la "$EX" >&2
  exit 1
}
build_and_run() {
  local bin="$1"
  local out="$2"
  rm -f "$out" "$EX"/workload_*_scenario_*.xml
  (cd "$EX" && "$bin" -i ssdconfig.xml -w workload_shared.xml </dev/null >/dev/null)
  cp "$(pick_result_xml)" "$out"
}
CUR="$ROOT/MQSim"
[[ -x "$CUR" ]] || make -j"$(nproc)" MQSim
build_and_run "$CUR" /tmp/mqsim-b0-current.xml
UPTREE="${UPTREE:-/tmp/mqsim-b0-upstream-3b84152}"
if [[ ! -d "$UPTREE" ]]; then
  git worktree add --detach "$UPTREE" 3b84152 >/dev/null
fi
make -C "$UPTREE" clean >/dev/null 2>&1 || true
make -C "$UPTREE" -j"$(nproc)" MQSim
build_and_run "$UPTREE/MQSim" /tmp/mqsim-b0-upstream.xml
make -j"$(nproc)" MQSim
if cmp -s /tmp/mqsim-b0-upstream.xml /tmp/mqsim-b0-current.xml; then
  echo "B0_PARITY: PASS (byte-exact result XML vs 3b84152 on examples/05-fdp)"
else
  echo "B0_PARITY: FAIL (result XML differs from upstream 3b84152)" >&2
  cmp -l /tmp/mqsim-b0-upstream.xml /tmp/mqsim-b0-current.xml | head -20 >&2 || true
  exit 1
fi