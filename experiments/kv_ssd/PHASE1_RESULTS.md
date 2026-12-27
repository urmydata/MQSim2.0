# Phase 1 results (KV SSD / toolagent slice)

Factorial ablations (Ideas 1–3): `B0`, `I1`, `I2`, `I3`, `I1+I2`, `I1+I3`, `I2+I3`, `I1+I2+I3` (`full`), × P1-NE and P1-EC (toolagent[:3000], shard 0).

Warm-up: **all ablations** share `preconditioning_layout.txt` + stage-2 deterministic background filler to ~95% logical occupancy; P1 uses 256-plane shrunk geometry, lazy FDP write frontiers, PROGRAM_ERASE suspend, and One-Shot programming off. Trace engine stamps invalidate smoke vs release runs.

Metrics are from MQSim batch CSVs (`kv_batches.csv`) and per-request READ latencies. EC regime adds Monte Carlo k-of-(k+1) synthesis (k=10, 2000 reps, i.i.d. shard-0 READ distribution).

## Verification checklist

| Check | Status |
|---|---|
| Zero dropped / quiescent-lost requests (all runs) | FAIL |
| Zero negative latencies in request CSVs | same |
| B0 = all KV XML flags OFF (see `ssdconfig.xml` per run) | manual |
| B0 byte-exact parity vs `3b84152` | **PASS** |
| ASAN/UBSAN smoke | **PASS** |
| All 16 MQSim runs (`phase1_manifest.json`) | PENDING (0/16) |

## Regime `ne`

| Ablation | Batch p50 | Batch p99 | Batch p99.9 | READ p99 | Read BW MB/s | N batches | WAF |
|---|---:|---:|---:|---:|---:|---:|---:|
| B0 | — | — | — | 4555.74 ms | 6.4 | 0 | 1.054 |
| I1 | — | — | — | 3756.45 ms | 7.4 | 0 | 1.030 |
| I2 | — | — | — | 4540.14 ms | 6.1 | 0 | 1.055 |
| I3 | — | — | — | 4555.74 ms | 6.4 | 0 | 1.054 |
| I1+I2 | — | — | — | 4136.95 ms | 7.3 | 0 | 1.035 |
| I1+I3 | — | — | — | 3756.45 ms | 7.4 | 0 | 1.030 |
| I2+I3 | — | — | — | 4540.14 ms | 6.1 | 0 | 1.055 |
| I1+I2+I3 | — | — | — | 4136.95 ms | 7.3 | 0 | 1.035 |

## Regime `ec`

| Ablation | Batch p50 | Batch p99 | Batch p99.9 | EC synth p99 | EC synth p99.9 | Read BW MB/s | N batches | WAF |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B0 | — | — | — | — | — | — | 0 | — |
| I1 | — | — | — | — | — | — | 0 | — |
| I2 | — | — | — | — | — | — | 0 | — |
| I3 | — | — | — | — | — | — | 0 | — |
| I1+I2 | — | — | — | — | — | — | 0 | — |
| I1+I3 | — | — | — | — | — | — | 0 | — |
| I2+I3 | — | — | — | — | — | — | 0 | — |
| I1+I2+I3 | — | — | — | — | — | — | 0 | — |

## GC copy-back & die imbalance (from result XML)

| Ablation (regime) | GC program pages | Die GC imbalance (max/min) | Layout mapped % |
|---|---:|---:|---:|
| B0 (ec) | — | — | — |
| I1 (ec) | — | — | — |
| I2 (ec) | — | — | — |
| I3 (ec) | — | — | — |
| I1+I2 (ec) | — | — | — |
| I1+I3 (ec) | — | — | — |
| I2+I3 (ec) | — | — | — |
| I1+I2+I3 (ec) | — | — | — |
| B0 (ne) | 7632 | — | 90.00 |
| I1 (ne) | 3286 | — | 90.00 |
| I2 (ne) | 7853 | — | 90.00 |
| I3 (ne) | 7632 | — | 90.00 |
| I1+I2 (ne) | 3794 | — | 90.00 |
| I1+I3 (ne) | 3286 | — | 90.00 |
| I2+I3 (ne) | 7853 | — | 90.00 |
| I1+I2+I3 (ne) | 3794 | — | 90.00 |

