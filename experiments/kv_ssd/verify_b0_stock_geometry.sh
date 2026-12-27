#!/usr/bin/env bash
# Compare B0 (all KV flags OFF) on stock example FDP geometry vs upstream commit 3b84152.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
EX="$ROOT/examples/05-fdp"
WL="$EX/workload_shared.xml"
SSD="$EX/ssdconfig.xml"
if [[ ! -f "$WL" ]]; then
  echo "Missing $WL" >&2
  exit 1
fi
build_and_run() {
  local bin="$1"
  local out="$2"
  rm -f "$out"
  (cd "$EX" && "$bin" -i ssdconfig.xml -w workload_shared.xml >/dev/null)
  mv "$EX/workload_scenario_1.xml" "$out"
}
CUR="$ROOT/MQSim"
[[ -x "$CUR" ]] || make -j"$(nproc)" MQSim
build_and_run "$CUR" /tmp/mqsim-b0-current.xml
git stash push -u -m 'b0-verify-stash' --quiet 2>/dev/null || true
git checkout 3b84152 --quiet
make -j"$(nproc)" MQSim
build_and_run "$ROOT/MQSim" /tmp/mqsim-b0-upstream.xml
git checkout - --quiet
git stash pop --quiet 2>/dev/null || true
make -j"$(nproc)" MQSim
python3 - <<'PY'
import re, sys
def stats(path):
    t=open(path).read()
    keys=["Issued_UserIO_Flash_Read_Transaction","Issued_UserIO_Flash_Program_Transaction","Issued_Single_Flash_Read_CMD","Total_gc_executions"]
    return {k:int(m.group(1)) for k in keys if (m:=re.search(rf'{k}="(\d+)"',t))}
a,b=stats("/tmp/mqsim-b0-upstream.xml"),stats("/tmp/mqsim-b0-current.xml")
print("upstream",a)
print("current (KV flags default OFF)",b)
diff={k:a.get(k,0)-b.get(k,0) for k in set(a)|set(b)}
if all(v==0 for v in diff.values()):
    print("B0_PARITY: PASS (selected FTL counters match on examples/05-fdp)")
else:
    print("B0_PARITY: DIFF",diff)
    sys.exit(1)
PY