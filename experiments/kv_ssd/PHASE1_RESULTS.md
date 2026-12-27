# Phase 1 results (KV SSD / toolagent slice)

Factorial ablations (Ideas 1–3): `B0`, `I1`, `I2`, `I3`, `I1+I2`, `I1+I3`, `I2+I3`, `I1+I2+I3` (`full`), × P1-NE and P1-EC (toolagent[:3000], shard 0).

Warm-up: **all ablations** share `preconditioning_layout.txt` + stage-2 deterministic background filler to ~95% logical occupancy; P1 uses 256-plane shrunk geometry, lazy FDP write frontiers, PROGRAM_ERASE suspend, and One-Shot programming off. Trace engine stamps invalidate smoke vs release runs.

Metrics are from MQSim batch CSVs (`kv_batches.csv`) and per-request READ latencies. EC regime adds Monte Carlo k-of-(k+1) synthesis (k=10, 2000 reps, i.i.d. shard-0 READ distribution).

## H1 suspend isolate (2025-12-27)

### Step 1 — suspend-mode bisect (`ne_B0`, `--max-requests 50`, reproducer = `MQSIM_KV_SEED_MAPPED_GARBAGE_ALL=1`)

| Case | `CMD_Suspension_Support` | Garbage env | serviced / generated | rc |
|---|---|---|---:|---:|
| Reproducer | `PROGRAM_ERASE` | yes | 4444 / 4444 | 0 |
| Reproducer | `ERASE` | yes | 4444 / 4444 | 0 |
| Reproducer | `NONE` | yes | 4444 / 4444 | 0 |
| Plain `ne_B0` @ tip (post-fix) | `PROGRAM_ERASE` (default XML) | no | 157690 / 157690 | 0 |

Pre-fix on `9110dbb`: reproducer `PROGRAM_ERASE` hung at **13/4444** (rc=1, SUSPEND without RESUME); plain `ne_B0` **14/157690** (rc=1).

### Step 2 — upstream stock @ `3b84152`

Stock MQSim 2.0 with `PROGRAM_ERASE`, GC-pressure workload, 8000 requests: **8000/8000 serviced**, `Issued_Flash_Suspend_Program_CMD=1318`, no quiescence. **Not** a pre-existing upstream RESUME bug; regression was branch-local (strict `FlashChip` finish gating + PHY resume liveness).

### Step 3 — fix (minimal)

- **PHY invariant:** `HasSuspend` ∧ no active dies / read data-outs / ongoing CMD xfers ⇒ `resumeSuspendedProgramsIfIdle()` (forces `ChipStatus::IDLE` if needed, then `sendResumeCommandToChip`). `PRINT_ERROR` if still suspended after resume attempt.
- **Kept:** `IsDieAvailable` = `Free && !Suspended`; `sendResumeCommandToChip` resync of `HasSuspend`; read completion keyed on `HasSuspend`.
- **Reverted:** `SendCommandToChip` hard-error on suspended die; strict `FlashChip` finish-event + sequence drops (restored `c3b9e4f`-style finish; H1 die-ring diagnostics deferred).

### Step 4 gate (post-fix)

| Check | Result |
|---|---|
| Plain `ne_B0` (3000 req) | **PASS** (157690/157690, rc=0) |
| Reproducer (`GARBAGE_ALL=1`, 50 req, `PROGRAM_ERASE`) | **PASS** (rc=0) |
| `verify_b0_stock_geometry.sh` | **PASS** |

Phase-1 XML remains **`PROGRAM_ERASE`** (fallback to `ERASE`-only not needed for resume liveness on this branch).

## Verification checklist

| Check | Status |
|---|---|
| Zero dropped / quiescent-lost requests (all runs) | FAIL (ne_I1_I2, ne_I1_I3, ec_I1) |
| Zero negative latencies in request CSVs | same |
| B0 = all KV XML flags OFF (see `ssdconfig.xml` per run) | manual |
| B0 byte-exact parity vs `3b84152` | **PASS** |
| ASAN/UBSAN smoke | **PASS** |
| All 16 MQSim runs (`phase1_manifest.json`) | **13/16 ok** (see harness) |

## Regime `ne`