## Mechanism counters (from result XML)

| Ablation (regime) | SWA_Padding_Pages | SWA_Plane_Aligned_Writes | Bimodal_Small_Tier_Placements | Bimodal_Large_Tier_Placements | Straggler_Page_Promotions | Straggler_Suspend_Issued | Straggler_Suspend_Capped | Straggler_Starvation_Cap_Hits | Deferred_Trim_Enqueued | Deferred_Trim_Applied | Deferred_Trim_Superseded | Proactive_ZeroCopy_Erases |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B0 (ec) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I1 (ec) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I2 (ec) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I3 (ec) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I1+I2 (ec) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I1+I3 (ec) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I2+I3 (ec) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I1+I2+I3 (ec) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| B0 (ne) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I1 (ne) | 3876 | 13491 | 21173 | 13491 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I2 (ne) | 0 | 0 | 0 | 0 | 42 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I3 (ne) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I1+I2 (ne) | 3876 | 13939 | 21851 | 13939 | 9 | 40 | 752 | 0 | 0 | 0 | 0 | 0 |
| I1+I3 (ne) | 3876 | 13491 | 21173 | 13491 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I2+I3 (ne) | 0 | 0 | 0 | 0 | 42 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I1+I2+I3 (ne) | 3876 | 13939 | 21851 | 13939 | 9 | 40 | 752 | 0 | 0 | 0 | 0 | 0 |

Idea-3 TRIM/erase: Deferred enq/applied/superseded and proactive zero-copy erases are in the XML keys above (full list in FTL attributes).

## Harness validation

