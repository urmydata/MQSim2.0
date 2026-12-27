# Phase 1 results (KV SSD / toolagent slice)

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