| Ablation | Batch p50 | Batch p99 | Batch p99.9 | READ p99 | Read BW MB/s | N batches | WAF |
|---|---:|---:|---:|---:|---:|---:|---:|
| B0 | — | — | — | 18446744024355.62 ms | 0.2 | 0 | 1.695 |
| I1 | 14.58 ms | 50003.23 ms | 50033.35 ms | 18446739773710.01 ms | 0.2 | 1851 | 1.822 |
| I2 | 534.98 ms | 4809.57 ms | 4839.52 ms | 18446744024341.97 ms | 0.2 | 35 | 8.030 |
| I3 | 534.98 ms | 4902.78 ms | 4932.73 ms | 18446744024341.97 ms | 0.2 | 35 | 8.027 |
| I1+I2 | — | — | — | 18446744028656.19 ms | 0.2 | 0 | 7.721 |
| I1+I3 | — | — | — | 18446744035342.00 ms | 0.2 | 0 | 9.541 |
| I2+I3 | 534.98 ms | 4809.57 ms | 4839.52 ms | 18446744024341.97 ms | 0.2 | 35 | 8.030 |
| I1+I2+I3 | 1699.83 ms | 27164.38 ms | 27219.20 ms | 18446744073285.68 ms | 0.2 | 35 | 7.664 |

## Regime `ec`

| Ablation | Batch p50 | Batch p99 | Batch p99.9 | EC synth p99 | EC synth p99.9 | Read BW MB/s | N batches | WAF |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B0 | 225.53 ms | 551.56 ms | 555.25 ms | 18446744067856.04 ms | 18446744067856.04 ms | 0.4 | 25 | 2.672 |
| I1 | — | — | — | 18446744069593.01 ms | 18446744069593.01 ms | 0.3 | 0 | 2.631 |
| I2 | 225.08 ms | 518.05 ms | 521.74 ms | 18446744067369.38 ms | 18446744067369.38 ms | 0.4 | 25 | 2.679 |
| I3 | 225.53 ms | 551.56 ms | 555.25 ms | 18446744068078.48 ms | 18446744068078.48 ms | 0.4 | 25 | 2.664 |
| I1+I2 | 206.73 ms | 530.96 ms | 543.33 ms | 18446744071202.08 ms | 18446744071202.08 ms | 0.3 | 25 | 2.795 |
| I1+I3 | 206.73 ms | 530.96 ms | 543.33 ms | 18446744070924.99 ms | 18446744070924.99 ms | 0.3 | 25 | 2.847 |
| I2+I3 | 225.08 ms | 518.05 ms | 521.74 ms | 18446744068056.06 ms | 18446744068056.06 ms | 0.4 | 25 | 2.700 |
| I1+I2+I3 | 206.73 ms | 530.96 ms | 543.33 ms | 18446744070919.40 ms | 18446744070919.40 ms | 0.3 | 25 | 2.818 |

## GC copy-back & die imbalance (from result XML)

| Ablation (regime) | GC program pages | Die GC imbalance (max/min) | Layout mapped % |
|---|---:|---:|---:|
| B0 (ec) | 28357 | — | 90.00 |
| I1 (ec) | 23396 | — | 90.00 |
| I2 (ec) | 28480 | — | 90.00 |
| I3 (ec) | 28228 | — | 90.00 |
| I1+I2 (ec) | 30445 | — | 90.00 |
| I1+I3 (ec) | 31333 | — | 90.00 |
| I2+I3 (ec) | 28825 | — | 90.00 |
| I1+I2+I3 (ec) | 30836 | — | 90.00 |
| B0 (ne) | 3005935 | — | 90.00 |
| I1 (ne) | 3393235 | — | 90.00 |
| I2 (ne) | 777213 | — | 90.00 |
| I3 (ne) | 776878 | — | 90.00 |
| I1+I2 (ne) | 729676 | — | 90.00 |
| I1+I3 (ne) | 737515 | — | 90.00 |
| I2+I3 (ne) | 777213 | — | 90.00 |
| I1+I2+I3 (ne) | 736788 | — | 90.00 |

## Mechanism counters (from result XML)