**INVALID_HARNESS**
- ne_B0: returncode=1
- ne_I1: returncode=1
- ne_I2: returncode=1
- ne_I3: returncode=1
- ne_I1_I2: returncode=1
- ne_I1_I3: returncode=1
- ne_I2_I3: returncode=1
- ne_full: returncode=1
- ec_B0: returncode=1
- ec_I1: returncode=1
- ec_I2: returncode=1
- ec_I3: returncode=1
- ec_I1_I2: returncode=1
- ec_I1_I3: returncode=1
- ec_I2_I3: returncode=1
- ec_full: returncode=1
- ec_B0: N_batches=0 < 1000
- ec_B0: Layout_mapped_pct=None < 90%
- ec_B0: GC_program_pages=None <= 0
- ec_B0: invalid WAF
- ec_B0: Read_BW=None MB/s <= 100
- ec_B0: Batch_p99=nan ms >= 5000
- ec_I1: N_batches=0 < 1000
- ec_I1: Layout_mapped_pct=None < 90%
- ec_I1: GC_program_pages=None <= 0
- ec_I1: invalid WAF
- ec_I1: Read_BW=None MB/s <= 100
- ec_I1: Batch_p99=nan ms >= 5000
- ec_I1: I1 mechanism inactive (no large-tier placements)
- ec_I1_I2: N_batches=0 < 1000
- ec_I1_I2: Layout_mapped_pct=None < 90%
- ec_I1_I2: GC_program_pages=None <= 0
- ec_I1_I2: invalid WAF
- ec_I1_I2: Read_BW=None MB/s <= 100
- ec_I1_I2: Batch_p99=nan ms >= 5000
- ec_I1_I2: I1 mechanism inactive (no large-tier placements)
- ec_I1_I2: I2 mechanism inactive (no straggler promo/suspend)
- ec_I1_I3: N_batches=0 < 1000
- ec_I1_I3: Layout_mapped_pct=None < 90%
- ec_I1_I3: GC_program_pages=None <= 0
- ec_I1_I3: invalid WAF
- ec_I1_I3: Read_BW=None MB/s <= 100
- ec_I1_I3: Batch_p99=nan ms >= 5000
- ec_I1_I3: I1 mechanism inactive (no large-tier placements)
- ec_I1_I3: I3 mechanism inactive (no deferred TRIM / proactive erase)
- ec_I2: N_batches=0 < 1000
- ec_I2: Layout_mapped_pct=None < 90%
- ec_I2: GC_program_pages=None <= 0
- ec_I2: invalid WAF
- ec_I2: Read_BW=None MB/s <= 100
- ec_I2: Batch_p99=nan ms >= 5000
- ec_I2: I2 mechanism inactive (no straggler promo/suspend)
- ec_I2_I3: N_batches=0 < 1000
- ec_I2_I3: Layout_mapped_pct=None < 90%
- ec_I2_I3: GC_program_pages=None <= 0
- ec_I2_I3: invalid WAF
- ec_I2_I3: Read_BW=None MB/s <= 100
- ec_I2_I3: Batch_p99=nan ms >= 5000
- ec_I2_I3: I2 mechanism inactive (no straggler promo/suspend)
- ec_I2_I3: I3 mechanism inactive (no deferred TRIM / proactive erase)
- ec_I3: N_batches=0 < 1000
- ec_I3: Layout_mapped_pct=None < 90%
- ec_I3: GC_program_pages=None <= 0
- ec_I3: invalid WAF
- ec_I3: Read_BW=None MB/s <= 100
- ec_I3: Batch_p99=nan ms >= 5000
- ec_I3: I3 mechanism inactive (no deferred TRIM / proactive erase)
- ec_full: N_batches=0 < 1000
- ec_full: Layout_mapped_pct=None < 90%
- ec_full: GC_program_pages=None <= 0
- ec_full: invalid WAF
- ec_full: Read_BW=None MB/s <= 100
- ec_full: Batch_p99=nan ms >= 5000
- ec_full: I1 mechanism inactive (no large-tier placements)
- ec_full: I2 mechanism inactive (no straggler promo/suspend)
- ec_full: I3 mechanism inactive (no deferred TRIM / proactive erase)
- ne_B0: dropped/quiescent-lost requests
- ne_B0: N_batches=0 < 1000
- ne_B0: Read_BW=6.376502408306 MB/s <= 100
- ne_B0: Batch_p99=nan ms >= 5000
- ne_I1: dropped/quiescent-lost requests
- ne_I1: N_batches=0 < 1000
- ne_I1: Read_BW=7.439664572024 MB/s <= 100
- ne_I1: Batch_p99=nan ms >= 5000
- ne_I1_I2: dropped/quiescent-lost requests
- ne_I1_I2: N_batches=0 < 1000
- ne_I1_I2: Read_BW=7.304956139544 MB/s <= 100
- ne_I1_I2: Batch_p99=nan ms >= 5000
- ne_I1_I3: dropped/quiescent-lost requests
- ne_I1_I3: N_batches=0 < 1000
- ne_I1_I3: Read_BW=7.439664572024 MB/s <= 100
- ne_I1_I3: Batch_p99=nan ms >= 5000
- ne_I1_I3: I3 mechanism inactive (no deferred TRIM / proactive erase)
- ne_I2: dropped/quiescent-lost requests
- ne_I2: N_batches=0 < 1000
- ne_I2: Read_BW=6.055688149923999 MB/s <= 100
- ne_I2: Batch_p99=nan ms >= 5000
- ne_I2_I3: dropped/quiescent-lost requests
- ne_I2_I3: N_batches=0 < 1000
- ne_I2_I3: Read_BW=6.055688149923999 MB/s <= 100
- ne_I2_I3: Batch_p99=nan ms >= 5000
- ne_I2_I3: I3 mechanism inactive (no deferred TRIM / proactive erase)
- ne_I3: dropped/quiescent-lost requests
- ne_I3: N_batches=0 < 1000
- ne_I3: Read_BW=6.376502408306 MB/s <= 100
- ne_I3: Batch_p99=nan ms >= 5000
- ne_I3: I3 mechanism inactive (no deferred TRIM / proactive erase)
- ne_full: dropped/quiescent-lost requests
- ne_full: N_batches=0 < 1000
- ne_full: Read_BW=7.304956139544 MB/s <= 100
- ne_full: Batch_p99=nan ms >= 5000
- ne_full: I3 mechanism inactive (no deferred TRIM / proactive erase)

## Go / No-Go

**INVALID_HARNESS** — harness=INVALID_HARNESS.

