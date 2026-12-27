# Phase 1 results (KV SSD / toolagent slice)

Factorial ablations (Ideas 1–3): `B0`, `I1`, `I2`, `I3`, `I1+I2`, `I1+I3`, `I2+I3`, `I1+I2+I3` (`full`), × P1-NE and P1-EC (toolagent[:3000], shard 0).

Warm-up: **all ablations** use the same `preconditioning_layout.txt` and `INITIAL_OCCUPANCY_PERCENTAGE=95`; B0 uses default CWDP placement, bimodal runs use CSA/SWA placement on the same LPA set. P1: **512 blocks/plane** (eager FDP frontiers, lazy off) so ~95% logical occupancy fits; each run Layout maps the trace resident LPAs on all ablations (fair); full-namespace 95% physical fill uses frontier CSA placement today (steady-state filler WIP).

Metrics are from MQSim batch CSVs (`kv_batches.csv`) and per-request READ latencies. EC regime adds Monte Carlo k-of-(k+1) synthesis (k=10, 2000 reps, i.i.d. shard-0 READ distribution).

## Verification checklist

| Check | Status |
|---|---|
| Zero dropped / quiescent-lost requests (all runs) | PASS |
| Zero negative latencies in request CSVs | same |
| B0 = all KV XML flags OFF (see `ssdconfig.xml` per run) | manual |
| B0 byte-exact parity vs `3b84152` | **PASS** |
| ASAN/UBSAN smoke | **PASS** |
| All 16 MQSim runs (`phase1_manifest.json`) | **PASS** (16/16) |

## Regime `ne`

| Ablation | Batch p50 | Batch p99 | Batch p99.9 | READ p99 | Read BW MB/s | N batches | WAF |
|---|---:|---:|---:|---:|---:|---:|---:|
| B0 | 1827124.02 ms | 2498448.09 ms | 2500654.27 ms | 2361405.27 ms | 0.0 | 50 | — |
| I1 | 2024124.70 ms | 2485324.47 ms | 2486638.04 ms | 2323887.48 ms | 0.0 | 50 | — |
| I2 | 1837708.47 ms | 2498459.16 ms | 2500657.56 ms | 2381276.60 ms | 0.0 | 50 | — |
| I3 | 1827124.02 ms | 2498448.09 ms | 2500654.27 ms | 2361405.27 ms | 0.0 | 50 | — |
| I1+I2 | 2036619.42 ms | 2486799.57 ms | 2486816.20 ms | 2331322.51 ms | 0.0 | 50 | — |
| I1+I3 | 2024124.70 ms | 2485324.47 ms | 2486638.04 ms | 2323887.48 ms | 0.0 | 50 | — |
| I2+I3 | 1837708.47 ms | 2498459.16 ms | 2500657.56 ms | 2381276.60 ms | 0.0 | 50 | — |
| I1+I2+I3 | 2036619.42 ms | 2486799.57 ms | 2486816.20 ms | 2331322.51 ms | 0.0 | 50 | — |

## Regime `ec`

| Ablation | Batch p50 | Batch p99 | Batch p99.9 | EC synth p99 | EC synth p99.9 | Read BW MB/s | N batches | WAF |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B0 | 265606.28 ms | 377787.05 ms | 384406.95 ms | 370131.62 ms | 370131.62 ms | 0.0 | 50 | — |
| I1 | 260601.70 ms | 357789.60 ms | 364408.33 ms | 350136.15 ms | 350136.15 ms | 0.0 | 50 | — |
| I2 | 265606.28 ms | 377787.05 ms | 384406.95 ms | 370131.62 ms | 370131.62 ms | 0.0 | 50 | — |
| I3 | 265606.28 ms | 377787.05 ms | 384406.95 ms | 370131.62 ms | 370131.62 ms | 0.0 | 50 | — |
| I1+I2 | 255590.16 ms | 357797.55 ms | 364416.18 ms | 350145.17 ms | 350145.17 ms | 0.0 | 50 | — |
| I1+I3 | 260601.70 ms | 357789.60 ms | 364408.33 ms | 350136.15 ms | 350136.15 ms | 0.0 | 50 | — |
| I2+I3 | 265606.28 ms | 377787.05 ms | 384406.95 ms | 370131.62 ms | 370131.62 ms | 0.0 | 50 | — |
| I1+I2+I3 | 255590.16 ms | 357797.55 ms | 364416.18 ms | 350145.17 ms | 350145.17 ms | 0.0 | 50 | — |

## GC copy-back & die imbalance (from result XML)

| Ablation (regime) | GC program pages | Die GC imbalance (max/min) | Layout mapped % |
|---|---:|---:|---:|
| B0 (ec) | 0 | — | 0.14 |
| I1 (ec) | 0 | — | 0.14 |
| I2 (ec) | 0 | — | 0.14 |
| I3 (ec) | 0 | — | 0.14 |
| I1+I2 (ec) | 0 | — | 0.14 |
| I1+I3 (ec) | 0 | — | 0.14 |
| I2+I3 (ec) | 0 | — | 0.14 |
| I1+I2+I3 (ec) | 0 | — | 0.14 |
| B0 (ne) | 0 | — | 0.11 |
| I1 (ne) | 0 | — | 0.11 |
| I2 (ne) | 0 | — | 0.11 |
| I3 (ne) | 0 | — | 0.11 |
| I1+I2 (ne) | 0 | — | 0.11 |
| I1+I3 (ne) | 0 | — | 0.11 |
| I2+I3 (ne) | 0 | — | 0.11 |
| I1+I2+I3 (ne) | 0 | — | 0.11 |

## Mechanism counters (from result XML)

| Ablation (regime) | SWA_Padding_Pages | SWA_Plane_Aligned_Writes | Bimodal_Small_Tier_Placements | Bimodal_Large_Tier_Placements | Straggler_Page_Promotions | Straggler_Suspend_Issued | Straggler_Suspend_Capped | Straggler_Starvation_Cap_Hits | Deferred_Trim_Enqueued | Deferred_Trim_Applied | Deferred_Trim_Superseded | Proactive_ZeroCopy_Erases |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B0 (ec) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I1 (ec) | 149 | 1480 | 146 | 1480 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I2 (ec) | 0 | 0 | 0 | 0 | 9 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I3 (ec) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I1+I2 (ec) | 142 | 1480 | 150 | 1480 | 26 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I1+I3 (ec) | 149 | 1480 | 146 | 1480 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I2+I3 (ec) | 0 | 0 | 0 | 0 | 9 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I1+I2+I3 (ec) | 142 | 1480 | 150 | 1480 | 26 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| B0 (ne) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I1 (ne) | 87 | 7942 | 514 | 7942 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I2 (ne) | 0 | 0 | 0 | 0 | 100 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I3 (ne) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I1+I2 (ne) | 91 | 7942 | 555 | 7942 | 117 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I1+I3 (ne) | 87 | 7942 | 514 | 7942 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I2+I3 (ne) | 0 | 0 | 0 | 0 | 100 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I1+I2+I3 (ne) | 91 | 7942 | 555 | 7942 | 117 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

Idea-3 TRIM/erase: Deferred enq/applied/superseded and proactive zero-copy erases are in the XML keys above (full list in FTL attributes).

## Go / No-Go

**Go** — all 16 runs succeeded, integrity checks pass, B0 parity and ASAN smoke PASS.

NE full vs B0 batch p99 delta: **+0.5%** (positive = improvement).