| Ablation (regime) | SWA_Padding_Pages | SWA_Plane_Aligned_Writes | Bimodal_Small_Tier_Placements | Bimodal_Large_Tier_Placements | Straggler_Page_Promotions | Straggler_Suspend_Issued | Straggler_Suspend_Capped | Straggler_Starvation_Cap_Hits | Deferred_Trim_Enqueued | Deferred_Trim_Applied | Deferred_Trim_Superseded | Proactive_ZeroCopy_Erases |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B0 (ec) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I1 (ec) | 240 | 2125 | 3606 | 2125 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I2 (ec) | 0 | 0 | 0 | 0 | 60 | 4 | 0 | 0 | 0 | 0 | 0 | 0 |
| I3 (ec) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 43 |
| I1+I2 (ec) | 279 | 2590 | 4070 | 2590 | 12 | 8 | 1 | 0 | 0 | 0 | 0 | 0 |
| I1+I3 (ec) | 279 | 2590 | 4135 | 2590 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 82 |
| I2+I3 (ec) | 0 | 0 | 0 | 0 | 54 | 7 | 0 | 0 | 0 | 0 | 0 | 45 |
| I1+I2+I3 (ec) | 279 | 2590 | 4239 | 2590 | 13 | 9 | 0 | 0 | 0 | 0 | 0 | 70 |
| B0 (ne) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I1 (ne) | 9045 | 734492 | 767686 | 734492 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I2 (ne) | 0 | 0 | 0 | 0 | 26 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I3 (ne) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 46 |
| I1+I2 (ne) | 207 | 17750 | 11432 | 17750 | 41 | 2 | 1 | 0 | 0 | 0 | 0 | 0 |
| I1+I3 (ne) | 171 | 13373 | 10053 | 13373 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 17 |
| I2+I3 (ne) | 0 | 0 | 0 | 0 | 33 | 1 | 0 | 0 | 0 | 0 | 0 | 45 |
| I1+I2+I3 (ne) | 216 | 18811 | 11532 | 18811 | 33 | 2 | 1 | 0 | 0 | 0 | 0 | 50 |

Idea-3 TRIM/erase: Deferred enq/applied/superseded and proactive zero-copy erases are in the XML keys above (full list in FTL attributes).

## Harness validation

**INVALID_HARNESS**
- ne_I1_I2: returncode=1
- ne_I1_I3: returncode=1
- ec_I1: returncode=1
- ec_B0: N_batches=25 < 1000
- ec_B0: Read_BW=0.36577506480300004 MB/s <= 100
- ec_I1: dropped/quiescent-lost requests
- ec_I1: N_batches=0 < 1000
- ec_I1: Read_BW=0.299359915802 MB/s <= 100
- ec_I1: Batch_p99=nan ms >= 5000
- ec_I1_I2: N_batches=25 < 1000
- ec_I1_I2: Read_BW=0.320949046056 MB/s <= 100
- ec_I1_I3: N_batches=25 < 1000
- ec_I1_I3: Read_BW=0.32049417104 MB/s <= 100
- ec_I2: N_batches=25 < 1000
- ec_I2: Read_BW=0.36577506480300004 MB/s <= 100
- ec_I2_I3: N_batches=25 < 1000
- ec_I2_I3: Read_BW=0.365772952727 MB/s <= 100
- ec_I3: N_batches=25 < 1000
- ec_I3: Read_BW=0.365774417208 MB/s <= 100
- ec_full: N_batches=25 < 1000
- ec_full: Read_BW=0.32402013245 MB/s <= 100
- ne_B0: N_batches=0 < 1000
- ne_B0: Read_BW=0.21119791920800002 MB/s <= 100
- ne_B0: Batch_p99=nan ms >= 5000
- ne_I1: Read_BW=0.241816612086 MB/s <= 100
- ne_I1: Batch_p99=50003.231457 ms >= 5000
- ne_I1_I2: dropped/quiescent-lost requests
- ne_I1_I2: N_batches=0 < 1000
- ne_I1_I2: Read_BW=0.19980229550599998 MB/s <= 100
- ne_I1_I2: Batch_p99=nan ms >= 5000
- ne_I1_I3: dropped/quiescent-lost requests
- ne_I1_I3: N_batches=0 < 1000
- ne_I1_I3: Read_BW=0.154450524798 MB/s <= 100
- ne_I1_I3: Batch_p99=nan ms >= 5000
- ne_I2: N_batches=35 < 1000
- ne_I2: Read_BW=0.208016823446 MB/s <= 100
- ne_I2_I3: N_batches=35 < 1000
- ne_I2_I3: Read_BW=0.20795407933 MB/s <= 100
- ne_I3: N_batches=35 < 1000
- ne_I3: Read_BW=0.20822746095800002 MB/s <= 100
- ne_full: N_batches=35 < 1000
- ne_full: Read_BW=0.20493204734700002 MB/s <= 100
- ne_full: Batch_p99=27164.3803092 ms >= 5000

## Go / No-Go

**INVALID_HARNESS** — harness=INVALID_HARNESS, B0 parity, ASAN smoke.

