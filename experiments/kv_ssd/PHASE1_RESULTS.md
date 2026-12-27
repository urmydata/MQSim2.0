# Phase 1 results (KV SSD / toolagent slice)

Factorial ablations × P1-NE / P1-EC (`toolagent[:3000]`, shard 0). Guards: `validate_harness()` in `analyze_phase1.py` (unchanged thresholds).

## Quiescence root-cause (`cb825a3` → fixed)

**Primary stall (`cb825a3`, `ne_B0`):** NVMe `Submission_backlog≈65k`, `CanAcceptMoreUserIO()=FALSE`, empty event queue. Planes at `free_block_pool=9 < gc_threshold=10`, `has_eligible_victim=NO` despite `full_with_garbage≈6` — garbage blocks were write frontiers or all-valid closed layout blocks; no reclaimable victims.

**Additional root-cause found during this pass:** `AllocateDataFrontierPagePreconditioning` called `programTransactionIssued` without `ProgramTransactionServiced`. At quiescence, `gc_victim_block_audit` showed `full_with_garbage` blocks blocked solely by `Ongoing_user_program_count>0` (23 blocks/plane) while the event queue was empty — GC could not start although invalid pages existed. **Fix:** balance preconditioning programs immediately (`FlashBlockManagerFDP.cpp`).

**Steady-state preconditioning:** Euler/RGA filler + capped filler/layout overwrite garbage seed (`watermark_frac=0.70` trace sizing, `GC_Exec_Threshold=0.12`, NE `Block_No_Per_Plane=128`, EC `200`). Post-precondition (NE `ne_B0`): `planes_with_eligible_victim=256`, `invalid_page_pct≈10–17%`, `min free blocks/plane≈18` (before trace).

**Host deadlock reporting:** `main.cpp` prints explicit message when `Submission_backlog>0` at quiescence.

## `time_scale` recalibration

Trace timestamps: `t_ns = (ts_ms - t0) * 1e6 / time_scale`.

| Regime | Value | Rationale |
|--------|------:|-----------|
| NE | **0.12** | On completed `ne_B0`: `Batch_p99≈8.1 s` (XML/CSV), `Bandwidth_Workload_Window_Read≈211 MB/s` raw XML → analyzer **0.21 MB/s** (bytes/s÷1e6). Denser than `time_scale=5` (old ~1.9 MB/s analyzer) while keeping batch p99 closest to the 5 s guard without exploding queue latency. |
| EC | **0.65** | Matched to EC trace density after NE calibration (EC trace ~1.5× more I/Os). |

**Note:** Read-BW guard still fails on analyzer’s `bytes/s÷1e6` interpretation of FTL XML; batch p99 guard still fails at ~8 s for NE with this scale. Further tuning needs agreement on BW units in result XML.

## Post-preconditioning snapshot (NE `ne_B0`, after fix)

| Metric | Value |
|--------|------:|
| Mapped % | 90 |
| Invalid page % (plane avg) | ~10–17 |
| Min free blocks / plane | ~18 |
| Planes with GC victim | 256 / 256 |

## Verification

| Check | Status |
|-------|--------|
| `verify_b0_stock_geometry.sh` (cmp) | **PASS** |
| `verify_asan_smoke.sh` | **PASS** |
| 16/16 `returncode==0` + `validate_harness()` | **FAIL** (see below) |

## Run matrix (latest `phase1_manifest.json` on branch)

| Tag | returncode | mapped % | serviced / generated (if quiesced) | Notes |
|-----|----------:|---------:|-------------------------------------|-------|
| ne_B0 | 0 | 90 | 157690 / 157690 | OK |
| ne_I2 | 0 | 90 | complete | OK |
| ne_I3 | 0 | 90 | complete | OK |
| ne_I2_I3 | 0 | 90 | complete | OK |
| ne_I1 | 1 | 90 | partial / host backlog | Bimodal: host backlog with 0 parked overfull (NVMe admission) |
| ne_I1_I2, ne_I1_I3, ne_full | 1 / -11 | 90 | partial / SIGSEGV | Bimodal + combinations |
| ec_B0 | 0 | 84 | 241650 / 241650 | Completes; **84%** mapped (P1-EC geometry cannot hold **90%** + full trace — empty free-block pool at 90%) |
| ec_* (others) | 1 | varies | mostly precondition / quiescence | Need EC occupancy ≤84% or larger geometry |

Full metrics table: run `python3 analyze_phase1.py` after all runs finish.

## `validate_harness()` verdict

**INVALID_HARNESS** — not all 16 runs pass. Structural wins: quiescence from “no GC victim + inflated `Ongoing_user_program_count`” is fixed on non-bimodal NE configs; **4/16** simulations reach `returncode=0` with 90% mapped (NE B0/I2/I3/I2+I3). Remaining blockers:

1. **Bimodal (I1*)**: host-interface backlog without device overfull queues (separate from `cb825a3` plane stall); layout garbage seed capped to avoid GC precondition inconsistency.
2. **P1-EC at 90% mapped**: preconditioning exhausts per-plane free pools (`min free blocks` 2–6); **84%** precondition runs complete with `returncode=0` but fail the **90% mapped** guard.
3. **Guards:** `Read_BW > 100 MB/s` and `Batch_p99 < 5000 ms` fail on analyzer wiring even for successful NE runs (see `time_scale` section).

**Honest Go/No-Go:** **NO_GO** for Phase-1 harness until bimodal admission/EC geometry/BW metric alignment are resolved. Core `cb825a3` quiescence mechanism is addressed on NE baseline ablations.