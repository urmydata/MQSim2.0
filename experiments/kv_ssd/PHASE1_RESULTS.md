# Phase 1 results (KV SSD / toolagent slice)

Factorial ablations (Ideas 1–3): `B0`, `I1`, `I2`, `I3`, `I1+I2`, `I1+I3`, `I2+I3`, `I1+I2+I3` (`full`), × P1-NE and P1-EC (toolagent[:3000], shard 0).

Warm-up: **all ablations** share `preconditioning_layout.txt` + stage-2 deterministic background filler to ~95% logical occupancy; P1 uses 256-plane shrunk geometry, lazy FDP write frontiers, PROGRAM_ERASE suspend, and One-Shot programming off. Trace engine stamps invalidate smoke vs release runs.

Metrics are from MQSim batch CSVs (`kv_batches.csv`) and per-request READ latencies. EC regime adds Monte Carlo k-of-(k+1) synthesis (k=10, 2000 reps, i.i.d. shard-0 READ distribution, RNG seed `phase1-ec:<tag>`).

## Batch latency definition

A KV batch is the set of sidecar-tagged shard operations that share one Mooncake request id (`batchId != 0`). Writes and TRIMs are emitted with `batchId = 0` and are not batch members. For a completed batch (`complete == 1`):

- **start** = `first_arrival_ns` = minimum host `Arrival_time` of any request in that batch
- **end** = `last_completion_ns` = host completion time of the last request of that batch
- **batch_latency_ns** = end − start

Batch p99 / p99.9 are percentiles of those completed-batch latencies. The harness guard `batch p99 < 5 s` uses this definition and is applied only after the definition above.

Read bandwidth guard: achieved/offered read BW ≥ 0.95. Achieved BW is `sum(READ bytes) / (max READ completion − min READ arrival)` from the request CSV. Offered BW is shard-read bytes from `batch_meta.csv` over the first-to-last batch arrival span.

## Verification checklist

