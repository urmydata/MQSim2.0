# Phase 1 results (KV SSD / Mooncake slice)

**Verification (audit fix pass, 2026-12-27)**

| Gate | Result |
|------|--------|
| Build `-Wall -Wextra -Wpedantic -O2` | PASS |
| ASAN/UBSAN smoke (`verify_asan_smoke.sh`) | Run after Phase 1 (script uses `OPTFLAGS` + `LDFLAGS`) |
| B0 byte-exact XML vs `main` @ `3b84152` (`verify_b0_stock_geometry.sh`) | **PASS** |
| Stopped invalid pre-audit tmux `phase1-full-16` | DONE |
| Harness: `INITIAL_OCCUPANCY=95%`, `use_layout_file=True`, CSA/SWA LBA split, `Block_No_Per_Plane` 50 (NE) / 50 (EC), lazy FDP on P1 only | DONE |
| Full 16-run suite (`phase1-full-16` tmux) | **IN PROGRESS** — refresh tables below when `phase1_run.log` completes |

**Warm-up note:** Layout file seeds the trace **working-set** resident set at the 95% watermark (~43% of full logical namespace for the 3k-req slice); device capacity is larger than the Mooncake working set.

---

Metrics are from MQSim batch CSVs (`kv_batches.csv`) and per-request READ latencies. EC regime adds Monte Carlo k-of-(k+1) synthesis (k=10, 2000 reps, i.i.d. shard-0 READ distribution).

## Regime `ne`

| Ablation | Batch p50 | Batch p99 | Batch p99.9 | READ p99 | N batches | WAF |
|---|---:|---:|---:|---:|---:|---:|
| B0 | — | — | — | — | 0 | — |
| I1 | — | — | — | — | 0 | — |
| I1_I2 | — | — | — | — | 0 | — |
| I1_I3 | — | — | — | — | 0 | — |
| I2 | — | — | — | — | 0 | — |
| I2_I3 | — | — | — | — | 0 | — |
| I3 | — | — | — | — | 0 | — |
| full | — | — | — | — | 0 | — |

## Regime `ec`

| Ablation | Batch p50 | Batch p99 | Batch p99.9 | EC synth p99 | EC synth p99.9 | N batches | WAF |
|---|---:|---:|---:|---:|---:|---:|---:|
| B0 | — | — | — | — | — | 0 | — |
| I1 | — | — | — | — | — | 0 | — |
| I1_I2 | — | — | — | — | — | 0 | — |
| I1_I3 | — | — | — | — | — | 0 | — |
| I2 | — | — | — | — | — | 0 | — |
| I2_I3 | — | — | — | — | — | 0 | — |
| I3 | — | — | — | — | — | 0 | — |
| full | — | — | — | — | — | 0 | — |

**Go/No-Go:** Pending full 16-run metrics and mechanism counters (`analyze_phase1.py` → update this file).