| Check | Status |
|---|---|
| Zero dropped / quiescent-lost requests (all runs) | PASS |
| Zero negative latencies in request CSVs | same |
| B0 = all KV XML flags OFF (see `ssdconfig.xml` per run) | manual |
| B0 byte-exact parity vs `3b84152` | **PASS** |
| ASAN/UBSAN smoke | **PASS** |
| Manifest suite | `2dfc34bbe8cc` / `release` / max_req=3000 / stamp=b5ffc2826431` |
| All 16 MQSim runs (`phase1_manifest.json`) | **PASS** (16/16, integrity ok) |

## Run stamps (per row)

| Tag | commit | stamp | run_tag | max_req | gen/svc | N_batches | batch p99 | batch p99.9 | EC k-of-(k+1) p99 | Read BW | achieved/offered | WAF | GC programs | Deferred_Trim enq/applied | suspends | chip busy % |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ec_B0 | 2dfc34bbe8cc | b5ffc2826431 | release | 3000 | 241650/241650 | 2754 | 1887.73 ms | 8151.02 ms | 7832.94 ms | 0.3 | 1.034 | 2.471 | 1013282 | 0/0 | 0 | 0.1 |
| ec_I1 | 2dfc34bbe8cc | b5ffc2826431 | release | 3000 | 241650/241650 | 2754 | 7016.64 ms | 17784.36 ms | 17369.66 ms | 0.3 | 1.034 | 2.630 | 1122504 | 0/0 | 0 | 0.2 |
| ec_I2 | 2dfc34bbe8cc | b5ffc2826431 | release | 3000 | 241650/241650 | 2754 | 1902.63 ms | 8038.11 ms | 7944.88 ms | 0.3 | 1.034 | 2.477 | 1017221 | 0/0 | 560 | 0.1 |
| ec_I3 | 2dfc34bbe8cc | b5ffc2826431 | release | 3000 | 241650/241650 | 2754 | 2764.41 ms | 8150.59 ms | 8038.03 ms | 0.3 | 1.034 | 2.599 | 1101377 | 114/103 | 0 | 0.2 |
| ec_I1_I2 | 2dfc34bbe8cc | b5ffc2826431 | release | 3000 | 241650/241650 | 2754 | 8439.24 ms | 19381.32 ms | 18746.45 ms | 0.3 | 1.034 | 2.614 | 1111638 | 0/0 | 542 | 0.2 |
| ec_I1_I3 | 2dfc34bbe8cc | b5ffc2826431 | release | 3000 | 241650/241650 | 2754 | 7016.69 ms | 17784.36 ms | 17263.97 ms | 0.3 | 1.034 | 2.661 | 1144180 | 138/129 | 0 | 0.2 |
| ec_I2_I3 | 2dfc34bbe8cc | b5ffc2826431 | release | 3000 | 241650/241650 | 2754 | 3093.25 ms | 7801.68 ms | 7632.65 ms | 0.3 | 1.034 | 2.596 | 1099551 | 128/113 | 475 | 0.2 |
| ec_full | 2dfc34bbe8cc | b5ffc2826431 | release | 3000 | 241650/241650 | 2754 | 8500.07 ms | 19461.64 ms | 18960.32 ms | 0.3 | 1.034 | 2.680 | 1157495 | 155/132 | 480 | 0.2 |
| ne_B0 | 2dfc34bbe8cc | b5ffc2826431 | release | 3000 | 157690/157690 | 3702 | 9461.76 ms | 15072.43 ms | — | 0.2 | 1.085 | 1.696 | 3007881 | 0/0 | 0 | 0.1 |
| ne_I1 | 2dfc34bbe8cc | b5ffc2826431 | release | 3000 | 157690/157690 | 3702 | 12148.00 ms | 19278.87 ms | — | 0.2 | 1.085 | 1.894 | 3863988 | 0/0 | 0 | 0.1 |
| ne_I2 | 2dfc34bbe8cc | b5ffc2826431 | release | 3000 | 157690/157690 | 3702 | 9196.08 ms | 13617.25 ms | — | 0.2 | 1.085 | 1.704 | 3043639 | 0/0 | 665 | 0.1 |
| ne_I3 | 2dfc34bbe8cc | b5ffc2826431 | release | 3000 | 157690/157690 | 3702 | 8297.08 ms | 13627.09 ms | — | 0.2 | 1.085 | 1.607 | 2621832 | 415/393 | 0 | 0.1 |
| ne_I1_I2 | 2dfc34bbe8cc | b5ffc2826431 | release | 3000 | 157690/157690 | 3702 | 12505.23 ms | 20623.08 ms | — | 0.2 | 1.085 | 1.890 | 3847361 | 0/0 | 683 | 0.1 |
| ne_I1_I3 | 2dfc34bbe8cc | b5ffc2826431 | release | 3000 | 157690/157690 | 3702 | 7901.29 ms | 11135.47 ms | — | 0.2 | 1.085 | 1.615 | 2656872 | 859/714 | 0 | 0.1 |
| ne_I2_I3 | 2dfc34bbe8cc | b5ffc2826431 | release | 3000 | 157690/157690 | 3702 | 8377.22 ms | 11393.98 ms | — | 0.2 | 1.085 | 1.606 | 2620121 | 392/358 | 575 | 0.1 |
| ne_full | 2dfc34bbe8cc | b5ffc2826431 | release | 3000 | 157690/157690 | 3702 | 7263.19 ms | 10918.60 ms | — | 0.2 | 1.085 | 1.616 | 2660765 | 914/746 | 763 | 0.1 |

## Regime `ne`

| Ablation | Batch p50 | Batch p99 | Batch p99.9 | READ p99 | Read BW MB/s | N batches | WAF |
|---|---:|---:|---:|---:|---:|---:|---:|
| B0 | 1.31 ms | 9461.76 ms | 15072.43 ms | 9438.14 ms | 0.2 | 3702 | 1.696 |
| I1 | 7.46 ms | 12148.00 ms | 19278.87 ms | 12126.60 ms | 0.2 | 3702 | 1.894 |
| I2 | 930.7 µs | 9196.08 ms | 13617.25 ms | 9195.75 ms | 0.2 | 3702 | 1.704 |
| I3 | 832.6 µs | 8297.08 ms | 13627.09 ms | 8292.77 ms | 0.2 | 3702 | 1.607 |
| I1+I2 | 5.01 ms | 12505.23 ms | 20623.08 ms | 12502.37 ms | 0.2 | 3702 | 1.890 |
| I1+I3 | 7.42 ms | 7901.29 ms | 11135.47 ms | 7900.39 ms | 0.2 | 3702 | 1.615 |
| I2+I3 | 733.8 µs | 8377.22 ms | 11393.98 ms | 8366.26 ms | 0.2 | 3702 | 1.606 |
| I1+I2+I3 | 4.97 ms | 7263.19 ms | 10918.60 ms | 7262.59 ms | 0.2 | 3702 | 1.616 |

## Regime `ec`

| Ablation | Batch p50 | Batch p99 | Batch p99.9 | EC synth p99 | EC synth p99.9 | Read BW MB/s | N batches | WAF |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B0 | 99.73 ms | 1887.73 ms | 8151.02 ms | 7832.94 ms | 8206.73 ms | 0.3 | 2754 | 2.471 |
| I1 | 3.23 ms | 7016.64 ms | 17784.36 ms | 17369.66 ms | 18680.99 ms | 0.3 | 2754 | 2.630 |
| I2 | 1.86 ms | 1902.63 ms | 8038.11 ms | 7944.88 ms | 8047.07 ms | 0.3 | 2754 | 2.477 |
| I3 | 75.73 ms | 2764.41 ms | 8150.59 ms | 8038.03 ms | 8334.48 ms | 0.3 | 2754 | 2.599 |
| I1+I2 | 1.69 ms | 8439.24 ms | 19381.32 ms | 18746.45 ms | 21094.15 ms | 0.3 | 2754 | 2.614 |
| I1+I3 | 2.25 ms | 7016.69 ms | 17784.36 ms | 17263.97 ms | 18462.08 ms | 0.3 | 2754 | 2.661 |
| I2+I3 | 874.7 µs | 3093.25 ms | 7801.68 ms | 7632.65 ms | 8046.98 ms | 0.3 | 2754 | 2.596 |
| I1+I2+I3 | 1.58 ms | 8500.07 ms | 19461.64 ms | 18960.32 ms | 21156.27 ms | 0.3 | 2754 | 2.680 |

## GC copy-back & die imbalance (from result XML)

| Ablation (regime) | GC program pages | Die GC imbalance (max/min) | Layout mapped % |
|---|---:|---:|---:|
| B0 (ec) | 1013282 | — | 90.00 |
| I1 (ec) | 1122504 | — | 90.00 |
| I2 (ec) | 1017221 | — | 90.00 |
| I3 (ec) | 1101377 | — | 90.00 |
| I1+I2 (ec) | 1111638 | — | 90.00 |
| I1+I3 (ec) | 1144180 | — | 90.00 |
| I2+I3 (ec) | 1099551 | — | 90.00 |
| I1+I2+I3 (ec) | 1157495 | — | 90.00 |
| B0 (ne) | 3007881 | — | 90.00 |
| I1 (ne) | 3863988 | — | 90.00 |
| I2 (ne) | 3043639 | — | 90.00 |
| I3 (ne) | 2621832 | — | 90.00 |
| I1+I2 (ne) | 3847361 | — | 90.00 |
| I1+I3 (ne) | 2656872 | — | 90.00 |
| I2+I3 (ne) | 2620121 | — | 90.00 |
| I1+I2+I3 (ne) | 2660765 | — | 90.00 |

## Mechanism counters (from result XML)

| Ablation (regime) | SWA_Padding_Pages | SWA_Plane_Aligned_Writes | Bimodal_Small_Tier_Placements | Bimodal_Large_Tier_Placements | Straggler_Page_Promotions | Straggler_Suspend_Issued | Straggler_Suspend_Capped | Straggler_Starvation_Cap_Hits | Deferred_Trim_Enqueued | Deferred_Trim_Applied | Deferred_Trim_Superseded | Trim_Invalidate_Calls | Trim_GcLock_Hits | Trim_GcLock_Dropped | Proactive_ZeroCopy_Erases |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B0 (ec) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I1 (ec) | 18162 | 168843 | 164467 | 168843 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 208242 | 63 | 63 | 0 |
| I2 (ec) | 0 | 0 | 0 | 0 | 1782 | 560 | 10267 | 2 | 0 | 0 | 0 | 208242 | 68 | 68 | 0 |
| I3 (ec) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 114 | 103 | 11 | 208345 | 114 | 0 | 13141 |
| I1+I2 (ec) | 18162 | 168910 | 165262 | 168910 | 1070 | 542 | 3671 | 0 | 0 | 0 | 0 | 208242 | 88 | 88 | 0 |
| I1+I3 (ec) | 18162 | 167429 | 150237 | 167429 | 0 | 0 | 0 | 0 | 138 | 129 | 9 | 208371 | 138 | 0 | 13856 |
| I2+I3 (ec) | 0 | 0 | 0 | 0 | 1431 | 475 | 1881 | 2 | 128 | 113 | 15 | 208355 | 128 | 0 | 13178 |
| I1+I2+I3 (ec) | 18162 | 167736 | 151386 | 167736 | 869 | 480 | 2768 | 1 | 155 | 132 | 23 | 208374 | 155 | 0 | 13707 |
| B0 (ne) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I1 (ne) | 12033 | 1086280 | 768770 | 1086280 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1308062 | 760 | 760 | 0 |
| I2 (ne) | 0 | 0 | 0 | 0 | 1662 | 665 | 13898 | 17 | 0 | 0 | 0 | 1308062 | 330 | 330 | 0 |
| I3 (ne) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 415 | 393 | 22 | 1308455 | 415 | 0 | 18852 |
| I1+I2 (ne) | 12033 | 1086125 | 775047 | 1086125 | 1122 | 683 | 6447 | 3 | 0 | 0 | 0 | 1308062 | 769 | 769 | 0 |
| I1+I3 (ne) | 12033 | 1083582 | 685564 | 1083582 | 0 | 0 | 0 | 0 | 859 | 714 | 145 | 1308776 | 859 | 0 | 20514 |
| I2+I3 (ne) | 0 | 0 | 0 | 0 | 1166 | 575 | 2134 | 8 | 392 | 358 | 34 | 1308420 | 392 | 0 | 18858 |
| I1+I2+I3 (ne) | 12033 | 1083866 | 690073 | 1083866 | 882 | 763 | 4187 | 1 | 914 | 746 | 168 | 1308808 | 914 | 0 | 20519 |

Idea-3 TRIM/erase: Deferred enq/applied/superseded and proactive zero-copy erases are in the XML keys above (full list in FTL attributes).

### I3 / TRIM diagnostic

Trace conversion emits TRIM NVMe ops on cache evictions (`trim_on=true` in `trace_engine_stamp`). **Deferred_Trim_Enqueued** increments only when `InvalidateLpa` hits an LPA **locked for GC** (`isLpaLockedForGc`); otherwise TRIM invalidates synchronously and never touches deferred counters.

| Tag | TRIM rows in kv_requests.csv | Deferred enq | Applied | Proactive ZC erase |
|---|---:|---:|---:|---:|
| ec_B0 | 53094 | 0 | 0 | 0 |
| ec_I3 | 53094 | 114 | 103 | 13141 |
| ec_I1_I3 | 53094 | 138 | 129 | 13856 |
| ec_I2_I3 | 53094 | 128 | 113 | 13178 |
| ec_full | 53094 | 155 | 132 | 13707 |
| ne_B0 | 35228 | 0 | 0 | 0 |
| ne_I3 | 35228 | 415 | 393 | 18852 |
| ne_I1_I3 | 35228 | 859 | 714 | 20514 |
| ne_I2_I3 | 35228 | 392 | 358 | 18858 |
| ne_full | 35228 | 914 | 746 | 20519 |

**ne_I1 slowest completed batch:** id=189 latency=25004.84 ms (see kv_batches.csv).

### ne_I1 worst-batch stage breakdown

Batch latency is last completion minus first arrival. Per-request stages: host_admit = NVMe initiation − host arrival (time the request waited before the device fetched it); queueing = enqueue−arrival on the host flow; staging/deferred SWA = staging_done−ftl_arrive on SWA writes (0 for reads); pre_nand = nand_issue−ftl_arrive (mapping, TSU wait, die occupancy); suspend/resume = PHY suspend command time charged to the request; GC stall = time parked on a GC LPA barrier; NAND = nand_complete−nand_issue; post_nand = completion−nand_complete.

| batch | n | max e2e ms | max host_admit ms | max queue ms | max staging/SWA ms | max pre_nand ms | max suspend ms | max GC stall ms | max NAND ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 189 | 1 | 25004.84 | 25000.00 | 0.001 | 0.00 | 2.40 | 0.000 | 0.000 | 2.398 |
| 188 | 1 | 25002.44 | 25000.00 | 0.001 | 0.00 | 0.00 | 0.000 | 0.000 | 2.400 |
| 403 | 1 | 20539.08 | 20534.82 | 0.001 | 0.00 | 0.04 | 0.601 | 0.000 | 4.185 |
| 1360 | 1 | 19357.86 | 19357.61 | 0.001 | 0.00 | 0.00 | 0.000 | 0.000 | 0.212 |
| 460 | 1 | 19245.18 | 19242.77 | 0.001 | 0.00 | 0.00 | 0.000 | 0.000 | 2.369 |

| batch | seq | op | size | e2e ms | host_admit ms | queue ms | staging/SWA ms | pre_nand ms | suspend ms | GC stall ms | NAND ms | post_nand ms |
|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 189 | 5953 | READ | CSA | 25004.84 | 25000.00 | 0.001 | 0.00 | 2.40 | 0.000 | 0.000 | 2.398 | 0.037 |
| 188 | 5950 | READ | CSA | 25002.44 | 25000.00 | 0.001 | 0.00 | 0.00 | 0.000 | 0.000 | 2.400 | 0.037 |
| 403 | 11011 | READ | CSA | 20539.08 | 20534.82 | 0.001 | 0.00 | 0.04 | 0.601 | 0.000 | 4.185 | 0.037 |
| 1360 | 31112 | READ | CSA | 19357.86 | 19357.61 | 0.001 | 0.00 | 0.00 | 0.000 | 0.000 | 0.212 | 0.037 |
| 460 | 12497 | READ | CSA | 19245.18 | 19242.77 | 0.001 | 0.00 | 0.00 | 0.000 | 0.000 | 2.369 | 0.037 |

On this matrix the worst ne_I1 batch is 25004.84 ms, of which host admission is 25000.00 ms. The worst reads share a burst arrival timestamp with hundreds to thousands of writes/TRIMs and are not fetched by NVMe until that backlog drains. After admission, FTL/NAND/GC/suspend are milliseconds.

## Time-scale sweep (measured chip busy)

# Phase-1 time_scale sweep

Chip busy % is the mean of `1 - Fraction_of_Time_Idle` across FlashChips.
Larger `time_scale` compresses trace arrivals (`t_ns = delta_ms * 1e6 / time_scale`).
On this 32-chip device the measured idle-based busy saturates below 2%;
the 10/40/70% targets were not reachable. Each row reports the measured fraction.

| Point | time_scale NE/EC | Config | rc | serviced | chip busy % |
|---|---|---|---:|---:|---:|
| default_matrix_load | 0.12/0.65 | ne_B0 | 0 | 157690 | 0.086 |
| default_matrix_load | 0.12/0.65 | ne_full | 0 | 157690 | 0.108 |
| default_matrix_load | 0.12/0.65 | ec_B0 | 0 | 241650 | 0.147 |
| default_matrix_load | 0.12/0.65 | ec_full | 0 | 241650 | 0.169 |
| compressed_mid_load | 14.0/45.0 | ne_B0 | 0 | 157690 | 0.707 |
| compressed_mid_load | 14.0/45.0 | ne_full | 0 | 157690 | 0.950 |
| compressed_mid_load | 14.0/45.0 | ec_B0 | 0 | 241650 | 1.304 |
| compressed_mid_load | 14.0/45.0 | ec_full | 0 | 241650 | 1.467 |
| compressed_high_load | 200.0/400.0 | ne_B0 | 0 | 157690 | 0.702 |
| compressed_high_load | 200.0/400.0 | ne_full | 0 | 157690 | 0.925 |
| compressed_high_load | 200.0/400.0 | ec_B0 | 0 | 241650 | 1.290 |
| compressed_high_load | 200.0/400.0 | ec_full | 0 | 241650 | 1.450 |

## Harness validation

**INVALID_HARNESS**
- ne_B0: Batch_p99=9461.760319869963 ms >= 5000
- ne_I1: Batch_p99=12148.002502139967 ms >= 5000
- ne_I2: Batch_p99=9196.082436289998 ms >= 5000
- ne_I3: Batch_p99=8297.079842259993 ms >= 5000
- ne_I1_I2: Batch_p99=12505.227008379996 ms >= 5000
- ne_I1_I3: Batch_p99=7901.285662779998 ms >= 5000
- ne_I2_I3: Batch_p99=8377.219202709983 ms >= 5000
- ne_full: Batch_p99=7263.193975799999 ms >= 5000
- ec_I1: Batch_p99=7016.638869719281 ms >= 5000
- ec_I1_I2: Batch_p99=8439.241065759348 ms >= 5000
- ec_I1_I3: Batch_p99=7016.691920069281 ms >= 5000
- ec_full: Batch_p99=8500.069382649302 ms >= 5000

## Go / No-Go

**INVALID_HARNESS** — harness=INVALID_HARNESS.

Chris criteria vs B0 (positive latency delta = improvement): GO if NE batch p99 ≥15% and p99.9 ≥10% better, EC k-of-(k+1) p99 ≥10% better, BW drop ≤5%, WAF rise ≤5%; NO_GO if NE p99 <5% better or WAF +15% or BW −10%; otherwise CONDITIONAL_PIVOT.

| Metric | B0 | full | delta |
|---|---:|---:|---:|
| NE batch p99 | 9461.76 ms | 7263.19 ms | +23.2% |
| NE batch p99.9 | 15072.43 ms | 10918.60 ms | +27.6% |
| EC k-of-(k+1) p99 | 7832.94 ms | 18960.32 ms | -142.1% |
| NE read BW | 0.211 MB/s | 0.211 MB/s | drop -0.0% |
| EC read BW | 0.297 MB/s | 0.297 MB/s | drop +0.0% |
| NE WAF | 1.696 | 1.616 | -4.7% |
| EC WAF | 2.471 | 2.680 | +8.5% |

Chris comparison on these numbers (independent of the 5 s harness gate): **CONDITIONAL_PIVOT**.

NE full vs B0 batch p99 delta: **+23.2%** (positive = improvement).

