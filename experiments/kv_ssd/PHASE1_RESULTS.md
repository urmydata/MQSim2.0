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

Pre-fix on `9110dbb`: reproducer `PROGRAM_ERASE` hung at **13/4444** (rc=1, SUSPEND without RESUME); plain `ne_B0` **14/157690** (rc=1). `ERASE`/`NONE` reproducer completed (ERASE still rc=1 quiescence at larger prefixes in earlier probes).

### Step 2 — upstream stock @ `3b84152`

Stock MQSim 2.0 with `PROGRAM_ERASE`, GC-pressure workload, 8000 requests: **8000/8000 serviced**, `Issued_Flash_Suspend_Program_CMD=1318`, no quiescence. **Conclusion:** RESUME loss is **not** a pre-existing upstream bug; regression was on this branch (strict `FlashChip` finish gating + PHY resume liveness).

### Step 3 — fix (minimal)

- **PHY invariant:** `HasSuspend` ∧ no active dies / read data-outs / ongoing CMD xfers ⇒ `resumeSuspendedProgramsIfIdle()` (forces `ChipStatus::IDLE` if needed, then `sendResumeCommandToChip`). `PRINT_ERROR` if still suspended after resume attempt.
- **Kept from `9110dbb` PHY:** `IsDieAvailable` = `Free && !Suspended`; `sendResumeCommandToChip` resync of `HasSuspend` after multi-die resume; read completion uses `HasSuspend` (not read-die `Suspended`).
- **Reverted:** `SendCommandToChip` hard-error on suspended die; strict `FlashChip` `CommandFinishEvent` + `DieFinishSequence` finish drops (restored `c3b9e4f`-style finish; H1 die-ring diagnostics deferred).

## Verification checklist

| Check | Status |
|---|---|
| Zero dropped / quiescent-lost requests (all runs) | FAIL |
| Zero negative latencies in request CSVs | same |
| B0 = all KV XML flags OFF (see `ssdconfig.xml` per run) | manual |
| B0 byte-exact parity vs `3b84152` | **PASS** |
| ASAN/UBSAN smoke | **PASS** |
| All 16 MQSim runs (`phase1_manifest.json`) | PENDING (0/1) |

## Regime `ne`

| Ablation | Batch p50 | Batch p99 | Batch p99.9 | READ p99 | Read BW MB/s | N batches | WAF |
|---|---:|---:|---:|---:|---:|---:|---:|
| B0 | 1.33 ms | 8136.71 ms | 10649.26 ms | 18446739777199.48 ms | 0.2 | 1851 | 1.709 |
| I1 | 11.15 ms | 11266.63 ms | 17377.92 ms | 9899.51 ms | 0.2 | 310 | 2.718 |
| I2 | 930.8 µs | 7564.96 ms | 11431.55 ms | 18446739777117.54 ms | 0.2 | 1851 | 1.705 |
| I3 | 842.7 µs | 6767.94 ms | 10645.80 ms | 18446739778005.22 ms | 0.2 | 1851 | 1.611 |
| I1+I2 | 10.58 ms | 13245.81 ms | 18006.54 ms | 9502.73 ms | 0.2 | 156 | 2.813 |
| I1+I3 | — | — | — | 2421.38 ms | 0.2 | 0 | 1.433 |
| I2+I3 | 733.7 µs | 6027.73 ms | 9547.76 ms | 6027.63 ms | 0.2 | 1663 | 1.615 |
| I1+I2+I3 | — | — | — | 7735.94 ms | 7.3 | 0 | 1.035 |

## Regime `ec`

| Ablation | Batch p50 | Batch p99 | Batch p99.9 | EC synth p99 | EC synth p99.9 | Read BW MB/s | N batches | WAF |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B0 | 100.05 ms | 1236.92 ms | 1933.38 ms | 18446743280696.27 ms | 18446743280793.48 ms | 0.3 | 1377 | 1.949 |
| I1 | — | — | — | — | — | — | 0 | — |
| I2 | — | — | — | — | — | 0.6 | 0 | 28.289 |
| I3 | — | — | — | — | — | 0.6 | 0 | 28.057 |
| I1+I2 | — | — | — | — | — | — | 0 | — |
| I1+I3 | — | — | — | — | — | — | 0 | — |
| I2+I3 | — | — | — | — | — | 0.6 | 0 | 28.289 |
| I1+I2+I3 | — | — | — | — | — | — | 0 | — |

## GC copy-back & die imbalance (from result XML)

| Ablation (regime) | GC program pages | Die GC imbalance (max/min) | Layout mapped % |
|---|---:|---:|---:|
| B0 (ec) | 653750 | — | 84.00 |
| I1 (ec) | — | — | 90.00 |
| I2 (ec) | 225513 | — | 90.00 |
| I3 (ec) | 225193 | — | 90.00 |
| I1+I2 (ec) | — | — | — |
| I1+I3 (ec) | — | — | — |
| I2+I3 (ec) | 225513 | — | 90.00 |
| I1+I2+I3 (ec) | — | — | — |
| B0 (ne) | 3064603 | — | 90.00 |
| I1 (ne) | 1030436 | — | 90.00 |
| I2 (ne) | 3045847 | — | 90.00 |
| I3 (ne) | 2641492 | — | — |
| I1+I2 (ne) | 648816 | — | 90.00 |
| I1+I3 (ne) | 34478 | — | 90.00 |
| I2+I3 (ne) | 2658436 | — | 90.00 |
| I1+I2+I3 (ne) | 3794 | — | 90.00 |

## Mechanism counters (from result XML)

| Ablation (regime) | SWA_Padding_Pages | SWA_Plane_Aligned_Writes | Bimodal_Small_Tier_Placements | Bimodal_Large_Tier_Placements | Straggler_Page_Promotions | Straggler_Suspend_Issued | Straggler_Suspend_Capped | Straggler_Starvation_Cap_Hits | Deferred_Trim_Enqueued | Deferred_Trim_Applied | Deferred_Trim_Superseded | Proactive_ZeroCopy_Erases |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B0 (ec) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I1 (ec) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I2 (ec) | 0 | 0 | 0 | 0 | 46 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I3 (ec) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I1+I2 (ec) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I1+I3 (ec) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I2+I3 (ec) | 0 | 0 | 0 | 0 | 46 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I1+I2+I3 (ec) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| B0 (ne) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I1 (ne) | 4020 | 128280 | 107010 | 128280 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| I2 (ne) | 0 | 0 | 0 | 0 | 2994 | 387 | 14235 | 37 | 0 | 0 | 0 | 0 |
| I3 (ne) | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 469 | 456 | 13 | 18782 |
| I1+I2 (ne) | 3630 | 75448 | 68642 | 75448 | 144 | 14 | 156 | 1 | 0 | 0 | 0 | 0 |
| I1+I3 (ne) | 3171 | 15274 | 17772 | 15274 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 178 |
| I2+I3 (ne) | 0 | 0 | 0 | 0 | 2318 | 338 | 8638 | 21 | 555 | 536 | 19 | 18697 |
| I1+I2+I3 (ne) | 3876 | 13939 | 21851 | 13939 | 9 | 40 | 752 | 0 | 0 | 0 | 0 | 0 |

Idea-3 TRIM/erase: Deferred enq/applied/superseded and proactive zero-copy erases are in the XML keys above (full list in FTL attributes).

## Harness validation

**INVALID_HARNESS**
- expected 16 manifest entries, got 1
- ne_I1: returncode=1
- ec_B0: Layout_mapped_pct=84.0 < 90%
- ec_B0: Read_BW=0.29682992015299997 MB/s <= 100
- ec_I1: N_batches=0 < 1000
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
- ec_I2: Read_BW=0.599807732973 MB/s <= 100
- ec_I2: Batch_p99=nan ms >= 5000
- ec_I2_I3: N_batches=0 < 1000
- ec_I2_I3: Read_BW=0.599807732973 MB/s <= 100
- ec_I2_I3: Batch_p99=nan ms >= 5000
- ec_I2_I3: I3 mechanism inactive (no deferred TRIM / proactive erase)
- ec_I3: N_batches=0 < 1000
- ec_I3: Read_BW=0.638419282903 MB/s <= 100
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
- ne_B0: Read_BW=0.21119492502 MB/s <= 100
- ne_B0: Batch_p99=8136.714754 ms >= 5000
- ne_I1: dropped/quiescent-lost requests
- ne_I1: N_batches=310 < 1000
- ne_I1: Read_BW=0.189667541408 MB/s <= 100
- ne_I1: Batch_p99=11266.628222160036 ms >= 5000
- ne_I1_I2: dropped/quiescent-lost requests
- ne_I1_I2: N_batches=156 < 1000
- ne_I1_I2: Read_BW=0.183982315211 MB/s <= 100
- ne_I1_I2: Batch_p99=13245.814168149902 ms >= 5000
- ne_I1_I3: dropped/quiescent-lost requests
- ne_I1_I3: N_batches=0 < 1000
- ne_I1_I3: Read_BW=0.198158720817 MB/s <= 100
- ne_I1_I3: Batch_p99=nan ms >= 5000
- ne_I2: Read_BW=0.211196520659 MB/s <= 100
- ne_I2: Batch_p99=7564.9566745 ms >= 5000
- ne_I2_I3: Read_BW=0.211193978887 MB/s <= 100
- ne_I2_I3: Batch_p99=6027.731148 ms >= 5000
- ne_I3: Layout_mapped_pct=None < 90%
- ne_I3: Read_BW=0.211198614179 MB/s <= 100
- ne_I3: Batch_p99=6767.94497 ms >= 5000
- ne_full: N_batches=0 < 1000
- ne_full: Read_BW=7.304956139544 MB/s <= 100
- ne_full: Batch_p99=nan ms >= 5000
- ne_full: I3 mechanism inactive (no deferred TRIM / proactive erase)

## Go / No-Go

**INVALID_HARNESS** — harness=INVALID_HARNESS.

NE full vs B0 batch p99 delta: **+nan%** (positive = improvement).

## Diagnosis: bimodal I1 UAF (`ne_I1`, ASAN, full toolagent[:3000])

**Evidence (ASAN on commit `718685e`, full trace):** heap-use-after-free in `planKvLargeTierPlaneSelection` at `AddressMappingUnitPageLevel.cpp:3635` when copying `userIORequest->ID` (`std::string` copy on freed `UserRequest`). Allocated in `ProcessPcieReadMessage`, freed in `InputStreamManagerNVMe::CompleteRequestToHost`. Stack: flash **PROGRAM complete** → `GCAndWLUnitBase::handleTransactionServicedSignalFromPHY` → `StartServicingWritesForOverfullPlane` → `allocatePlaneForUserWrite` → `planKvLargeTierPlaneSelection`.

**Mechanism:** Bimodal large-tier (I1) keeps SWA die reservations keyed by host request ID across many flash pages. Late flash completions for page *N* can run after the host has already serviced the user request and freed `userIORequest`, while earlier pages still drain from overfull-plane queues. `isLargeKvWrite` was already switched to `kvUserRequestId` metadata on the transaction; `planKvLargeTierPlaneSelection` / `commitKvLargeTierPagePlaced` still preferred `userIORequest->ID` whenever the stale pointer was non-null.

**Fix (SWA):** Key SWA placement exclusively on `transaction->kvUserRequestId` (set in `copyKvMetadataFromUserRequest` / `kvPagesTotal` on split); only fall back to `userIORequest->transactionList.size()` when metadata page count is zero and the pointer is still used on the synchronous allocate path.

## Diagnosis: bimodal I1 duplicate COMMAND_FINISHED UAF (ASAN, after SWA fix)

**Evidence:** heap-use-after-free in `FlashChip::finishCommandExecution` reading `command->Address[0]` after the command was `delete`d in `DieBookKeepingEntry::ClearCommand()` from nested `handleReadySignalFromChip` (erase completion) while an outer `COMMAND_FINISHED` event for the **same** `Flash_Command*` is still pending.

**Mechanism:** `broadcastReadySignal` runs inside `finishCommandExecution` before the sim event returns; erase-ready handling frees `ActiveCommand` immediately, but a second registered `COMMAND_FINISHED` for that pointer can still fire under heavy GC + I1 write fan-out.

**Fix (COMMAND_FINISHED):** Ignore stale `finishCommandExecution` when no die still lists the command in `CurrentCMD` / `SuspendedCMD` (pointer match only, no dereference of freed storage).

## Diagnosis: EC regime (preconditioning / mapped %)

**ec_B0 @ 84% (`718685e`):** Only occupancy that completed full EC trace; `INITIAL_OCCUPANCY=90` left planes with `free_block_pool` below `gc_threshold` during stage-2 filler / layout (no eligible GC victims, fast fail). Manifest targeted **84%** while I2/I3 runs used **90%** layout target → inconsistent EC ablations.

**ec_I1 (`generated/runs/ec_I1`):** Dies in KV layout preconditioning after filler garbage seed; stderr: `Invalid LPA … NO_LPA … while locking a physical block for GC` (Q-07-class phantom valid page) on bimodal path before trace replay. I2/I3 reach **90% mapped** with same layout file when I1 (bimodal SWA superpage placement) is off.

**Harness config (applied):** `INITIAL_OCCUPANCY ec=90` for all eight ablations; `Block_No_Per_Plane` **200→240** on P1-EC XML. **Evidence:** `ec_I1` quick run now preconditions to **90% mapped** with eligible victims on all 256 planes; replay still fails early with `Inconsistency found when moving a page for GC/WL!` (mapping moved under GC read — same class as overfull-plane drain barrier fix, now on EC+bimodal path).

## Read BW cross-check (`ne_B0`, toolagent[:3000], `time_scale=0.12`)

| Metric | MB/s | Notes |
|---|---:|---|
| XML `Bandwidth_Workload_Window_Read` | **0.211** | bytes/s ÷ 1e6; workload window **8600 s** sim time |
| Independent (Σ read bytes / arrival→completion span) | **0.211** | matches XML — parser/units OK |
| Offered (batch_meta shard reads × CSA size / arrival span) | **0.195** | trace at `time_scale`; achieved ≤ offered |

The **Read_BW > 100 MB/s** guard cannot pass at this `time_scale` without violating trace offered load; raising offered rate requires lowering `time_scale` (user/team to set guard vs sweep).

## Batch p99 breakdown (`ne_B0`)

Completed batches **N=1851**, batch **p99 ≈ 8137 ms**. Representative slow batch **#189** (~16.1 s): host queue p99 **1 µs** vs device_response p99 **≈ batch latency** → tail is **device-side** (flash program/erase, GC, suspend), not NVMe admission backlog. MQSim serviced **157690/157690** requests on this run.

## Static audit fixes (`da19863`, independent review @ `016ff3a`)

**Quiescence discriminator:** `PrintQuiescenceDiagnostics` prints all five `FTL::HasOutstandingPhysicalWork()` subterms and labels **H1** when `PHY->HasOutstandingPhysicalCommands()`, **H2** when PHY idle and `TSU->HasOutstandingTransactions()`.

**Evidence on pre-fix `ne_I1` quiescence (stdout):** `HasOutstandingPhysicalWork=YES` with **H1** classifier — PHY stuck while event queue empty (not TSU-only).

| Fix | Scope | Notes |
|---|---|---|
| **H1** `finishCommandExecution` matches `CurrentCMD` only (never `SuspendedCMD`) | all | Removes stale suspend-finish clearing an interrupting READ’s die. |
| **H2** `getNext*ServiceQueue` requires ready txns | all | Avoids head-of-line `StagingTransferPending` blocking mapping/GC. |
| **H3** `deque` deferred retry, multi-pass, suppress broadcast while deferred | all | Fair chunked SWA admission. |
| Die loop in `issueCommandToChip` + per-die `suspendRequired` | all | Correct multi-die issue/suspend. |
| `serviceWriteTransaction` chip-`WRITING` die-interleave | **reverted** | Regressed `ne_I1` to **47** serviced (H1 quiescence); without it **`ne_I1` → 23679** on same tip. Per-die `issueCommandToChip` gating kept. |
| Remove `CheckGcRequired` on KV layout frontier rollover | all | No GC during preconditioning. |
| Staging: retry deferred before broadcast; `RetryPendingTransactions` on fetch broadcast; 1/8 large-write quota | all | Liveness, not Idea-1 placement. |
| `kvPagesTotal` required for SWA (no `transactionList` fallback) | I1 path | Die release when `pagesPlaced >= pagesTotal`. |

## Open blockers (2025-12-27 H1 checkpoint)

| Blocker | Status |
|---|---|
| `seed_mapped_overwrite_garbage` still **I1-gated** (confound) | `MQSIM_KV_SEED_MAPPED_GARBAGE_ALL=1` for repro only |
| Strict H1 + die dump | **Landed**: `CommandFinishEvent`/`DieFinishSequence` match, phy event ring, append to this file on quiescence |
| Fast reproducer | `MQSIM_KV_SEED_MAPPED_GARBAGE_ALL=1 python3 run_phase1.py --only ne_B0 --max-requests 3000` → **H1 @ serviced=14** (quiescence), die dumps below |
| PHY suspend/resume liveness | **Partial**: `IsDieAvailable` excludes PHY-suspended dies; read completion resumes on `chipBKE->HasSuspend`; multi-die `HasSuspend` resync; **resume still not issued** when chip PHY `Status` stays non-IDLE after suspend (programs stuck `Suspended=true`, `CommandFinishEvent=0`) |
| Full 16 runs / B0 parity / ASAN | **Not re-verified** this turn (B0 regressed to early quiescence on current tip) |

**Reproducer quiescence (ne_B0 + garbage seed):** classifier **H1**, `unmatchedFinishEvents=0`, many dies `Suspended=true` with valid `SuspendedCMD` and **no** `CommandFinishEvent` (finish ignored at suspend, resume never ran). Example phy trail: `SUSPEND` without following `RESUME`/`FINISH` (see appended `### H1 PHY outstanding die dump` sections).

## Circular-wait graph at quiescence (`ne_I1`, full trace, post staging/TSU fixes)

Artifact: `experiments/kv_ssd/generated/quiescence_wait_graph.txt` (written on quiescent-lost flows when bimodal is on).

**Verdict: circular wait confirmed** with an additional **TSU scheduling wedge**:

| Hypothesis | Result |
|---|---|
| (a) 128 pinned staging entries waiting on NAND on dies reserved by stuck SWA? | **Yes.** All `staging_pool_entries=128` at full 2 MiB; most list `die_reserved_by=<kvUserRequestId>` matching incomplete `swa_die_reserved_` owners (e.g. reqs `14083`–`14227` at `pagesPlaced` 47–299 / `pagesTotal` 361). `staging_pending=0`, `phys_det=1` on every entry → memory staging done, **occupancy released only on PHY** (B0 semantics). |
| (b) Deferred SWA hosts waiting on staging while dies reserved? | **Yes.** `deferred_write_requests=226` at quiescence; NVMe `CanAcceptMoreUserIO=FALSE`, `Submission_backlog≈65k`, `InProgressRequests=256`. |
| (c) Single SWA object ≫ 2 MiB pool? | **Yes.** `pagesTotal=361` × 16 KiB ≈ **5.6 MiB** per object (trace SWA up to ~8.59 MiB); requires chunked admission. |

**New wedge (2025-12-27 run):** `HasOutstandingPhysicalWork=YES` while the sim event queue is empty → user writes still in TSU/PHY queues with **no further scheduling events**. Bimodal-only `TSU::RetryPendingTransactions()` from write-staging PHY/memory paths improves serviced count (~14k → **~28k**) but does **not** reach 157690/157690.

**Structural fixes landed (B0 bit-exact path unchanged):**

- Large SWA admission capped to **1/8** of `Write_Staging_SRAM_Capacity` per host request per pass.
- On PHY staging release: **retry deferred before NVMe fetch** (bimodal); `releaseStagingReservationForWrite` helper.
- `OnKvUserRequestCompleted`: do not tear down partial SWA placement (`pagesPlaced < pagesTotal`).
- Bimodal `RetryPendingTransactions` nudge from `tryBroadcastFreeSlotAvailableInCache`.
- Quiescence **wait-for graph** dumps (AMU die/placement + staging pins + waiting host writes).

**Rejected again:** staging release on memory ACK (bimodal) → `NO_LPA` at ~25% trace; multi-pass deferred retry in one PHY handler → `logic_error` duplicate TSU queue insert.

## Diagnosis: `ne_I1` admission deadlock (write staging, post-`e56c17d`)

**Evidence (forensics on quiescence, SWA-only build, full trace):** **17848/157690** serviced; **Submission_backlog≈65525**; **10** `Waiting_user_requests` / **10** `InProgressRequests`; **CanAcceptMoreUserIO=FALSE**; **parked overfull=0**; **CMT/barrier waiters=0**.

**Traced stall at device (not host batch completion):**
- `write-staging: sram_occupied_bytes=2097152` (full **2 MiB** `Write_Staging_SRAM_Capacity`), **`staging_pool_entries=128`** (= 128×16 KiB pages), **`staging_pending=0`**, all **128** pool entries **`phys_det=1`** (address allocated, memory transfer finished).
- **10** stuck host writes are **multi-page SWA** (`transactionList` 276–333 pages, `sectorsServicedInCache=0`); **`deferred_write_requests=10`** — no chunk ever admitted because staging never drained.
- Example waiting ids: `17290`, `17394`, `17826` (1 page remainder), `17857`.

**Mechanism:** `Device_Level_Data_Caching_Mode=TURNED_OFF` still uses **2 MiB write staging** for admission (`DataCacheManagerFlashSimple::CanAcceptMoreUserIO`). Transactions reserve staging at admit + `AssignPpaAndDispatch`; release was keyed to **NAND completion** while **128** entries had **`physicalAddressDetermined`** and **`StagingTransferPending=0`** at quiescence — occupancy never returned, deferred multi-page writes never retried, NVMe fetch stayed blocked.

**Rejected / partial fix attempts (this pass):** (a) `retryDeferredWriteRequests` from `MEMORY_WRITE_FOR_USERIO_FINISHED` **before** PHY release — regression to **4022** serviced / **243** in-flight (reentrancy). (b) Release **all** staging on memory ACK — eventual **`NO_LPA`** / crash after long runs. (c) Park-path release without completing SRAM event-path retry — **7968** serviced.

**SWA fixes applied (keep):** die-fallback keeps `swa_request_placement_` + `commitKvLargeTierPagePlaced` counting; no die re-assign on retry; tail padding only when `dieReserved`; pagesTotal sticky on first page.

**Next fix (not landed):** Release staging occupancy on **modeled memory-transfer completion** (and on AMU **park** paths) with **deferred retry after** `ExecuteSimulatorEvent` (SRAM path must not `return` before retry); confirm **128** pool drains and **157690/157690** without `NO_LPA`.

## Diagnosis: EC `Inconsistency found when moving a page for GC/WL` (unchanged)

Still fails on `ec_I1*` replay after **90%** preconditioning — mapping changes under GC read (SWA superpage / padding / deferred TRIM suspects). **Not fixed this pass.**

## Items 3–5 (not completed this pass)

- **Batch latency definition / batch #189:** not re-analyzed in harness this pass (prior note: first-arrival batch window in `IOFlowTraceBased.cpp`).
- **`validate_harness()` Read_BW → achieved/offered ≥ 0.95** and **time_scale sweep:** not implemented.
- **Full 16 + sweep + B0/ASAN re-verify:** not run to completion in this turn.


### H1 PHY outstanding die dump (sim_time=8600000001000)

unmatched_finish_events=0

FlashChip ch=0 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56526294e5b0 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3308590
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x565262947f00 finishEv=0x56523917f4c0
      t=585968 FINISH seq=1 cmd=0x565262947f00 finishEv=0x56523917f4c0
      t=680288 START seq=2 cmd=0x56526294e5b0 finishEv=0x56523900f1a0
      t=758308 FINISH seq=2 cmd=0x56526294e5b0 finishEv=0x56523900f1a0
      t=2093590 START seq=3 cmd=0x56526294e5b0 finishEv=0x565238eaf150
      t=2883870 SUSPEND seq=3 cmd=0x56526294e5b0 finishEv=0x565238eaf150

FlashChip ch=0 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x565262947f50 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8383695
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=695578 START seq=2 cmd=0x56526294c920 finishEv=0x565239205940
      t=773598 FINISH seq=2 cmd=0x56526294c920 finishEv=0x565239205940
      t=2104191 START seq=3 cmd=0x56526294ca10 finishEv=0x5652391f67f0
      t=3319191 FINISH seq=3 cmd=0x56526294ca10 finishEv=0x5652391f67f0
      t=4545082 START seq=4 cmd=0x56526294c880 finishEv=0x565239118650
      t=4608102 FINISH seq=4 cmd=0x56526294c880 finishEv=0x565239118650
      t=4628943 START seq=5 cmd=0x56526294c7e0 finishEv=0x565238ea2250
      t=5843943 FINISH seq=5 cmd=0x56526294c7e0 finishEv=0x565238ea2250
      t=7168695 START seq=6 cmd=0x565262947f50 finishEv=0x5652390bd900
      t=7208284 SUSPEND seq=6 cmd=0x565262947f50 finishEv=0x5652390bd900

FlashChip ch=1 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x565262947f00 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3329431
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x56526294e5b0 finishEv=0x565238f655b0
      t=585968 FINISH seq=1 cmd=0x56526294e5b0 finishEv=0x565238f655b0
      t=695288 START seq=2 cmd=0x56526294e560 finishEv=0x565238ea32d0
      t=773308 FINISH seq=2 cmd=0x56526294e560 finishEv=0x565238ea32d0
      t=2114431 START seq=3 cmd=0x565262947f00 finishEv=0x565238fdd2c0
      t=3138480 SUSPEND seq=3 cmd=0x565262947f00 finishEv=0x565238fdd2c0

FlashChip ch=1 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56525e597ba0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8406919
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=680578 START seq=2 cmd=0x565262947f00 finishEv=0x565238eeaca0
      t=758598 FINISH seq=2 cmd=0x565262947f00 finishEv=0x565238eeaca0
      t=2005040 START seq=3 cmd=0x56526294ca60 finishEv=0x56523900db20
      t=3220040 FINISH seq=3 cmd=0x56526294ca60 finishEv=0x56523900db20
      t=4553306 START seq=4 cmd=0x56526294c920 finishEv=0x56523904a520
      t=4631326 FINISH seq=4 cmd=0x56526294c920 finishEv=0x56523904a520
      t=4652167 START seq=5 cmd=0x56526294c9c0 finishEv=0x565238c2df70
      t=5867167 FINISH seq=5 cmd=0x56526294c9c0 finishEv=0x565238c2df70
      t=7191919 START seq=6 cmd=0x56525e597ba0 finishEv=0x565238f655b0
      t=7208284 SUSPEND seq=6 cmd=0x56525e597ba0 finishEv=0x565238f655b0

FlashChip ch=2 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56525e5937b0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x56525e5a7c10 finishEv=0x565238d56c40
      t=319598 FINISH seq=4 cmd=0x56525e5a7c10 finishEv=0x565238d56c40
      t=340368 START seq=5 cmd=0x56525e5a7c10 finishEv=0x565238c44940
      t=403388 FINISH seq=5 cmd=0x56525e5a7c10 finishEv=0x565238c44940
      t=424158 START seq=6 cmd=0x56526294e5b0 finishEv=0x565238c210a0
      t=487178 FINISH seq=6 cmd=0x56526294e5b0 finishEv=0x565238c210a0
      t=606738 START seq=7 cmd=0x56526294ca10 finishEv=0x565239118650
      t=684758 FINISH seq=7 cmd=0x56526294ca10 finishEv=0x565239118650
      t=814629 START seq=8 cmd=0x56525e5937b0 finishEv=0x565239080f60
      t=1643269 SUSPEND seq=8 cmd=0x56525e5937b0 finishEv=0x565239080f60

FlashChip ch=3 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56526294a650 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2034749
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x56526294e5b0 finishEv=0x565239112560
      t=319598 FINISH seq=4 cmd=0x56526294e5b0 finishEv=0x565239112560
      t=340368 START seq=5 cmd=0x56526294c6f0 finishEv=0x5652391f0ac0
      t=403388 FINISH seq=5 cmd=0x56526294c6f0 finishEv=0x5652391f0ac0
      t=424158 START seq=6 cmd=0x56526294e510 finishEv=0x565238d87200
      t=487178 FINISH seq=6 cmd=0x56526294e510 finishEv=0x565238d87200
      t=606738 START seq=7 cmd=0x56525e59c140 finishEv=0x565238e10cd0
      t=684758 FINISH seq=7 cmd=0x56525e59c140 finishEv=0x565238e10cd0
      t=819749 START seq=8 cmd=0x56526294a650 finishEv=0x565238cfbdd0
      t=1648749 SUSPEND seq=8 cmd=0x56526294a650 finishEv=0x565238cfbdd0

FlashChip ch=4 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56525e5a2220 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x56526294a330 finishEv=0x56523915b790
      t=319598 FINISH seq=4 cmd=0x56526294a330 finishEv=0x56523915b790
      t=340368 START seq=5 cmd=0x56526294c740 finishEv=0x56523903f300
      t=403388 FINISH seq=5 cmd=0x56526294c740 finishEv=0x56523903f300
      t=424158 START seq=6 cmd=0x56526294a4c0 finishEv=0x565238fbf160
      t=487178 FINISH seq=6 cmd=0x56526294a4c0 finishEv=0x565238fbf160
      t=606738 START seq=7 cmd=0x56526294a650 finishEv=0x565238ff6e50
      t=684758 FINISH seq=7 cmd=0x56526294a650 finishEv=0x565238ff6e50
      t=814629 START seq=8 cmd=0x56525e5a2220 finishEv=0x56523906e9c0
      t=1653509 SUSPEND seq=8 cmd=0x56525e5a2220 finishEv=0x56523906e9c0

FlashChip ch=4 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56525e59c140 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10973637
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=3354671 START seq=4 cmd=0x56526294c970 finishEv=0x565239020120
      t=3432691 FINISH seq=4 cmd=0x56526294c970 finishEv=0x565239020120
      t=4679133 START seq=5 cmd=0x56526294a600 finishEv=0x5652391f67f0
      t=5894133 FINISH seq=5 cmd=0x56526294a600 finishEv=0x5652391f67f0
      t=7218885 START seq=6 cmd=0x56525e59c140 finishEv=0x565238c4a6d0
      t=8433885 FINISH seq=6 cmd=0x56525e59c140 finishEv=0x565238c4a6d0
      t=8434175 START seq=7 cmd=0x56525e59c140 finishEv=0x565238fc4ef0
      t=8512195 FINISH seq=7 cmd=0x56525e59c140 finishEv=0x565238fc4ef0
      t=9758637 START seq=8 cmd=0x56525e59c140 finishEv=0x565238f3ed10
      t=9870403 SUSPEND seq=8 cmd=0x56525e59c140 finishEv=0x565238f3ed10

FlashChip ch=5 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56526294c8d0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2004389
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x56526294c830 finishEv=0x565238dcf230
      t=319598 FINISH seq=4 cmd=0x56526294c830 finishEv=0x565238dcf230
      t=340368 START seq=5 cmd=0x56526294c790 finishEv=0x565238ce2b40
      t=403388 FINISH seq=5 cmd=0x56526294c790 finishEv=0x565238ce2b40
      t=424158 START seq=6 cmd=0x56525e5a2220 finishEv=0x5652391c7eb0
      t=487178 FINISH seq=6 cmd=0x56525e5a2220 finishEv=0x5652391c7eb0
      t=581498 START seq=7 cmd=0x56526294c9c0 finishEv=0x5652391f2ec0
      t=659518 FINISH seq=7 cmd=0x56526294c9c0 finishEv=0x5652391f2ec0
      t=789389 START seq=8 cmd=0x56526294c8d0 finishEv=0x565238d97aa0
      t=1658269 SUSPEND seq=8 cmd=0x56526294c8d0 finishEv=0x565238d97aa0

FlashChip ch=5 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56526294a3d0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10933397
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4555032 START seq=4 cmd=0x56525e5a7c10 finishEv=0x56523900db20
      t=4618052 FINISH seq=4 cmd=0x56525e5a7c10 finishEv=0x56523900db20
      t=4638893 START seq=5 cmd=0x56525e593490 finishEv=0x5652391f0ac0
      t=5853893 FINISH seq=5 cmd=0x56525e593490 finishEv=0x5652391f0ac0
      t=7178645 START seq=6 cmd=0x56526294a3d0 finishEv=0x565239043f50
      t=8393645 FINISH seq=6 cmd=0x56526294a3d0 finishEv=0x565239043f50
      t=9619536 START seq=7 cmd=0x56526294a3d0 finishEv=0x565239043f50
      t=9697556 FINISH seq=7 cmd=0x56526294a3d0 finishEv=0x565239043f50
      t=9718397 START seq=8 cmd=0x56526294a3d0 finishEv=0x565238dff630
      t=9870403 SUSPEND seq=8 cmd=0x56526294a3d0 finishEv=0x565238dff630

FlashChip ch=6 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56526294a4c0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2025520
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x56526294c880 finishEv=0x5652391c8390
      t=319598 FINISH seq=4 cmd=0x56526294c880 finishEv=0x5652391c8390
      t=340368 START seq=5 cmd=0x56526294e470 finishEv=0x565238f52350
      t=403388 FINISH seq=5 cmd=0x56526294e470 finishEv=0x565238f52350
      t=424158 START seq=6 cmd=0x565262947eb0 finishEv=0x565238f76690
      t=487178 FINISH seq=6 cmd=0x565262947eb0 finishEv=0x565238f76690
      t=606738 START seq=7 cmd=0x56525e5a2220 finishEv=0x565238eb5850
      t=684758 FINISH seq=7 cmd=0x56525e5a2220 finishEv=0x565238eb5850
      t=810520 START seq=8 cmd=0x56526294a4c0 finishEv=0x565238e10cd0
      t=1912879 SUSPEND seq=8 cmd=0x56526294a4c0 finishEv=0x565238e10cd0

FlashChip ch=6 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56526294c880 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7077768
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x56525e5a7c10 finishEv=0x565238e1d930
      t=685048 FINISH seq=7 cmd=0x56525e5a7c10 finishEv=0x565238e1d930
      t=789679 START seq=8 cmd=0x56526294c880 finishEv=0x565239044610
      t=2004679 FINISH seq=8 cmd=0x56526294c880 finishEv=0x565239044610
      t=3239155 START seq=9 cmd=0x56526294c7e0 finishEv=0x565238ea2250
      t=3302175 FINISH seq=9 cmd=0x56526294c7e0 finishEv=0x565238ea2250
      t=3323016 START seq=10 cmd=0x56525e593490 finishEv=0x565238ce2b40
      t=4538016 FINISH seq=10 cmd=0x56525e593490 finishEv=0x565238ce2b40
      t=5862768 START seq=11 cmd=0x56526294c880 finishEv=0x56523904a520
      t=5862768 SUSPEND seq=11 cmd=0x56526294c880 finishEv=0x56523904a520

FlashChip ch=7 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56525e5933a0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7044233
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=597438 START seq=7 cmd=0x56526294ca60 finishEv=0x565238e41410
      t=660458 FINISH seq=7 cmd=0x56526294ca60 finishEv=0x565238e41410
      t=769849 START seq=8 cmd=0x56526294a470 finishEv=0x565238facb00
      t=1984849 FINISH seq=8 cmd=0x56526294a470 finishEv=0x565238facb00
      t=3205620 START seq=9 cmd=0x565262947f50 finishEv=0x565238fc0360
      t=3283640 FINISH seq=9 cmd=0x565262947f50 finishEv=0x565238fc0360
      t=3304481 START seq=10 cmd=0x56525e5938f0 finishEv=0x565238d02450
      t=4519481 FINISH seq=10 cmd=0x56525e5938f0 finishEv=0x565238d02450
      t=5829233 START seq=11 cmd=0x56525e5933a0 finishEv=0x565238f5e260
      t=5858582 SUSPEND seq=11 cmd=0x56525e5933a0 finishEv=0x565238f5e260

FlashChip ch=8 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56526294ca10 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7054183
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x56526294a600 finishEv=0x565238e597e0
      t=670048 FINISH seq=7 cmd=0x56526294a600 finishEv=0x565238e597e0
      t=774679 START seq=8 cmd=0x56526294ca60 finishEv=0x565238fc0360
      t=1989679 FINISH seq=8 cmd=0x56526294ca60 finishEv=0x565238fc0360
      t=3215570 START seq=9 cmd=0x56525e593490 finishEv=0x565239118650
      t=3293590 FINISH seq=9 cmd=0x56525e593490 finishEv=0x565239118650
      t=3314431 START seq=10 cmd=0x565262947f50 finishEv=0x565238ea2250
      t=4529431 FINISH seq=10 cmd=0x565262947f50 finishEv=0x565238ea2250
      t=5839183 START seq=11 cmd=0x56526294ca10 finishEv=0x565239118290
      t=5865657 SUSPEND seq=11 cmd=0x56526294ca10 finishEv=0x565239118290

FlashChip ch=9 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56526294c790 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7069254
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=596788 START seq=7 cmd=0x56526294c8d0 finishEv=0x565238d02450
      t=674808 FINISH seq=7 cmd=0x56526294c8d0 finishEv=0x565238d02450
      t=784199 START seq=8 cmd=0x56526294c7e0 finishEv=0x565239118650
      t=1999199 FINISH seq=8 cmd=0x56526294c7e0 finishEv=0x565239118650
      t=3225090 START seq=9 cmd=0x56525e597ba0 finishEv=0x565238e53ab0
      t=3303110 FINISH seq=9 cmd=0x56525e597ba0 finishEv=0x565238e53ab0
      t=3323951 START seq=10 cmd=0x56526294c7e0 finishEv=0x565238d8cb10
      t=4538951 FINISH seq=10 cmd=0x56526294c7e0 finishEv=0x565238d8cb10
      t=5854254 START seq=11 cmd=0x56526294c790 finishEv=0x565239205940
      t=5867167 SUSPEND seq=11 cmd=0x56526294c790 finishEv=0x565239205940

FlashChip ch=10 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x565262947eb0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8404175
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=705528 START seq=2 cmd=0x56525e5937b0 finishEv=0x565238fdd2c0
      t=783548 FINISH seq=2 cmd=0x56525e5937b0 finishEv=0x565238fdd2c0
      t=2109671 START seq=3 cmd=0x56526294c920 finishEv=0x565239044610
      t=3324671 FINISH seq=3 cmd=0x56526294c920 finishEv=0x565239044610
      t=3329721 START seq=4 cmd=0x56526294a6a0 finishEv=0x565239056670
      t=3392741 FINISH seq=4 cmd=0x56526294a6a0 finishEv=0x565239056670
      t=4643582 START seq=5 cmd=0x56526294ca60 finishEv=0x565238fa6d70
      t=5858582 FINISH seq=5 cmd=0x56526294ca60 finishEv=0x565238fa6d70
      t=7189175 START seq=6 cmd=0x565262947eb0 finishEv=0x5652391f67f0
      t=7199776 SUSPEND seq=6 cmd=0x565262947eb0 finishEv=0x5652391f67f0

FlashChip ch=10 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56525e593490 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10954528
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4544721 START seq=4 cmd=0x56525e597ba0 finishEv=0x565238f655b0
      t=4622741 FINISH seq=4 cmd=0x56525e597ba0 finishEv=0x565238f655b0
      t=4654183 START seq=5 cmd=0x56526294c920 finishEv=0x565238eba620
      t=5869183 FINISH seq=5 cmd=0x56526294c920 finishEv=0x565238eba620
      t=7199776 START seq=6 cmd=0x56525e593490 finishEv=0x565238fc4ef0
      t=8414776 FINISH seq=6 cmd=0x56525e593490 finishEv=0x565238fc4ef0
      t=9640667 START seq=7 cmd=0x56525e593490 finishEv=0x565238c931c0
      t=9718687 FINISH seq=7 cmd=0x56525e593490 finishEv=0x565238c931c0
      t=9739528 START seq=8 cmd=0x56525e593490 finishEv=0x565238da56c0
      t=9870403 SUSPEND seq=8 cmd=0x56525e593490 finishEv=0x565238da56c0

FlashChip ch=11 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56526294e560 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8388455
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=685048 START seq=2 cmd=0x56526294c7e0 finishEv=0x565238e29020
      t=763068 FINISH seq=2 cmd=0x56526294c7e0 finishEv=0x565238e29020
      t=2113420 START seq=3 cmd=0x56525e5a7c10 finishEv=0x565239020120
      t=3328420 FINISH seq=3 cmd=0x56525e5a7c10 finishEv=0x565239020120
      t=3329071 START seq=4 cmd=0x56525e59c140 finishEv=0x565238d13880
      t=3407091 FINISH seq=4 cmd=0x56525e59c140 finishEv=0x565238d13880
      t=4653823 START seq=5 cmd=0x56526294a3d0 finishEv=0x565238fc4ef0
      t=5868823 FINISH seq=5 cmd=0x56526294a3d0 finishEv=0x565238fc4ef0
      t=7173455 START seq=6 cmd=0x56526294e560 finishEv=0x565238f0e550
      t=7184568 SUSPEND seq=6 cmd=0x56526294e560 finishEv=0x565238f0e550

FlashChip ch=11 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56526294c7e0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=11050306
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4554962 START seq=4 cmd=0x56526294a420 finishEv=0x565239086cf0
      t=4632982 FINISH seq=4 cmd=0x56526294a420 finishEv=0x565239086cf0
      t=4664424 START seq=5 cmd=0x56525e5a7c10 finishEv=0x565238d8c990
      t=5879424 FINISH seq=5 cmd=0x56525e5a7c10 finishEv=0x565238d8c990
      t=7295554 START seq=6 cmd=0x56526294c7e0 finishEv=0x565238d4ef90
      t=8510554 FINISH seq=6 cmd=0x56526294c7e0 finishEv=0x565238d4ef90
      t=9736445 START seq=7 cmd=0x56526294c7e0 finishEv=0x5652391f67f0
      t=9814465 FINISH seq=7 cmd=0x56526294c7e0 finishEv=0x5652391f67f0
      t=9835306 START seq=8 cmd=0x56526294c7e0 finishEv=0x5652390137f0
      t=9870403 SUSPEND seq=8 cmd=0x56526294c7e0 finishEv=0x5652390137f0

FlashChip ch=12 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56525e5933f0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8358969
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=600899 START seq=2 cmd=0x56525e593850 finishEv=0x565238e840d0
      t=678919 FINISH seq=2 cmd=0x56525e593850 finishEv=0x565238e840d0
      t=1925361 START seq=3 cmd=0x56526294c9c0 finishEv=0x5652390c9ef0
      t=3140361 FINISH seq=3 cmd=0x56526294c9c0 finishEv=0x5652390c9ef0
      t=4454802 START seq=4 cmd=0x56526294c790 finishEv=0x565239020120
      t=4532822 FINISH seq=4 cmd=0x56526294c790 finishEv=0x565239020120
      t=4619217 START seq=5 cmd=0x565262947f50 finishEv=0x565238d51150
      t=5834217 FINISH seq=5 cmd=0x565262947f50 finishEv=0x565238d51150
      t=7143969 START seq=6 cmd=0x56525e5933f0 finishEv=0x565238d85400
      t=7189175 SUSPEND seq=6 cmd=0x56525e5933f0 finishEv=0x565238d85400

FlashChip ch=12 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56526294c6a0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5408622
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=167308 START seq=1 cmd=0x56526294a420 finishEv=0x565238f52350
      t=245328 FINISH seq=1 cmd=0x56526294a420 finishEv=0x565238f52350
      t=344408 START seq=2 cmd=0x56526294a420 finishEv=0x565238e84130
      t=422428 FINISH seq=2 cmd=0x56526294a420 finishEv=0x565238e84130
      t=1668870 START seq=3 cmd=0x56525e58ec80 finishEv=0x565238c69990
      t=2883870 FINISH seq=3 cmd=0x56525e58ec80 finishEv=0x565238c69990
      t=4193622 START seq=4 cmd=0x56526294c6a0 finishEv=0x565238f58ce0
      t=4497991 SUSPEND seq=4 cmd=0x56526294c6a0 finishEv=0x565238f58ce0

FlashChip ch=13 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56526294c920 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8395459
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=644378 START seq=2 cmd=0x56525e59cb70 finishEv=0x5652390b1660
      t=722398 FINISH seq=2 cmd=0x56525e59cb70 finishEv=0x5652390b1660
      t=1968840 START seq=3 cmd=0x56525e5938f0 finishEv=0x565238d8cb10
      t=3183840 FINISH seq=3 cmd=0x56525e5938f0 finishEv=0x565238d8cb10
      t=4498281 START seq=4 cmd=0x56526294ca60 finishEv=0x565238e89e60
      t=4576301 FINISH seq=4 cmd=0x56526294ca60 finishEv=0x565238e89e60
      t=4640707 START seq=5 cmd=0x56525e59cb70 finishEv=0x56523900db20
      t=5855707 FINISH seq=5 cmd=0x56525e59cb70 finishEv=0x56523900db20
      t=7180459 START seq=6 cmd=0x56526294c920 finishEv=0x565238c2c5f0
      t=7191643 SUSPEND seq=6 cmd=0x56526294c920 finishEv=0x565238c2c5f0

FlashChip ch=13 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56525e58ec80 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5414102
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x56526294a3d0 finishEv=0x5652392042c0
      t=225568 FINISH seq=1 cmd=0x56526294a3d0 finishEv=0x5652392042c0
      t=334888 START seq=2 cmd=0x56526294e5b0 finishEv=0x565238f655b0
      t=412908 FINISH seq=2 cmd=0x56526294e5b0 finishEv=0x565238f655b0
      t=1659350 START seq=3 cmd=0x56525e5938a0 finishEv=0x565238cfba70
      t=2874350 FINISH seq=3 cmd=0x56525e5938a0 finishEv=0x565238cfba70
      t=4199102 START seq=4 cmd=0x56525e58ec80 finishEv=0x565238df8880
      t=4519481 SUSPEND seq=4 cmd=0x56525e58ec80 finishEv=0x565238df8880

FlashChip ch=14 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56526294ca60 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8405409
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=619138 START seq=2 cmd=0x56526294c830 finishEv=0x565238ea2250
      t=697158 FINISH seq=2 cmd=0x56526294c830 finishEv=0x565238ea2250
      t=1943600 START seq=3 cmd=0x56526294a420 finishEv=0x565238d8cbd0
      t=3158600 FINISH seq=3 cmd=0x56526294a420 finishEv=0x565238d8cbd0
      t=4458041 START seq=4 cmd=0x56526294c9c0 finishEv=0x5652390c9ef0
      t=4536061 FINISH seq=4 cmd=0x56526294c9c0 finishEv=0x5652390c9ef0
      t=4650657 START seq=5 cmd=0x56525e597ba0 finishEv=0x565239043f50
      t=5865657 FINISH seq=5 cmd=0x56525e597ba0 finishEv=0x565239043f50
      t=7190409 START seq=6 cmd=0x56526294ca60 finishEv=0x565238fb8500
      t=7193575 SUSPEND seq=6 cmd=0x56526294ca60 finishEv=0x565238fb8500

FlashChip ch=14 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56525e5938a0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5418862
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x56525e5901e0 finishEv=0x5652390016b0
      t=240568 FINISH seq=1 cmd=0x56525e5901e0 finishEv=0x5652390016b0
      t=339648 START seq=2 cmd=0x56525e5901e0 finishEv=0x5652391a3d80
      t=417668 FINISH seq=2 cmd=0x56525e5901e0 finishEv=0x5652391a3d80
      t=1664110 START seq=3 cmd=0x56525e5a7c60 finishEv=0x565238eaf330
      t=2879110 FINISH seq=3 cmd=0x56525e5a7c60 finishEv=0x565238eaf330
      t=4203862 START seq=4 cmd=0x56525e5938a0 finishEv=0x565238ea32d0
      t=4529431 SUSPEND seq=4 cmd=0x56525e5938a0 finishEv=0x565238ea32d0

FlashChip ch=15 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56525e889a30 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=6987263
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=520348 START seq=7 cmd=0x56526294a420 finishEv=0x565238e1d930
      t=583368 FINISH seq=7 cmd=0x56526294a420 finishEv=0x565238e1d930
      t=697879 START seq=8 cmd=0x56526294c9c0 finishEv=0x565238dc81e0
      t=1912879 FINISH seq=8 cmd=0x56526294c9c0 finishEv=0x565238dc81e0
      t=3138770 START seq=9 cmd=0x56526294c790 finishEv=0x565238d13880
      t=3216790 FINISH seq=9 cmd=0x56526294c790 finishEv=0x565238d13880
      t=3237631 START seq=10 cmd=0x56525e593440 finishEv=0x565238d20090
      t=4452631 FINISH seq=10 cmd=0x56525e593440 finishEv=0x565238d20090
      t=5772263 START seq=11 cmd=0x56525e889a30 finishEv=0x565239056670
      t=5822812 SUSPEND seq=11 cmd=0x56525e889a30 finishEv=0x565239056670

FlashChip ch=15 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x565262947e60 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=4094471
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=78758 START seq=1 cmd=0x56526294a6a0 finishEv=0x5652391c8390
      t=156778 FINISH seq=1 cmd=0x56526294a6a0 finishEv=0x5652391c8390
      t=240858 START seq=2 cmd=0x56526294a6a0 finishEv=0x565238ce2b40
      t=318878 FINISH seq=2 cmd=0x56526294a6a0 finishEv=0x565238ce2b40
      t=428269 START seq=3 cmd=0x56526294c6f0 finishEv=0x565238dcf230
      t=1643269 FINISH seq=3 cmd=0x56526294c6f0 finishEv=0x565238dcf230
      t=2879471 START seq=4 cmd=0x565262947e60 finishEv=0x565238d61670
      t=2879471 SUSPEND seq=4 cmd=0x565262947e60 finishEv=0x565238d61670


### H1 PHY outstanding die dump (sim_time=8600000001000)

unmatched_finish_events=0

FlashChip ch=0 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55777cfa25b0 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3308590
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x55777cf9bf00 finishEv=0x5577537d34c0
      t=585968 FINISH seq=1 cmd=0x55777cf9bf00 finishEv=0x5577537d34c0
      t=680288 START seq=2 cmd=0x55777cfa25b0 finishEv=0x5577536631a0
      t=758308 FINISH seq=2 cmd=0x55777cfa25b0 finishEv=0x5577536631a0
      t=2093590 START seq=3 cmd=0x55777cfa25b0 finishEv=0x557753503150
      t=2883870 SUSPEND seq=3 cmd=0x55777cfa25b0 finishEv=0x557753503150

FlashChip ch=0 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55777cf9bf50 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8383695
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=695578 START seq=2 cmd=0x55777cfa0920 finishEv=0x557753859940
      t=773598 FINISH seq=2 cmd=0x55777cfa0920 finishEv=0x557753859940
      t=2104191 START seq=3 cmd=0x55777cfa0a10 finishEv=0x55775384a7f0
      t=3319191 FINISH seq=3 cmd=0x55777cfa0a10 finishEv=0x55775384a7f0
      t=4545082 START seq=4 cmd=0x55777cfa0880 finishEv=0x55775376c650
      t=4608102 FINISH seq=4 cmd=0x55777cfa0880 finishEv=0x55775376c650
      t=4628943 START seq=5 cmd=0x55777cfa07e0 finishEv=0x5577534f6250
      t=5843943 FINISH seq=5 cmd=0x55777cfa07e0 finishEv=0x5577534f6250
      t=7168695 START seq=6 cmd=0x55777cf9bf50 finishEv=0x557753711900
      t=7208284 SUSPEND seq=6 cmd=0x55777cf9bf50 finishEv=0x557753711900

FlashChip ch=1 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55777cf9bf00 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3329431
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x55777cfa25b0 finishEv=0x5577535b95b0
      t=585968 FINISH seq=1 cmd=0x55777cfa25b0 finishEv=0x5577535b95b0
      t=695288 START seq=2 cmd=0x55777cfa2560 finishEv=0x5577534f72d0
      t=773308 FINISH seq=2 cmd=0x55777cfa2560 finishEv=0x5577534f72d0
      t=2114431 START seq=3 cmd=0x55777cf9bf00 finishEv=0x5577536312c0
      t=3138480 SUSPEND seq=3 cmd=0x55777cf9bf00 finishEv=0x5577536312c0

FlashChip ch=1 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x557778bebba0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8406919
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=680578 START seq=2 cmd=0x55777cf9bf00 finishEv=0x55775353eca0
      t=758598 FINISH seq=2 cmd=0x55777cf9bf00 finishEv=0x55775353eca0
      t=2005040 START seq=3 cmd=0x55777cfa0a60 finishEv=0x557753661b20
      t=3220040 FINISH seq=3 cmd=0x55777cfa0a60 finishEv=0x557753661b20
      t=4553306 START seq=4 cmd=0x55777cfa0920 finishEv=0x55775369e520
      t=4631326 FINISH seq=4 cmd=0x55777cfa0920 finishEv=0x55775369e520
      t=4652167 START seq=5 cmd=0x55777cfa09c0 finishEv=0x557753281f70
      t=5867167 FINISH seq=5 cmd=0x55777cfa09c0 finishEv=0x557753281f70
      t=7191919 START seq=6 cmd=0x557778bebba0 finishEv=0x5577535b95b0
      t=7208284 SUSPEND seq=6 cmd=0x557778bebba0 finishEv=0x5577535b95b0

FlashChip ch=2 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x557778be77b0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x557778bfbc10 finishEv=0x5577533aac40
      t=319598 FINISH seq=4 cmd=0x557778bfbc10 finishEv=0x5577533aac40
      t=340368 START seq=5 cmd=0x557778bfbc10 finishEv=0x557753298940
      t=403388 FINISH seq=5 cmd=0x557778bfbc10 finishEv=0x557753298940
      t=424158 START seq=6 cmd=0x55777cfa25b0 finishEv=0x5577532750a0
      t=487178 FINISH seq=6 cmd=0x55777cfa25b0 finishEv=0x5577532750a0
      t=606738 START seq=7 cmd=0x55777cfa0a10 finishEv=0x55775376c650
      t=684758 FINISH seq=7 cmd=0x55777cfa0a10 finishEv=0x55775376c650
      t=814629 START seq=8 cmd=0x557778be77b0 finishEv=0x5577536d4f60
      t=1643269 SUSPEND seq=8 cmd=0x557778be77b0 finishEv=0x5577536d4f60

FlashChip ch=3 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55777cf9e650 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2034749
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55777cfa25b0 finishEv=0x557753766560
      t=319598 FINISH seq=4 cmd=0x55777cfa25b0 finishEv=0x557753766560
      t=340368 START seq=5 cmd=0x55777cfa06f0 finishEv=0x557753844ac0
      t=403388 FINISH seq=5 cmd=0x55777cfa06f0 finishEv=0x557753844ac0
      t=424158 START seq=6 cmd=0x55777cfa2510 finishEv=0x5577533db200
      t=487178 FINISH seq=6 cmd=0x55777cfa2510 finishEv=0x5577533db200
      t=606738 START seq=7 cmd=0x557778bf0140 finishEv=0x557753464cd0
      t=684758 FINISH seq=7 cmd=0x557778bf0140 finishEv=0x557753464cd0
      t=819749 START seq=8 cmd=0x55777cf9e650 finishEv=0x55775334fdd0
      t=1648749 SUSPEND seq=8 cmd=0x55777cf9e650 finishEv=0x55775334fdd0

FlashChip ch=4 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x557778bf6220 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55777cf9e330 finishEv=0x5577537af790
      t=319598 FINISH seq=4 cmd=0x55777cf9e330 finishEv=0x5577537af790
      t=340368 START seq=5 cmd=0x55777cfa0740 finishEv=0x557753693300
      t=403388 FINISH seq=5 cmd=0x55777cfa0740 finishEv=0x557753693300
      t=424158 START seq=6 cmd=0x55777cf9e4c0 finishEv=0x557753613160
      t=487178 FINISH seq=6 cmd=0x55777cf9e4c0 finishEv=0x557753613160
      t=606738 START seq=7 cmd=0x55777cf9e650 finishEv=0x55775364ae50
      t=684758 FINISH seq=7 cmd=0x55777cf9e650 finishEv=0x55775364ae50
      t=814629 START seq=8 cmd=0x557778bf6220 finishEv=0x5577536c29c0
      t=1653509 SUSPEND seq=8 cmd=0x557778bf6220 finishEv=0x5577536c29c0

FlashChip ch=4 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x557778bf0140 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10973637
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=3354671 START seq=4 cmd=0x55777cfa0970 finishEv=0x557753674120
      t=3432691 FINISH seq=4 cmd=0x55777cfa0970 finishEv=0x557753674120
      t=4679133 START seq=5 cmd=0x55777cf9e600 finishEv=0x55775384a7f0
      t=5894133 FINISH seq=5 cmd=0x55777cf9e600 finishEv=0x55775384a7f0
      t=7218885 START seq=6 cmd=0x557778bf0140 finishEv=0x55775329e6d0
      t=8433885 FINISH seq=6 cmd=0x557778bf0140 finishEv=0x55775329e6d0
      t=8434175 START seq=7 cmd=0x557778bf0140 finishEv=0x557753618ef0
      t=8512195 FINISH seq=7 cmd=0x557778bf0140 finishEv=0x557753618ef0
      t=9758637 START seq=8 cmd=0x557778bf0140 finishEv=0x557753592d10
      t=9870403 SUSPEND seq=8 cmd=0x557778bf0140 finishEv=0x557753592d10

FlashChip ch=5 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55777cfa08d0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2004389
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55777cfa0830 finishEv=0x557753423230
      t=319598 FINISH seq=4 cmd=0x55777cfa0830 finishEv=0x557753423230
      t=340368 START seq=5 cmd=0x55777cfa0790 finishEv=0x557753336b40
      t=403388 FINISH seq=5 cmd=0x55777cfa0790 finishEv=0x557753336b40
      t=424158 START seq=6 cmd=0x557778bf6220 finishEv=0x55775381beb0
      t=487178 FINISH seq=6 cmd=0x557778bf6220 finishEv=0x55775381beb0
      t=581498 START seq=7 cmd=0x55777cfa09c0 finishEv=0x557753846ec0
      t=659518 FINISH seq=7 cmd=0x55777cfa09c0 finishEv=0x557753846ec0
      t=789389 START seq=8 cmd=0x55777cfa08d0 finishEv=0x5577533ebaa0
      t=1658269 SUSPEND seq=8 cmd=0x55777cfa08d0 finishEv=0x5577533ebaa0

FlashChip ch=5 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55777cf9e3d0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10933397
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4555032 START seq=4 cmd=0x557778bfbc10 finishEv=0x557753661b20
      t=4618052 FINISH seq=4 cmd=0x557778bfbc10 finishEv=0x557753661b20
      t=4638893 START seq=5 cmd=0x557778be7490 finishEv=0x557753844ac0
      t=5853893 FINISH seq=5 cmd=0x557778be7490 finishEv=0x557753844ac0
      t=7178645 START seq=6 cmd=0x55777cf9e3d0 finishEv=0x557753697f50
      t=8393645 FINISH seq=6 cmd=0x55777cf9e3d0 finishEv=0x557753697f50
      t=9619536 START seq=7 cmd=0x55777cf9e3d0 finishEv=0x557753697f50
      t=9697556 FINISH seq=7 cmd=0x55777cf9e3d0 finishEv=0x557753697f50
      t=9718397 START seq=8 cmd=0x55777cf9e3d0 finishEv=0x557753453630
      t=9870403 SUSPEND seq=8 cmd=0x55777cf9e3d0 finishEv=0x557753453630

FlashChip ch=6 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55777cf9e4c0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2025520
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55777cfa0880 finishEv=0x55775381c390
      t=319598 FINISH seq=4 cmd=0x55777cfa0880 finishEv=0x55775381c390
      t=340368 START seq=5 cmd=0x55777cfa2470 finishEv=0x5577535a6350
      t=403388 FINISH seq=5 cmd=0x55777cfa2470 finishEv=0x5577535a6350
      t=424158 START seq=6 cmd=0x55777cf9beb0 finishEv=0x5577535ca690
      t=487178 FINISH seq=6 cmd=0x55777cf9beb0 finishEv=0x5577535ca690
      t=606738 START seq=7 cmd=0x557778bf6220 finishEv=0x557753509850
      t=684758 FINISH seq=7 cmd=0x557778bf6220 finishEv=0x557753509850
      t=810520 START seq=8 cmd=0x55777cf9e4c0 finishEv=0x557753464cd0
      t=1912879 SUSPEND seq=8 cmd=0x55777cf9e4c0 finishEv=0x557753464cd0

FlashChip ch=6 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55777cfa0880 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7077768
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x557778bfbc10 finishEv=0x557753471930
      t=685048 FINISH seq=7 cmd=0x557778bfbc10 finishEv=0x557753471930
      t=789679 START seq=8 cmd=0x55777cfa0880 finishEv=0x557753698610
      t=2004679 FINISH seq=8 cmd=0x55777cfa0880 finishEv=0x557753698610
      t=3239155 START seq=9 cmd=0x55777cfa07e0 finishEv=0x5577534f6250
      t=3302175 FINISH seq=9 cmd=0x55777cfa07e0 finishEv=0x5577534f6250
      t=3323016 START seq=10 cmd=0x557778be7490 finishEv=0x557753336b40
      t=4538016 FINISH seq=10 cmd=0x557778be7490 finishEv=0x557753336b40
      t=5862768 START seq=11 cmd=0x55777cfa0880 finishEv=0x55775369e520
      t=5862768 SUSPEND seq=11 cmd=0x55777cfa0880 finishEv=0x55775369e520

FlashChip ch=7 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x557778be73a0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7044233
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=597438 START seq=7 cmd=0x55777cfa0a60 finishEv=0x557753495410
      t=660458 FINISH seq=7 cmd=0x55777cfa0a60 finishEv=0x557753495410
      t=769849 START seq=8 cmd=0x55777cf9e470 finishEv=0x557753600b00
      t=1984849 FINISH seq=8 cmd=0x55777cf9e470 finishEv=0x557753600b00
      t=3205620 START seq=9 cmd=0x55777cf9bf50 finishEv=0x557753614360
      t=3283640 FINISH seq=9 cmd=0x55777cf9bf50 finishEv=0x557753614360
      t=3304481 START seq=10 cmd=0x557778be78f0 finishEv=0x557753356450
      t=4519481 FINISH seq=10 cmd=0x557778be78f0 finishEv=0x557753356450
      t=5829233 START seq=11 cmd=0x557778be73a0 finishEv=0x5577535b2260
      t=5858582 SUSPEND seq=11 cmd=0x557778be73a0 finishEv=0x5577535b2260

FlashChip ch=8 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55777cfa0a10 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7054183
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x55777cf9e600 finishEv=0x5577534ad7e0
      t=670048 FINISH seq=7 cmd=0x55777cf9e600 finishEv=0x5577534ad7e0
      t=774679 START seq=8 cmd=0x55777cfa0a60 finishEv=0x557753614360
      t=1989679 FINISH seq=8 cmd=0x55777cfa0a60 finishEv=0x557753614360
      t=3215570 START seq=9 cmd=0x557778be7490 finishEv=0x55775376c650
      t=3293590 FINISH seq=9 cmd=0x557778be7490 finishEv=0x55775376c650
      t=3314431 START seq=10 cmd=0x55777cf9bf50 finishEv=0x5577534f6250
      t=4529431 FINISH seq=10 cmd=0x55777cf9bf50 finishEv=0x5577534f6250
      t=5839183 START seq=11 cmd=0x55777cfa0a10 finishEv=0x55775376c290
      t=5865657 SUSPEND seq=11 cmd=0x55777cfa0a10 finishEv=0x55775376c290

FlashChip ch=9 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55777cfa0790 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7069254
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=596788 START seq=7 cmd=0x55777cfa08d0 finishEv=0x557753356450
      t=674808 FINISH seq=7 cmd=0x55777cfa08d0 finishEv=0x557753356450
      t=784199 START seq=8 cmd=0x55777cfa07e0 finishEv=0x55775376c650
      t=1999199 FINISH seq=8 cmd=0x55777cfa07e0 finishEv=0x55775376c650
      t=3225090 START seq=9 cmd=0x557778bebba0 finishEv=0x5577534a7ab0
      t=3303110 FINISH seq=9 cmd=0x557778bebba0 finishEv=0x5577534a7ab0
      t=3323951 START seq=10 cmd=0x55777cfa07e0 finishEv=0x5577533e0b10
      t=4538951 FINISH seq=10 cmd=0x55777cfa07e0 finishEv=0x5577533e0b10
      t=5854254 START seq=11 cmd=0x55777cfa0790 finishEv=0x557753859940
      t=5867167 SUSPEND seq=11 cmd=0x55777cfa0790 finishEv=0x557753859940

FlashChip ch=10 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55777cf9beb0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8404175
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=705528 START seq=2 cmd=0x557778be77b0 finishEv=0x5577536312c0
      t=783548 FINISH seq=2 cmd=0x557778be77b0 finishEv=0x5577536312c0
      t=2109671 START seq=3 cmd=0x55777cfa0920 finishEv=0x557753698610
      t=3324671 FINISH seq=3 cmd=0x55777cfa0920 finishEv=0x557753698610
      t=3329721 START seq=4 cmd=0x55777cf9e6a0 finishEv=0x5577536aa670
      t=3392741 FINISH seq=4 cmd=0x55777cf9e6a0 finishEv=0x5577536aa670
      t=4643582 START seq=5 cmd=0x55777cfa0a60 finishEv=0x5577535fad70
      t=5858582 FINISH seq=5 cmd=0x55777cfa0a60 finishEv=0x5577535fad70
      t=7189175 START seq=6 cmd=0x55777cf9beb0 finishEv=0x55775384a7f0
      t=7199776 SUSPEND seq=6 cmd=0x55777cf9beb0 finishEv=0x55775384a7f0

FlashChip ch=10 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x557778be7490 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10954528
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4544721 START seq=4 cmd=0x557778bebba0 finishEv=0x5577535b95b0
      t=4622741 FINISH seq=4 cmd=0x557778bebba0 finishEv=0x5577535b95b0
      t=4654183 START seq=5 cmd=0x55777cfa0920 finishEv=0x55775350e620
      t=5869183 FINISH seq=5 cmd=0x55777cfa0920 finishEv=0x55775350e620
      t=7199776 START seq=6 cmd=0x557778be7490 finishEv=0x557753618ef0
      t=8414776 FINISH seq=6 cmd=0x557778be7490 finishEv=0x557753618ef0
      t=9640667 START seq=7 cmd=0x557778be7490 finishEv=0x5577532e71c0
      t=9718687 FINISH seq=7 cmd=0x557778be7490 finishEv=0x5577532e71c0
      t=9739528 START seq=8 cmd=0x557778be7490 finishEv=0x5577533f96c0
      t=9870403 SUSPEND seq=8 cmd=0x557778be7490 finishEv=0x5577533f96c0

FlashChip ch=11 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55777cfa2560 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8388455
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=685048 START seq=2 cmd=0x55777cfa07e0 finishEv=0x55775347d020
      t=763068 FINISH seq=2 cmd=0x55777cfa07e0 finishEv=0x55775347d020
      t=2113420 START seq=3 cmd=0x557778bfbc10 finishEv=0x557753674120
      t=3328420 FINISH seq=3 cmd=0x557778bfbc10 finishEv=0x557753674120
      t=3329071 START seq=4 cmd=0x557778bf0140 finishEv=0x557753367880
      t=3407091 FINISH seq=4 cmd=0x557778bf0140 finishEv=0x557753367880
      t=4653823 START seq=5 cmd=0x55777cf9e3d0 finishEv=0x557753618ef0
      t=5868823 FINISH seq=5 cmd=0x55777cf9e3d0 finishEv=0x557753618ef0
      t=7173455 START seq=6 cmd=0x55777cfa2560 finishEv=0x557753562550
      t=7184568 SUSPEND seq=6 cmd=0x55777cfa2560 finishEv=0x557753562550

FlashChip ch=11 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55777cfa07e0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=11050306
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4554962 START seq=4 cmd=0x55777cf9e420 finishEv=0x5577536dacf0
      t=4632982 FINISH seq=4 cmd=0x55777cf9e420 finishEv=0x5577536dacf0
      t=4664424 START seq=5 cmd=0x557778bfbc10 finishEv=0x5577533e0990
      t=5879424 FINISH seq=5 cmd=0x557778bfbc10 finishEv=0x5577533e0990
      t=7295554 START seq=6 cmd=0x55777cfa07e0 finishEv=0x5577533a2f90
      t=8510554 FINISH seq=6 cmd=0x55777cfa07e0 finishEv=0x5577533a2f90
      t=9736445 START seq=7 cmd=0x55777cfa07e0 finishEv=0x55775384a7f0
      t=9814465 FINISH seq=7 cmd=0x55777cfa07e0 finishEv=0x55775384a7f0
      t=9835306 START seq=8 cmd=0x55777cfa07e0 finishEv=0x5577536677f0
      t=9870403 SUSPEND seq=8 cmd=0x55777cfa07e0 finishEv=0x5577536677f0

FlashChip ch=12 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x557778be73f0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8358969
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=600899 START seq=2 cmd=0x557778be7850 finishEv=0x5577534d80d0
      t=678919 FINISH seq=2 cmd=0x557778be7850 finishEv=0x5577534d80d0
      t=1925361 START seq=3 cmd=0x55777cfa09c0 finishEv=0x55775371def0
      t=3140361 FINISH seq=3 cmd=0x55777cfa09c0 finishEv=0x55775371def0
      t=4454802 START seq=4 cmd=0x55777cfa0790 finishEv=0x557753674120
      t=4532822 FINISH seq=4 cmd=0x55777cfa0790 finishEv=0x557753674120
      t=4619217 START seq=5 cmd=0x55777cf9bf50 finishEv=0x5577533a5150
      t=5834217 FINISH seq=5 cmd=0x55777cf9bf50 finishEv=0x5577533a5150
      t=7143969 START seq=6 cmd=0x557778be73f0 finishEv=0x5577533d9400
      t=7189175 SUSPEND seq=6 cmd=0x557778be73f0 finishEv=0x5577533d9400

FlashChip ch=12 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55777cfa06a0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5408622
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=167308 START seq=1 cmd=0x55777cf9e420 finishEv=0x5577535a6350
      t=245328 FINISH seq=1 cmd=0x55777cf9e420 finishEv=0x5577535a6350
      t=344408 START seq=2 cmd=0x55777cf9e420 finishEv=0x5577534d8130
      t=422428 FINISH seq=2 cmd=0x55777cf9e420 finishEv=0x5577534d8130
      t=1668870 START seq=3 cmd=0x557778be2c80 finishEv=0x5577532bd990
      t=2883870 FINISH seq=3 cmd=0x557778be2c80 finishEv=0x5577532bd990
      t=4193622 START seq=4 cmd=0x55777cfa06a0 finishEv=0x5577535acce0
      t=4497991 SUSPEND seq=4 cmd=0x55777cfa06a0 finishEv=0x5577535acce0

FlashChip ch=13 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55777cfa0920 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8395459
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=644378 START seq=2 cmd=0x557778bf0b70 finishEv=0x557753705660
      t=722398 FINISH seq=2 cmd=0x557778bf0b70 finishEv=0x557753705660
      t=1968840 START seq=3 cmd=0x557778be78f0 finishEv=0x5577533e0b10
      t=3183840 FINISH seq=3 cmd=0x557778be78f0 finishEv=0x5577533e0b10
      t=4498281 START seq=4 cmd=0x55777cfa0a60 finishEv=0x5577534dde60
      t=4576301 FINISH seq=4 cmd=0x55777cfa0a60 finishEv=0x5577534dde60
      t=4640707 START seq=5 cmd=0x557778bf0b70 finishEv=0x557753661b20
      t=5855707 FINISH seq=5 cmd=0x557778bf0b70 finishEv=0x557753661b20
      t=7180459 START seq=6 cmd=0x55777cfa0920 finishEv=0x5577532805f0
      t=7191643 SUSPEND seq=6 cmd=0x55777cfa0920 finishEv=0x5577532805f0

FlashChip ch=13 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x557778be2c80 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5414102
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x55777cf9e3d0 finishEv=0x5577538582c0
      t=225568 FINISH seq=1 cmd=0x55777cf9e3d0 finishEv=0x5577538582c0
      t=334888 START seq=2 cmd=0x55777cfa25b0 finishEv=0x5577535b95b0
      t=412908 FINISH seq=2 cmd=0x55777cfa25b0 finishEv=0x5577535b95b0
      t=1659350 START seq=3 cmd=0x557778be78a0 finishEv=0x55775334fa70
      t=2874350 FINISH seq=3 cmd=0x557778be78a0 finishEv=0x55775334fa70
      t=4199102 START seq=4 cmd=0x557778be2c80 finishEv=0x55775344c880
      t=4519481 SUSPEND seq=4 cmd=0x557778be2c80 finishEv=0x55775344c880

FlashChip ch=14 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55777cfa0a60 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8405409
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=619138 START seq=2 cmd=0x55777cfa0830 finishEv=0x5577534f6250
      t=697158 FINISH seq=2 cmd=0x55777cfa0830 finishEv=0x5577534f6250
      t=1943600 START seq=3 cmd=0x55777cf9e420 finishEv=0x5577533e0bd0
      t=3158600 FINISH seq=3 cmd=0x55777cf9e420 finishEv=0x5577533e0bd0
      t=4458041 START seq=4 cmd=0x55777cfa09c0 finishEv=0x55775371def0
      t=4536061 FINISH seq=4 cmd=0x55777cfa09c0 finishEv=0x55775371def0
      t=4650657 START seq=5 cmd=0x557778bebba0 finishEv=0x557753697f50
      t=5865657 FINISH seq=5 cmd=0x557778bebba0 finishEv=0x557753697f50
      t=7190409 START seq=6 cmd=0x55777cfa0a60 finishEv=0x55775360c500
      t=7193575 SUSPEND seq=6 cmd=0x55777cfa0a60 finishEv=0x55775360c500

FlashChip ch=14 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x557778be78a0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5418862
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x557778be41e0 finishEv=0x5577536556b0
      t=240568 FINISH seq=1 cmd=0x557778be41e0 finishEv=0x5577536556b0
      t=339648 START seq=2 cmd=0x557778be41e0 finishEv=0x5577537f7d80
      t=417668 FINISH seq=2 cmd=0x557778be41e0 finishEv=0x5577537f7d80
      t=1664110 START seq=3 cmd=0x557778bfbc60 finishEv=0x557753503330
      t=2879110 FINISH seq=3 cmd=0x557778bfbc60 finishEv=0x557753503330
      t=4203862 START seq=4 cmd=0x557778be78a0 finishEv=0x5577534f72d0
      t=4529431 SUSPEND seq=4 cmd=0x557778be78a0 finishEv=0x5577534f72d0

FlashChip ch=15 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x557778edda30 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=6987263
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=520348 START seq=7 cmd=0x55777cf9e420 finishEv=0x557753471930
      t=583368 FINISH seq=7 cmd=0x55777cf9e420 finishEv=0x557753471930
      t=697879 START seq=8 cmd=0x55777cfa09c0 finishEv=0x55775341c1e0
      t=1912879 FINISH seq=8 cmd=0x55777cfa09c0 finishEv=0x55775341c1e0
      t=3138770 START seq=9 cmd=0x55777cfa0790 finishEv=0x557753367880
      t=3216790 FINISH seq=9 cmd=0x55777cfa0790 finishEv=0x557753367880
      t=3237631 START seq=10 cmd=0x557778be7440 finishEv=0x557753374090
      t=4452631 FINISH seq=10 cmd=0x557778be7440 finishEv=0x557753374090
      t=5772263 START seq=11 cmd=0x557778edda30 finishEv=0x5577536aa670
      t=5822812 SUSPEND seq=11 cmd=0x557778edda30 finishEv=0x5577536aa670

FlashChip ch=15 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55777cf9be60 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=4094471
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=78758 START seq=1 cmd=0x55777cf9e6a0 finishEv=0x55775381c390
      t=156778 FINISH seq=1 cmd=0x55777cf9e6a0 finishEv=0x55775381c390
      t=240858 START seq=2 cmd=0x55777cf9e6a0 finishEv=0x557753336b40
      t=318878 FINISH seq=2 cmd=0x55777cf9e6a0 finishEv=0x557753336b40
      t=428269 START seq=3 cmd=0x55777cfa06f0 finishEv=0x557753423230
      t=1643269 FINISH seq=3 cmd=0x55777cfa06f0 finishEv=0x557753423230
      t=2879471 START seq=4 cmd=0x55777cf9be60 finishEv=0x5577533b5670
      t=2879471 SUSPEND seq=4 cmd=0x55777cf9be60 finishEv=0x5577533b5670


### H1 PHY outstanding die dump (sim_time=8600000001000)

unmatched_finish_events=0

FlashChip ch=0 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5640f3c8c5b0 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3308590
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x5640f3c85f00 finishEv=0x5640ca4bd4c0
      t=585968 FINISH seq=1 cmd=0x5640f3c85f00 finishEv=0x5640ca4bd4c0
      t=680288 START seq=2 cmd=0x5640f3c8c5b0 finishEv=0x5640ca34d1a0
      t=758308 FINISH seq=2 cmd=0x5640f3c8c5b0 finishEv=0x5640ca34d1a0
      t=2093590 START seq=3 cmd=0x5640f3c8c5b0 finishEv=0x5640ca1ed150
      t=2883870 SUSPEND seq=3 cmd=0x5640f3c8c5b0 finishEv=0x5640ca1ed150

FlashChip ch=0 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5640f3c85f50 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8383695
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=695578 START seq=2 cmd=0x5640f3c8a920 finishEv=0x5640ca543940
      t=773598 FINISH seq=2 cmd=0x5640f3c8a920 finishEv=0x5640ca543940
      t=2104191 START seq=3 cmd=0x5640f3c8aa10 finishEv=0x5640ca5347f0
      t=3319191 FINISH seq=3 cmd=0x5640f3c8aa10 finishEv=0x5640ca5347f0
      t=4545082 START seq=4 cmd=0x5640f3c8a880 finishEv=0x5640ca456650
      t=4608102 FINISH seq=4 cmd=0x5640f3c8a880 finishEv=0x5640ca456650
      t=4628943 START seq=5 cmd=0x5640f3c8a7e0 finishEv=0x5640ca1e0250
      t=5843943 FINISH seq=5 cmd=0x5640f3c8a7e0 finishEv=0x5640ca1e0250
      t=7168695 START seq=6 cmd=0x5640f3c85f50 finishEv=0x5640ca3fb900
      t=7208284 SUSPEND seq=6 cmd=0x5640f3c85f50 finishEv=0x5640ca3fb900

FlashChip ch=1 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5640f3c85f00 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3329431
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x5640f3c8c5b0 finishEv=0x5640ca2a35b0
      t=585968 FINISH seq=1 cmd=0x5640f3c8c5b0 finishEv=0x5640ca2a35b0
      t=695288 START seq=2 cmd=0x5640f3c8c560 finishEv=0x5640ca1e12d0
      t=773308 FINISH seq=2 cmd=0x5640f3c8c560 finishEv=0x5640ca1e12d0
      t=2114431 START seq=3 cmd=0x5640f3c85f00 finishEv=0x5640ca31b2c0
      t=3138480 SUSPEND seq=3 cmd=0x5640f3c85f00 finishEv=0x5640ca31b2c0

FlashChip ch=1 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5640ef8d5ba0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8406919
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=680578 START seq=2 cmd=0x5640f3c85f00 finishEv=0x5640ca228ca0
      t=758598 FINISH seq=2 cmd=0x5640f3c85f00 finishEv=0x5640ca228ca0
      t=2005040 START seq=3 cmd=0x5640f3c8aa60 finishEv=0x5640ca34bb20
      t=3220040 FINISH seq=3 cmd=0x5640f3c8aa60 finishEv=0x5640ca34bb20
      t=4553306 START seq=4 cmd=0x5640f3c8a920 finishEv=0x5640ca388520
      t=4631326 FINISH seq=4 cmd=0x5640f3c8a920 finishEv=0x5640ca388520
      t=4652167 START seq=5 cmd=0x5640f3c8a9c0 finishEv=0x5640c9f6bf70
      t=5867167 FINISH seq=5 cmd=0x5640f3c8a9c0 finishEv=0x5640c9f6bf70
      t=7191919 START seq=6 cmd=0x5640ef8d5ba0 finishEv=0x5640ca2a35b0
      t=7208284 SUSPEND seq=6 cmd=0x5640ef8d5ba0 finishEv=0x5640ca2a35b0

FlashChip ch=2 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5640ef8d17b0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5640ef8e5c10 finishEv=0x5640ca094c40
      t=319598 FINISH seq=4 cmd=0x5640ef8e5c10 finishEv=0x5640ca094c40
      t=340368 START seq=5 cmd=0x5640ef8e5c10 finishEv=0x5640c9f82940
      t=403388 FINISH seq=5 cmd=0x5640ef8e5c10 finishEv=0x5640c9f82940
      t=424158 START seq=6 cmd=0x5640f3c8c5b0 finishEv=0x5640c9f5f0a0
      t=487178 FINISH seq=6 cmd=0x5640f3c8c5b0 finishEv=0x5640c9f5f0a0
      t=606738 START seq=7 cmd=0x5640f3c8aa10 finishEv=0x5640ca456650
      t=684758 FINISH seq=7 cmd=0x5640f3c8aa10 finishEv=0x5640ca456650
      t=814629 START seq=8 cmd=0x5640ef8d17b0 finishEv=0x5640ca3bef60
      t=1643269 SUSPEND seq=8 cmd=0x5640ef8d17b0 finishEv=0x5640ca3bef60

FlashChip ch=3 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5640f3c88650 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2034749
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5640f3c8c5b0 finishEv=0x5640ca450560
      t=319598 FINISH seq=4 cmd=0x5640f3c8c5b0 finishEv=0x5640ca450560
      t=340368 START seq=5 cmd=0x5640f3c8a6f0 finishEv=0x5640ca52eac0
      t=403388 FINISH seq=5 cmd=0x5640f3c8a6f0 finishEv=0x5640ca52eac0
      t=424158 START seq=6 cmd=0x5640f3c8c510 finishEv=0x5640ca0c5200
      t=487178 FINISH seq=6 cmd=0x5640f3c8c510 finishEv=0x5640ca0c5200
      t=606738 START seq=7 cmd=0x5640ef8da140 finishEv=0x5640ca14ecd0
      t=684758 FINISH seq=7 cmd=0x5640ef8da140 finishEv=0x5640ca14ecd0
      t=819749 START seq=8 cmd=0x5640f3c88650 finishEv=0x5640ca039dd0
      t=1648749 SUSPEND seq=8 cmd=0x5640f3c88650 finishEv=0x5640ca039dd0

FlashChip ch=4 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5640ef8e0220 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5640f3c88330 finishEv=0x5640ca499790
      t=319598 FINISH seq=4 cmd=0x5640f3c88330 finishEv=0x5640ca499790
      t=340368 START seq=5 cmd=0x5640f3c8a740 finishEv=0x5640ca37d300
      t=403388 FINISH seq=5 cmd=0x5640f3c8a740 finishEv=0x5640ca37d300
      t=424158 START seq=6 cmd=0x5640f3c884c0 finishEv=0x5640ca2fd160
      t=487178 FINISH seq=6 cmd=0x5640f3c884c0 finishEv=0x5640ca2fd160
      t=606738 START seq=7 cmd=0x5640f3c88650 finishEv=0x5640ca334e50
      t=684758 FINISH seq=7 cmd=0x5640f3c88650 finishEv=0x5640ca334e50
      t=814629 START seq=8 cmd=0x5640ef8e0220 finishEv=0x5640ca3ac9c0
      t=1653509 SUSPEND seq=8 cmd=0x5640ef8e0220 finishEv=0x5640ca3ac9c0

FlashChip ch=4 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5640ef8da140 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10973637
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=3354671 START seq=4 cmd=0x5640f3c8a970 finishEv=0x5640ca35e120
      t=3432691 FINISH seq=4 cmd=0x5640f3c8a970 finishEv=0x5640ca35e120
      t=4679133 START seq=5 cmd=0x5640f3c88600 finishEv=0x5640ca5347f0
      t=5894133 FINISH seq=5 cmd=0x5640f3c88600 finishEv=0x5640ca5347f0
      t=7218885 START seq=6 cmd=0x5640ef8da140 finishEv=0x5640c9f886d0
      t=8433885 FINISH seq=6 cmd=0x5640ef8da140 finishEv=0x5640c9f886d0
      t=8434175 START seq=7 cmd=0x5640ef8da140 finishEv=0x5640ca302ef0
      t=8512195 FINISH seq=7 cmd=0x5640ef8da140 finishEv=0x5640ca302ef0
      t=9758637 START seq=8 cmd=0x5640ef8da140 finishEv=0x5640ca27cd10
      t=9870403 SUSPEND seq=8 cmd=0x5640ef8da140 finishEv=0x5640ca27cd10

FlashChip ch=5 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5640f3c8a8d0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2004389
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5640f3c8a830 finishEv=0x5640ca10d230
      t=319598 FINISH seq=4 cmd=0x5640f3c8a830 finishEv=0x5640ca10d230
      t=340368 START seq=5 cmd=0x5640f3c8a790 finishEv=0x5640ca020b40
      t=403388 FINISH seq=5 cmd=0x5640f3c8a790 finishEv=0x5640ca020b40
      t=424158 START seq=6 cmd=0x5640ef8e0220 finishEv=0x5640ca505eb0
      t=487178 FINISH seq=6 cmd=0x5640ef8e0220 finishEv=0x5640ca505eb0
      t=581498 START seq=7 cmd=0x5640f3c8a9c0 finishEv=0x5640ca530ec0
      t=659518 FINISH seq=7 cmd=0x5640f3c8a9c0 finishEv=0x5640ca530ec0
      t=789389 START seq=8 cmd=0x5640f3c8a8d0 finishEv=0x5640ca0d5aa0
      t=1658269 SUSPEND seq=8 cmd=0x5640f3c8a8d0 finishEv=0x5640ca0d5aa0

FlashChip ch=5 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5640f3c883d0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10933397
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4555032 START seq=4 cmd=0x5640ef8e5c10 finishEv=0x5640ca34bb20
      t=4618052 FINISH seq=4 cmd=0x5640ef8e5c10 finishEv=0x5640ca34bb20
      t=4638893 START seq=5 cmd=0x5640ef8d1490 finishEv=0x5640ca52eac0
      t=5853893 FINISH seq=5 cmd=0x5640ef8d1490 finishEv=0x5640ca52eac0
      t=7178645 START seq=6 cmd=0x5640f3c883d0 finishEv=0x5640ca381f50
      t=8393645 FINISH seq=6 cmd=0x5640f3c883d0 finishEv=0x5640ca381f50
      t=9619536 START seq=7 cmd=0x5640f3c883d0 finishEv=0x5640ca381f50
      t=9697556 FINISH seq=7 cmd=0x5640f3c883d0 finishEv=0x5640ca381f50
      t=9718397 START seq=8 cmd=0x5640f3c883d0 finishEv=0x5640ca13d630
      t=9870403 SUSPEND seq=8 cmd=0x5640f3c883d0 finishEv=0x5640ca13d630

FlashChip ch=6 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5640f3c884c0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2025520
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5640f3c8a880 finishEv=0x5640ca506390
      t=319598 FINISH seq=4 cmd=0x5640f3c8a880 finishEv=0x5640ca506390
      t=340368 START seq=5 cmd=0x5640f3c8c470 finishEv=0x5640ca290350
      t=403388 FINISH seq=5 cmd=0x5640f3c8c470 finishEv=0x5640ca290350
      t=424158 START seq=6 cmd=0x5640f3c85eb0 finishEv=0x5640ca2b4690
      t=487178 FINISH seq=6 cmd=0x5640f3c85eb0 finishEv=0x5640ca2b4690
      t=606738 START seq=7 cmd=0x5640ef8e0220 finishEv=0x5640ca1f3850
      t=684758 FINISH seq=7 cmd=0x5640ef8e0220 finishEv=0x5640ca1f3850
      t=810520 START seq=8 cmd=0x5640f3c884c0 finishEv=0x5640ca14ecd0
      t=1912879 SUSPEND seq=8 cmd=0x5640f3c884c0 finishEv=0x5640ca14ecd0

FlashChip ch=6 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5640f3c8a880 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7077768
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x5640ef8e5c10 finishEv=0x5640ca15b930
      t=685048 FINISH seq=7 cmd=0x5640ef8e5c10 finishEv=0x5640ca15b930
      t=789679 START seq=8 cmd=0x5640f3c8a880 finishEv=0x5640ca382610
      t=2004679 FINISH seq=8 cmd=0x5640f3c8a880 finishEv=0x5640ca382610
      t=3239155 START seq=9 cmd=0x5640f3c8a7e0 finishEv=0x5640ca1e0250
      t=3302175 FINISH seq=9 cmd=0x5640f3c8a7e0 finishEv=0x5640ca1e0250
      t=3323016 START seq=10 cmd=0x5640ef8d1490 finishEv=0x5640ca020b40
      t=4538016 FINISH seq=10 cmd=0x5640ef8d1490 finishEv=0x5640ca020b40
      t=5862768 START seq=11 cmd=0x5640f3c8a880 finishEv=0x5640ca388520
      t=5862768 SUSPEND seq=11 cmd=0x5640f3c8a880 finishEv=0x5640ca388520

FlashChip ch=7 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5640ef8d13a0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7044233
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=597438 START seq=7 cmd=0x5640f3c8aa60 finishEv=0x5640ca17f410
      t=660458 FINISH seq=7 cmd=0x5640f3c8aa60 finishEv=0x5640ca17f410
      t=769849 START seq=8 cmd=0x5640f3c88470 finishEv=0x5640ca2eab00
      t=1984849 FINISH seq=8 cmd=0x5640f3c88470 finishEv=0x5640ca2eab00
      t=3205620 START seq=9 cmd=0x5640f3c85f50 finishEv=0x5640ca2fe360
      t=3283640 FINISH seq=9 cmd=0x5640f3c85f50 finishEv=0x5640ca2fe360
      t=3304481 START seq=10 cmd=0x5640ef8d18f0 finishEv=0x5640ca040450
      t=4519481 FINISH seq=10 cmd=0x5640ef8d18f0 finishEv=0x5640ca040450
      t=5829233 START seq=11 cmd=0x5640ef8d13a0 finishEv=0x5640ca29c260
      t=5858582 SUSPEND seq=11 cmd=0x5640ef8d13a0 finishEv=0x5640ca29c260

FlashChip ch=8 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5640f3c8aa10 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7054183
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x5640f3c88600 finishEv=0x5640ca1977e0
      t=670048 FINISH seq=7 cmd=0x5640f3c88600 finishEv=0x5640ca1977e0
      t=774679 START seq=8 cmd=0x5640f3c8aa60 finishEv=0x5640ca2fe360
      t=1989679 FINISH seq=8 cmd=0x5640f3c8aa60 finishEv=0x5640ca2fe360
      t=3215570 START seq=9 cmd=0x5640ef8d1490 finishEv=0x5640ca456650
      t=3293590 FINISH seq=9 cmd=0x5640ef8d1490 finishEv=0x5640ca456650
      t=3314431 START seq=10 cmd=0x5640f3c85f50 finishEv=0x5640ca1e0250
      t=4529431 FINISH seq=10 cmd=0x5640f3c85f50 finishEv=0x5640ca1e0250
      t=5839183 START seq=11 cmd=0x5640f3c8aa10 finishEv=0x5640ca456290
      t=5865657 SUSPEND seq=11 cmd=0x5640f3c8aa10 finishEv=0x5640ca456290

FlashChip ch=9 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5640f3c8a790 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7069254
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=596788 START seq=7 cmd=0x5640f3c8a8d0 finishEv=0x5640ca040450
      t=674808 FINISH seq=7 cmd=0x5640f3c8a8d0 finishEv=0x5640ca040450
      t=784199 START seq=8 cmd=0x5640f3c8a7e0 finishEv=0x5640ca456650
      t=1999199 FINISH seq=8 cmd=0x5640f3c8a7e0 finishEv=0x5640ca456650
      t=3225090 START seq=9 cmd=0x5640ef8d5ba0 finishEv=0x5640ca191ab0
      t=3303110 FINISH seq=9 cmd=0x5640ef8d5ba0 finishEv=0x5640ca191ab0
      t=3323951 START seq=10 cmd=0x5640f3c8a7e0 finishEv=0x5640ca0cab10
      t=4538951 FINISH seq=10 cmd=0x5640f3c8a7e0 finishEv=0x5640ca0cab10
      t=5854254 START seq=11 cmd=0x5640f3c8a790 finishEv=0x5640ca543940
      t=5867167 SUSPEND seq=11 cmd=0x5640f3c8a790 finishEv=0x5640ca543940

FlashChip ch=10 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5640f3c85eb0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8404175
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=705528 START seq=2 cmd=0x5640ef8d17b0 finishEv=0x5640ca31b2c0
      t=783548 FINISH seq=2 cmd=0x5640ef8d17b0 finishEv=0x5640ca31b2c0
      t=2109671 START seq=3 cmd=0x5640f3c8a920 finishEv=0x5640ca382610
      t=3324671 FINISH seq=3 cmd=0x5640f3c8a920 finishEv=0x5640ca382610
      t=3329721 START seq=4 cmd=0x5640f3c886a0 finishEv=0x5640ca394670
      t=3392741 FINISH seq=4 cmd=0x5640f3c886a0 finishEv=0x5640ca394670
      t=4643582 START seq=5 cmd=0x5640f3c8aa60 finishEv=0x5640ca2e4d70
      t=5858582 FINISH seq=5 cmd=0x5640f3c8aa60 finishEv=0x5640ca2e4d70
      t=7189175 START seq=6 cmd=0x5640f3c85eb0 finishEv=0x5640ca5347f0
      t=7199776 SUSPEND seq=6 cmd=0x5640f3c85eb0 finishEv=0x5640ca5347f0

FlashChip ch=10 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5640ef8d1490 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10954528
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4544721 START seq=4 cmd=0x5640ef8d5ba0 finishEv=0x5640ca2a35b0
      t=4622741 FINISH seq=4 cmd=0x5640ef8d5ba0 finishEv=0x5640ca2a35b0
      t=4654183 START seq=5 cmd=0x5640f3c8a920 finishEv=0x5640ca1f8620
      t=5869183 FINISH seq=5 cmd=0x5640f3c8a920 finishEv=0x5640ca1f8620
      t=7199776 START seq=6 cmd=0x5640ef8d1490 finishEv=0x5640ca302ef0
      t=8414776 FINISH seq=6 cmd=0x5640ef8d1490 finishEv=0x5640ca302ef0
      t=9640667 START seq=7 cmd=0x5640ef8d1490 finishEv=0x5640c9fd11c0
      t=9718687 FINISH seq=7 cmd=0x5640ef8d1490 finishEv=0x5640c9fd11c0
      t=9739528 START seq=8 cmd=0x5640ef8d1490 finishEv=0x5640ca0e36c0
      t=9870403 SUSPEND seq=8 cmd=0x5640ef8d1490 finishEv=0x5640ca0e36c0

FlashChip ch=11 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5640f3c8c560 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8388455
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=685048 START seq=2 cmd=0x5640f3c8a7e0 finishEv=0x5640ca167020
      t=763068 FINISH seq=2 cmd=0x5640f3c8a7e0 finishEv=0x5640ca167020
      t=2113420 START seq=3 cmd=0x5640ef8e5c10 finishEv=0x5640ca35e120
      t=3328420 FINISH seq=3 cmd=0x5640ef8e5c10 finishEv=0x5640ca35e120
      t=3329071 START seq=4 cmd=0x5640ef8da140 finishEv=0x5640ca051880
      t=3407091 FINISH seq=4 cmd=0x5640ef8da140 finishEv=0x5640ca051880
      t=4653823 START seq=5 cmd=0x5640f3c883d0 finishEv=0x5640ca302ef0
      t=5868823 FINISH seq=5 cmd=0x5640f3c883d0 finishEv=0x5640ca302ef0
      t=7173455 START seq=6 cmd=0x5640f3c8c560 finishEv=0x5640ca24c550
      t=7184568 SUSPEND seq=6 cmd=0x5640f3c8c560 finishEv=0x5640ca24c550

FlashChip ch=11 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5640f3c8a7e0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=11050306
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4554962 START seq=4 cmd=0x5640f3c88420 finishEv=0x5640ca3c4cf0
      t=4632982 FINISH seq=4 cmd=0x5640f3c88420 finishEv=0x5640ca3c4cf0
      t=4664424 START seq=5 cmd=0x5640ef8e5c10 finishEv=0x5640ca0ca990
      t=5879424 FINISH seq=5 cmd=0x5640ef8e5c10 finishEv=0x5640ca0ca990
      t=7295554 START seq=6 cmd=0x5640f3c8a7e0 finishEv=0x5640ca08cf90
      t=8510554 FINISH seq=6 cmd=0x5640f3c8a7e0 finishEv=0x5640ca08cf90
      t=9736445 START seq=7 cmd=0x5640f3c8a7e0 finishEv=0x5640ca5347f0
      t=9814465 FINISH seq=7 cmd=0x5640f3c8a7e0 finishEv=0x5640ca5347f0
      t=9835306 START seq=8 cmd=0x5640f3c8a7e0 finishEv=0x5640ca3517f0
      t=9870403 SUSPEND seq=8 cmd=0x5640f3c8a7e0 finishEv=0x5640ca3517f0

FlashChip ch=12 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5640ef8d13f0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8358969
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=600899 START seq=2 cmd=0x5640ef8d1850 finishEv=0x5640ca1c20d0
      t=678919 FINISH seq=2 cmd=0x5640ef8d1850 finishEv=0x5640ca1c20d0
      t=1925361 START seq=3 cmd=0x5640f3c8a9c0 finishEv=0x5640ca407ef0
      t=3140361 FINISH seq=3 cmd=0x5640f3c8a9c0 finishEv=0x5640ca407ef0
      t=4454802 START seq=4 cmd=0x5640f3c8a790 finishEv=0x5640ca35e120
      t=4532822 FINISH seq=4 cmd=0x5640f3c8a790 finishEv=0x5640ca35e120
      t=4619217 START seq=5 cmd=0x5640f3c85f50 finishEv=0x5640ca08f150
      t=5834217 FINISH seq=5 cmd=0x5640f3c85f50 finishEv=0x5640ca08f150
      t=7143969 START seq=6 cmd=0x5640ef8d13f0 finishEv=0x5640ca0c3400
      t=7189175 SUSPEND seq=6 cmd=0x5640ef8d13f0 finishEv=0x5640ca0c3400

FlashChip ch=12 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5640f3c8a6a0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5408622
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=167308 START seq=1 cmd=0x5640f3c88420 finishEv=0x5640ca290350
      t=245328 FINISH seq=1 cmd=0x5640f3c88420 finishEv=0x5640ca290350
      t=344408 START seq=2 cmd=0x5640f3c88420 finishEv=0x5640ca1c2130
      t=422428 FINISH seq=2 cmd=0x5640f3c88420 finishEv=0x5640ca1c2130
      t=1668870 START seq=3 cmd=0x5640ef8ccc80 finishEv=0x5640c9fa7990
      t=2883870 FINISH seq=3 cmd=0x5640ef8ccc80 finishEv=0x5640c9fa7990
      t=4193622 START seq=4 cmd=0x5640f3c8a6a0 finishEv=0x5640ca296ce0
      t=4497991 SUSPEND seq=4 cmd=0x5640f3c8a6a0 finishEv=0x5640ca296ce0

FlashChip ch=13 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5640f3c8a920 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8395459
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=644378 START seq=2 cmd=0x5640ef8dab70 finishEv=0x5640ca3ef660
      t=722398 FINISH seq=2 cmd=0x5640ef8dab70 finishEv=0x5640ca3ef660
      t=1968840 START seq=3 cmd=0x5640ef8d18f0 finishEv=0x5640ca0cab10
      t=3183840 FINISH seq=3 cmd=0x5640ef8d18f0 finishEv=0x5640ca0cab10
      t=4498281 START seq=4 cmd=0x5640f3c8aa60 finishEv=0x5640ca1c7e60
      t=4576301 FINISH seq=4 cmd=0x5640f3c8aa60 finishEv=0x5640ca1c7e60
      t=4640707 START seq=5 cmd=0x5640ef8dab70 finishEv=0x5640ca34bb20
      t=5855707 FINISH seq=5 cmd=0x5640ef8dab70 finishEv=0x5640ca34bb20
      t=7180459 START seq=6 cmd=0x5640f3c8a920 finishEv=0x5640c9f6a5f0
      t=7191643 SUSPEND seq=6 cmd=0x5640f3c8a920 finishEv=0x5640c9f6a5f0

FlashChip ch=13 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5640ef8ccc80 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5414102
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x5640f3c883d0 finishEv=0x5640ca5422c0
      t=225568 FINISH seq=1 cmd=0x5640f3c883d0 finishEv=0x5640ca5422c0
      t=334888 START seq=2 cmd=0x5640f3c8c5b0 finishEv=0x5640ca2a35b0
      t=412908 FINISH seq=2 cmd=0x5640f3c8c5b0 finishEv=0x5640ca2a35b0
      t=1659350 START seq=3 cmd=0x5640ef8d18a0 finishEv=0x5640ca039a70
      t=2874350 FINISH seq=3 cmd=0x5640ef8d18a0 finishEv=0x5640ca039a70
      t=4199102 START seq=4 cmd=0x5640ef8ccc80 finishEv=0x5640ca136880
      t=4519481 SUSPEND seq=4 cmd=0x5640ef8ccc80 finishEv=0x5640ca136880

FlashChip ch=14 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5640f3c8aa60 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8405409
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=619138 START seq=2 cmd=0x5640f3c8a830 finishEv=0x5640ca1e0250
      t=697158 FINISH seq=2 cmd=0x5640f3c8a830 finishEv=0x5640ca1e0250
      t=1943600 START seq=3 cmd=0x5640f3c88420 finishEv=0x5640ca0cabd0
      t=3158600 FINISH seq=3 cmd=0x5640f3c88420 finishEv=0x5640ca0cabd0
      t=4458041 START seq=4 cmd=0x5640f3c8a9c0 finishEv=0x5640ca407ef0
      t=4536061 FINISH seq=4 cmd=0x5640f3c8a9c0 finishEv=0x5640ca407ef0
      t=4650657 START seq=5 cmd=0x5640ef8d5ba0 finishEv=0x5640ca381f50
      t=5865657 FINISH seq=5 cmd=0x5640ef8d5ba0 finishEv=0x5640ca381f50
      t=7190409 START seq=6 cmd=0x5640f3c8aa60 finishEv=0x5640ca2f6500
      t=7193575 SUSPEND seq=6 cmd=0x5640f3c8aa60 finishEv=0x5640ca2f6500

FlashChip ch=14 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5640ef8d18a0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5418862
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x5640ef8ce1e0 finishEv=0x5640ca33f6b0
      t=240568 FINISH seq=1 cmd=0x5640ef8ce1e0 finishEv=0x5640ca33f6b0
      t=339648 START seq=2 cmd=0x5640ef8ce1e0 finishEv=0x5640ca4e1d80
      t=417668 FINISH seq=2 cmd=0x5640ef8ce1e0 finishEv=0x5640ca4e1d80
      t=1664110 START seq=3 cmd=0x5640ef8e5c60 finishEv=0x5640ca1ed330
      t=2879110 FINISH seq=3 cmd=0x5640ef8e5c60 finishEv=0x5640ca1ed330
      t=4203862 START seq=4 cmd=0x5640ef8d18a0 finishEv=0x5640ca1e12d0
      t=4529431 SUSPEND seq=4 cmd=0x5640ef8d18a0 finishEv=0x5640ca1e12d0

FlashChip ch=15 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5640efbc7a30 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=6987263
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=520348 START seq=7 cmd=0x5640f3c88420 finishEv=0x5640ca15b930
      t=583368 FINISH seq=7 cmd=0x5640f3c88420 finishEv=0x5640ca15b930
      t=697879 START seq=8 cmd=0x5640f3c8a9c0 finishEv=0x5640ca1061e0
      t=1912879 FINISH seq=8 cmd=0x5640f3c8a9c0 finishEv=0x5640ca1061e0
      t=3138770 START seq=9 cmd=0x5640f3c8a790 finishEv=0x5640ca051880
      t=3216790 FINISH seq=9 cmd=0x5640f3c8a790 finishEv=0x5640ca051880
      t=3237631 START seq=10 cmd=0x5640ef8d1440 finishEv=0x5640ca05e090
      t=4452631 FINISH seq=10 cmd=0x5640ef8d1440 finishEv=0x5640ca05e090
      t=5772263 START seq=11 cmd=0x5640efbc7a30 finishEv=0x5640ca394670
      t=5822812 SUSPEND seq=11 cmd=0x5640efbc7a30 finishEv=0x5640ca394670

FlashChip ch=15 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5640f3c85e60 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=4094471
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=78758 START seq=1 cmd=0x5640f3c886a0 finishEv=0x5640ca506390
      t=156778 FINISH seq=1 cmd=0x5640f3c886a0 finishEv=0x5640ca506390
      t=240858 START seq=2 cmd=0x5640f3c886a0 finishEv=0x5640ca020b40
      t=318878 FINISH seq=2 cmd=0x5640f3c886a0 finishEv=0x5640ca020b40
      t=428269 START seq=3 cmd=0x5640f3c8a6f0 finishEv=0x5640ca10d230
      t=1643269 FINISH seq=3 cmd=0x5640f3c8a6f0 finishEv=0x5640ca10d230
      t=2879471 START seq=4 cmd=0x5640f3c85e60 finishEv=0x5640ca09f670
      t=2879471 SUSPEND seq=4 cmd=0x5640f3c85e60 finishEv=0x5640ca09f670


### H1 PHY outstanding die dump (sim_time=8600000001000)

unmatched_finish_events=0

FlashChip ch=0 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55f0b695d5b0 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3308590
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x55f0b6956f00 finishEv=0x55f08d18e4c0
      t=585968 FINISH seq=1 cmd=0x55f0b6956f00 finishEv=0x55f08d18e4c0
      t=680288 START seq=2 cmd=0x55f0b695d5b0 finishEv=0x55f08d01e1a0
      t=758308 FINISH seq=2 cmd=0x55f0b695d5b0 finishEv=0x55f08d01e1a0
      t=2093590 START seq=3 cmd=0x55f0b695d5b0 finishEv=0x55f08cebe150
      t=2883870 SUSPEND seq=3 cmd=0x55f0b695d5b0 finishEv=0x55f08cebe150

FlashChip ch=0 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55f0b6956f50 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8383695
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=695578 START seq=2 cmd=0x55f0b695b920 finishEv=0x55f08d214940
      t=773598 FINISH seq=2 cmd=0x55f0b695b920 finishEv=0x55f08d214940
      t=2104191 START seq=3 cmd=0x55f0b695ba10 finishEv=0x55f08d2057f0
      t=3319191 FINISH seq=3 cmd=0x55f0b695ba10 finishEv=0x55f08d2057f0
      t=4545082 START seq=4 cmd=0x55f0b695b880 finishEv=0x55f08d127650
      t=4608102 FINISH seq=4 cmd=0x55f0b695b880 finishEv=0x55f08d127650
      t=4628943 START seq=5 cmd=0x55f0b695b7e0 finishEv=0x55f08ceb1250
      t=5843943 FINISH seq=5 cmd=0x55f0b695b7e0 finishEv=0x55f08ceb1250
      t=7168695 START seq=6 cmd=0x55f0b6956f50 finishEv=0x55f08d0cc900
      t=7208284 SUSPEND seq=6 cmd=0x55f0b6956f50 finishEv=0x55f08d0cc900

FlashChip ch=1 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55f0b6956f00 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3329431
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x55f0b695d5b0 finishEv=0x55f08cf745b0
      t=585968 FINISH seq=1 cmd=0x55f0b695d5b0 finishEv=0x55f08cf745b0
      t=695288 START seq=2 cmd=0x55f0b695d560 finishEv=0x55f08ceb22d0
      t=773308 FINISH seq=2 cmd=0x55f0b695d560 finishEv=0x55f08ceb22d0
      t=2114431 START seq=3 cmd=0x55f0b6956f00 finishEv=0x55f08cfec2c0
      t=3138480 SUSPEND seq=3 cmd=0x55f0b6956f00 finishEv=0x55f08cfec2c0

FlashChip ch=1 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55f0b25a6ba0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8406919
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=680578 START seq=2 cmd=0x55f0b6956f00 finishEv=0x55f08cef9ca0
      t=758598 FINISH seq=2 cmd=0x55f0b6956f00 finishEv=0x55f08cef9ca0
      t=2005040 START seq=3 cmd=0x55f0b695ba60 finishEv=0x55f08d01cb20
      t=3220040 FINISH seq=3 cmd=0x55f0b695ba60 finishEv=0x55f08d01cb20
      t=4553306 START seq=4 cmd=0x55f0b695b920 finishEv=0x55f08d059520
      t=4631326 FINISH seq=4 cmd=0x55f0b695b920 finishEv=0x55f08d059520
      t=4652167 START seq=5 cmd=0x55f0b695b9c0 finishEv=0x55f08cc3cf70
      t=5867167 FINISH seq=5 cmd=0x55f0b695b9c0 finishEv=0x55f08cc3cf70
      t=7191919 START seq=6 cmd=0x55f0b25a6ba0 finishEv=0x55f08cf745b0
      t=7208284 SUSPEND seq=6 cmd=0x55f0b25a6ba0 finishEv=0x55f08cf745b0

FlashChip ch=2 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55f0b25a27b0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55f0b25b6c10 finishEv=0x55f08cd65c40
      t=319598 FINISH seq=4 cmd=0x55f0b25b6c10 finishEv=0x55f08cd65c40
      t=340368 START seq=5 cmd=0x55f0b25b6c10 finishEv=0x55f08cc53940
      t=403388 FINISH seq=5 cmd=0x55f0b25b6c10 finishEv=0x55f08cc53940
      t=424158 START seq=6 cmd=0x55f0b695d5b0 finishEv=0x55f08cc300a0
      t=487178 FINISH seq=6 cmd=0x55f0b695d5b0 finishEv=0x55f08cc300a0
      t=606738 START seq=7 cmd=0x55f0b695ba10 finishEv=0x55f08d127650
      t=684758 FINISH seq=7 cmd=0x55f0b695ba10 finishEv=0x55f08d127650
      t=814629 START seq=8 cmd=0x55f0b25a27b0 finishEv=0x55f08d08ff60
      t=1643269 SUSPEND seq=8 cmd=0x55f0b25a27b0 finishEv=0x55f08d08ff60

FlashChip ch=3 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55f0b6959650 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2034749
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55f0b695d5b0 finishEv=0x55f08d121560
      t=319598 FINISH seq=4 cmd=0x55f0b695d5b0 finishEv=0x55f08d121560
      t=340368 START seq=5 cmd=0x55f0b695b6f0 finishEv=0x55f08d1ffac0
      t=403388 FINISH seq=5 cmd=0x55f0b695b6f0 finishEv=0x55f08d1ffac0
      t=424158 START seq=6 cmd=0x55f0b695d510 finishEv=0x55f08cd96200
      t=487178 FINISH seq=6 cmd=0x55f0b695d510 finishEv=0x55f08cd96200
      t=606738 START seq=7 cmd=0x55f0b25ab140 finishEv=0x55f08ce1fcd0
      t=684758 FINISH seq=7 cmd=0x55f0b25ab140 finishEv=0x55f08ce1fcd0
      t=819749 START seq=8 cmd=0x55f0b6959650 finishEv=0x55f08cd0add0
      t=1648749 SUSPEND seq=8 cmd=0x55f0b6959650 finishEv=0x55f08cd0add0

FlashChip ch=4 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55f0b25b1220 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55f0b6959330 finishEv=0x55f08d16a790
      t=319598 FINISH seq=4 cmd=0x55f0b6959330 finishEv=0x55f08d16a790
      t=340368 START seq=5 cmd=0x55f0b695b740 finishEv=0x55f08d04e300
      t=403388 FINISH seq=5 cmd=0x55f0b695b740 finishEv=0x55f08d04e300
      t=424158 START seq=6 cmd=0x55f0b69594c0 finishEv=0x55f08cfce160
      t=487178 FINISH seq=6 cmd=0x55f0b69594c0 finishEv=0x55f08cfce160
      t=606738 START seq=7 cmd=0x55f0b6959650 finishEv=0x55f08d005e50
      t=684758 FINISH seq=7 cmd=0x55f0b6959650 finishEv=0x55f08d005e50
      t=814629 START seq=8 cmd=0x55f0b25b1220 finishEv=0x55f08d07d9c0
      t=1653509 SUSPEND seq=8 cmd=0x55f0b25b1220 finishEv=0x55f08d07d9c0

FlashChip ch=4 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55f0b25ab140 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10973637
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=3354671 START seq=4 cmd=0x55f0b695b970 finishEv=0x55f08d02f120
      t=3432691 FINISH seq=4 cmd=0x55f0b695b970 finishEv=0x55f08d02f120
      t=4679133 START seq=5 cmd=0x55f0b6959600 finishEv=0x55f08d2057f0
      t=5894133 FINISH seq=5 cmd=0x55f0b6959600 finishEv=0x55f08d2057f0
      t=7218885 START seq=6 cmd=0x55f0b25ab140 finishEv=0x55f08cc596d0
      t=8433885 FINISH seq=6 cmd=0x55f0b25ab140 finishEv=0x55f08cc596d0
      t=8434175 START seq=7 cmd=0x55f0b25ab140 finishEv=0x55f08cfd3ef0
      t=8512195 FINISH seq=7 cmd=0x55f0b25ab140 finishEv=0x55f08cfd3ef0
      t=9758637 START seq=8 cmd=0x55f0b25ab140 finishEv=0x55f08cf4dd10
      t=9870403 SUSPEND seq=8 cmd=0x55f0b25ab140 finishEv=0x55f08cf4dd10

FlashChip ch=5 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55f0b695b8d0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2004389
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55f0b695b830 finishEv=0x55f08cdde230
      t=319598 FINISH seq=4 cmd=0x55f0b695b830 finishEv=0x55f08cdde230
      t=340368 START seq=5 cmd=0x55f0b695b790 finishEv=0x55f08ccf1b40
      t=403388 FINISH seq=5 cmd=0x55f0b695b790 finishEv=0x55f08ccf1b40
      t=424158 START seq=6 cmd=0x55f0b25b1220 finishEv=0x55f08d1d6eb0
      t=487178 FINISH seq=6 cmd=0x55f0b25b1220 finishEv=0x55f08d1d6eb0
      t=581498 START seq=7 cmd=0x55f0b695b9c0 finishEv=0x55f08d201ec0
      t=659518 FINISH seq=7 cmd=0x55f0b695b9c0 finishEv=0x55f08d201ec0
      t=789389 START seq=8 cmd=0x55f0b695b8d0 finishEv=0x55f08cda6aa0
      t=1658269 SUSPEND seq=8 cmd=0x55f0b695b8d0 finishEv=0x55f08cda6aa0

FlashChip ch=5 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55f0b69593d0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10933397
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4555032 START seq=4 cmd=0x55f0b25b6c10 finishEv=0x55f08d01cb20
      t=4618052 FINISH seq=4 cmd=0x55f0b25b6c10 finishEv=0x55f08d01cb20
      t=4638893 START seq=5 cmd=0x55f0b25a2490 finishEv=0x55f08d1ffac0
      t=5853893 FINISH seq=5 cmd=0x55f0b25a2490 finishEv=0x55f08d1ffac0
      t=7178645 START seq=6 cmd=0x55f0b69593d0 finishEv=0x55f08d052f50
      t=8393645 FINISH seq=6 cmd=0x55f0b69593d0 finishEv=0x55f08d052f50
      t=9619536 START seq=7 cmd=0x55f0b69593d0 finishEv=0x55f08d052f50
      t=9697556 FINISH seq=7 cmd=0x55f0b69593d0 finishEv=0x55f08d052f50
      t=9718397 START seq=8 cmd=0x55f0b69593d0 finishEv=0x55f08ce0e630
      t=9870403 SUSPEND seq=8 cmd=0x55f0b69593d0 finishEv=0x55f08ce0e630

FlashChip ch=6 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55f0b69594c0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2025520
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55f0b695b880 finishEv=0x55f08d1d7390
      t=319598 FINISH seq=4 cmd=0x55f0b695b880 finishEv=0x55f08d1d7390
      t=340368 START seq=5 cmd=0x55f0b695d470 finishEv=0x55f08cf61350
      t=403388 FINISH seq=5 cmd=0x55f0b695d470 finishEv=0x55f08cf61350
      t=424158 START seq=6 cmd=0x55f0b6956eb0 finishEv=0x55f08cf85690
      t=487178 FINISH seq=6 cmd=0x55f0b6956eb0 finishEv=0x55f08cf85690
      t=606738 START seq=7 cmd=0x55f0b25b1220 finishEv=0x55f08cec4850
      t=684758 FINISH seq=7 cmd=0x55f0b25b1220 finishEv=0x55f08cec4850
      t=810520 START seq=8 cmd=0x55f0b69594c0 finishEv=0x55f08ce1fcd0
      t=1912879 SUSPEND seq=8 cmd=0x55f0b69594c0 finishEv=0x55f08ce1fcd0

FlashChip ch=6 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55f0b695b880 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7077768
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x55f0b25b6c10 finishEv=0x55f08ce2c930
      t=685048 FINISH seq=7 cmd=0x55f0b25b6c10 finishEv=0x55f08ce2c930
      t=789679 START seq=8 cmd=0x55f0b695b880 finishEv=0x55f08d053610
      t=2004679 FINISH seq=8 cmd=0x55f0b695b880 finishEv=0x55f08d053610
      t=3239155 START seq=9 cmd=0x55f0b695b7e0 finishEv=0x55f08ceb1250
      t=3302175 FINISH seq=9 cmd=0x55f0b695b7e0 finishEv=0x55f08ceb1250
      t=3323016 START seq=10 cmd=0x55f0b25a2490 finishEv=0x55f08ccf1b40
      t=4538016 FINISH seq=10 cmd=0x55f0b25a2490 finishEv=0x55f08ccf1b40
      t=5862768 START seq=11 cmd=0x55f0b695b880 finishEv=0x55f08d059520
      t=5862768 SUSPEND seq=11 cmd=0x55f0b695b880 finishEv=0x55f08d059520

FlashChip ch=7 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55f0b25a23a0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7044233
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=597438 START seq=7 cmd=0x55f0b695ba60 finishEv=0x55f08ce50410
      t=660458 FINISH seq=7 cmd=0x55f0b695ba60 finishEv=0x55f08ce50410
      t=769849 START seq=8 cmd=0x55f0b6959470 finishEv=0x55f08cfbbb00
      t=1984849 FINISH seq=8 cmd=0x55f0b6959470 finishEv=0x55f08cfbbb00
      t=3205620 START seq=9 cmd=0x55f0b6956f50 finishEv=0x55f08cfcf360
      t=3283640 FINISH seq=9 cmd=0x55f0b6956f50 finishEv=0x55f08cfcf360
      t=3304481 START seq=10 cmd=0x55f0b25a28f0 finishEv=0x55f08cd11450
      t=4519481 FINISH seq=10 cmd=0x55f0b25a28f0 finishEv=0x55f08cd11450
      t=5829233 START seq=11 cmd=0x55f0b25a23a0 finishEv=0x55f08cf6d260
      t=5858582 SUSPEND seq=11 cmd=0x55f0b25a23a0 finishEv=0x55f08cf6d260

FlashChip ch=8 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55f0b695ba10 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7054183
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x55f0b6959600 finishEv=0x55f08ce687e0
      t=670048 FINISH seq=7 cmd=0x55f0b6959600 finishEv=0x55f08ce687e0
      t=774679 START seq=8 cmd=0x55f0b695ba60 finishEv=0x55f08cfcf360
      t=1989679 FINISH seq=8 cmd=0x55f0b695ba60 finishEv=0x55f08cfcf360
      t=3215570 START seq=9 cmd=0x55f0b25a2490 finishEv=0x55f08d127650
      t=3293590 FINISH seq=9 cmd=0x55f0b25a2490 finishEv=0x55f08d127650
      t=3314431 START seq=10 cmd=0x55f0b6956f50 finishEv=0x55f08ceb1250
      t=4529431 FINISH seq=10 cmd=0x55f0b6956f50 finishEv=0x55f08ceb1250
      t=5839183 START seq=11 cmd=0x55f0b695ba10 finishEv=0x55f08d127290
      t=5865657 SUSPEND seq=11 cmd=0x55f0b695ba10 finishEv=0x55f08d127290

FlashChip ch=9 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55f0b695b790 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7069254
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=596788 START seq=7 cmd=0x55f0b695b8d0 finishEv=0x55f08cd11450
      t=674808 FINISH seq=7 cmd=0x55f0b695b8d0 finishEv=0x55f08cd11450
      t=784199 START seq=8 cmd=0x55f0b695b7e0 finishEv=0x55f08d127650
      t=1999199 FINISH seq=8 cmd=0x55f0b695b7e0 finishEv=0x55f08d127650
      t=3225090 START seq=9 cmd=0x55f0b25a6ba0 finishEv=0x55f08ce62ab0
      t=3303110 FINISH seq=9 cmd=0x55f0b25a6ba0 finishEv=0x55f08ce62ab0
      t=3323951 START seq=10 cmd=0x55f0b695b7e0 finishEv=0x55f08cd9bb10
      t=4538951 FINISH seq=10 cmd=0x55f0b695b7e0 finishEv=0x55f08cd9bb10
      t=5854254 START seq=11 cmd=0x55f0b695b790 finishEv=0x55f08d214940
      t=5867167 SUSPEND seq=11 cmd=0x55f0b695b790 finishEv=0x55f08d214940

FlashChip ch=10 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55f0b6956eb0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8404175
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=705528 START seq=2 cmd=0x55f0b25a27b0 finishEv=0x55f08cfec2c0
      t=783548 FINISH seq=2 cmd=0x55f0b25a27b0 finishEv=0x55f08cfec2c0
      t=2109671 START seq=3 cmd=0x55f0b695b920 finishEv=0x55f08d053610
      t=3324671 FINISH seq=3 cmd=0x55f0b695b920 finishEv=0x55f08d053610
      t=3329721 START seq=4 cmd=0x55f0b69596a0 finishEv=0x55f08d065670
      t=3392741 FINISH seq=4 cmd=0x55f0b69596a0 finishEv=0x55f08d065670
      t=4643582 START seq=5 cmd=0x55f0b695ba60 finishEv=0x55f08cfb5d70
      t=5858582 FINISH seq=5 cmd=0x55f0b695ba60 finishEv=0x55f08cfb5d70
      t=7189175 START seq=6 cmd=0x55f0b6956eb0 finishEv=0x55f08d2057f0
      t=7199776 SUSPEND seq=6 cmd=0x55f0b6956eb0 finishEv=0x55f08d2057f0

FlashChip ch=10 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55f0b25a2490 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10954528
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4544721 START seq=4 cmd=0x55f0b25a6ba0 finishEv=0x55f08cf745b0
      t=4622741 FINISH seq=4 cmd=0x55f0b25a6ba0 finishEv=0x55f08cf745b0
      t=4654183 START seq=5 cmd=0x55f0b695b920 finishEv=0x55f08cec9620
      t=5869183 FINISH seq=5 cmd=0x55f0b695b920 finishEv=0x55f08cec9620
      t=7199776 START seq=6 cmd=0x55f0b25a2490 finishEv=0x55f08cfd3ef0
      t=8414776 FINISH seq=6 cmd=0x55f0b25a2490 finishEv=0x55f08cfd3ef0
      t=9640667 START seq=7 cmd=0x55f0b25a2490 finishEv=0x55f08cca21c0
      t=9718687 FINISH seq=7 cmd=0x55f0b25a2490 finishEv=0x55f08cca21c0
      t=9739528 START seq=8 cmd=0x55f0b25a2490 finishEv=0x55f08cdb46c0
      t=9870403 SUSPEND seq=8 cmd=0x55f0b25a2490 finishEv=0x55f08cdb46c0

FlashChip ch=11 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55f0b695d560 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8388455
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=685048 START seq=2 cmd=0x55f0b695b7e0 finishEv=0x55f08ce38020
      t=763068 FINISH seq=2 cmd=0x55f0b695b7e0 finishEv=0x55f08ce38020
      t=2113420 START seq=3 cmd=0x55f0b25b6c10 finishEv=0x55f08d02f120
      t=3328420 FINISH seq=3 cmd=0x55f0b25b6c10 finishEv=0x55f08d02f120
      t=3329071 START seq=4 cmd=0x55f0b25ab140 finishEv=0x55f08cd22880
      t=3407091 FINISH seq=4 cmd=0x55f0b25ab140 finishEv=0x55f08cd22880
      t=4653823 START seq=5 cmd=0x55f0b69593d0 finishEv=0x55f08cfd3ef0
      t=5868823 FINISH seq=5 cmd=0x55f0b69593d0 finishEv=0x55f08cfd3ef0
      t=7173455 START seq=6 cmd=0x55f0b695d560 finishEv=0x55f08cf1d550
      t=7184568 SUSPEND seq=6 cmd=0x55f0b695d560 finishEv=0x55f08cf1d550

FlashChip ch=11 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55f0b695b7e0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=11050306
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4554962 START seq=4 cmd=0x55f0b6959420 finishEv=0x55f08d095cf0
      t=4632982 FINISH seq=4 cmd=0x55f0b6959420 finishEv=0x55f08d095cf0
      t=4664424 START seq=5 cmd=0x55f0b25b6c10 finishEv=0x55f08cd9b990
      t=5879424 FINISH seq=5 cmd=0x55f0b25b6c10 finishEv=0x55f08cd9b990
      t=7295554 START seq=6 cmd=0x55f0b695b7e0 finishEv=0x55f08cd5df90
      t=8510554 FINISH seq=6 cmd=0x55f0b695b7e0 finishEv=0x55f08cd5df90
      t=9736445 START seq=7 cmd=0x55f0b695b7e0 finishEv=0x55f08d2057f0
      t=9814465 FINISH seq=7 cmd=0x55f0b695b7e0 finishEv=0x55f08d2057f0
      t=9835306 START seq=8 cmd=0x55f0b695b7e0 finishEv=0x55f08d0227f0
      t=9870403 SUSPEND seq=8 cmd=0x55f0b695b7e0 finishEv=0x55f08d0227f0

FlashChip ch=12 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55f0b25a23f0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8358969
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=600899 START seq=2 cmd=0x55f0b25a2850 finishEv=0x55f08ce930d0
      t=678919 FINISH seq=2 cmd=0x55f0b25a2850 finishEv=0x55f08ce930d0
      t=1925361 START seq=3 cmd=0x55f0b695b9c0 finishEv=0x55f08d0d8ef0
      t=3140361 FINISH seq=3 cmd=0x55f0b695b9c0 finishEv=0x55f08d0d8ef0
      t=4454802 START seq=4 cmd=0x55f0b695b790 finishEv=0x55f08d02f120
      t=4532822 FINISH seq=4 cmd=0x55f0b695b790 finishEv=0x55f08d02f120
      t=4619217 START seq=5 cmd=0x55f0b6956f50 finishEv=0x55f08cd60150
      t=5834217 FINISH seq=5 cmd=0x55f0b6956f50 finishEv=0x55f08cd60150
      t=7143969 START seq=6 cmd=0x55f0b25a23f0 finishEv=0x55f08cd94400
      t=7189175 SUSPEND seq=6 cmd=0x55f0b25a23f0 finishEv=0x55f08cd94400

FlashChip ch=12 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55f0b695b6a0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5408622
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=167308 START seq=1 cmd=0x55f0b6959420 finishEv=0x55f08cf61350
      t=245328 FINISH seq=1 cmd=0x55f0b6959420 finishEv=0x55f08cf61350
      t=344408 START seq=2 cmd=0x55f0b6959420 finishEv=0x55f08ce93130
      t=422428 FINISH seq=2 cmd=0x55f0b6959420 finishEv=0x55f08ce93130
      t=1668870 START seq=3 cmd=0x55f0b259dc80 finishEv=0x55f08cc78990
      t=2883870 FINISH seq=3 cmd=0x55f0b259dc80 finishEv=0x55f08cc78990
      t=4193622 START seq=4 cmd=0x55f0b695b6a0 finishEv=0x55f08cf67ce0
      t=4497991 SUSPEND seq=4 cmd=0x55f0b695b6a0 finishEv=0x55f08cf67ce0

FlashChip ch=13 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55f0b695b920 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8395459
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=644378 START seq=2 cmd=0x55f0b25abb70 finishEv=0x55f08d0c0660
      t=722398 FINISH seq=2 cmd=0x55f0b25abb70 finishEv=0x55f08d0c0660
      t=1968840 START seq=3 cmd=0x55f0b25a28f0 finishEv=0x55f08cd9bb10
      t=3183840 FINISH seq=3 cmd=0x55f0b25a28f0 finishEv=0x55f08cd9bb10
      t=4498281 START seq=4 cmd=0x55f0b695ba60 finishEv=0x55f08ce98e60
      t=4576301 FINISH seq=4 cmd=0x55f0b695ba60 finishEv=0x55f08ce98e60
      t=4640707 START seq=5 cmd=0x55f0b25abb70 finishEv=0x55f08d01cb20
      t=5855707 FINISH seq=5 cmd=0x55f0b25abb70 finishEv=0x55f08d01cb20
      t=7180459 START seq=6 cmd=0x55f0b695b920 finishEv=0x55f08cc3b5f0
      t=7191643 SUSPEND seq=6 cmd=0x55f0b695b920 finishEv=0x55f08cc3b5f0

FlashChip ch=13 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55f0b259dc80 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5414102
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x55f0b69593d0 finishEv=0x55f08d2132c0
      t=225568 FINISH seq=1 cmd=0x55f0b69593d0 finishEv=0x55f08d2132c0
      t=334888 START seq=2 cmd=0x55f0b695d5b0 finishEv=0x55f08cf745b0
      t=412908 FINISH seq=2 cmd=0x55f0b695d5b0 finishEv=0x55f08cf745b0
      t=1659350 START seq=3 cmd=0x55f0b25a28a0 finishEv=0x55f08cd0aa70
      t=2874350 FINISH seq=3 cmd=0x55f0b25a28a0 finishEv=0x55f08cd0aa70
      t=4199102 START seq=4 cmd=0x55f0b259dc80 finishEv=0x55f08ce07880
      t=4519481 SUSPEND seq=4 cmd=0x55f0b259dc80 finishEv=0x55f08ce07880

FlashChip ch=14 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55f0b695ba60 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8405409
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=619138 START seq=2 cmd=0x55f0b695b830 finishEv=0x55f08ceb1250
      t=697158 FINISH seq=2 cmd=0x55f0b695b830 finishEv=0x55f08ceb1250
      t=1943600 START seq=3 cmd=0x55f0b6959420 finishEv=0x55f08cd9bbd0
      t=3158600 FINISH seq=3 cmd=0x55f0b6959420 finishEv=0x55f08cd9bbd0
      t=4458041 START seq=4 cmd=0x55f0b695b9c0 finishEv=0x55f08d0d8ef0
      t=4536061 FINISH seq=4 cmd=0x55f0b695b9c0 finishEv=0x55f08d0d8ef0
      t=4650657 START seq=5 cmd=0x55f0b25a6ba0 finishEv=0x55f08d052f50
      t=5865657 FINISH seq=5 cmd=0x55f0b25a6ba0 finishEv=0x55f08d052f50
      t=7190409 START seq=6 cmd=0x55f0b695ba60 finishEv=0x55f08cfc7500
      t=7193575 SUSPEND seq=6 cmd=0x55f0b695ba60 finishEv=0x55f08cfc7500

FlashChip ch=14 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55f0b25a28a0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5418862
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x55f0b259f1e0 finishEv=0x55f08d0106b0
      t=240568 FINISH seq=1 cmd=0x55f0b259f1e0 finishEv=0x55f08d0106b0
      t=339648 START seq=2 cmd=0x55f0b259f1e0 finishEv=0x55f08d1b2d80
      t=417668 FINISH seq=2 cmd=0x55f0b259f1e0 finishEv=0x55f08d1b2d80
      t=1664110 START seq=3 cmd=0x55f0b25b6c60 finishEv=0x55f08cebe330
      t=2879110 FINISH seq=3 cmd=0x55f0b25b6c60 finishEv=0x55f08cebe330
      t=4203862 START seq=4 cmd=0x55f0b25a28a0 finishEv=0x55f08ceb22d0
      t=4529431 SUSPEND seq=4 cmd=0x55f0b25a28a0 finishEv=0x55f08ceb22d0

FlashChip ch=15 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55f0b2898a30 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=6987263
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=520348 START seq=7 cmd=0x55f0b6959420 finishEv=0x55f08ce2c930
      t=583368 FINISH seq=7 cmd=0x55f0b6959420 finishEv=0x55f08ce2c930
      t=697879 START seq=8 cmd=0x55f0b695b9c0 finishEv=0x55f08cdd71e0
      t=1912879 FINISH seq=8 cmd=0x55f0b695b9c0 finishEv=0x55f08cdd71e0
      t=3138770 START seq=9 cmd=0x55f0b695b790 finishEv=0x55f08cd22880
      t=3216790 FINISH seq=9 cmd=0x55f0b695b790 finishEv=0x55f08cd22880
      t=3237631 START seq=10 cmd=0x55f0b25a2440 finishEv=0x55f08cd2f090
      t=4452631 FINISH seq=10 cmd=0x55f0b25a2440 finishEv=0x55f08cd2f090
      t=5772263 START seq=11 cmd=0x55f0b2898a30 finishEv=0x55f08d065670
      t=5822812 SUSPEND seq=11 cmd=0x55f0b2898a30 finishEv=0x55f08d065670

FlashChip ch=15 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55f0b6956e60 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=4094471
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=78758 START seq=1 cmd=0x55f0b69596a0 finishEv=0x55f08d1d7390
      t=156778 FINISH seq=1 cmd=0x55f0b69596a0 finishEv=0x55f08d1d7390
      t=240858 START seq=2 cmd=0x55f0b69596a0 finishEv=0x55f08ccf1b40
      t=318878 FINISH seq=2 cmd=0x55f0b69596a0 finishEv=0x55f08ccf1b40
      t=428269 START seq=3 cmd=0x55f0b695b6f0 finishEv=0x55f08cdde230
      t=1643269 FINISH seq=3 cmd=0x55f0b695b6f0 finishEv=0x55f08cdde230
      t=2879471 START seq=4 cmd=0x55f0b6956e60 finishEv=0x55f08cd70670
      t=2879471 SUSPEND seq=4 cmd=0x55f0b6956e60 finishEv=0x55f08cd70670


### H1 PHY outstanding die dump (sim_time=8600000001000)

unmatched_finish_events=0

FlashChip ch=0 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5632b82925b0 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3308590
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x5632b828bf00 finishEv=0x56328eac34c0
      t=585968 FINISH seq=1 cmd=0x5632b828bf00 finishEv=0x56328eac34c0
      t=680288 START seq=2 cmd=0x5632b82925b0 finishEv=0x56328e9531a0
      t=758308 FINISH seq=2 cmd=0x5632b82925b0 finishEv=0x56328e9531a0
      t=2093590 START seq=3 cmd=0x5632b82925b0 finishEv=0x56328e7f3150
      t=2883870 SUSPEND seq=3 cmd=0x5632b82925b0 finishEv=0x56328e7f3150

FlashChip ch=0 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5632b828bf50 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8383695
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=695578 START seq=2 cmd=0x5632b8290920 finishEv=0x56328eb49940
      t=773598 FINISH seq=2 cmd=0x5632b8290920 finishEv=0x56328eb49940
      t=2104191 START seq=3 cmd=0x5632b8290a10 finishEv=0x56328eb3a7f0
      t=3319191 FINISH seq=3 cmd=0x5632b8290a10 finishEv=0x56328eb3a7f0
      t=4545082 START seq=4 cmd=0x5632b8290880 finishEv=0x56328ea5c650
      t=4608102 FINISH seq=4 cmd=0x5632b8290880 finishEv=0x56328ea5c650
      t=4628943 START seq=5 cmd=0x5632b82907e0 finishEv=0x56328e7e6250
      t=5843943 FINISH seq=5 cmd=0x5632b82907e0 finishEv=0x56328e7e6250
      t=7168695 START seq=6 cmd=0x5632b828bf50 finishEv=0x56328ea01900
      t=7208284 SUSPEND seq=6 cmd=0x5632b828bf50 finishEv=0x56328ea01900

FlashChip ch=1 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5632b828bf00 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3329431
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x5632b82925b0 finishEv=0x56328e8a95b0
      t=585968 FINISH seq=1 cmd=0x5632b82925b0 finishEv=0x56328e8a95b0
      t=695288 START seq=2 cmd=0x5632b8292560 finishEv=0x56328e7e72d0
      t=773308 FINISH seq=2 cmd=0x5632b8292560 finishEv=0x56328e7e72d0
      t=2114431 START seq=3 cmd=0x5632b828bf00 finishEv=0x56328e9212c0
      t=3138480 SUSPEND seq=3 cmd=0x5632b828bf00 finishEv=0x56328e9212c0

FlashChip ch=1 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5632b3edbba0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8406919
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=680578 START seq=2 cmd=0x5632b828bf00 finishEv=0x56328e82eca0
      t=758598 FINISH seq=2 cmd=0x5632b828bf00 finishEv=0x56328e82eca0
      t=2005040 START seq=3 cmd=0x5632b8290a60 finishEv=0x56328e951b20
      t=3220040 FINISH seq=3 cmd=0x5632b8290a60 finishEv=0x56328e951b20
      t=4553306 START seq=4 cmd=0x5632b8290920 finishEv=0x56328e98e520
      t=4631326 FINISH seq=4 cmd=0x5632b8290920 finishEv=0x56328e98e520
      t=4652167 START seq=5 cmd=0x5632b82909c0 finishEv=0x56328e571f70
      t=5867167 FINISH seq=5 cmd=0x5632b82909c0 finishEv=0x56328e571f70
      t=7191919 START seq=6 cmd=0x5632b3edbba0 finishEv=0x56328e8a95b0
      t=7208284 SUSPEND seq=6 cmd=0x5632b3edbba0 finishEv=0x56328e8a95b0

FlashChip ch=2 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5632b3ed77b0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5632b3eebc10 finishEv=0x56328e69ac40
      t=319598 FINISH seq=4 cmd=0x5632b3eebc10 finishEv=0x56328e69ac40
      t=340368 START seq=5 cmd=0x5632b3eebc10 finishEv=0x56328e588940
      t=403388 FINISH seq=5 cmd=0x5632b3eebc10 finishEv=0x56328e588940
      t=424158 START seq=6 cmd=0x5632b82925b0 finishEv=0x56328e5650a0
      t=487178 FINISH seq=6 cmd=0x5632b82925b0 finishEv=0x56328e5650a0
      t=606738 START seq=7 cmd=0x5632b8290a10 finishEv=0x56328ea5c650
      t=684758 FINISH seq=7 cmd=0x5632b8290a10 finishEv=0x56328ea5c650
      t=814629 START seq=8 cmd=0x5632b3ed77b0 finishEv=0x56328e9c4f60
      t=1643269 SUSPEND seq=8 cmd=0x5632b3ed77b0 finishEv=0x56328e9c4f60

FlashChip ch=3 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5632b828e650 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2034749
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5632b82925b0 finishEv=0x56328ea56560
      t=319598 FINISH seq=4 cmd=0x5632b82925b0 finishEv=0x56328ea56560
      t=340368 START seq=5 cmd=0x5632b82906f0 finishEv=0x56328eb34ac0
      t=403388 FINISH seq=5 cmd=0x5632b82906f0 finishEv=0x56328eb34ac0
      t=424158 START seq=6 cmd=0x5632b8292510 finishEv=0x56328e6cb200
      t=487178 FINISH seq=6 cmd=0x5632b8292510 finishEv=0x56328e6cb200
      t=606738 START seq=7 cmd=0x5632b3ee0140 finishEv=0x56328e754cd0
      t=684758 FINISH seq=7 cmd=0x5632b3ee0140 finishEv=0x56328e754cd0
      t=819749 START seq=8 cmd=0x5632b828e650 finishEv=0x56328e63fdd0
      t=1648749 SUSPEND seq=8 cmd=0x5632b828e650 finishEv=0x56328e63fdd0

FlashChip ch=4 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5632b3ee6220 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5632b828e330 finishEv=0x56328ea9f790
      t=319598 FINISH seq=4 cmd=0x5632b828e330 finishEv=0x56328ea9f790
      t=340368 START seq=5 cmd=0x5632b8290740 finishEv=0x56328e983300
      t=403388 FINISH seq=5 cmd=0x5632b8290740 finishEv=0x56328e983300
      t=424158 START seq=6 cmd=0x5632b828e4c0 finishEv=0x56328e903160
      t=487178 FINISH seq=6 cmd=0x5632b828e4c0 finishEv=0x56328e903160
      t=606738 START seq=7 cmd=0x5632b828e650 finishEv=0x56328e93ae50
      t=684758 FINISH seq=7 cmd=0x5632b828e650 finishEv=0x56328e93ae50
      t=814629 START seq=8 cmd=0x5632b3ee6220 finishEv=0x56328e9b29c0
      t=1653509 SUSPEND seq=8 cmd=0x5632b3ee6220 finishEv=0x56328e9b29c0

FlashChip ch=4 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5632b3ee0140 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10973637
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=3354671 START seq=4 cmd=0x5632b8290970 finishEv=0x56328e964120
      t=3432691 FINISH seq=4 cmd=0x5632b8290970 finishEv=0x56328e964120
      t=4679133 START seq=5 cmd=0x5632b828e600 finishEv=0x56328eb3a7f0
      t=5894133 FINISH seq=5 cmd=0x5632b828e600 finishEv=0x56328eb3a7f0
      t=7218885 START seq=6 cmd=0x5632b3ee0140 finishEv=0x56328e58e6d0
      t=8433885 FINISH seq=6 cmd=0x5632b3ee0140 finishEv=0x56328e58e6d0
      t=8434175 START seq=7 cmd=0x5632b3ee0140 finishEv=0x56328e908ef0
      t=8512195 FINISH seq=7 cmd=0x5632b3ee0140 finishEv=0x56328e908ef0
      t=9758637 START seq=8 cmd=0x5632b3ee0140 finishEv=0x56328e882d10
      t=9870403 SUSPEND seq=8 cmd=0x5632b3ee0140 finishEv=0x56328e882d10

FlashChip ch=5 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5632b82908d0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2004389
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5632b8290830 finishEv=0x56328e713230
      t=319598 FINISH seq=4 cmd=0x5632b8290830 finishEv=0x56328e713230
      t=340368 START seq=5 cmd=0x5632b8290790 finishEv=0x56328e626b40
      t=403388 FINISH seq=5 cmd=0x5632b8290790 finishEv=0x56328e626b40
      t=424158 START seq=6 cmd=0x5632b3ee6220 finishEv=0x56328eb0beb0
      t=487178 FINISH seq=6 cmd=0x5632b3ee6220 finishEv=0x56328eb0beb0
      t=581498 START seq=7 cmd=0x5632b82909c0 finishEv=0x56328eb36ec0
      t=659518 FINISH seq=7 cmd=0x5632b82909c0 finishEv=0x56328eb36ec0
      t=789389 START seq=8 cmd=0x5632b82908d0 finishEv=0x56328e6dbaa0
      t=1658269 SUSPEND seq=8 cmd=0x5632b82908d0 finishEv=0x56328e6dbaa0

FlashChip ch=5 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5632b828e3d0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10933397
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4555032 START seq=4 cmd=0x5632b3eebc10 finishEv=0x56328e951b20
      t=4618052 FINISH seq=4 cmd=0x5632b3eebc10 finishEv=0x56328e951b20
      t=4638893 START seq=5 cmd=0x5632b3ed7490 finishEv=0x56328eb34ac0
      t=5853893 FINISH seq=5 cmd=0x5632b3ed7490 finishEv=0x56328eb34ac0
      t=7178645 START seq=6 cmd=0x5632b828e3d0 finishEv=0x56328e987f50
      t=8393645 FINISH seq=6 cmd=0x5632b828e3d0 finishEv=0x56328e987f50
      t=9619536 START seq=7 cmd=0x5632b828e3d0 finishEv=0x56328e987f50
      t=9697556 FINISH seq=7 cmd=0x5632b828e3d0 finishEv=0x56328e987f50
      t=9718397 START seq=8 cmd=0x5632b828e3d0 finishEv=0x56328e743630
      t=9870403 SUSPEND seq=8 cmd=0x5632b828e3d0 finishEv=0x56328e743630

FlashChip ch=6 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5632b828e4c0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2025520
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5632b8290880 finishEv=0x56328eb0c390
      t=319598 FINISH seq=4 cmd=0x5632b8290880 finishEv=0x56328eb0c390
      t=340368 START seq=5 cmd=0x5632b8292470 finishEv=0x56328e896350
      t=403388 FINISH seq=5 cmd=0x5632b8292470 finishEv=0x56328e896350
      t=424158 START seq=6 cmd=0x5632b828beb0 finishEv=0x56328e8ba690
      t=487178 FINISH seq=6 cmd=0x5632b828beb0 finishEv=0x56328e8ba690
      t=606738 START seq=7 cmd=0x5632b3ee6220 finishEv=0x56328e7f9850
      t=684758 FINISH seq=7 cmd=0x5632b3ee6220 finishEv=0x56328e7f9850
      t=810520 START seq=8 cmd=0x5632b828e4c0 finishEv=0x56328e754cd0
      t=1912879 SUSPEND seq=8 cmd=0x5632b828e4c0 finishEv=0x56328e754cd0

FlashChip ch=6 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5632b8290880 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7077768
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x5632b3eebc10 finishEv=0x56328e761930
      t=685048 FINISH seq=7 cmd=0x5632b3eebc10 finishEv=0x56328e761930
      t=789679 START seq=8 cmd=0x5632b8290880 finishEv=0x56328e988610
      t=2004679 FINISH seq=8 cmd=0x5632b8290880 finishEv=0x56328e988610
      t=3239155 START seq=9 cmd=0x5632b82907e0 finishEv=0x56328e7e6250
      t=3302175 FINISH seq=9 cmd=0x5632b82907e0 finishEv=0x56328e7e6250
      t=3323016 START seq=10 cmd=0x5632b3ed7490 finishEv=0x56328e626b40
      t=4538016 FINISH seq=10 cmd=0x5632b3ed7490 finishEv=0x56328e626b40
      t=5862768 START seq=11 cmd=0x5632b8290880 finishEv=0x56328e98e520
      t=5862768 SUSPEND seq=11 cmd=0x5632b8290880 finishEv=0x56328e98e520

FlashChip ch=7 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5632b3ed73a0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7044233
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=597438 START seq=7 cmd=0x5632b8290a60 finishEv=0x56328e785410
      t=660458 FINISH seq=7 cmd=0x5632b8290a60 finishEv=0x56328e785410
      t=769849 START seq=8 cmd=0x5632b828e470 finishEv=0x56328e8f0b00
      t=1984849 FINISH seq=8 cmd=0x5632b828e470 finishEv=0x56328e8f0b00
      t=3205620 START seq=9 cmd=0x5632b828bf50 finishEv=0x56328e904360
      t=3283640 FINISH seq=9 cmd=0x5632b828bf50 finishEv=0x56328e904360
      t=3304481 START seq=10 cmd=0x5632b3ed78f0 finishEv=0x56328e646450
      t=4519481 FINISH seq=10 cmd=0x5632b3ed78f0 finishEv=0x56328e646450
      t=5829233 START seq=11 cmd=0x5632b3ed73a0 finishEv=0x56328e8a2260
      t=5858582 SUSPEND seq=11 cmd=0x5632b3ed73a0 finishEv=0x56328e8a2260

FlashChip ch=8 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5632b8290a10 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7054183
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x5632b828e600 finishEv=0x56328e79d7e0
      t=670048 FINISH seq=7 cmd=0x5632b828e600 finishEv=0x56328e79d7e0
      t=774679 START seq=8 cmd=0x5632b8290a60 finishEv=0x56328e904360
      t=1989679 FINISH seq=8 cmd=0x5632b8290a60 finishEv=0x56328e904360
      t=3215570 START seq=9 cmd=0x5632b3ed7490 finishEv=0x56328ea5c650
      t=3293590 FINISH seq=9 cmd=0x5632b3ed7490 finishEv=0x56328ea5c650
      t=3314431 START seq=10 cmd=0x5632b828bf50 finishEv=0x56328e7e6250
      t=4529431 FINISH seq=10 cmd=0x5632b828bf50 finishEv=0x56328e7e6250
      t=5839183 START seq=11 cmd=0x5632b8290a10 finishEv=0x56328ea5c290
      t=5865657 SUSPEND seq=11 cmd=0x5632b8290a10 finishEv=0x56328ea5c290

FlashChip ch=9 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5632b8290790 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7069254
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=596788 START seq=7 cmd=0x5632b82908d0 finishEv=0x56328e646450
      t=674808 FINISH seq=7 cmd=0x5632b82908d0 finishEv=0x56328e646450
      t=784199 START seq=8 cmd=0x5632b82907e0 finishEv=0x56328ea5c650
      t=1999199 FINISH seq=8 cmd=0x5632b82907e0 finishEv=0x56328ea5c650
      t=3225090 START seq=9 cmd=0x5632b3edbba0 finishEv=0x56328e797ab0
      t=3303110 FINISH seq=9 cmd=0x5632b3edbba0 finishEv=0x56328e797ab0
      t=3323951 START seq=10 cmd=0x5632b82907e0 finishEv=0x56328e6d0b10
      t=4538951 FINISH seq=10 cmd=0x5632b82907e0 finishEv=0x56328e6d0b10
      t=5854254 START seq=11 cmd=0x5632b8290790 finishEv=0x56328eb49940
      t=5867167 SUSPEND seq=11 cmd=0x5632b8290790 finishEv=0x56328eb49940

FlashChip ch=10 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5632b828beb0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8404175
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=705528 START seq=2 cmd=0x5632b3ed77b0 finishEv=0x56328e9212c0
      t=783548 FINISH seq=2 cmd=0x5632b3ed77b0 finishEv=0x56328e9212c0
      t=2109671 START seq=3 cmd=0x5632b8290920 finishEv=0x56328e988610
      t=3324671 FINISH seq=3 cmd=0x5632b8290920 finishEv=0x56328e988610
      t=3329721 START seq=4 cmd=0x5632b828e6a0 finishEv=0x56328e99a670
      t=3392741 FINISH seq=4 cmd=0x5632b828e6a0 finishEv=0x56328e99a670
      t=4643582 START seq=5 cmd=0x5632b8290a60 finishEv=0x56328e8ead70
      t=5858582 FINISH seq=5 cmd=0x5632b8290a60 finishEv=0x56328e8ead70
      t=7189175 START seq=6 cmd=0x5632b828beb0 finishEv=0x56328eb3a7f0
      t=7199776 SUSPEND seq=6 cmd=0x5632b828beb0 finishEv=0x56328eb3a7f0

FlashChip ch=10 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5632b3ed7490 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10954528
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4544721 START seq=4 cmd=0x5632b3edbba0 finishEv=0x56328e8a95b0
      t=4622741 FINISH seq=4 cmd=0x5632b3edbba0 finishEv=0x56328e8a95b0
      t=4654183 START seq=5 cmd=0x5632b8290920 finishEv=0x56328e7fe620
      t=5869183 FINISH seq=5 cmd=0x5632b8290920 finishEv=0x56328e7fe620
      t=7199776 START seq=6 cmd=0x5632b3ed7490 finishEv=0x56328e908ef0
      t=8414776 FINISH seq=6 cmd=0x5632b3ed7490 finishEv=0x56328e908ef0
      t=9640667 START seq=7 cmd=0x5632b3ed7490 finishEv=0x56328e5d71c0
      t=9718687 FINISH seq=7 cmd=0x5632b3ed7490 finishEv=0x56328e5d71c0
      t=9739528 START seq=8 cmd=0x5632b3ed7490 finishEv=0x56328e6e96c0
      t=9870403 SUSPEND seq=8 cmd=0x5632b3ed7490 finishEv=0x56328e6e96c0

FlashChip ch=11 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5632b8292560 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8388455
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=685048 START seq=2 cmd=0x5632b82907e0 finishEv=0x56328e76d020
      t=763068 FINISH seq=2 cmd=0x5632b82907e0 finishEv=0x56328e76d020
      t=2113420 START seq=3 cmd=0x5632b3eebc10 finishEv=0x56328e964120
      t=3328420 FINISH seq=3 cmd=0x5632b3eebc10 finishEv=0x56328e964120
      t=3329071 START seq=4 cmd=0x5632b3ee0140 finishEv=0x56328e657880
      t=3407091 FINISH seq=4 cmd=0x5632b3ee0140 finishEv=0x56328e657880
      t=4653823 START seq=5 cmd=0x5632b828e3d0 finishEv=0x56328e908ef0
      t=5868823 FINISH seq=5 cmd=0x5632b828e3d0 finishEv=0x56328e908ef0
      t=7173455 START seq=6 cmd=0x5632b8292560 finishEv=0x56328e852550
      t=7184568 SUSPEND seq=6 cmd=0x5632b8292560 finishEv=0x56328e852550

FlashChip ch=11 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5632b82907e0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=11050306
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4554962 START seq=4 cmd=0x5632b828e420 finishEv=0x56328e9cacf0
      t=4632982 FINISH seq=4 cmd=0x5632b828e420 finishEv=0x56328e9cacf0
      t=4664424 START seq=5 cmd=0x5632b3eebc10 finishEv=0x56328e6d0990
      t=5879424 FINISH seq=5 cmd=0x5632b3eebc10 finishEv=0x56328e6d0990
      t=7295554 START seq=6 cmd=0x5632b82907e0 finishEv=0x56328e692f90
      t=8510554 FINISH seq=6 cmd=0x5632b82907e0 finishEv=0x56328e692f90
      t=9736445 START seq=7 cmd=0x5632b82907e0 finishEv=0x56328eb3a7f0
      t=9814465 FINISH seq=7 cmd=0x5632b82907e0 finishEv=0x56328eb3a7f0
      t=9835306 START seq=8 cmd=0x5632b82907e0 finishEv=0x56328e9577f0
      t=9870403 SUSPEND seq=8 cmd=0x5632b82907e0 finishEv=0x56328e9577f0

FlashChip ch=12 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5632b3ed73f0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8358969
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=600899 START seq=2 cmd=0x5632b3ed7850 finishEv=0x56328e7c80d0
      t=678919 FINISH seq=2 cmd=0x5632b3ed7850 finishEv=0x56328e7c80d0
      t=1925361 START seq=3 cmd=0x5632b82909c0 finishEv=0x56328ea0def0
      t=3140361 FINISH seq=3 cmd=0x5632b82909c0 finishEv=0x56328ea0def0
      t=4454802 START seq=4 cmd=0x5632b8290790 finishEv=0x56328e964120
      t=4532822 FINISH seq=4 cmd=0x5632b8290790 finishEv=0x56328e964120
      t=4619217 START seq=5 cmd=0x5632b828bf50 finishEv=0x56328e695150
      t=5834217 FINISH seq=5 cmd=0x5632b828bf50 finishEv=0x56328e695150
      t=7143969 START seq=6 cmd=0x5632b3ed73f0 finishEv=0x56328e6c9400
      t=7189175 SUSPEND seq=6 cmd=0x5632b3ed73f0 finishEv=0x56328e6c9400

FlashChip ch=12 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5632b82906a0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5408622
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=167308 START seq=1 cmd=0x5632b828e420 finishEv=0x56328e896350
      t=245328 FINISH seq=1 cmd=0x5632b828e420 finishEv=0x56328e896350
      t=344408 START seq=2 cmd=0x5632b828e420 finishEv=0x56328e7c8130
      t=422428 FINISH seq=2 cmd=0x5632b828e420 finishEv=0x56328e7c8130
      t=1668870 START seq=3 cmd=0x5632b3ed2c80 finishEv=0x56328e5ad990
      t=2883870 FINISH seq=3 cmd=0x5632b3ed2c80 finishEv=0x56328e5ad990
      t=4193622 START seq=4 cmd=0x5632b82906a0 finishEv=0x56328e89cce0
      t=4497991 SUSPEND seq=4 cmd=0x5632b82906a0 finishEv=0x56328e89cce0

FlashChip ch=13 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5632b8290920 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8395459
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=644378 START seq=2 cmd=0x5632b3ee0b70 finishEv=0x56328e9f5660
      t=722398 FINISH seq=2 cmd=0x5632b3ee0b70 finishEv=0x56328e9f5660
      t=1968840 START seq=3 cmd=0x5632b3ed78f0 finishEv=0x56328e6d0b10
      t=3183840 FINISH seq=3 cmd=0x5632b3ed78f0 finishEv=0x56328e6d0b10
      t=4498281 START seq=4 cmd=0x5632b8290a60 finishEv=0x56328e7cde60
      t=4576301 FINISH seq=4 cmd=0x5632b8290a60 finishEv=0x56328e7cde60
      t=4640707 START seq=5 cmd=0x5632b3ee0b70 finishEv=0x56328e951b20
      t=5855707 FINISH seq=5 cmd=0x5632b3ee0b70 finishEv=0x56328e951b20
      t=7180459 START seq=6 cmd=0x5632b8290920 finishEv=0x56328e5705f0
      t=7191643 SUSPEND seq=6 cmd=0x5632b8290920 finishEv=0x56328e5705f0

FlashChip ch=13 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5632b3ed2c80 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5414102
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x5632b828e3d0 finishEv=0x56328eb482c0
      t=225568 FINISH seq=1 cmd=0x5632b828e3d0 finishEv=0x56328eb482c0
      t=334888 START seq=2 cmd=0x5632b82925b0 finishEv=0x56328e8a95b0
      t=412908 FINISH seq=2 cmd=0x5632b82925b0 finishEv=0x56328e8a95b0
      t=1659350 START seq=3 cmd=0x5632b3ed78a0 finishEv=0x56328e63fa70
      t=2874350 FINISH seq=3 cmd=0x5632b3ed78a0 finishEv=0x56328e63fa70
      t=4199102 START seq=4 cmd=0x5632b3ed2c80 finishEv=0x56328e73c880
      t=4519481 SUSPEND seq=4 cmd=0x5632b3ed2c80 finishEv=0x56328e73c880

FlashChip ch=14 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5632b8290a60 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8405409
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=619138 START seq=2 cmd=0x5632b8290830 finishEv=0x56328e7e6250
      t=697158 FINISH seq=2 cmd=0x5632b8290830 finishEv=0x56328e7e6250
      t=1943600 START seq=3 cmd=0x5632b828e420 finishEv=0x56328e6d0bd0
      t=3158600 FINISH seq=3 cmd=0x5632b828e420 finishEv=0x56328e6d0bd0
      t=4458041 START seq=4 cmd=0x5632b82909c0 finishEv=0x56328ea0def0
      t=4536061 FINISH seq=4 cmd=0x5632b82909c0 finishEv=0x56328ea0def0
      t=4650657 START seq=5 cmd=0x5632b3edbba0 finishEv=0x56328e987f50
      t=5865657 FINISH seq=5 cmd=0x5632b3edbba0 finishEv=0x56328e987f50
      t=7190409 START seq=6 cmd=0x5632b8290a60 finishEv=0x56328e8fc500
      t=7193575 SUSPEND seq=6 cmd=0x5632b8290a60 finishEv=0x56328e8fc500

FlashChip ch=14 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5632b3ed78a0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5418862
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x5632b3ed41e0 finishEv=0x56328e9456b0
      t=240568 FINISH seq=1 cmd=0x5632b3ed41e0 finishEv=0x56328e9456b0
      t=339648 START seq=2 cmd=0x5632b3ed41e0 finishEv=0x56328eae7d80
      t=417668 FINISH seq=2 cmd=0x5632b3ed41e0 finishEv=0x56328eae7d80
      t=1664110 START seq=3 cmd=0x5632b3eebc60 finishEv=0x56328e7f3330
      t=2879110 FINISH seq=3 cmd=0x5632b3eebc60 finishEv=0x56328e7f3330
      t=4203862 START seq=4 cmd=0x5632b3ed78a0 finishEv=0x56328e7e72d0
      t=4529431 SUSPEND seq=4 cmd=0x5632b3ed78a0 finishEv=0x56328e7e72d0

FlashChip ch=15 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5632b41cda30 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=6987263
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=520348 START seq=7 cmd=0x5632b828e420 finishEv=0x56328e761930
      t=583368 FINISH seq=7 cmd=0x5632b828e420 finishEv=0x56328e761930
      t=697879 START seq=8 cmd=0x5632b82909c0 finishEv=0x56328e70c1e0
      t=1912879 FINISH seq=8 cmd=0x5632b82909c0 finishEv=0x56328e70c1e0
      t=3138770 START seq=9 cmd=0x5632b8290790 finishEv=0x56328e657880
      t=3216790 FINISH seq=9 cmd=0x5632b8290790 finishEv=0x56328e657880
      t=3237631 START seq=10 cmd=0x5632b3ed7440 finishEv=0x56328e664090
      t=4452631 FINISH seq=10 cmd=0x5632b3ed7440 finishEv=0x56328e664090
      t=5772263 START seq=11 cmd=0x5632b41cda30 finishEv=0x56328e99a670
      t=5822812 SUSPEND seq=11 cmd=0x5632b41cda30 finishEv=0x56328e99a670

FlashChip ch=15 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5632b828be60 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=4094471
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=78758 START seq=1 cmd=0x5632b828e6a0 finishEv=0x56328eb0c390
      t=156778 FINISH seq=1 cmd=0x5632b828e6a0 finishEv=0x56328eb0c390
      t=240858 START seq=2 cmd=0x5632b828e6a0 finishEv=0x56328e626b40
      t=318878 FINISH seq=2 cmd=0x5632b828e6a0 finishEv=0x56328e626b40
      t=428269 START seq=3 cmd=0x5632b82906f0 finishEv=0x56328e713230
      t=1643269 FINISH seq=3 cmd=0x5632b82906f0 finishEv=0x56328e713230
      t=2879471 START seq=4 cmd=0x5632b828be60 finishEv=0x56328e6a5670
      t=2879471 SUSPEND seq=4 cmd=0x5632b828be60 finishEv=0x56328e6a5670


### H1 PHY outstanding die dump (sim_time=8600000001000)

unmatched_finish_events=0

FlashChip ch=0 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5579aa74e920 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3308590
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x5579aa748270 finishEv=0x557980d56a40
      t=585968 FINISH seq=1 cmd=0x5579aa748270 finishEv=0x557980d56a40
      t=680288 START seq=2 cmd=0x5579aa74e920 finishEv=0x5579997bea30
      t=758308 FINISH seq=2 cmd=0x5579aa74e920 finishEv=0x5579997bea30
      t=2093590 START seq=3 cmd=0x5579aa74e920 finishEv=0x557980a87380
      t=2883870 SUSPEND seq=3 cmd=0x5579aa74e920 finishEv=0x557980a87380

FlashChip ch=0 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5579aa7482c0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8383695
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=695578 START seq=2 cmd=0x5579aa74cc90 finishEv=0x557980aa3840
      t=773598 FINISH seq=2 cmd=0x5579aa74cc90 finishEv=0x557980aa3840
      t=2104191 START seq=3 cmd=0x5579aa74cd80 finishEv=0x557980e3c280
      t=3319191 FINISH seq=3 cmd=0x5579aa74cd80 finishEv=0x557980e3c280
      t=4545082 START seq=4 cmd=0x5579aa74cbf0 finishEv=0x557980a9db10
      t=4608102 FINISH seq=4 cmd=0x5579aa74cbf0 finishEv=0x557980a9db10
      t=4628943 START seq=5 cmd=0x5579aa74cb50 finishEv=0x557980ecd7a0
      t=5843943 FINISH seq=5 cmd=0x5579aa74cb50 finishEv=0x557980ecd7a0
      t=7168695 START seq=6 cmd=0x5579aa7482c0 finishEv=0x557980ddb2c0
      t=7208284 SUSPEND seq=6 cmd=0x5579aa7482c0 finishEv=0x557980ddb2c0

FlashChip ch=1 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5579aa748270 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3329431
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x5579aa74e920 finishEv=0x557980cfc260
      t=585968 FINISH seq=1 cmd=0x5579aa74e920 finishEv=0x557980cfc260
      t=695288 START seq=2 cmd=0x5579aa74e8d0 finishEv=0x557980a6d3d0
      t=773308 FINISH seq=2 cmd=0x5579aa74e8d0 finishEv=0x557980a6d3d0
      t=2114431 START seq=3 cmd=0x5579aa748270 finishEv=0x557980b617d0
      t=3138480 SUSPEND seq=3 cmd=0x5579aa748270 finishEv=0x557980b617d0

FlashChip ch=1 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5579a6395ba0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8406919
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=680578 START seq=2 cmd=0x5579aa748270 finishEv=0x557980f2e640
      t=758598 FINISH seq=2 cmd=0x5579aa748270 finishEv=0x557980f2e640
      t=2005040 START seq=3 cmd=0x5579aa74cdd0 finishEv=0x557980e6dd40
      t=3220040 FINISH seq=3 cmd=0x5579aa74cdd0 finishEv=0x557980e6dd40
      t=4553306 START seq=4 cmd=0x5579aa74cc90 finishEv=0x557980abbb70
      t=4631326 FINISH seq=4 cmd=0x5579aa74cc90 finishEv=0x557980abbb70
      t=4652167 START seq=5 cmd=0x5579aa74cd30 finishEv=0x557980e6dd40
      t=5867167 FINISH seq=5 cmd=0x5579aa74cd30 finishEv=0x557980e6dd40
      t=7191919 START seq=6 cmd=0x5579a6395ba0 finishEv=0x557980cfc260
      t=7208284 SUSPEND seq=6 cmd=0x5579a6395ba0 finishEv=0x557980cfc260

FlashChip ch=2 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5579a63917b0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5579a63a5c10 finishEv=0x557980b8fd70
      t=319598 FINISH seq=4 cmd=0x5579a63a5c10 finishEv=0x557980b8fd70
      t=340368 START seq=5 cmd=0x5579a63a5c10 finishEv=0x557980a42940
      t=403388 FINISH seq=5 cmd=0x5579a63a5c10 finishEv=0x557980a42940
      t=424158 START seq=6 cmd=0x5579aa74e920 finishEv=0x557980b5f670
      t=487178 FINISH seq=6 cmd=0x5579aa74e920 finishEv=0x557980b5f670
      t=606738 START seq=7 cmd=0x5579aa74cd80 finishEv=0x557980a9db10
      t=684758 FINISH seq=7 cmd=0x5579aa74cd80 finishEv=0x557980a9db10
      t=814629 START seq=8 cmd=0x5579a63917b0 finishEv=0x557980e7ef60
      t=1643269 SUSPEND seq=8 cmd=0x5579a63917b0 finishEv=0x557980e7ef60

FlashChip ch=3 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5579aa74a9c0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2034749
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5579aa74e920 finishEv=0x557980fcc600
      t=319598 FINISH seq=4 cmd=0x5579aa74e920 finishEv=0x557980fcc600
      t=340368 START seq=5 cmd=0x5579aa74ca60 finishEv=0x557980c9b420
      t=403388 FINISH seq=5 cmd=0x5579aa74ca60 finishEv=0x557980c9b420
      t=424158 START seq=6 cmd=0x5579aa74e880 finishEv=0x557980e36550
      t=487178 FINISH seq=6 cmd=0x5579aa74e880 finishEv=0x557980e36550
      t=606738 START seq=7 cmd=0x5579a639a140 finishEv=0x557980e23eb0
      t=684758 FINISH seq=7 cmd=0x5579a639a140 finishEv=0x557980e23eb0
      t=819749 START seq=8 cmd=0x5579aa74a9c0 finishEv=0x557980f16290
      t=1648749 SUSPEND seq=8 cmd=0x5579aa74a9c0 finishEv=0x557980f16290

FlashChip ch=4 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5579a639fab0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5579aa74a6a0 finishEv=0x557980ee4ed0
      t=319598 FINISH seq=4 cmd=0x5579aa74a6a0 finishEv=0x557980ee4ed0
      t=340368 START seq=5 cmd=0x5579aa74cab0 finishEv=0x557980f411e0
      t=403388 FINISH seq=5 cmd=0x5579aa74cab0 finishEv=0x557980f411e0
      t=424158 START seq=6 cmd=0x5579aa74a830 finishEv=0x557980f10560
      t=487178 FINISH seq=6 cmd=0x5579aa74a830 finishEv=0x557980f10560
      t=606738 START seq=7 cmd=0x5579aa74a9c0 finishEv=0x5579a1ddd540
      t=684758 FINISH seq=7 cmd=0x5579aa74a9c0 finishEv=0x5579a1ddd540
      t=814629 START seq=8 cmd=0x5579a639fab0 finishEv=0x557980bb4be0
      t=1653509 SUSPEND seq=8 cmd=0x5579a639fab0 finishEv=0x557980bb4be0

FlashChip ch=4 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5579a639a140 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10973637
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=3354671 START seq=4 cmd=0x5579aa74cce0 finishEv=0x557980e1e120
      t=3432691 FINISH seq=4 cmd=0x5579aa74cce0 finishEv=0x557980e1e120
      t=4679133 START seq=5 cmd=0x5579aa74a970 finishEv=0x557980ac18a0
      t=5894133 FINISH seq=5 cmd=0x5579aa74a970 finishEv=0x557980ac18a0
      t=7218885 START seq=6 cmd=0x5579a639a140 finishEv=0x557980ceea30
      t=8433885 FINISH seq=6 cmd=0x5579a639a140 finishEv=0x557980ceea30
      t=8434175 START seq=7 cmd=0x5579a639a140 finishEv=0x55798100f340
      t=8512195 FINISH seq=7 cmd=0x5579a639a140 finishEv=0x55798100f340
      t=9758637 START seq=8 cmd=0x5579a639a140 finishEv=0x557980aa9570
      t=9870403 SUSPEND seq=8 cmd=0x5579a639a140 finishEv=0x557980aa9570

FlashChip ch=5 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5579aa74cc40 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2004389
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5579aa74cba0 finishEv=0x557980bebd10
      t=319598 FINISH seq=4 cmd=0x5579aa74cba0 finishEv=0x557980bebd10
      t=340368 START seq=5 cmd=0x5579aa74cb00 finishEv=0x557980aebc70
      t=403388 FINISH seq=5 cmd=0x5579aa74cb00 finishEv=0x557980aebc70
      t=424158 START seq=6 cmd=0x5579a639fab0 finishEv=0x557980e85ad0
      t=487178 FINISH seq=6 cmd=0x5579a639fab0 finishEv=0x557980e85ad0
      t=581498 START seq=7 cmd=0x5579aa74cd30 finishEv=0x557980a12380
      t=659518 FINISH seq=7 cmd=0x5579aa74cd30 finishEv=0x557980a12380
      t=789389 START seq=8 cmd=0x5579aa74cc40 finishEv=0x557980daab00
      t=1658269 SUSPEND seq=8 cmd=0x5579aa74cc40 finishEv=0x557980daab00

FlashChip ch=5 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5579aa74a740 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10933397
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4555032 START seq=4 cmd=0x5579a63a5c10 finishEv=0x557980a911c0
      t=4618052 FINISH seq=4 cmd=0x5579a63a5c10 finishEv=0x557980a911c0
      t=4638893 START seq=5 cmd=0x5579a6391490 finishEv=0x557980c9b420
      t=5853893 FINISH seq=5 cmd=0x5579a6391490 finishEv=0x557980c9b420
      t=7178645 START seq=6 cmd=0x5579aa74a740 finishEv=0x557980e41f50
      t=8393645 FINISH seq=6 cmd=0x5579aa74a740 finishEv=0x557980e41f50
      t=9619536 START seq=7 cmd=0x5579aa74a740 finishEv=0x557980e41f50
      t=9697556 FINISH seq=7 cmd=0x5579aa74a740 finishEv=0x557980e41f50
      t=9718397 START seq=8 cmd=0x5579aa74a740 finishEv=0x557980c14a00
      t=9870403 SUSPEND seq=8 cmd=0x5579aa74a740 finishEv=0x557980c14a00

FlashChip ch=6 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5579aa74a830 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2025520
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5579aa74cbf0 finishEv=0x557980cb22f0
      t=319598 FINISH seq=4 cmd=0x5579aa74cbf0 finishEv=0x557980cb22f0
      t=340368 START seq=5 cmd=0x5579aa74e7e0 finishEv=0x557980b472c0
      t=403388 FINISH seq=5 cmd=0x5579aa74e7e0 finishEv=0x557980b472c0
      t=424158 START seq=6 cmd=0x5579aa748220 finishEv=0x557980ec7a70
      t=487178 FINISH seq=6 cmd=0x5579aa748220 finishEv=0x557980ec7a70
      t=606738 START seq=7 cmd=0x5579a639fab0 finishEv=0x557980b1c950
      t=684758 FINISH seq=7 cmd=0x5579a639fab0 finishEv=0x557980b1c950
      t=810520 START seq=8 cmd=0x5579aa74a830 finishEv=0x557980e23eb0
      t=1912879 SUSPEND seq=8 cmd=0x5579aa74a830 finishEv=0x557980e23eb0

FlashChip ch=6 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5579aa74cbf0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7077768
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x5579a63a5c10 finishEv=0x557980aec270
      t=685048 FINISH seq=7 cmd=0x5579a63a5c10 finishEv=0x557980aec270
      t=789679 START seq=8 cmd=0x5579aa74cbf0 finishEv=0x557980a56200
      t=2004679 FINISH seq=8 cmd=0x5579aa74cbf0 finishEv=0x557980a56200
      t=3239155 START seq=9 cmd=0x5579aa74cb50 finishEv=0x557980ecd7a0
      t=3302175 FINISH seq=9 cmd=0x5579aa74cb50 finishEv=0x557980ecd7a0
      t=3323016 START seq=10 cmd=0x5579a6391490 finishEv=0x557980aebc70
      t=4538016 FINISH seq=10 cmd=0x5579a6391490 finishEv=0x557980aebc70
      t=5862768 START seq=11 cmd=0x5579aa74cbf0 finishEv=0x557980abbb70
      t=5862768 SUSPEND seq=11 cmd=0x5579aa74cbf0 finishEv=0x557980abbb70

FlashChip ch=7 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5579a63913a0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7044233
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=597438 START seq=7 cmd=0x5579aa74cdd0 finishEv=0x557980e6c9c0
      t=660458 FINISH seq=7 cmd=0x5579aa74cdd0 finishEv=0x557980e6c9c0
      t=769849 START seq=8 cmd=0x5579aa74a7e0 finishEv=0x55798100cb20
      t=1984849 FINISH seq=8 cmd=0x5579aa74a7e0 finishEv=0x55798100cb20
      t=3205620 START seq=9 cmd=0x5579aa7482c0 finishEv=0x557980d07f60
      t=3283640 FINISH seq=9 cmd=0x5579aa7482c0 finishEv=0x557980d07f60
      t=3304481 START seq=10 cmd=0x5579a63918f0 finishEv=0x557980eb5b70
      t=4519481 FINISH seq=10 cmd=0x5579a63918f0 finishEv=0x557980eb5b70
      t=5829233 START seq=11 cmd=0x5579a63913a0 finishEv=0x557980d5c260
      t=5858582 SUSPEND seq=11 cmd=0x5579a63913a0 finishEv=0x557980d5c260

FlashChip ch=8 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5579aa74cd80 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7054183
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x5579aa74a970 finishEv=0x557980e84cf0
      t=670048 FINISH seq=7 cmd=0x5579aa74a970 finishEv=0x557980e84cf0
      t=774679 START seq=8 cmd=0x5579aa74cdd0 finishEv=0x557980d07f60
      t=1989679 FINISH seq=8 cmd=0x5579aa74cdd0 finishEv=0x557980d07f60
      t=3215570 START seq=9 cmd=0x5579a6391490 finishEv=0x557980a9db10
      t=3293590 FINISH seq=9 cmd=0x5579a6391490 finishEv=0x557980a9db10
      t=3314431 START seq=10 cmd=0x5579aa7482c0 finishEv=0x557980ecd7a0
      t=4529431 FINISH seq=10 cmd=0x5579aa7482c0 finishEv=0x557980ecd7a0
      t=5839183 START seq=11 cmd=0x5579aa74cd80 finishEv=0x557980af1fa0
      t=5865657 SUSPEND seq=11 cmd=0x5579aa74cd80 finishEv=0x557980af1fa0

FlashChip ch=9 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5579aa74cb00 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7069254
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=596788 START seq=7 cmd=0x5579aa74cc40 finishEv=0x557980eb5b70
      t=674808 FINISH seq=7 cmd=0x5579aa74cc40 finishEv=0x557980eb5b70
      t=784199 START seq=8 cmd=0x5579aa74cb50 finishEv=0x557980a9db10
      t=1999199 FINISH seq=8 cmd=0x5579aa74cb50 finishEv=0x557980a9db10
      t=3225090 START seq=9 cmd=0x5579a6395ba0 finishEv=0x557980da4d70
      t=3303110 FINISH seq=9 cmd=0x5579a6395ba0 finishEv=0x557980da4d70
      t=3323951 START seq=10 cmd=0x5579aa74cb50 finishEv=0x557980f8a110
      t=4538951 FINISH seq=10 cmd=0x5579aa74cb50 finishEv=0x557980f8a110
      t=5854254 START seq=11 cmd=0x5579aa74cb00 finishEv=0x557980aa3840
      t=5867167 SUSPEND seq=11 cmd=0x5579aa74cb00 finishEv=0x557980aa3840

FlashChip ch=10 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5579aa748220 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8404175
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=705528 START seq=2 cmd=0x5579a63917b0 finishEv=0x557980b617d0
      t=783548 FINISH seq=2 cmd=0x5579a63917b0 finishEv=0x557980b617d0
      t=2109671 START seq=3 cmd=0x5579aa74cc90 finishEv=0x557980a56200
      t=3324671 FINISH seq=3 cmd=0x5579aa74cc90 finishEv=0x557980a56200
      t=3329721 START seq=4 cmd=0x5579aa74aa10 finishEv=0x557980c158a0
      t=3392741 FINISH seq=4 cmd=0x5579aa74aa10 finishEv=0x557980c158a0
      t=4643582 START seq=5 cmd=0x5579aa74cdd0 finishEv=0x557980ef81d0
      t=5858582 FINISH seq=5 cmd=0x5579aa74cdd0 finishEv=0x557980ef81d0
      t=7189175 START seq=6 cmd=0x5579aa748220 finishEv=0x557980ac18a0
      t=7199776 SUSPEND seq=6 cmd=0x5579aa748220 finishEv=0x557980ac18a0

FlashChip ch=10 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5579a6391490 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10954528
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4544721 START seq=4 cmd=0x5579a6395ba0 finishEv=0x557980cfc260
      t=4622741 FINISH seq=4 cmd=0x5579a6395ba0 finishEv=0x557980cfc260
      t=4654183 START seq=5 cmd=0x5579aa74cc90 finishEv=0x557980aa9570
      t=5869183 FINISH seq=5 cmd=0x5579aa74cc90 finishEv=0x557980aa9570
      t=7199776 START seq=6 cmd=0x5579a6391490 finishEv=0x55798100f340
      t=8414776 FINISH seq=6 cmd=0x5579a6391490 finishEv=0x55798100f340
      t=9640667 START seq=7 cmd=0x5579a6391490 finishEv=0x557980d5d220
      t=9718687 FINISH seq=7 cmd=0x5579a6391490 finishEv=0x557980d5d220
      t=9739528 START seq=8 cmd=0x5579a6391490 finishEv=0x557980b9b7d0
      t=9870403 SUSPEND seq=8 cmd=0x5579a6391490 finishEv=0x557980b9b7d0

FlashChip ch=11 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5579aa74e8d0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8388455
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=685048 START seq=2 cmd=0x5579aa74cb50 finishEv=0x557980e54670
      t=763068 FINISH seq=2 cmd=0x5579aa74cb50 finishEv=0x557980e54670
      t=2113420 START seq=3 cmd=0x5579a63a5c10 finishEv=0x557980e1e120
      t=3328420 FINISH seq=3 cmd=0x5579a63a5c10 finishEv=0x557980e1e120
      t=3329071 START seq=4 cmd=0x5579a639a140 finishEv=0x557980aa5400
      t=3407091 FINISH seq=4 cmd=0x5579a639a140 finishEv=0x557980aa5400
      t=4653823 START seq=5 cmd=0x5579aa74a740 finishEv=0x55798100f340
      t=5868823 FINISH seq=5 cmd=0x5579aa74a740 finishEv=0x55798100f340
      t=7173455 START seq=6 cmd=0x5579aa74e8d0 finishEv=0x557980dce3b0
      t=7184568 SUSPEND seq=6 cmd=0x5579aa74e8d0 finishEv=0x557980dce3b0

FlashChip ch=11 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5579aa74a790 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=11050306
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4554962 START seq=4 cmd=0x5579aa74a790 finishEv=0x557980c15960
      t=4632982 FINISH seq=4 cmd=0x5579aa74a790 finishEv=0x557980c15960
      t=4664424 START seq=5 cmd=0x5579a63a5c10 finishEv=0x557980b1e510
      t=5879424 FINISH seq=5 cmd=0x5579a63a5c10 finishEv=0x557980b1e510
      t=7295554 START seq=6 cmd=0x5579aa74a790 finishEv=0x557980b4cf90
      t=8510554 FINISH seq=6 cmd=0x5579aa74a790 finishEv=0x557980b4cf90
      t=9736445 START seq=7 cmd=0x5579aa74a790 finishEv=0x557980d98480
      t=9814465 FINISH seq=7 cmd=0x5579aa74a790 finishEv=0x557980d98480
      t=9835306 START seq=8 cmd=0x5579aa74a790 finishEv=0x557980e117f0
      t=9870403 SUSPEND seq=8 cmd=0x5579aa74a790 finishEv=0x557980e117f0

FlashChip ch=12 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5579a63913f0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8358969
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=600899 START seq=2 cmd=0x5579a6391850 finishEv=0x557980c820d0
      t=678919 FINISH seq=2 cmd=0x5579a6391850 finishEv=0x557980c820d0
      t=1925361 START seq=3 cmd=0x5579aa74cd30 finishEv=0x557980bc21f0
      t=3140361 FINISH seq=3 cmd=0x5579aa74cd30 finishEv=0x557980bc21f0
      t=4454802 START seq=4 cmd=0x5579aa74cb00 finishEv=0x557980e1e120
      t=4532822 FINISH seq=4 cmd=0x5579aa74cb00 finishEv=0x557980e1e120
      t=4619217 START seq=5 cmd=0x5579aa7482c0 finishEv=0x557980bb4ee0
      t=5834217 FINISH seq=5 cmd=0x5579aa7482c0 finishEv=0x557980bb4ee0
      t=7143969 START seq=6 cmd=0x5579a63913f0 finishEv=0x557980b06000
      t=7189175 SUSPEND seq=6 cmd=0x5579a63913f0 finishEv=0x557980b06000

FlashChip ch=12 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5579a6381a10 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5408622
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=167308 START seq=1 cmd=0x5579aa74a790 finishEv=0x557980b472c0
      t=245328 FINISH seq=1 cmd=0x5579aa74a790 finishEv=0x557980b472c0
      t=344408 START seq=2 cmd=0x5579aa74a790 finishEv=0x557980dd5590
      t=422428 FINISH seq=2 cmd=0x5579aa74a790 finishEv=0x557980dd5590
      t=1668870 START seq=3 cmd=0x5579a638cc80 finishEv=0x557980b2e990
      t=2883870 FINISH seq=3 cmd=0x5579a638cc80 finishEv=0x557980b2e990
      t=4193622 START seq=4 cmd=0x5579a6381a10 finishEv=0x557980d2cb40
      t=4497991 SUSPEND seq=4 cmd=0x5579a6381a10 finishEv=0x557980d2cb40

FlashChip ch=13 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5579aa74cc90 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8395459
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=644378 START seq=2 cmd=0x5579a639ab70 finishEv=0x557980eaf660
      t=722398 FINISH seq=2 cmd=0x5579a639ab70 finishEv=0x557980eaf660
      t=1968840 START seq=3 cmd=0x5579a63918f0 finishEv=0x557980f8a110
      t=3183840 FINISH seq=3 cmd=0x5579a63918f0 finishEv=0x557980f8a110
      t=4498281 START seq=4 cmd=0x5579aa74cdd0 finishEv=0x557980eb53f0
      t=4576301 FINISH seq=4 cmd=0x5579aa74cdd0 finishEv=0x557980eb53f0
      t=4640707 START seq=5 cmd=0x5579a639ab70 finishEv=0x557980a911c0
      t=5855707 FINISH seq=5 cmd=0x5579a639ab70 finishEv=0x557980a911c0
      t=7180459 START seq=6 cmd=0x5579aa74cc90 finishEv=0x557980a2a5f0
      t=7191643 SUSPEND seq=6 cmd=0x5579aa74cc90 finishEv=0x557980a2a5f0

FlashChip ch=13 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5579a638cc80 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5414102
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x5579aa74a740 finishEv=0x557980bc71a0
      t=225568 FINISH seq=1 cmd=0x5579aa74a740 finishEv=0x557980bc71a0
      t=334888 START seq=2 cmd=0x5579aa74e920 finishEv=0x557980cfc260
      t=412908 FINISH seq=2 cmd=0x5579aa74e920 finishEv=0x557980cfc260
      t=1659350 START seq=3 cmd=0x5579a63918a0 finishEv=0x557980d5d220
      t=2874350 FINISH seq=3 cmd=0x5579a63918a0 finishEv=0x557980d5d220
      t=4199102 START seq=4 cmd=0x5579a638cc80 finishEv=0x557980bf6880
      t=4519481 SUSPEND seq=4 cmd=0x5579a638cc80 finishEv=0x557980bf6880

FlashChip ch=14 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5579aa74cdd0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8405409
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=619138 START seq=2 cmd=0x5579aa74cba0 finishEv=0x557980ecd7a0
      t=697158 FINISH seq=2 cmd=0x5579aa74cba0 finishEv=0x557980ecd7a0
      t=1943600 START seq=3 cmd=0x5579aa74a790 finishEv=0x557980dcf910
      t=3158600 FINISH seq=3 cmd=0x5579aa74a790 finishEv=0x557980dcf910
      t=4458041 START seq=4 cmd=0x5579aa74cd30 finishEv=0x557980bc21f0
      t=4536061 FINISH seq=4 cmd=0x5579aa74cd30 finishEv=0x557980bc21f0
      t=4650657 START seq=5 cmd=0x5579a6395ba0 finishEv=0x557980e41f50
      t=5865657 FINISH seq=5 cmd=0x5579a6395ba0 finishEv=0x557980e41f50
      t=7190409 START seq=6 cmd=0x5579aa74cdd0 finishEv=0x557980d55660
      t=7193575 SUSPEND seq=6 cmd=0x5579aa74cdd0 finishEv=0x557980d55660

FlashChip ch=14 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5579a63918a0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5418862
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x5579a638e1e0 finishEv=0x557980b779a0
      t=240568 FINISH seq=1 cmd=0x5579a638e1e0 finishEv=0x557980b779a0
      t=339648 START seq=2 cmd=0x5579a638e1e0 finishEv=0x557980a3de70
      t=417668 FINISH seq=2 cmd=0x5579a638e1e0 finishEv=0x557980a3de70
      t=1664110 START seq=3 cmd=0x5579a63a5c60 finishEv=0x557980f6b0a0
      t=2879110 FINISH seq=3 cmd=0x5579a63a5c60 finishEv=0x557980f6b0a0
      t=4203862 START seq=4 cmd=0x5579a63918a0 finishEv=0x557980a6d3d0
      t=4529431 SUSPEND seq=4 cmd=0x5579a63918a0 finishEv=0x557980a6d3d0

FlashChip ch=15 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55798f8f2a70 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=6987263
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=520348 START seq=7 cmd=0x5579aa74a790 finishEv=0x557980aec270
      t=583368 FINISH seq=7 cmd=0x5579aa74a790 finishEv=0x557980aec270
      t=697879 START seq=8 cmd=0x5579aa74cd30 finishEv=0x557980ddb2c0
      t=1912879 FINISH seq=8 cmd=0x5579aa74cd30 finishEv=0x557980ddb2c0
      t=3138770 START seq=9 cmd=0x5579aa74cb00 finishEv=0x557980aa5400
      t=3216790 FINISH seq=9 cmd=0x5579aa74cb00 finishEv=0x557980aa5400
      t=3237631 START seq=10 cmd=0x5579a6391440 finishEv=0x557980f5fb80
      t=4452631 FINISH seq=10 cmd=0x5579a6391440 finishEv=0x557980f5fb80
      t=5772263 START seq=11 cmd=0x55798f8f2a70 finishEv=0x557980c158a0
      t=5822812 SUSPEND seq=11 cmd=0x55798f8f2a70 finishEv=0x557980c158a0

FlashChip ch=15 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5579aa74ca10 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=4094471
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=78758 START seq=1 cmd=0x5579aa74aa10 finishEv=0x557980cb22f0
      t=156778 FINISH seq=1 cmd=0x5579aa74aa10 finishEv=0x557980cb22f0
      t=240858 START seq=2 cmd=0x5579aa74aa10 finishEv=0x557980aebc70
      t=318878 FINISH seq=2 cmd=0x5579aa74aa10 finishEv=0x557980aebc70
      t=428269 START seq=3 cmd=0x5579aa74ca60 finishEv=0x557980bebd10
      t=1643269 FINISH seq=3 cmd=0x5579aa74ca60 finishEv=0x557980bebd10
      t=2879471 START seq=4 cmd=0x5579aa74ca10 finishEv=0x557980ce2f70
      t=2879471 SUSPEND seq=4 cmd=0x5579aa74ca10 finishEv=0x557980ce2f70


### H1 PHY outstanding die dump (sim_time=8600000001000)

unmatched_finish_events=0

FlashChip ch=0 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5596ef5e4920 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3308590
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x5596ef5de270 finishEv=0x5596c5beca40
      t=585968 FINISH seq=1 cmd=0x5596ef5de270 finishEv=0x5596c5beca40
      t=680288 START seq=2 cmd=0x5596ef5e4920 finishEv=0x5596de654a30
      t=758308 FINISH seq=2 cmd=0x5596ef5e4920 finishEv=0x5596de654a30
      t=2093590 START seq=3 cmd=0x5596ef5e4920 finishEv=0x5596c591d380
      t=2883870 SUSPEND seq=3 cmd=0x5596ef5e4920 finishEv=0x5596c591d380

FlashChip ch=0 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5596ef5de2c0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8383695
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=695578 START seq=2 cmd=0x5596ef5e2c90 finishEv=0x5596c5939840
      t=773598 FINISH seq=2 cmd=0x5596ef5e2c90 finishEv=0x5596c5939840
      t=2104191 START seq=3 cmd=0x5596ef5e2d80 finishEv=0x5596c5cd2280
      t=3319191 FINISH seq=3 cmd=0x5596ef5e2d80 finishEv=0x5596c5cd2280
      t=4545082 START seq=4 cmd=0x5596ef5e2bf0 finishEv=0x5596c5933b10
      t=4608102 FINISH seq=4 cmd=0x5596ef5e2bf0 finishEv=0x5596c5933b10
      t=4628943 START seq=5 cmd=0x5596ef5e2b50 finishEv=0x5596c5d637a0
      t=5843943 FINISH seq=5 cmd=0x5596ef5e2b50 finishEv=0x5596c5d637a0
      t=7168695 START seq=6 cmd=0x5596ef5de2c0 finishEv=0x5596c5c712c0
      t=7208284 SUSPEND seq=6 cmd=0x5596ef5de2c0 finishEv=0x5596c5c712c0

FlashChip ch=1 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5596ef5de270 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3329431
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x5596ef5e4920 finishEv=0x5596c5b92260
      t=585968 FINISH seq=1 cmd=0x5596ef5e4920 finishEv=0x5596c5b92260
      t=695288 START seq=2 cmd=0x5596ef5e48d0 finishEv=0x5596c59033d0
      t=773308 FINISH seq=2 cmd=0x5596ef5e48d0 finishEv=0x5596c59033d0
      t=2114431 START seq=3 cmd=0x5596ef5de270 finishEv=0x5596c59f77d0
      t=3138480 SUSPEND seq=3 cmd=0x5596ef5de270 finishEv=0x5596c59f77d0

FlashChip ch=1 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5596eb22bba0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8406919
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=680578 START seq=2 cmd=0x5596ef5de270 finishEv=0x5596c5dc4640
      t=758598 FINISH seq=2 cmd=0x5596ef5de270 finishEv=0x5596c5dc4640
      t=2005040 START seq=3 cmd=0x5596ef5e2dd0 finishEv=0x5596c5d03d40
      t=3220040 FINISH seq=3 cmd=0x5596ef5e2dd0 finishEv=0x5596c5d03d40
      t=4553306 START seq=4 cmd=0x5596ef5e2c90 finishEv=0x5596c5951b70
      t=4631326 FINISH seq=4 cmd=0x5596ef5e2c90 finishEv=0x5596c5951b70
      t=4652167 START seq=5 cmd=0x5596ef5e2d30 finishEv=0x5596c5d03d40
      t=5867167 FINISH seq=5 cmd=0x5596ef5e2d30 finishEv=0x5596c5d03d40
      t=7191919 START seq=6 cmd=0x5596eb22bba0 finishEv=0x5596c5b92260
      t=7208284 SUSPEND seq=6 cmd=0x5596eb22bba0 finishEv=0x5596c5b92260

FlashChip ch=2 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5596eb2277b0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5596eb23bc10 finishEv=0x5596c5a25d70
      t=319598 FINISH seq=4 cmd=0x5596eb23bc10 finishEv=0x5596c5a25d70
      t=340368 START seq=5 cmd=0x5596eb23bc10 finishEv=0x5596c58d8940
      t=403388 FINISH seq=5 cmd=0x5596eb23bc10 finishEv=0x5596c58d8940
      t=424158 START seq=6 cmd=0x5596ef5e4920 finishEv=0x5596c59f5670
      t=487178 FINISH seq=6 cmd=0x5596ef5e4920 finishEv=0x5596c59f5670
      t=606738 START seq=7 cmd=0x5596ef5e2d80 finishEv=0x5596c5933b10
      t=684758 FINISH seq=7 cmd=0x5596ef5e2d80 finishEv=0x5596c5933b10
      t=814629 START seq=8 cmd=0x5596eb2277b0 finishEv=0x5596c5d14f60
      t=1643269 SUSPEND seq=8 cmd=0x5596eb2277b0 finishEv=0x5596c5d14f60

FlashChip ch=3 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5596ef5e09c0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2034749
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5596ef5e4920 finishEv=0x5596c5e62600
      t=319598 FINISH seq=4 cmd=0x5596ef5e4920 finishEv=0x5596c5e62600
      t=340368 START seq=5 cmd=0x5596ef5e2a60 finishEv=0x5596c5b31420
      t=403388 FINISH seq=5 cmd=0x5596ef5e2a60 finishEv=0x5596c5b31420
      t=424158 START seq=6 cmd=0x5596ef5e4880 finishEv=0x5596c5ccc550
      t=487178 FINISH seq=6 cmd=0x5596ef5e4880 finishEv=0x5596c5ccc550
      t=606738 START seq=7 cmd=0x5596eb230140 finishEv=0x5596c5cb9eb0
      t=684758 FINISH seq=7 cmd=0x5596eb230140 finishEv=0x5596c5cb9eb0
      t=819749 START seq=8 cmd=0x5596ef5e09c0 finishEv=0x5596c5dac290
      t=1648749 SUSPEND seq=8 cmd=0x5596ef5e09c0 finishEv=0x5596c5dac290

FlashChip ch=4 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5596eb235ab0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5596ef5e06a0 finishEv=0x5596c5d7aed0
      t=319598 FINISH seq=4 cmd=0x5596ef5e06a0 finishEv=0x5596c5d7aed0
      t=340368 START seq=5 cmd=0x5596ef5e2ab0 finishEv=0x5596c5dd71e0
      t=403388 FINISH seq=5 cmd=0x5596ef5e2ab0 finishEv=0x5596c5dd71e0
      t=424158 START seq=6 cmd=0x5596ef5e0830 finishEv=0x5596c5da6560
      t=487178 FINISH seq=6 cmd=0x5596ef5e0830 finishEv=0x5596c5da6560
      t=606738 START seq=7 cmd=0x5596ef5e09c0 finishEv=0x5596e6c73540
      t=684758 FINISH seq=7 cmd=0x5596ef5e09c0 finishEv=0x5596e6c73540
      t=814629 START seq=8 cmd=0x5596eb235ab0 finishEv=0x5596c5a4abe0
      t=1653509 SUSPEND seq=8 cmd=0x5596eb235ab0 finishEv=0x5596c5a4abe0

FlashChip ch=4 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5596eb230140 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10973637
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=3354671 START seq=4 cmd=0x5596ef5e2ce0 finishEv=0x5596c5cb4120
      t=3432691 FINISH seq=4 cmd=0x5596ef5e2ce0 finishEv=0x5596c5cb4120
      t=4679133 START seq=5 cmd=0x5596ef5e0970 finishEv=0x5596c59578a0
      t=5894133 FINISH seq=5 cmd=0x5596ef5e0970 finishEv=0x5596c59578a0
      t=7218885 START seq=6 cmd=0x5596eb230140 finishEv=0x5596c5b84a30
      t=8433885 FINISH seq=6 cmd=0x5596eb230140 finishEv=0x5596c5b84a30
      t=8434175 START seq=7 cmd=0x5596eb230140 finishEv=0x5596c5ea5340
      t=8512195 FINISH seq=7 cmd=0x5596eb230140 finishEv=0x5596c5ea5340
      t=9758637 START seq=8 cmd=0x5596eb230140 finishEv=0x5596c593f570
      t=9870403 SUSPEND seq=8 cmd=0x5596eb230140 finishEv=0x5596c593f570

FlashChip ch=5 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5596ef5e2c40 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2004389
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5596ef5e2ba0 finishEv=0x5596c5a81d10
      t=319598 FINISH seq=4 cmd=0x5596ef5e2ba0 finishEv=0x5596c5a81d10
      t=340368 START seq=5 cmd=0x5596ef5e2b00 finishEv=0x5596c5981c70
      t=403388 FINISH seq=5 cmd=0x5596ef5e2b00 finishEv=0x5596c5981c70
      t=424158 START seq=6 cmd=0x5596eb235ab0 finishEv=0x5596c5d1bad0
      t=487178 FINISH seq=6 cmd=0x5596eb235ab0 finishEv=0x5596c5d1bad0
      t=581498 START seq=7 cmd=0x5596ef5e2d30 finishEv=0x5596c58a8380
      t=659518 FINISH seq=7 cmd=0x5596ef5e2d30 finishEv=0x5596c58a8380
      t=789389 START seq=8 cmd=0x5596ef5e2c40 finishEv=0x5596c5c40b00
      t=1658269 SUSPEND seq=8 cmd=0x5596ef5e2c40 finishEv=0x5596c5c40b00

FlashChip ch=5 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5596ef5e0740 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10933397
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4555032 START seq=4 cmd=0x5596eb23bc10 finishEv=0x5596c59271c0
      t=4618052 FINISH seq=4 cmd=0x5596eb23bc10 finishEv=0x5596c59271c0
      t=4638893 START seq=5 cmd=0x5596eb227490 finishEv=0x5596c5b31420
      t=5853893 FINISH seq=5 cmd=0x5596eb227490 finishEv=0x5596c5b31420
      t=7178645 START seq=6 cmd=0x5596ef5e0740 finishEv=0x5596c5cd7f50
      t=8393645 FINISH seq=6 cmd=0x5596ef5e0740 finishEv=0x5596c5cd7f50
      t=9619536 START seq=7 cmd=0x5596ef5e0740 finishEv=0x5596c5cd7f50
      t=9697556 FINISH seq=7 cmd=0x5596ef5e0740 finishEv=0x5596c5cd7f50
      t=9718397 START seq=8 cmd=0x5596ef5e0740 finishEv=0x5596c5aaaa00
      t=9870403 SUSPEND seq=8 cmd=0x5596ef5e0740 finishEv=0x5596c5aaaa00

FlashChip ch=6 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5596ef5e0830 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2025520
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5596ef5e2bf0 finishEv=0x5596c5b482f0
      t=319598 FINISH seq=4 cmd=0x5596ef5e2bf0 finishEv=0x5596c5b482f0
      t=340368 START seq=5 cmd=0x5596ef5e47e0 finishEv=0x5596c59dd2c0
      t=403388 FINISH seq=5 cmd=0x5596ef5e47e0 finishEv=0x5596c59dd2c0
      t=424158 START seq=6 cmd=0x5596ef5de220 finishEv=0x5596c5d5da70
      t=487178 FINISH seq=6 cmd=0x5596ef5de220 finishEv=0x5596c5d5da70
      t=606738 START seq=7 cmd=0x5596eb235ab0 finishEv=0x5596c59b2950
      t=684758 FINISH seq=7 cmd=0x5596eb235ab0 finishEv=0x5596c59b2950
      t=810520 START seq=8 cmd=0x5596ef5e0830 finishEv=0x5596c5cb9eb0
      t=1912879 SUSPEND seq=8 cmd=0x5596ef5e0830 finishEv=0x5596c5cb9eb0

FlashChip ch=6 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5596ef5e2bf0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7077768
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x5596eb23bc10 finishEv=0x5596c5982270
      t=685048 FINISH seq=7 cmd=0x5596eb23bc10 finishEv=0x5596c5982270
      t=789679 START seq=8 cmd=0x5596ef5e2bf0 finishEv=0x5596c58ec200
      t=2004679 FINISH seq=8 cmd=0x5596ef5e2bf0 finishEv=0x5596c58ec200
      t=3239155 START seq=9 cmd=0x5596ef5e2b50 finishEv=0x5596c5d637a0
      t=3302175 FINISH seq=9 cmd=0x5596ef5e2b50 finishEv=0x5596c5d637a0
      t=3323016 START seq=10 cmd=0x5596eb227490 finishEv=0x5596c5981c70
      t=4538016 FINISH seq=10 cmd=0x5596eb227490 finishEv=0x5596c5981c70
      t=5862768 START seq=11 cmd=0x5596ef5e2bf0 finishEv=0x5596c5951b70
      t=5862768 SUSPEND seq=11 cmd=0x5596ef5e2bf0 finishEv=0x5596c5951b70

FlashChip ch=7 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5596eb2273a0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7044233
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=597438 START seq=7 cmd=0x5596ef5e2dd0 finishEv=0x5596c5d029c0
      t=660458 FINISH seq=7 cmd=0x5596ef5e2dd0 finishEv=0x5596c5d029c0
      t=769849 START seq=8 cmd=0x5596ef5e07e0 finishEv=0x5596c5ea2b20
      t=1984849 FINISH seq=8 cmd=0x5596ef5e07e0 finishEv=0x5596c5ea2b20
      t=3205620 START seq=9 cmd=0x5596ef5de2c0 finishEv=0x5596c5b9df60
      t=3283640 FINISH seq=9 cmd=0x5596ef5de2c0 finishEv=0x5596c5b9df60
      t=3304481 START seq=10 cmd=0x5596eb2278f0 finishEv=0x5596c5d4bb70
      t=4519481 FINISH seq=10 cmd=0x5596eb2278f0 finishEv=0x5596c5d4bb70
      t=5829233 START seq=11 cmd=0x5596eb2273a0 finishEv=0x5596c5bf2260
      t=5858582 SUSPEND seq=11 cmd=0x5596eb2273a0 finishEv=0x5596c5bf2260

FlashChip ch=8 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5596ef5e2d80 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7054183
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x5596ef5e0970 finishEv=0x5596c5d1acf0
      t=670048 FINISH seq=7 cmd=0x5596ef5e0970 finishEv=0x5596c5d1acf0
      t=774679 START seq=8 cmd=0x5596ef5e2dd0 finishEv=0x5596c5b9df60
      t=1989679 FINISH seq=8 cmd=0x5596ef5e2dd0 finishEv=0x5596c5b9df60
      t=3215570 START seq=9 cmd=0x5596eb227490 finishEv=0x5596c5933b10
      t=3293590 FINISH seq=9 cmd=0x5596eb227490 finishEv=0x5596c5933b10
      t=3314431 START seq=10 cmd=0x5596ef5de2c0 finishEv=0x5596c5d637a0
      t=4529431 FINISH seq=10 cmd=0x5596ef5de2c0 finishEv=0x5596c5d637a0
      t=5839183 START seq=11 cmd=0x5596ef5e2d80 finishEv=0x5596c5987fa0
      t=5865657 SUSPEND seq=11 cmd=0x5596ef5e2d80 finishEv=0x5596c5987fa0

FlashChip ch=9 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5596ef5e2b00 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7069254
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=596788 START seq=7 cmd=0x5596ef5e2c40 finishEv=0x5596c5d4bb70
      t=674808 FINISH seq=7 cmd=0x5596ef5e2c40 finishEv=0x5596c5d4bb70
      t=784199 START seq=8 cmd=0x5596ef5e2b50 finishEv=0x5596c5933b10
      t=1999199 FINISH seq=8 cmd=0x5596ef5e2b50 finishEv=0x5596c5933b10
      t=3225090 START seq=9 cmd=0x5596eb22bba0 finishEv=0x5596c5c3ad70
      t=3303110 FINISH seq=9 cmd=0x5596eb22bba0 finishEv=0x5596c5c3ad70
      t=3323951 START seq=10 cmd=0x5596ef5e2b50 finishEv=0x5596c5e20110
      t=4538951 FINISH seq=10 cmd=0x5596ef5e2b50 finishEv=0x5596c5e20110
      t=5854254 START seq=11 cmd=0x5596ef5e2b00 finishEv=0x5596c5939840
      t=5867167 SUSPEND seq=11 cmd=0x5596ef5e2b00 finishEv=0x5596c5939840

FlashChip ch=10 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5596ef5de220 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8404175
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=705528 START seq=2 cmd=0x5596eb2277b0 finishEv=0x5596c59f77d0
      t=783548 FINISH seq=2 cmd=0x5596eb2277b0 finishEv=0x5596c59f77d0
      t=2109671 START seq=3 cmd=0x5596ef5e2c90 finishEv=0x5596c58ec200
      t=3324671 FINISH seq=3 cmd=0x5596ef5e2c90 finishEv=0x5596c58ec200
      t=3329721 START seq=4 cmd=0x5596ef5e0a10 finishEv=0x5596c5aab8a0
      t=3392741 FINISH seq=4 cmd=0x5596ef5e0a10 finishEv=0x5596c5aab8a0
      t=4643582 START seq=5 cmd=0x5596ef5e2dd0 finishEv=0x5596c5d8e1d0
      t=5858582 FINISH seq=5 cmd=0x5596ef5e2dd0 finishEv=0x5596c5d8e1d0
      t=7189175 START seq=6 cmd=0x5596ef5de220 finishEv=0x5596c59578a0
      t=7199776 SUSPEND seq=6 cmd=0x5596ef5de220 finishEv=0x5596c59578a0

FlashChip ch=10 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5596eb227490 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10954528
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4544721 START seq=4 cmd=0x5596eb22bba0 finishEv=0x5596c5b92260
      t=4622741 FINISH seq=4 cmd=0x5596eb22bba0 finishEv=0x5596c5b92260
      t=4654183 START seq=5 cmd=0x5596ef5e2c90 finishEv=0x5596c593f570
      t=5869183 FINISH seq=5 cmd=0x5596ef5e2c90 finishEv=0x5596c593f570
      t=7199776 START seq=6 cmd=0x5596eb227490 finishEv=0x5596c5ea5340
      t=8414776 FINISH seq=6 cmd=0x5596eb227490 finishEv=0x5596c5ea5340
      t=9640667 START seq=7 cmd=0x5596eb227490 finishEv=0x5596c5bf3220
      t=9718687 FINISH seq=7 cmd=0x5596eb227490 finishEv=0x5596c5bf3220
      t=9739528 START seq=8 cmd=0x5596eb227490 finishEv=0x5596c5a317d0
      t=9870403 SUSPEND seq=8 cmd=0x5596eb227490 finishEv=0x5596c5a317d0

FlashChip ch=11 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5596ef5e48d0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8388455
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=685048 START seq=2 cmd=0x5596ef5e2b50 finishEv=0x5596c5cea670
      t=763068 FINISH seq=2 cmd=0x5596ef5e2b50 finishEv=0x5596c5cea670
      t=2113420 START seq=3 cmd=0x5596eb23bc10 finishEv=0x5596c5cb4120
      t=3328420 FINISH seq=3 cmd=0x5596eb23bc10 finishEv=0x5596c5cb4120
      t=3329071 START seq=4 cmd=0x5596eb230140 finishEv=0x5596c593b400
      t=3407091 FINISH seq=4 cmd=0x5596eb230140 finishEv=0x5596c593b400
      t=4653823 START seq=5 cmd=0x5596ef5e0740 finishEv=0x5596c5ea5340
      t=5868823 FINISH seq=5 cmd=0x5596ef5e0740 finishEv=0x5596c5ea5340
      t=7173455 START seq=6 cmd=0x5596ef5e48d0 finishEv=0x5596c5c643b0
      t=7184568 SUSPEND seq=6 cmd=0x5596ef5e48d0 finishEv=0x5596c5c643b0

FlashChip ch=11 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5596ef5e0790 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=11050306
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4554962 START seq=4 cmd=0x5596ef5e0790 finishEv=0x5596c5aab960
      t=4632982 FINISH seq=4 cmd=0x5596ef5e0790 finishEv=0x5596c5aab960
      t=4664424 START seq=5 cmd=0x5596eb23bc10 finishEv=0x5596c59b4510
      t=5879424 FINISH seq=5 cmd=0x5596eb23bc10 finishEv=0x5596c59b4510
      t=7295554 START seq=6 cmd=0x5596ef5e0790 finishEv=0x5596c59e2f90
      t=8510554 FINISH seq=6 cmd=0x5596ef5e0790 finishEv=0x5596c59e2f90
      t=9736445 START seq=7 cmd=0x5596ef5e0790 finishEv=0x5596c5c2e480
      t=9814465 FINISH seq=7 cmd=0x5596ef5e0790 finishEv=0x5596c5c2e480
      t=9835306 START seq=8 cmd=0x5596ef5e0790 finishEv=0x5596c5ca77f0
      t=9870403 SUSPEND seq=8 cmd=0x5596ef5e0790 finishEv=0x5596c5ca77f0

FlashChip ch=12 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5596eb2273f0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8358969
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=600899 START seq=2 cmd=0x5596eb227850 finishEv=0x5596c5b180d0
      t=678919 FINISH seq=2 cmd=0x5596eb227850 finishEv=0x5596c5b180d0
      t=1925361 START seq=3 cmd=0x5596ef5e2d30 finishEv=0x5596c5a581f0
      t=3140361 FINISH seq=3 cmd=0x5596ef5e2d30 finishEv=0x5596c5a581f0
      t=4454802 START seq=4 cmd=0x5596ef5e2b00 finishEv=0x5596c5cb4120
      t=4532822 FINISH seq=4 cmd=0x5596ef5e2b00 finishEv=0x5596c5cb4120
      t=4619217 START seq=5 cmd=0x5596ef5de2c0 finishEv=0x5596c5a4aee0
      t=5834217 FINISH seq=5 cmd=0x5596ef5de2c0 finishEv=0x5596c5a4aee0
      t=7143969 START seq=6 cmd=0x5596eb2273f0 finishEv=0x5596c599c000
      t=7189175 SUSPEND seq=6 cmd=0x5596eb2273f0 finishEv=0x5596c599c000

FlashChip ch=12 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5596eb217a10 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5408622
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=167308 START seq=1 cmd=0x5596ef5e0790 finishEv=0x5596c59dd2c0
      t=245328 FINISH seq=1 cmd=0x5596ef5e0790 finishEv=0x5596c59dd2c0
      t=344408 START seq=2 cmd=0x5596ef5e0790 finishEv=0x5596c5c6b590
      t=422428 FINISH seq=2 cmd=0x5596ef5e0790 finishEv=0x5596c5c6b590
      t=1668870 START seq=3 cmd=0x5596eb222c80 finishEv=0x5596c59c4990
      t=2883870 FINISH seq=3 cmd=0x5596eb222c80 finishEv=0x5596c59c4990
      t=4193622 START seq=4 cmd=0x5596eb217a10 finishEv=0x5596c5bc2b40
      t=4497991 SUSPEND seq=4 cmd=0x5596eb217a10 finishEv=0x5596c5bc2b40

FlashChip ch=13 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5596ef5e2c90 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8395459
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=644378 START seq=2 cmd=0x5596eb230b70 finishEv=0x5596c5d45660
      t=722398 FINISH seq=2 cmd=0x5596eb230b70 finishEv=0x5596c5d45660
      t=1968840 START seq=3 cmd=0x5596eb2278f0 finishEv=0x5596c5e20110
      t=3183840 FINISH seq=3 cmd=0x5596eb2278f0 finishEv=0x5596c5e20110
      t=4498281 START seq=4 cmd=0x5596ef5e2dd0 finishEv=0x5596c5d4b3f0
      t=4576301 FINISH seq=4 cmd=0x5596ef5e2dd0 finishEv=0x5596c5d4b3f0
      t=4640707 START seq=5 cmd=0x5596eb230b70 finishEv=0x5596c59271c0
      t=5855707 FINISH seq=5 cmd=0x5596eb230b70 finishEv=0x5596c59271c0
      t=7180459 START seq=6 cmd=0x5596ef5e2c90 finishEv=0x5596c58c05f0
      t=7191643 SUSPEND seq=6 cmd=0x5596ef5e2c90 finishEv=0x5596c58c05f0

FlashChip ch=13 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5596eb222c80 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5414102
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x5596ef5e0740 finishEv=0x5596c5a5d1a0
      t=225568 FINISH seq=1 cmd=0x5596ef5e0740 finishEv=0x5596c5a5d1a0
      t=334888 START seq=2 cmd=0x5596ef5e4920 finishEv=0x5596c5b92260
      t=412908 FINISH seq=2 cmd=0x5596ef5e4920 finishEv=0x5596c5b92260
      t=1659350 START seq=3 cmd=0x5596eb2278a0 finishEv=0x5596c5bf3220
      t=2874350 FINISH seq=3 cmd=0x5596eb2278a0 finishEv=0x5596c5bf3220
      t=4199102 START seq=4 cmd=0x5596eb222c80 finishEv=0x5596c5a8c880
      t=4519481 SUSPEND seq=4 cmd=0x5596eb222c80 finishEv=0x5596c5a8c880

FlashChip ch=14 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5596ef5e2dd0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8405409
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=619138 START seq=2 cmd=0x5596ef5e2ba0 finishEv=0x5596c5d637a0
      t=697158 FINISH seq=2 cmd=0x5596ef5e2ba0 finishEv=0x5596c5d637a0
      t=1943600 START seq=3 cmd=0x5596ef5e0790 finishEv=0x5596c5c65910
      t=3158600 FINISH seq=3 cmd=0x5596ef5e0790 finishEv=0x5596c5c65910
      t=4458041 START seq=4 cmd=0x5596ef5e2d30 finishEv=0x5596c5a581f0
      t=4536061 FINISH seq=4 cmd=0x5596ef5e2d30 finishEv=0x5596c5a581f0
      t=4650657 START seq=5 cmd=0x5596eb22bba0 finishEv=0x5596c5cd7f50
      t=5865657 FINISH seq=5 cmd=0x5596eb22bba0 finishEv=0x5596c5cd7f50
      t=7190409 START seq=6 cmd=0x5596ef5e2dd0 finishEv=0x5596c5beb660
      t=7193575 SUSPEND seq=6 cmd=0x5596ef5e2dd0 finishEv=0x5596c5beb660

FlashChip ch=14 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5596eb2278a0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5418862
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x5596eb2241e0 finishEv=0x5596c5a0d9a0
      t=240568 FINISH seq=1 cmd=0x5596eb2241e0 finishEv=0x5596c5a0d9a0
      t=339648 START seq=2 cmd=0x5596eb2241e0 finishEv=0x5596c58d3e70
      t=417668 FINISH seq=2 cmd=0x5596eb2241e0 finishEv=0x5596c58d3e70
      t=1664110 START seq=3 cmd=0x5596eb23bc60 finishEv=0x5596c5e010a0
      t=2879110 FINISH seq=3 cmd=0x5596eb23bc60 finishEv=0x5596c5e010a0
      t=4203862 START seq=4 cmd=0x5596eb2278a0 finishEv=0x5596c59033d0
      t=4529431 SUSPEND seq=4 cmd=0x5596eb2278a0 finishEv=0x5596c59033d0

FlashChip ch=15 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5596d4788a70 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=6987263
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=520348 START seq=7 cmd=0x5596ef5e0790 finishEv=0x5596c5982270
      t=583368 FINISH seq=7 cmd=0x5596ef5e0790 finishEv=0x5596c5982270
      t=697879 START seq=8 cmd=0x5596ef5e2d30 finishEv=0x5596c5c712c0
      t=1912879 FINISH seq=8 cmd=0x5596ef5e2d30 finishEv=0x5596c5c712c0
      t=3138770 START seq=9 cmd=0x5596ef5e2b00 finishEv=0x5596c593b400
      t=3216790 FINISH seq=9 cmd=0x5596ef5e2b00 finishEv=0x5596c593b400
      t=3237631 START seq=10 cmd=0x5596eb227440 finishEv=0x5596c5df5b80
      t=4452631 FINISH seq=10 cmd=0x5596eb227440 finishEv=0x5596c5df5b80
      t=5772263 START seq=11 cmd=0x5596d4788a70 finishEv=0x5596c5aab8a0
      t=5822812 SUSPEND seq=11 cmd=0x5596d4788a70 finishEv=0x5596c5aab8a0

FlashChip ch=15 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5596ef5e2a10 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=4094471
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=78758 START seq=1 cmd=0x5596ef5e0a10 finishEv=0x5596c5b482f0
      t=156778 FINISH seq=1 cmd=0x5596ef5e0a10 finishEv=0x5596c5b482f0
      t=240858 START seq=2 cmd=0x5596ef5e0a10 finishEv=0x5596c5981c70
      t=318878 FINISH seq=2 cmd=0x5596ef5e0a10 finishEv=0x5596c5981c70
      t=428269 START seq=3 cmd=0x5596ef5e2a60 finishEv=0x5596c5a81d10
      t=1643269 FINISH seq=3 cmd=0x5596ef5e2a60 finishEv=0x5596c5a81d10
      t=2879471 START seq=4 cmd=0x5596ef5e2a10 finishEv=0x5596c5b78f70
      t=2879471 SUSPEND seq=4 cmd=0x5596ef5e2a10 finishEv=0x5596c5b78f70


### H1 PHY outstanding die dump (sim_time=8600000001000)

unmatched_finish_events=0

FlashChip ch=0 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x557999f5c920 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3308590
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x557999f56270 finishEv=0x557970564a40
      t=585968 FINISH seq=1 cmd=0x557999f56270 finishEv=0x557970564a40
      t=680288 START seq=2 cmd=0x557999f5c920 finishEv=0x557988fcca30
      t=758308 FINISH seq=2 cmd=0x557999f5c920 finishEv=0x557988fcca30
      t=2093590 START seq=3 cmd=0x557999f5c920 finishEv=0x557970295380
      t=2883870 SUSPEND seq=3 cmd=0x557999f5c920 finishEv=0x557970295380

FlashChip ch=0 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x557999f562c0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8383695
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=695578 START seq=2 cmd=0x557999f5ac90 finishEv=0x5579702b1840
      t=773598 FINISH seq=2 cmd=0x557999f5ac90 finishEv=0x5579702b1840
      t=2104191 START seq=3 cmd=0x557999f5ad80 finishEv=0x55797064a280
      t=3319191 FINISH seq=3 cmd=0x557999f5ad80 finishEv=0x55797064a280
      t=4545082 START seq=4 cmd=0x557999f5abf0 finishEv=0x5579702abb10
      t=4608102 FINISH seq=4 cmd=0x557999f5abf0 finishEv=0x5579702abb10
      t=4628943 START seq=5 cmd=0x557999f5ab50 finishEv=0x5579706db7a0
      t=5843943 FINISH seq=5 cmd=0x557999f5ab50 finishEv=0x5579706db7a0
      t=7168695 START seq=6 cmd=0x557999f562c0 finishEv=0x5579705e92c0
      t=7208284 SUSPEND seq=6 cmd=0x557999f562c0 finishEv=0x5579705e92c0

FlashChip ch=1 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x557999f56270 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3329431
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x557999f5c920 finishEv=0x55797050a260
      t=585968 FINISH seq=1 cmd=0x557999f5c920 finishEv=0x55797050a260
      t=695288 START seq=2 cmd=0x557999f5c8d0 finishEv=0x55797027b3d0
      t=773308 FINISH seq=2 cmd=0x557999f5c8d0 finishEv=0x55797027b3d0
      t=2114431 START seq=3 cmd=0x557999f56270 finishEv=0x55797036f7d0
      t=3138480 SUSPEND seq=3 cmd=0x557999f56270 finishEv=0x55797036f7d0

FlashChip ch=1 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x557995ba3ba0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8406919
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=680578 START seq=2 cmd=0x557999f56270 finishEv=0x55797073c640
      t=758598 FINISH seq=2 cmd=0x557999f56270 finishEv=0x55797073c640
      t=2005040 START seq=3 cmd=0x557999f5add0 finishEv=0x55797067bd40
      t=3220040 FINISH seq=3 cmd=0x557999f5add0 finishEv=0x55797067bd40
      t=4553306 START seq=4 cmd=0x557999f5ac90 finishEv=0x5579702c9b70
      t=4631326 FINISH seq=4 cmd=0x557999f5ac90 finishEv=0x5579702c9b70
      t=4652167 START seq=5 cmd=0x557999f5ad30 finishEv=0x55797067bd40
      t=5867167 FINISH seq=5 cmd=0x557999f5ad30 finishEv=0x55797067bd40
      t=7191919 START seq=6 cmd=0x557995ba3ba0 finishEv=0x55797050a260
      t=7208284 SUSPEND seq=6 cmd=0x557995ba3ba0 finishEv=0x55797050a260

FlashChip ch=2 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x557995b9f7b0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x557995bb3c10 finishEv=0x55797039dd70
      t=319598 FINISH seq=4 cmd=0x557995bb3c10 finishEv=0x55797039dd70
      t=340368 START seq=5 cmd=0x557995bb3c10 finishEv=0x557970250940
      t=403388 FINISH seq=5 cmd=0x557995bb3c10 finishEv=0x557970250940
      t=424158 START seq=6 cmd=0x557999f5c920 finishEv=0x55797036d670
      t=487178 FINISH seq=6 cmd=0x557999f5c920 finishEv=0x55797036d670
      t=606738 START seq=7 cmd=0x557999f5ad80 finishEv=0x5579702abb10
      t=684758 FINISH seq=7 cmd=0x557999f5ad80 finishEv=0x5579702abb10
      t=814629 START seq=8 cmd=0x557995b9f7b0 finishEv=0x55797068cf60
      t=1643269 SUSPEND seq=8 cmd=0x557995b9f7b0 finishEv=0x55797068cf60

FlashChip ch=3 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x557999f589c0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2034749
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x557999f5c920 finishEv=0x5579707da600
      t=319598 FINISH seq=4 cmd=0x557999f5c920 finishEv=0x5579707da600
      t=340368 START seq=5 cmd=0x557999f5aa60 finishEv=0x5579704a9420
      t=403388 FINISH seq=5 cmd=0x557999f5aa60 finishEv=0x5579704a9420
      t=424158 START seq=6 cmd=0x557999f5c880 finishEv=0x557970644550
      t=487178 FINISH seq=6 cmd=0x557999f5c880 finishEv=0x557970644550
      t=606738 START seq=7 cmd=0x557995ba8140 finishEv=0x557970631eb0
      t=684758 FINISH seq=7 cmd=0x557995ba8140 finishEv=0x557970631eb0
      t=819749 START seq=8 cmd=0x557999f589c0 finishEv=0x557970724290
      t=1648749 SUSPEND seq=8 cmd=0x557999f589c0 finishEv=0x557970724290

FlashChip ch=4 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x557995badab0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x557999f586a0 finishEv=0x5579706f2ed0
      t=319598 FINISH seq=4 cmd=0x557999f586a0 finishEv=0x5579706f2ed0
      t=340368 START seq=5 cmd=0x557999f5aab0 finishEv=0x55797074f1e0
      t=403388 FINISH seq=5 cmd=0x557999f5aab0 finishEv=0x55797074f1e0
      t=424158 START seq=6 cmd=0x557999f58830 finishEv=0x55797071e560
      t=487178 FINISH seq=6 cmd=0x557999f58830 finishEv=0x55797071e560
      t=606738 START seq=7 cmd=0x557999f589c0 finishEv=0x5579915eb540
      t=684758 FINISH seq=7 cmd=0x557999f589c0 finishEv=0x5579915eb540
      t=814629 START seq=8 cmd=0x557995badab0 finishEv=0x5579703c2be0
      t=1653509 SUSPEND seq=8 cmd=0x557995badab0 finishEv=0x5579703c2be0

FlashChip ch=4 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x557995ba8140 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10973637
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=3354671 START seq=4 cmd=0x557999f5ace0 finishEv=0x55797062c120
      t=3432691 FINISH seq=4 cmd=0x557999f5ace0 finishEv=0x55797062c120
      t=4679133 START seq=5 cmd=0x557999f58970 finishEv=0x5579702cf8a0
      t=5894133 FINISH seq=5 cmd=0x557999f58970 finishEv=0x5579702cf8a0
      t=7218885 START seq=6 cmd=0x557995ba8140 finishEv=0x5579704fca30
      t=8433885 FINISH seq=6 cmd=0x557995ba8140 finishEv=0x5579704fca30
      t=8434175 START seq=7 cmd=0x557995ba8140 finishEv=0x55797081d340
      t=8512195 FINISH seq=7 cmd=0x557995ba8140 finishEv=0x55797081d340
      t=9758637 START seq=8 cmd=0x557995ba8140 finishEv=0x5579702b7570
      t=9870403 SUSPEND seq=8 cmd=0x557995ba8140 finishEv=0x5579702b7570

FlashChip ch=5 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x557999f5ac40 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2004389
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x557999f5aba0 finishEv=0x5579703f9d10
      t=319598 FINISH seq=4 cmd=0x557999f5aba0 finishEv=0x5579703f9d10
      t=340368 START seq=5 cmd=0x557999f5ab00 finishEv=0x5579702f9c70
      t=403388 FINISH seq=5 cmd=0x557999f5ab00 finishEv=0x5579702f9c70
      t=424158 START seq=6 cmd=0x557995badab0 finishEv=0x557970693ad0
      t=487178 FINISH seq=6 cmd=0x557995badab0 finishEv=0x557970693ad0
      t=581498 START seq=7 cmd=0x557999f5ad30 finishEv=0x557970220380
      t=659518 FINISH seq=7 cmd=0x557999f5ad30 finishEv=0x557970220380
      t=789389 START seq=8 cmd=0x557999f5ac40 finishEv=0x5579705b8b00
      t=1658269 SUSPEND seq=8 cmd=0x557999f5ac40 finishEv=0x5579705b8b00

FlashChip ch=5 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x557999f58740 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10933397
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4555032 START seq=4 cmd=0x557995bb3c10 finishEv=0x55797029f1c0
      t=4618052 FINISH seq=4 cmd=0x557995bb3c10 finishEv=0x55797029f1c0
      t=4638893 START seq=5 cmd=0x557995b9f490 finishEv=0x5579704a9420
      t=5853893 FINISH seq=5 cmd=0x557995b9f490 finishEv=0x5579704a9420
      t=7178645 START seq=6 cmd=0x557999f58740 finishEv=0x55797064ff50
      t=8393645 FINISH seq=6 cmd=0x557999f58740 finishEv=0x55797064ff50
      t=9619536 START seq=7 cmd=0x557999f58740 finishEv=0x55797064ff50
      t=9697556 FINISH seq=7 cmd=0x557999f58740 finishEv=0x55797064ff50
      t=9718397 START seq=8 cmd=0x557999f58740 finishEv=0x557970422a00
      t=9870403 SUSPEND seq=8 cmd=0x557999f58740 finishEv=0x557970422a00

FlashChip ch=6 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x557999f58830 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2025520
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x557999f5abf0 finishEv=0x5579704c02f0
      t=319598 FINISH seq=4 cmd=0x557999f5abf0 finishEv=0x5579704c02f0
      t=340368 START seq=5 cmd=0x557999f5c7e0 finishEv=0x5579703552c0
      t=403388 FINISH seq=5 cmd=0x557999f5c7e0 finishEv=0x5579703552c0
      t=424158 START seq=6 cmd=0x557999f56220 finishEv=0x5579706d5a70
      t=487178 FINISH seq=6 cmd=0x557999f56220 finishEv=0x5579706d5a70
      t=606738 START seq=7 cmd=0x557995badab0 finishEv=0x55797032a950
      t=684758 FINISH seq=7 cmd=0x557995badab0 finishEv=0x55797032a950
      t=810520 START seq=8 cmd=0x557999f58830 finishEv=0x557970631eb0
      t=1912879 SUSPEND seq=8 cmd=0x557999f58830 finishEv=0x557970631eb0

FlashChip ch=6 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x557999f5abf0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7077768
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x557995bb3c10 finishEv=0x5579702fa270
      t=685048 FINISH seq=7 cmd=0x557995bb3c10 finishEv=0x5579702fa270
      t=789679 START seq=8 cmd=0x557999f5abf0 finishEv=0x557970264200
      t=2004679 FINISH seq=8 cmd=0x557999f5abf0 finishEv=0x557970264200
      t=3239155 START seq=9 cmd=0x557999f5ab50 finishEv=0x5579706db7a0
      t=3302175 FINISH seq=9 cmd=0x557999f5ab50 finishEv=0x5579706db7a0
      t=3323016 START seq=10 cmd=0x557995b9f490 finishEv=0x5579702f9c70
      t=4538016 FINISH seq=10 cmd=0x557995b9f490 finishEv=0x5579702f9c70
      t=5862768 START seq=11 cmd=0x557999f5abf0 finishEv=0x5579702c9b70
      t=5862768 SUSPEND seq=11 cmd=0x557999f5abf0 finishEv=0x5579702c9b70

FlashChip ch=7 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x557995b9f3a0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7044233
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=597438 START seq=7 cmd=0x557999f5add0 finishEv=0x55797067a9c0
      t=660458 FINISH seq=7 cmd=0x557999f5add0 finishEv=0x55797067a9c0
      t=769849 START seq=8 cmd=0x557999f587e0 finishEv=0x55797081ab20
      t=1984849 FINISH seq=8 cmd=0x557999f587e0 finishEv=0x55797081ab20
      t=3205620 START seq=9 cmd=0x557999f562c0 finishEv=0x557970515f60
      t=3283640 FINISH seq=9 cmd=0x557999f562c0 finishEv=0x557970515f60
      t=3304481 START seq=10 cmd=0x557995b9f8f0 finishEv=0x5579706c3b70
      t=4519481 FINISH seq=10 cmd=0x557995b9f8f0 finishEv=0x5579706c3b70
      t=5829233 START seq=11 cmd=0x557995b9f3a0 finishEv=0x55797056a260
      t=5858582 SUSPEND seq=11 cmd=0x557995b9f3a0 finishEv=0x55797056a260

FlashChip ch=8 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x557999f5ad80 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7054183
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x557999f58970 finishEv=0x557970692cf0
      t=670048 FINISH seq=7 cmd=0x557999f58970 finishEv=0x557970692cf0
      t=774679 START seq=8 cmd=0x557999f5add0 finishEv=0x557970515f60
      t=1989679 FINISH seq=8 cmd=0x557999f5add0 finishEv=0x557970515f60
      t=3215570 START seq=9 cmd=0x557995b9f490 finishEv=0x5579702abb10
      t=3293590 FINISH seq=9 cmd=0x557995b9f490 finishEv=0x5579702abb10
      t=3314431 START seq=10 cmd=0x557999f562c0 finishEv=0x5579706db7a0
      t=4529431 FINISH seq=10 cmd=0x557999f562c0 finishEv=0x5579706db7a0
      t=5839183 START seq=11 cmd=0x557999f5ad80 finishEv=0x5579702fffa0
      t=5865657 SUSPEND seq=11 cmd=0x557999f5ad80 finishEv=0x5579702fffa0

FlashChip ch=9 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x557999f5ab00 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7069254
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=596788 START seq=7 cmd=0x557999f5ac40 finishEv=0x5579706c3b70
      t=674808 FINISH seq=7 cmd=0x557999f5ac40 finishEv=0x5579706c3b70
      t=784199 START seq=8 cmd=0x557999f5ab50 finishEv=0x5579702abb10
      t=1999199 FINISH seq=8 cmd=0x557999f5ab50 finishEv=0x5579702abb10
      t=3225090 START seq=9 cmd=0x557995ba3ba0 finishEv=0x5579705b2d70
      t=3303110 FINISH seq=9 cmd=0x557995ba3ba0 finishEv=0x5579705b2d70
      t=3323951 START seq=10 cmd=0x557999f5ab50 finishEv=0x557970798110
      t=4538951 FINISH seq=10 cmd=0x557999f5ab50 finishEv=0x557970798110
      t=5854254 START seq=11 cmd=0x557999f5ab00 finishEv=0x5579702b1840
      t=5867167 SUSPEND seq=11 cmd=0x557999f5ab00 finishEv=0x5579702b1840

FlashChip ch=10 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x557999f56220 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8404175
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=705528 START seq=2 cmd=0x557995b9f7b0 finishEv=0x55797036f7d0
      t=783548 FINISH seq=2 cmd=0x557995b9f7b0 finishEv=0x55797036f7d0
      t=2109671 START seq=3 cmd=0x557999f5ac90 finishEv=0x557970264200
      t=3324671 FINISH seq=3 cmd=0x557999f5ac90 finishEv=0x557970264200
      t=3329721 START seq=4 cmd=0x557999f58a10 finishEv=0x5579704238a0
      t=3392741 FINISH seq=4 cmd=0x557999f58a10 finishEv=0x5579704238a0
      t=4643582 START seq=5 cmd=0x557999f5add0 finishEv=0x5579707061d0
      t=5858582 FINISH seq=5 cmd=0x557999f5add0 finishEv=0x5579707061d0
      t=7189175 START seq=6 cmd=0x557999f56220 finishEv=0x5579702cf8a0
      t=7199776 SUSPEND seq=6 cmd=0x557999f56220 finishEv=0x5579702cf8a0

FlashChip ch=10 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x557995b9f490 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10954528
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4544721 START seq=4 cmd=0x557995ba3ba0 finishEv=0x55797050a260
      t=4622741 FINISH seq=4 cmd=0x557995ba3ba0 finishEv=0x55797050a260
      t=4654183 START seq=5 cmd=0x557999f5ac90 finishEv=0x5579702b7570
      t=5869183 FINISH seq=5 cmd=0x557999f5ac90 finishEv=0x5579702b7570
      t=7199776 START seq=6 cmd=0x557995b9f490 finishEv=0x55797081d340
      t=8414776 FINISH seq=6 cmd=0x557995b9f490 finishEv=0x55797081d340
      t=9640667 START seq=7 cmd=0x557995b9f490 finishEv=0x55797056b220
      t=9718687 FINISH seq=7 cmd=0x557995b9f490 finishEv=0x55797056b220
      t=9739528 START seq=8 cmd=0x557995b9f490 finishEv=0x5579703a97d0
      t=9870403 SUSPEND seq=8 cmd=0x557995b9f490 finishEv=0x5579703a97d0

FlashChip ch=11 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x557999f5c8d0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8388455
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=685048 START seq=2 cmd=0x557999f5ab50 finishEv=0x557970662670
      t=763068 FINISH seq=2 cmd=0x557999f5ab50 finishEv=0x557970662670
      t=2113420 START seq=3 cmd=0x557995bb3c10 finishEv=0x55797062c120
      t=3328420 FINISH seq=3 cmd=0x557995bb3c10 finishEv=0x55797062c120
      t=3329071 START seq=4 cmd=0x557995ba8140 finishEv=0x5579702b3400
      t=3407091 FINISH seq=4 cmd=0x557995ba8140 finishEv=0x5579702b3400
      t=4653823 START seq=5 cmd=0x557999f58740 finishEv=0x55797081d340
      t=5868823 FINISH seq=5 cmd=0x557999f58740 finishEv=0x55797081d340
      t=7173455 START seq=6 cmd=0x557999f5c8d0 finishEv=0x5579705dc3b0
      t=7184568 SUSPEND seq=6 cmd=0x557999f5c8d0 finishEv=0x5579705dc3b0

FlashChip ch=11 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x557999f58790 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=11050306
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4554962 START seq=4 cmd=0x557999f58790 finishEv=0x557970423960
      t=4632982 FINISH seq=4 cmd=0x557999f58790 finishEv=0x557970423960
      t=4664424 START seq=5 cmd=0x557995bb3c10 finishEv=0x55797032c510
      t=5879424 FINISH seq=5 cmd=0x557995bb3c10 finishEv=0x55797032c510
      t=7295554 START seq=6 cmd=0x557999f58790 finishEv=0x55797035af90
      t=8510554 FINISH seq=6 cmd=0x557999f58790 finishEv=0x55797035af90
      t=9736445 START seq=7 cmd=0x557999f58790 finishEv=0x5579705a6480
      t=9814465 FINISH seq=7 cmd=0x557999f58790 finishEv=0x5579705a6480
      t=9835306 START seq=8 cmd=0x557999f58790 finishEv=0x55797061f7f0
      t=9870403 SUSPEND seq=8 cmd=0x557999f58790 finishEv=0x55797061f7f0

FlashChip ch=12 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x557995b9f3f0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8358969
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=600899 START seq=2 cmd=0x557995b9f850 finishEv=0x5579704900d0
      t=678919 FINISH seq=2 cmd=0x557995b9f850 finishEv=0x5579704900d0
      t=1925361 START seq=3 cmd=0x557999f5ad30 finishEv=0x5579703d01f0
      t=3140361 FINISH seq=3 cmd=0x557999f5ad30 finishEv=0x5579703d01f0
      t=4454802 START seq=4 cmd=0x557999f5ab00 finishEv=0x55797062c120
      t=4532822 FINISH seq=4 cmd=0x557999f5ab00 finishEv=0x55797062c120
      t=4619217 START seq=5 cmd=0x557999f562c0 finishEv=0x5579703c2ee0
      t=5834217 FINISH seq=5 cmd=0x557999f562c0 finishEv=0x5579703c2ee0
      t=7143969 START seq=6 cmd=0x557995b9f3f0 finishEv=0x557970314000
      t=7189175 SUSPEND seq=6 cmd=0x557995b9f3f0 finishEv=0x557970314000

FlashChip ch=12 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x557995b8fa10 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5408622
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=167308 START seq=1 cmd=0x557999f58790 finishEv=0x5579703552c0
      t=245328 FINISH seq=1 cmd=0x557999f58790 finishEv=0x5579703552c0
      t=344408 START seq=2 cmd=0x557999f58790 finishEv=0x5579705e3590
      t=422428 FINISH seq=2 cmd=0x557999f58790 finishEv=0x5579705e3590
      t=1668870 START seq=3 cmd=0x557995b9ac80 finishEv=0x55797033c990
      t=2883870 FINISH seq=3 cmd=0x557995b9ac80 finishEv=0x55797033c990
      t=4193622 START seq=4 cmd=0x557995b8fa10 finishEv=0x55797053ab40
      t=4497991 SUSPEND seq=4 cmd=0x557995b8fa10 finishEv=0x55797053ab40

FlashChip ch=13 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x557999f5ac90 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8395459
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=644378 START seq=2 cmd=0x557995ba8b70 finishEv=0x5579706bd660
      t=722398 FINISH seq=2 cmd=0x557995ba8b70 finishEv=0x5579706bd660
      t=1968840 START seq=3 cmd=0x557995b9f8f0 finishEv=0x557970798110
      t=3183840 FINISH seq=3 cmd=0x557995b9f8f0 finishEv=0x557970798110
      t=4498281 START seq=4 cmd=0x557999f5add0 finishEv=0x5579706c33f0
      t=4576301 FINISH seq=4 cmd=0x557999f5add0 finishEv=0x5579706c33f0
      t=4640707 START seq=5 cmd=0x557995ba8b70 finishEv=0x55797029f1c0
      t=5855707 FINISH seq=5 cmd=0x557995ba8b70 finishEv=0x55797029f1c0
      t=7180459 START seq=6 cmd=0x557999f5ac90 finishEv=0x5579702385f0
      t=7191643 SUSPEND seq=6 cmd=0x557999f5ac90 finishEv=0x5579702385f0

FlashChip ch=13 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x557995b9ac80 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5414102
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x557999f58740 finishEv=0x5579703d51a0
      t=225568 FINISH seq=1 cmd=0x557999f58740 finishEv=0x5579703d51a0
      t=334888 START seq=2 cmd=0x557999f5c920 finishEv=0x55797050a260
      t=412908 FINISH seq=2 cmd=0x557999f5c920 finishEv=0x55797050a260
      t=1659350 START seq=3 cmd=0x557995b9f8a0 finishEv=0x55797056b220
      t=2874350 FINISH seq=3 cmd=0x557995b9f8a0 finishEv=0x55797056b220
      t=4199102 START seq=4 cmd=0x557995b9ac80 finishEv=0x557970404880
      t=4519481 SUSPEND seq=4 cmd=0x557995b9ac80 finishEv=0x557970404880

FlashChip ch=14 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x557999f5add0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8405409
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=619138 START seq=2 cmd=0x557999f5aba0 finishEv=0x5579706db7a0
      t=697158 FINISH seq=2 cmd=0x557999f5aba0 finishEv=0x5579706db7a0
      t=1943600 START seq=3 cmd=0x557999f58790 finishEv=0x5579705dd910
      t=3158600 FINISH seq=3 cmd=0x557999f58790 finishEv=0x5579705dd910
      t=4458041 START seq=4 cmd=0x557999f5ad30 finishEv=0x5579703d01f0
      t=4536061 FINISH seq=4 cmd=0x557999f5ad30 finishEv=0x5579703d01f0
      t=4650657 START seq=5 cmd=0x557995ba3ba0 finishEv=0x55797064ff50
      t=5865657 FINISH seq=5 cmd=0x557995ba3ba0 finishEv=0x55797064ff50
      t=7190409 START seq=6 cmd=0x557999f5add0 finishEv=0x557970563660
      t=7193575 SUSPEND seq=6 cmd=0x557999f5add0 finishEv=0x557970563660

FlashChip ch=14 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x557995b9f8a0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5418862
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x557995b9c1e0 finishEv=0x5579703859a0
      t=240568 FINISH seq=1 cmd=0x557995b9c1e0 finishEv=0x5579703859a0
      t=339648 START seq=2 cmd=0x557995b9c1e0 finishEv=0x55797024be70
      t=417668 FINISH seq=2 cmd=0x557995b9c1e0 finishEv=0x55797024be70
      t=1664110 START seq=3 cmd=0x557995bb3c60 finishEv=0x5579707790a0
      t=2879110 FINISH seq=3 cmd=0x557995bb3c60 finishEv=0x5579707790a0
      t=4203862 START seq=4 cmd=0x557995b9f8a0 finishEv=0x55797027b3d0
      t=4529431 SUSPEND seq=4 cmd=0x557995b9f8a0 finishEv=0x55797027b3d0

FlashChip ch=15 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55797f100a70 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=6987263
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=520348 START seq=7 cmd=0x557999f58790 finishEv=0x5579702fa270
      t=583368 FINISH seq=7 cmd=0x557999f58790 finishEv=0x5579702fa270
      t=697879 START seq=8 cmd=0x557999f5ad30 finishEv=0x5579705e92c0
      t=1912879 FINISH seq=8 cmd=0x557999f5ad30 finishEv=0x5579705e92c0
      t=3138770 START seq=9 cmd=0x557999f5ab00 finishEv=0x5579702b3400
      t=3216790 FINISH seq=9 cmd=0x557999f5ab00 finishEv=0x5579702b3400
      t=3237631 START seq=10 cmd=0x557995b9f440 finishEv=0x55797076db80
      t=4452631 FINISH seq=10 cmd=0x557995b9f440 finishEv=0x55797076db80
      t=5772263 START seq=11 cmd=0x55797f100a70 finishEv=0x5579704238a0
      t=5822812 SUSPEND seq=11 cmd=0x55797f100a70 finishEv=0x5579704238a0

FlashChip ch=15 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x557999f5aa10 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=4094471
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=78758 START seq=1 cmd=0x557999f58a10 finishEv=0x5579704c02f0
      t=156778 FINISH seq=1 cmd=0x557999f58a10 finishEv=0x5579704c02f0
      t=240858 START seq=2 cmd=0x557999f58a10 finishEv=0x5579702f9c70
      t=318878 FINISH seq=2 cmd=0x557999f58a10 finishEv=0x5579702f9c70
      t=428269 START seq=3 cmd=0x557999f5aa60 finishEv=0x5579703f9d10
      t=1643269 FINISH seq=3 cmd=0x557999f5aa60 finishEv=0x5579703f9d10
      t=2879471 START seq=4 cmd=0x557999f5aa10 finishEv=0x5579704f0f70
      t=2879471 SUSPEND seq=4 cmd=0x557999f5aa10 finishEv=0x5579704f0f70


### H1 PHY outstanding die dump (sim_time=8600000001000)

unmatched_finish_events=0

FlashChip ch=0 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x560a87c85920 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3308590
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x560a87c7f270 finishEv=0x560a5e28da40
      t=585968 FINISH seq=1 cmd=0x560a87c7f270 finishEv=0x560a5e28da40
      t=680288 START seq=2 cmd=0x560a87c85920 finishEv=0x560a76cf5a30
      t=758308 FINISH seq=2 cmd=0x560a87c85920 finishEv=0x560a76cf5a30
      t=2093590 START seq=3 cmd=0x560a87c85920 finishEv=0x560a5dfbe380
      t=2883870 SUSPEND seq=3 cmd=0x560a87c85920 finishEv=0x560a5dfbe380

FlashChip ch=0 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x560a87c7f2c0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8383695
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=695578 START seq=2 cmd=0x560a87c83c90 finishEv=0x560a5dfda840
      t=773598 FINISH seq=2 cmd=0x560a87c83c90 finishEv=0x560a5dfda840
      t=2104191 START seq=3 cmd=0x560a87c83d80 finishEv=0x560a5e373280
      t=3319191 FINISH seq=3 cmd=0x560a87c83d80 finishEv=0x560a5e373280
      t=4545082 START seq=4 cmd=0x560a87c83bf0 finishEv=0x560a5dfd4b10
      t=4608102 FINISH seq=4 cmd=0x560a87c83bf0 finishEv=0x560a5dfd4b10
      t=4628943 START seq=5 cmd=0x560a87c83b50 finishEv=0x560a5e4047a0
      t=5843943 FINISH seq=5 cmd=0x560a87c83b50 finishEv=0x560a5e4047a0
      t=7168695 START seq=6 cmd=0x560a87c7f2c0 finishEv=0x560a5e3122c0
      t=7208284 SUSPEND seq=6 cmd=0x560a87c7f2c0 finishEv=0x560a5e3122c0

FlashChip ch=1 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x560a87c7f270 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3329431
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x560a87c85920 finishEv=0x560a5e233260
      t=585968 FINISH seq=1 cmd=0x560a87c85920 finishEv=0x560a5e233260
      t=695288 START seq=2 cmd=0x560a87c858d0 finishEv=0x560a5dfa43d0
      t=773308 FINISH seq=2 cmd=0x560a87c858d0 finishEv=0x560a5dfa43d0
      t=2114431 START seq=3 cmd=0x560a87c7f270 finishEv=0x560a5e0987d0
      t=3138480 SUSPEND seq=3 cmd=0x560a87c7f270 finishEv=0x560a5e0987d0

FlashChip ch=1 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x560a838ccba0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8406919
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=680578 START seq=2 cmd=0x560a87c7f270 finishEv=0x560a5e465640
      t=758598 FINISH seq=2 cmd=0x560a87c7f270 finishEv=0x560a5e465640
      t=2005040 START seq=3 cmd=0x560a87c83dd0 finishEv=0x560a5e3a4d40
      t=3220040 FINISH seq=3 cmd=0x560a87c83dd0 finishEv=0x560a5e3a4d40
      t=4553306 START seq=4 cmd=0x560a87c83c90 finishEv=0x560a5dff2b70
      t=4631326 FINISH seq=4 cmd=0x560a87c83c90 finishEv=0x560a5dff2b70
      t=4652167 START seq=5 cmd=0x560a87c83d30 finishEv=0x560a5e3a4d40
      t=5867167 FINISH seq=5 cmd=0x560a87c83d30 finishEv=0x560a5e3a4d40
      t=7191919 START seq=6 cmd=0x560a838ccba0 finishEv=0x560a5e233260
      t=7208284 SUSPEND seq=6 cmd=0x560a838ccba0 finishEv=0x560a5e233260

FlashChip ch=2 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x560a838c87b0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x560a838dcc10 finishEv=0x560a5e0c6d70
      t=319598 FINISH seq=4 cmd=0x560a838dcc10 finishEv=0x560a5e0c6d70
      t=340368 START seq=5 cmd=0x560a838dcc10 finishEv=0x560a5df79940
      t=403388 FINISH seq=5 cmd=0x560a838dcc10 finishEv=0x560a5df79940
      t=424158 START seq=6 cmd=0x560a87c85920 finishEv=0x560a5e096670
      t=487178 FINISH seq=6 cmd=0x560a87c85920 finishEv=0x560a5e096670
      t=606738 START seq=7 cmd=0x560a87c83d80 finishEv=0x560a5dfd4b10
      t=684758 FINISH seq=7 cmd=0x560a87c83d80 finishEv=0x560a5dfd4b10
      t=814629 START seq=8 cmd=0x560a838c87b0 finishEv=0x560a5e3b5f60
      t=1643269 SUSPEND seq=8 cmd=0x560a838c87b0 finishEv=0x560a5e3b5f60

FlashChip ch=3 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x560a87c819c0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2034749
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x560a87c85920 finishEv=0x560a5e503600
      t=319598 FINISH seq=4 cmd=0x560a87c85920 finishEv=0x560a5e503600
      t=340368 START seq=5 cmd=0x560a87c83a60 finishEv=0x560a5e1d2420
      t=403388 FINISH seq=5 cmd=0x560a87c83a60 finishEv=0x560a5e1d2420
      t=424158 START seq=6 cmd=0x560a87c85880 finishEv=0x560a5e36d550
      t=487178 FINISH seq=6 cmd=0x560a87c85880 finishEv=0x560a5e36d550
      t=606738 START seq=7 cmd=0x560a838d1140 finishEv=0x560a5e35aeb0
      t=684758 FINISH seq=7 cmd=0x560a838d1140 finishEv=0x560a5e35aeb0
      t=819749 START seq=8 cmd=0x560a87c819c0 finishEv=0x560a5e44d290
      t=1648749 SUSPEND seq=8 cmd=0x560a87c819c0 finishEv=0x560a5e44d290

FlashChip ch=4 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x560a838d6ab0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x560a87c816a0 finishEv=0x560a5e41bed0
      t=319598 FINISH seq=4 cmd=0x560a87c816a0 finishEv=0x560a5e41bed0
      t=340368 START seq=5 cmd=0x560a87c83ab0 finishEv=0x560a5e4781e0
      t=403388 FINISH seq=5 cmd=0x560a87c83ab0 finishEv=0x560a5e4781e0
      t=424158 START seq=6 cmd=0x560a87c81830 finishEv=0x560a5e447560
      t=487178 FINISH seq=6 cmd=0x560a87c81830 finishEv=0x560a5e447560
      t=606738 START seq=7 cmd=0x560a87c819c0 finishEv=0x560a7f314540
      t=684758 FINISH seq=7 cmd=0x560a87c819c0 finishEv=0x560a7f314540
      t=814629 START seq=8 cmd=0x560a838d6ab0 finishEv=0x560a5e0ebbe0
      t=1653509 SUSPEND seq=8 cmd=0x560a838d6ab0 finishEv=0x560a5e0ebbe0

FlashChip ch=4 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x560a838d1140 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10973637
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=3354671 START seq=4 cmd=0x560a87c83ce0 finishEv=0x560a5e355120
      t=3432691 FINISH seq=4 cmd=0x560a87c83ce0 finishEv=0x560a5e355120
      t=4679133 START seq=5 cmd=0x560a87c81970 finishEv=0x560a5dff88a0
      t=5894133 FINISH seq=5 cmd=0x560a87c81970 finishEv=0x560a5dff88a0
      t=7218885 START seq=6 cmd=0x560a838d1140 finishEv=0x560a5e225a30
      t=8433885 FINISH seq=6 cmd=0x560a838d1140 finishEv=0x560a5e225a30
      t=8434175 START seq=7 cmd=0x560a838d1140 finishEv=0x560a5e546340
      t=8512195 FINISH seq=7 cmd=0x560a838d1140 finishEv=0x560a5e546340
      t=9758637 START seq=8 cmd=0x560a838d1140 finishEv=0x560a5dfe0570
      t=9870403 SUSPEND seq=8 cmd=0x560a838d1140 finishEv=0x560a5dfe0570

FlashChip ch=5 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x560a87c83c40 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2004389
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x560a87c83ba0 finishEv=0x560a5e122d10
      t=319598 FINISH seq=4 cmd=0x560a87c83ba0 finishEv=0x560a5e122d10
      t=340368 START seq=5 cmd=0x560a87c83b00 finishEv=0x560a5e022c70
      t=403388 FINISH seq=5 cmd=0x560a87c83b00 finishEv=0x560a5e022c70
      t=424158 START seq=6 cmd=0x560a838d6ab0 finishEv=0x560a5e3bcad0
      t=487178 FINISH seq=6 cmd=0x560a838d6ab0 finishEv=0x560a5e3bcad0
      t=581498 START seq=7 cmd=0x560a87c83d30 finishEv=0x560a5df49380
      t=659518 FINISH seq=7 cmd=0x560a87c83d30 finishEv=0x560a5df49380
      t=789389 START seq=8 cmd=0x560a87c83c40 finishEv=0x560a5e2e1b00
      t=1658269 SUSPEND seq=8 cmd=0x560a87c83c40 finishEv=0x560a5e2e1b00

FlashChip ch=5 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x560a87c81740 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10933397
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4555032 START seq=4 cmd=0x560a838dcc10 finishEv=0x560a5dfc81c0
      t=4618052 FINISH seq=4 cmd=0x560a838dcc10 finishEv=0x560a5dfc81c0
      t=4638893 START seq=5 cmd=0x560a838c8490 finishEv=0x560a5e1d2420
      t=5853893 FINISH seq=5 cmd=0x560a838c8490 finishEv=0x560a5e1d2420
      t=7178645 START seq=6 cmd=0x560a87c81740 finishEv=0x560a5e378f50
      t=8393645 FINISH seq=6 cmd=0x560a87c81740 finishEv=0x560a5e378f50
      t=9619536 START seq=7 cmd=0x560a87c81740 finishEv=0x560a5e378f50
      t=9697556 FINISH seq=7 cmd=0x560a87c81740 finishEv=0x560a5e378f50
      t=9718397 START seq=8 cmd=0x560a87c81740 finishEv=0x560a5e14ba00
      t=9870403 SUSPEND seq=8 cmd=0x560a87c81740 finishEv=0x560a5e14ba00

FlashChip ch=6 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x560a87c81830 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2025520
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x560a87c83bf0 finishEv=0x560a5e1e92f0
      t=319598 FINISH seq=4 cmd=0x560a87c83bf0 finishEv=0x560a5e1e92f0
      t=340368 START seq=5 cmd=0x560a87c857e0 finishEv=0x560a5e07e2c0
      t=403388 FINISH seq=5 cmd=0x560a87c857e0 finishEv=0x560a5e07e2c0
      t=424158 START seq=6 cmd=0x560a87c7f220 finishEv=0x560a5e3fea70
      t=487178 FINISH seq=6 cmd=0x560a87c7f220 finishEv=0x560a5e3fea70
      t=606738 START seq=7 cmd=0x560a838d6ab0 finishEv=0x560a5e053950
      t=684758 FINISH seq=7 cmd=0x560a838d6ab0 finishEv=0x560a5e053950
      t=810520 START seq=8 cmd=0x560a87c81830 finishEv=0x560a5e35aeb0
      t=1912879 SUSPEND seq=8 cmd=0x560a87c81830 finishEv=0x560a5e35aeb0

FlashChip ch=6 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x560a87c83bf0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7077768
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x560a838dcc10 finishEv=0x560a5e023270
      t=685048 FINISH seq=7 cmd=0x560a838dcc10 finishEv=0x560a5e023270
      t=789679 START seq=8 cmd=0x560a87c83bf0 finishEv=0x560a5df8d200
      t=2004679 FINISH seq=8 cmd=0x560a87c83bf0 finishEv=0x560a5df8d200
      t=3239155 START seq=9 cmd=0x560a87c83b50 finishEv=0x560a5e4047a0
      t=3302175 FINISH seq=9 cmd=0x560a87c83b50 finishEv=0x560a5e4047a0
      t=3323016 START seq=10 cmd=0x560a838c8490 finishEv=0x560a5e022c70
      t=4538016 FINISH seq=10 cmd=0x560a838c8490 finishEv=0x560a5e022c70
      t=5862768 START seq=11 cmd=0x560a87c83bf0 finishEv=0x560a5dff2b70
      t=5862768 SUSPEND seq=11 cmd=0x560a87c83bf0 finishEv=0x560a5dff2b70

FlashChip ch=7 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x560a838c83a0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7044233
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=597438 START seq=7 cmd=0x560a87c83dd0 finishEv=0x560a5e3a39c0
      t=660458 FINISH seq=7 cmd=0x560a87c83dd0 finishEv=0x560a5e3a39c0
      t=769849 START seq=8 cmd=0x560a87c817e0 finishEv=0x560a5e543b20
      t=1984849 FINISH seq=8 cmd=0x560a87c817e0 finishEv=0x560a5e543b20
      t=3205620 START seq=9 cmd=0x560a87c7f2c0 finishEv=0x560a5e23ef60
      t=3283640 FINISH seq=9 cmd=0x560a87c7f2c0 finishEv=0x560a5e23ef60
      t=3304481 START seq=10 cmd=0x560a838c88f0 finishEv=0x560a5e3ecb70
      t=4519481 FINISH seq=10 cmd=0x560a838c88f0 finishEv=0x560a5e3ecb70
      t=5829233 START seq=11 cmd=0x560a838c83a0 finishEv=0x560a5e293260
      t=5858582 SUSPEND seq=11 cmd=0x560a838c83a0 finishEv=0x560a5e293260

FlashChip ch=8 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x560a87c83d80 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7054183
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x560a87c81970 finishEv=0x560a5e3bbcf0
      t=670048 FINISH seq=7 cmd=0x560a87c81970 finishEv=0x560a5e3bbcf0
      t=774679 START seq=8 cmd=0x560a87c83dd0 finishEv=0x560a5e23ef60
      t=1989679 FINISH seq=8 cmd=0x560a87c83dd0 finishEv=0x560a5e23ef60
      t=3215570 START seq=9 cmd=0x560a838c8490 finishEv=0x560a5dfd4b10
      t=3293590 FINISH seq=9 cmd=0x560a838c8490 finishEv=0x560a5dfd4b10
      t=3314431 START seq=10 cmd=0x560a87c7f2c0 finishEv=0x560a5e4047a0
      t=4529431 FINISH seq=10 cmd=0x560a87c7f2c0 finishEv=0x560a5e4047a0
      t=5839183 START seq=11 cmd=0x560a87c83d80 finishEv=0x560a5e028fa0
      t=5865657 SUSPEND seq=11 cmd=0x560a87c83d80 finishEv=0x560a5e028fa0

FlashChip ch=9 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x560a87c83b00 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7069254
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=596788 START seq=7 cmd=0x560a87c83c40 finishEv=0x560a5e3ecb70
      t=674808 FINISH seq=7 cmd=0x560a87c83c40 finishEv=0x560a5e3ecb70
      t=784199 START seq=8 cmd=0x560a87c83b50 finishEv=0x560a5dfd4b10
      t=1999199 FINISH seq=8 cmd=0x560a87c83b50 finishEv=0x560a5dfd4b10
      t=3225090 START seq=9 cmd=0x560a838ccba0 finishEv=0x560a5e2dbd70
      t=3303110 FINISH seq=9 cmd=0x560a838ccba0 finishEv=0x560a5e2dbd70
      t=3323951 START seq=10 cmd=0x560a87c83b50 finishEv=0x560a5e4c1110
      t=4538951 FINISH seq=10 cmd=0x560a87c83b50 finishEv=0x560a5e4c1110
      t=5854254 START seq=11 cmd=0x560a87c83b00 finishEv=0x560a5dfda840
      t=5867167 SUSPEND seq=11 cmd=0x560a87c83b00 finishEv=0x560a5dfda840

FlashChip ch=10 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x560a87c7f220 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8404175
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=705528 START seq=2 cmd=0x560a838c87b0 finishEv=0x560a5e0987d0
      t=783548 FINISH seq=2 cmd=0x560a838c87b0 finishEv=0x560a5e0987d0
      t=2109671 START seq=3 cmd=0x560a87c83c90 finishEv=0x560a5df8d200
      t=3324671 FINISH seq=3 cmd=0x560a87c83c90 finishEv=0x560a5df8d200
      t=3329721 START seq=4 cmd=0x560a87c81a10 finishEv=0x560a5e14c8a0
      t=3392741 FINISH seq=4 cmd=0x560a87c81a10 finishEv=0x560a5e14c8a0
      t=4643582 START seq=5 cmd=0x560a87c83dd0 finishEv=0x560a5e42f1d0
      t=5858582 FINISH seq=5 cmd=0x560a87c83dd0 finishEv=0x560a5e42f1d0
      t=7189175 START seq=6 cmd=0x560a87c7f220 finishEv=0x560a5dff88a0
      t=7199776 SUSPEND seq=6 cmd=0x560a87c7f220 finishEv=0x560a5dff88a0

FlashChip ch=10 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x560a838c8490 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10954528
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4544721 START seq=4 cmd=0x560a838ccba0 finishEv=0x560a5e233260
      t=4622741 FINISH seq=4 cmd=0x560a838ccba0 finishEv=0x560a5e233260
      t=4654183 START seq=5 cmd=0x560a87c83c90 finishEv=0x560a5dfe0570
      t=5869183 FINISH seq=5 cmd=0x560a87c83c90 finishEv=0x560a5dfe0570
      t=7199776 START seq=6 cmd=0x560a838c8490 finishEv=0x560a5e546340
      t=8414776 FINISH seq=6 cmd=0x560a838c8490 finishEv=0x560a5e546340
      t=9640667 START seq=7 cmd=0x560a838c8490 finishEv=0x560a5e294220
      t=9718687 FINISH seq=7 cmd=0x560a838c8490 finishEv=0x560a5e294220
      t=9739528 START seq=8 cmd=0x560a838c8490 finishEv=0x560a5e0d27d0
      t=9870403 SUSPEND seq=8 cmd=0x560a838c8490 finishEv=0x560a5e0d27d0

FlashChip ch=11 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x560a87c858d0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8388455
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=685048 START seq=2 cmd=0x560a87c83b50 finishEv=0x560a5e38b670
      t=763068 FINISH seq=2 cmd=0x560a87c83b50 finishEv=0x560a5e38b670
      t=2113420 START seq=3 cmd=0x560a838dcc10 finishEv=0x560a5e355120
      t=3328420 FINISH seq=3 cmd=0x560a838dcc10 finishEv=0x560a5e355120
      t=3329071 START seq=4 cmd=0x560a838d1140 finishEv=0x560a5dfdc400
      t=3407091 FINISH seq=4 cmd=0x560a838d1140 finishEv=0x560a5dfdc400
      t=4653823 START seq=5 cmd=0x560a87c81740 finishEv=0x560a5e546340
      t=5868823 FINISH seq=5 cmd=0x560a87c81740 finishEv=0x560a5e546340
      t=7173455 START seq=6 cmd=0x560a87c858d0 finishEv=0x560a5e3053b0
      t=7184568 SUSPEND seq=6 cmd=0x560a87c858d0 finishEv=0x560a5e3053b0

FlashChip ch=11 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x560a87c81790 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=11050306
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4554962 START seq=4 cmd=0x560a87c81790 finishEv=0x560a5e14c960
      t=4632982 FINISH seq=4 cmd=0x560a87c81790 finishEv=0x560a5e14c960
      t=4664424 START seq=5 cmd=0x560a838dcc10 finishEv=0x560a5e055510
      t=5879424 FINISH seq=5 cmd=0x560a838dcc10 finishEv=0x560a5e055510
      t=7295554 START seq=6 cmd=0x560a87c81790 finishEv=0x560a5e083f90
      t=8510554 FINISH seq=6 cmd=0x560a87c81790 finishEv=0x560a5e083f90
      t=9736445 START seq=7 cmd=0x560a87c81790 finishEv=0x560a5e2cf480
      t=9814465 FINISH seq=7 cmd=0x560a87c81790 finishEv=0x560a5e2cf480
      t=9835306 START seq=8 cmd=0x560a87c81790 finishEv=0x560a5e3487f0
      t=9870403 SUSPEND seq=8 cmd=0x560a87c81790 finishEv=0x560a5e3487f0

FlashChip ch=12 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x560a838c83f0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8358969
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=600899 START seq=2 cmd=0x560a838c8850 finishEv=0x560a5e1b90d0
      t=678919 FINISH seq=2 cmd=0x560a838c8850 finishEv=0x560a5e1b90d0
      t=1925361 START seq=3 cmd=0x560a87c83d30 finishEv=0x560a5e0f91f0
      t=3140361 FINISH seq=3 cmd=0x560a87c83d30 finishEv=0x560a5e0f91f0
      t=4454802 START seq=4 cmd=0x560a87c83b00 finishEv=0x560a5e355120
      t=4532822 FINISH seq=4 cmd=0x560a87c83b00 finishEv=0x560a5e355120
      t=4619217 START seq=5 cmd=0x560a87c7f2c0 finishEv=0x560a5e0ebee0
      t=5834217 FINISH seq=5 cmd=0x560a87c7f2c0 finishEv=0x560a5e0ebee0
      t=7143969 START seq=6 cmd=0x560a838c83f0 finishEv=0x560a5e03d000
      t=7189175 SUSPEND seq=6 cmd=0x560a838c83f0 finishEv=0x560a5e03d000

FlashChip ch=12 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x560a838b8a10 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5408622
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=167308 START seq=1 cmd=0x560a87c81790 finishEv=0x560a5e07e2c0
      t=245328 FINISH seq=1 cmd=0x560a87c81790 finishEv=0x560a5e07e2c0
      t=344408 START seq=2 cmd=0x560a87c81790 finishEv=0x560a5e30c590
      t=422428 FINISH seq=2 cmd=0x560a87c81790 finishEv=0x560a5e30c590
      t=1668870 START seq=3 cmd=0x560a838c3c80 finishEv=0x560a5e065990
      t=2883870 FINISH seq=3 cmd=0x560a838c3c80 finishEv=0x560a5e065990
      t=4193622 START seq=4 cmd=0x560a838b8a10 finishEv=0x560a5e263b40
      t=4497991 SUSPEND seq=4 cmd=0x560a838b8a10 finishEv=0x560a5e263b40

FlashChip ch=13 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x560a87c83c90 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8395459
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=644378 START seq=2 cmd=0x560a838d1b70 finishEv=0x560a5e3e6660
      t=722398 FINISH seq=2 cmd=0x560a838d1b70 finishEv=0x560a5e3e6660
      t=1968840 START seq=3 cmd=0x560a838c88f0 finishEv=0x560a5e4c1110
      t=3183840 FINISH seq=3 cmd=0x560a838c88f0 finishEv=0x560a5e4c1110
      t=4498281 START seq=4 cmd=0x560a87c83dd0 finishEv=0x560a5e3ec3f0
      t=4576301 FINISH seq=4 cmd=0x560a87c83dd0 finishEv=0x560a5e3ec3f0
      t=4640707 START seq=5 cmd=0x560a838d1b70 finishEv=0x560a5dfc81c0
      t=5855707 FINISH seq=5 cmd=0x560a838d1b70 finishEv=0x560a5dfc81c0
      t=7180459 START seq=6 cmd=0x560a87c83c90 finishEv=0x560a5df615f0
      t=7191643 SUSPEND seq=6 cmd=0x560a87c83c90 finishEv=0x560a5df615f0

FlashChip ch=13 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x560a838c3c80 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5414102
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x560a87c81740 finishEv=0x560a5e0fe1a0
      t=225568 FINISH seq=1 cmd=0x560a87c81740 finishEv=0x560a5e0fe1a0
      t=334888 START seq=2 cmd=0x560a87c85920 finishEv=0x560a5e233260
      t=412908 FINISH seq=2 cmd=0x560a87c85920 finishEv=0x560a5e233260
      t=1659350 START seq=3 cmd=0x560a838c88a0 finishEv=0x560a5e294220
      t=2874350 FINISH seq=3 cmd=0x560a838c88a0 finishEv=0x560a5e294220
      t=4199102 START seq=4 cmd=0x560a838c3c80 finishEv=0x560a5e12d880
      t=4519481 SUSPEND seq=4 cmd=0x560a838c3c80 finishEv=0x560a5e12d880

FlashChip ch=14 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x560a87c83dd0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8405409
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=619138 START seq=2 cmd=0x560a87c83ba0 finishEv=0x560a5e4047a0
      t=697158 FINISH seq=2 cmd=0x560a87c83ba0 finishEv=0x560a5e4047a0
      t=1943600 START seq=3 cmd=0x560a87c81790 finishEv=0x560a5e306910
      t=3158600 FINISH seq=3 cmd=0x560a87c81790 finishEv=0x560a5e306910
      t=4458041 START seq=4 cmd=0x560a87c83d30 finishEv=0x560a5e0f91f0
      t=4536061 FINISH seq=4 cmd=0x560a87c83d30 finishEv=0x560a5e0f91f0
      t=4650657 START seq=5 cmd=0x560a838ccba0 finishEv=0x560a5e378f50
      t=5865657 FINISH seq=5 cmd=0x560a838ccba0 finishEv=0x560a5e378f50
      t=7190409 START seq=6 cmd=0x560a87c83dd0 finishEv=0x560a5e28c660
      t=7193575 SUSPEND seq=6 cmd=0x560a87c83dd0 finishEv=0x560a5e28c660

FlashChip ch=14 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x560a838c88a0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5418862
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x560a838c51e0 finishEv=0x560a5e0ae9a0
      t=240568 FINISH seq=1 cmd=0x560a838c51e0 finishEv=0x560a5e0ae9a0
      t=339648 START seq=2 cmd=0x560a838c51e0 finishEv=0x560a5df74e70
      t=417668 FINISH seq=2 cmd=0x560a838c51e0 finishEv=0x560a5df74e70
      t=1664110 START seq=3 cmd=0x560a838dcc60 finishEv=0x560a5e4a20a0
      t=2879110 FINISH seq=3 cmd=0x560a838dcc60 finishEv=0x560a5e4a20a0
      t=4203862 START seq=4 cmd=0x560a838c88a0 finishEv=0x560a5dfa43d0
      t=4529431 SUSPEND seq=4 cmd=0x560a838c88a0 finishEv=0x560a5dfa43d0

FlashChip ch=15 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x560a6ce29a70 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=6987263
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=520348 START seq=7 cmd=0x560a87c81790 finishEv=0x560a5e023270
      t=583368 FINISH seq=7 cmd=0x560a87c81790 finishEv=0x560a5e023270
      t=697879 START seq=8 cmd=0x560a87c83d30 finishEv=0x560a5e3122c0
      t=1912879 FINISH seq=8 cmd=0x560a87c83d30 finishEv=0x560a5e3122c0
      t=3138770 START seq=9 cmd=0x560a87c83b00 finishEv=0x560a5dfdc400
      t=3216790 FINISH seq=9 cmd=0x560a87c83b00 finishEv=0x560a5dfdc400
      t=3237631 START seq=10 cmd=0x560a838c8440 finishEv=0x560a5e496b80
      t=4452631 FINISH seq=10 cmd=0x560a838c8440 finishEv=0x560a5e496b80
      t=5772263 START seq=11 cmd=0x560a6ce29a70 finishEv=0x560a5e14c8a0
      t=5822812 SUSPEND seq=11 cmd=0x560a6ce29a70 finishEv=0x560a5e14c8a0

FlashChip ch=15 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x560a87c83a10 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=4094471
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=78758 START seq=1 cmd=0x560a87c81a10 finishEv=0x560a5e1e92f0
      t=156778 FINISH seq=1 cmd=0x560a87c81a10 finishEv=0x560a5e1e92f0
      t=240858 START seq=2 cmd=0x560a87c81a10 finishEv=0x560a5e022c70
      t=318878 FINISH seq=2 cmd=0x560a87c81a10 finishEv=0x560a5e022c70
      t=428269 START seq=3 cmd=0x560a87c83a60 finishEv=0x560a5e122d10
      t=1643269 FINISH seq=3 cmd=0x560a87c83a60 finishEv=0x560a5e122d10
      t=2879471 START seq=4 cmd=0x560a87c83a10 finishEv=0x560a5e219f70
      t=2879471 SUSPEND seq=4 cmd=0x560a87c83a10 finishEv=0x560a5e219f70


### H1 PHY outstanding die dump (sim_time=8600000001000)

unmatched_finish_events=0

FlashChip ch=0 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55c49ee12920 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3308590
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x55c49ee0c270 finishEv=0x55c47541aa40
      t=585968 FINISH seq=1 cmd=0x55c49ee0c270 finishEv=0x55c47541aa40
      t=680288 START seq=2 cmd=0x55c49ee12920 finishEv=0x55c48de82a30
      t=758308 FINISH seq=2 cmd=0x55c49ee12920 finishEv=0x55c48de82a30
      t=2093590 START seq=3 cmd=0x55c49ee12920 finishEv=0x55c47514b380
      t=2883870 SUSPEND seq=3 cmd=0x55c49ee12920 finishEv=0x55c47514b380

FlashChip ch=0 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55c49ee0c2c0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8383695
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=695578 START seq=2 cmd=0x55c49ee10c90 finishEv=0x55c475167840
      t=773598 FINISH seq=2 cmd=0x55c49ee10c90 finishEv=0x55c475167840
      t=2104191 START seq=3 cmd=0x55c49ee10d80 finishEv=0x55c475500280
      t=3319191 FINISH seq=3 cmd=0x55c49ee10d80 finishEv=0x55c475500280
      t=4545082 START seq=4 cmd=0x55c49ee10bf0 finishEv=0x55c475161b10
      t=4608102 FINISH seq=4 cmd=0x55c49ee10bf0 finishEv=0x55c475161b10
      t=4628943 START seq=5 cmd=0x55c49ee10b50 finishEv=0x55c4755917a0
      t=5843943 FINISH seq=5 cmd=0x55c49ee10b50 finishEv=0x55c4755917a0
      t=7168695 START seq=6 cmd=0x55c49ee0c2c0 finishEv=0x55c47549f2c0
      t=7208284 SUSPEND seq=6 cmd=0x55c49ee0c2c0 finishEv=0x55c47549f2c0

FlashChip ch=1 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55c49ee0c270 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3329431
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x55c49ee12920 finishEv=0x55c4753c0260
      t=585968 FINISH seq=1 cmd=0x55c49ee12920 finishEv=0x55c4753c0260
      t=695288 START seq=2 cmd=0x55c49ee128d0 finishEv=0x55c4751313d0
      t=773308 FINISH seq=2 cmd=0x55c49ee128d0 finishEv=0x55c4751313d0
      t=2114431 START seq=3 cmd=0x55c49ee0c270 finishEv=0x55c4752257d0
      t=3138480 SUSPEND seq=3 cmd=0x55c49ee0c270 finishEv=0x55c4752257d0

FlashChip ch=1 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55c49aa59ba0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8406919
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=680578 START seq=2 cmd=0x55c49ee0c270 finishEv=0x55c4755f2640
      t=758598 FINISH seq=2 cmd=0x55c49ee0c270 finishEv=0x55c4755f2640
      t=2005040 START seq=3 cmd=0x55c49ee10dd0 finishEv=0x55c475531d40
      t=3220040 FINISH seq=3 cmd=0x55c49ee10dd0 finishEv=0x55c475531d40
      t=4553306 START seq=4 cmd=0x55c49ee10c90 finishEv=0x55c47517fb70
      t=4631326 FINISH seq=4 cmd=0x55c49ee10c90 finishEv=0x55c47517fb70
      t=4652167 START seq=5 cmd=0x55c49ee10d30 finishEv=0x55c475531d40
      t=5867167 FINISH seq=5 cmd=0x55c49ee10d30 finishEv=0x55c475531d40
      t=7191919 START seq=6 cmd=0x55c49aa59ba0 finishEv=0x55c4753c0260
      t=7208284 SUSPEND seq=6 cmd=0x55c49aa59ba0 finishEv=0x55c4753c0260

FlashChip ch=2 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55c49aa557b0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55c49aa69c10 finishEv=0x55c475253d70
      t=319598 FINISH seq=4 cmd=0x55c49aa69c10 finishEv=0x55c475253d70
      t=340368 START seq=5 cmd=0x55c49aa69c10 finishEv=0x55c475106940
      t=403388 FINISH seq=5 cmd=0x55c49aa69c10 finishEv=0x55c475106940
      t=424158 START seq=6 cmd=0x55c49ee12920 finishEv=0x55c475223670
      t=487178 FINISH seq=6 cmd=0x55c49ee12920 finishEv=0x55c475223670
      t=606738 START seq=7 cmd=0x55c49ee10d80 finishEv=0x55c475161b10
      t=684758 FINISH seq=7 cmd=0x55c49ee10d80 finishEv=0x55c475161b10
      t=814629 START seq=8 cmd=0x55c49aa557b0 finishEv=0x55c475542f60
      t=1643269 SUSPEND seq=8 cmd=0x55c49aa557b0 finishEv=0x55c475542f60

FlashChip ch=3 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55c49ee0e9c0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2034749
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55c49ee12920 finishEv=0x55c475690600
      t=319598 FINISH seq=4 cmd=0x55c49ee12920 finishEv=0x55c475690600
      t=340368 START seq=5 cmd=0x55c49ee10a60 finishEv=0x55c47535f420
      t=403388 FINISH seq=5 cmd=0x55c49ee10a60 finishEv=0x55c47535f420
      t=424158 START seq=6 cmd=0x55c49ee12880 finishEv=0x55c4754fa550
      t=487178 FINISH seq=6 cmd=0x55c49ee12880 finishEv=0x55c4754fa550
      t=606738 START seq=7 cmd=0x55c49aa5e140 finishEv=0x55c4754e7eb0
      t=684758 FINISH seq=7 cmd=0x55c49aa5e140 finishEv=0x55c4754e7eb0
      t=819749 START seq=8 cmd=0x55c49ee0e9c0 finishEv=0x55c4755da290
      t=1648749 SUSPEND seq=8 cmd=0x55c49ee0e9c0 finishEv=0x55c4755da290

FlashChip ch=4 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55c49aa63ab0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55c49ee0e6a0 finishEv=0x55c4755a8ed0
      t=319598 FINISH seq=4 cmd=0x55c49ee0e6a0 finishEv=0x55c4755a8ed0
      t=340368 START seq=5 cmd=0x55c49ee10ab0 finishEv=0x55c4756051e0
      t=403388 FINISH seq=5 cmd=0x55c49ee10ab0 finishEv=0x55c4756051e0
      t=424158 START seq=6 cmd=0x55c49ee0e830 finishEv=0x55c4755d4560
      t=487178 FINISH seq=6 cmd=0x55c49ee0e830 finishEv=0x55c4755d4560
      t=606738 START seq=7 cmd=0x55c49ee0e9c0 finishEv=0x55c4964a1540
      t=684758 FINISH seq=7 cmd=0x55c49ee0e9c0 finishEv=0x55c4964a1540
      t=814629 START seq=8 cmd=0x55c49aa63ab0 finishEv=0x55c475278be0
      t=1653509 SUSPEND seq=8 cmd=0x55c49aa63ab0 finishEv=0x55c475278be0

FlashChip ch=4 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55c49aa5e140 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10973637
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=3354671 START seq=4 cmd=0x55c49ee10ce0 finishEv=0x55c4754e2120
      t=3432691 FINISH seq=4 cmd=0x55c49ee10ce0 finishEv=0x55c4754e2120
      t=4679133 START seq=5 cmd=0x55c49ee0e970 finishEv=0x55c4751858a0
      t=5894133 FINISH seq=5 cmd=0x55c49ee0e970 finishEv=0x55c4751858a0
      t=7218885 START seq=6 cmd=0x55c49aa5e140 finishEv=0x55c4753b2a30
      t=8433885 FINISH seq=6 cmd=0x55c49aa5e140 finishEv=0x55c4753b2a30
      t=8434175 START seq=7 cmd=0x55c49aa5e140 finishEv=0x55c4756d3340
      t=8512195 FINISH seq=7 cmd=0x55c49aa5e140 finishEv=0x55c4756d3340
      t=9758637 START seq=8 cmd=0x55c49aa5e140 finishEv=0x55c47516d570
      t=9870403 SUSPEND seq=8 cmd=0x55c49aa5e140 finishEv=0x55c47516d570

FlashChip ch=5 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55c49ee10c40 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2004389
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55c49ee10ba0 finishEv=0x55c4752afd10
      t=319598 FINISH seq=4 cmd=0x55c49ee10ba0 finishEv=0x55c4752afd10
      t=340368 START seq=5 cmd=0x55c49ee10b00 finishEv=0x55c4751afc70
      t=403388 FINISH seq=5 cmd=0x55c49ee10b00 finishEv=0x55c4751afc70
      t=424158 START seq=6 cmd=0x55c49aa63ab0 finishEv=0x55c475549ad0
      t=487178 FINISH seq=6 cmd=0x55c49aa63ab0 finishEv=0x55c475549ad0
      t=581498 START seq=7 cmd=0x55c49ee10d30 finishEv=0x55c4750d6380
      t=659518 FINISH seq=7 cmd=0x55c49ee10d30 finishEv=0x55c4750d6380
      t=789389 START seq=8 cmd=0x55c49ee10c40 finishEv=0x55c47546eb00
      t=1658269 SUSPEND seq=8 cmd=0x55c49ee10c40 finishEv=0x55c47546eb00

FlashChip ch=5 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55c49ee0e740 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10933397
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4555032 START seq=4 cmd=0x55c49aa69c10 finishEv=0x55c4751551c0
      t=4618052 FINISH seq=4 cmd=0x55c49aa69c10 finishEv=0x55c4751551c0
      t=4638893 START seq=5 cmd=0x55c49aa55490 finishEv=0x55c47535f420
      t=5853893 FINISH seq=5 cmd=0x55c49aa55490 finishEv=0x55c47535f420
      t=7178645 START seq=6 cmd=0x55c49ee0e740 finishEv=0x55c475505f50
      t=8393645 FINISH seq=6 cmd=0x55c49ee0e740 finishEv=0x55c475505f50
      t=9619536 START seq=7 cmd=0x55c49ee0e740 finishEv=0x55c475505f50
      t=9697556 FINISH seq=7 cmd=0x55c49ee0e740 finishEv=0x55c475505f50
      t=9718397 START seq=8 cmd=0x55c49ee0e740 finishEv=0x55c4752d8a00
      t=9870403 SUSPEND seq=8 cmd=0x55c49ee0e740 finishEv=0x55c4752d8a00

FlashChip ch=6 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55c49ee0e830 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2025520
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55c49ee10bf0 finishEv=0x55c4753762f0
      t=319598 FINISH seq=4 cmd=0x55c49ee10bf0 finishEv=0x55c4753762f0
      t=340368 START seq=5 cmd=0x55c49ee127e0 finishEv=0x55c47520b2c0
      t=403388 FINISH seq=5 cmd=0x55c49ee127e0 finishEv=0x55c47520b2c0
      t=424158 START seq=6 cmd=0x55c49ee0c220 finishEv=0x55c47558ba70
      t=487178 FINISH seq=6 cmd=0x55c49ee0c220 finishEv=0x55c47558ba70
      t=606738 START seq=7 cmd=0x55c49aa63ab0 finishEv=0x55c4751e0950
      t=684758 FINISH seq=7 cmd=0x55c49aa63ab0 finishEv=0x55c4751e0950
      t=810520 START seq=8 cmd=0x55c49ee0e830 finishEv=0x55c4754e7eb0
      t=1912879 SUSPEND seq=8 cmd=0x55c49ee0e830 finishEv=0x55c4754e7eb0

FlashChip ch=6 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55c49ee10bf0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7077768
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x55c49aa69c10 finishEv=0x55c4751b0270
      t=685048 FINISH seq=7 cmd=0x55c49aa69c10 finishEv=0x55c4751b0270
      t=789679 START seq=8 cmd=0x55c49ee10bf0 finishEv=0x55c47511a200
      t=2004679 FINISH seq=8 cmd=0x55c49ee10bf0 finishEv=0x55c47511a200
      t=3239155 START seq=9 cmd=0x55c49ee10b50 finishEv=0x55c4755917a0
      t=3302175 FINISH seq=9 cmd=0x55c49ee10b50 finishEv=0x55c4755917a0
      t=3323016 START seq=10 cmd=0x55c49aa55490 finishEv=0x55c4751afc70
      t=4538016 FINISH seq=10 cmd=0x55c49aa55490 finishEv=0x55c4751afc70
      t=5862768 START seq=11 cmd=0x55c49ee10bf0 finishEv=0x55c47517fb70
      t=5862768 SUSPEND seq=11 cmd=0x55c49ee10bf0 finishEv=0x55c47517fb70

FlashChip ch=7 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55c49aa553a0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7044233
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=597438 START seq=7 cmd=0x55c49ee10dd0 finishEv=0x55c4755309c0
      t=660458 FINISH seq=7 cmd=0x55c49ee10dd0 finishEv=0x55c4755309c0
      t=769849 START seq=8 cmd=0x55c49ee0e7e0 finishEv=0x55c4756d0b20
      t=1984849 FINISH seq=8 cmd=0x55c49ee0e7e0 finishEv=0x55c4756d0b20
      t=3205620 START seq=9 cmd=0x55c49ee0c2c0 finishEv=0x55c4753cbf60
      t=3283640 FINISH seq=9 cmd=0x55c49ee0c2c0 finishEv=0x55c4753cbf60
      t=3304481 START seq=10 cmd=0x55c49aa558f0 finishEv=0x55c475579b70
      t=4519481 FINISH seq=10 cmd=0x55c49aa558f0 finishEv=0x55c475579b70
      t=5829233 START seq=11 cmd=0x55c49aa553a0 finishEv=0x55c475420260
      t=5858582 SUSPEND seq=11 cmd=0x55c49aa553a0 finishEv=0x55c475420260

FlashChip ch=8 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55c49ee10d80 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7054183
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x55c49ee0e970 finishEv=0x55c475548cf0
      t=670048 FINISH seq=7 cmd=0x55c49ee0e970 finishEv=0x55c475548cf0
      t=774679 START seq=8 cmd=0x55c49ee10dd0 finishEv=0x55c4753cbf60
      t=1989679 FINISH seq=8 cmd=0x55c49ee10dd0 finishEv=0x55c4753cbf60
      t=3215570 START seq=9 cmd=0x55c49aa55490 finishEv=0x55c475161b10
      t=3293590 FINISH seq=9 cmd=0x55c49aa55490 finishEv=0x55c475161b10
      t=3314431 START seq=10 cmd=0x55c49ee0c2c0 finishEv=0x55c4755917a0
      t=4529431 FINISH seq=10 cmd=0x55c49ee0c2c0 finishEv=0x55c4755917a0
      t=5839183 START seq=11 cmd=0x55c49ee10d80 finishEv=0x55c4751b5fa0
      t=5865657 SUSPEND seq=11 cmd=0x55c49ee10d80 finishEv=0x55c4751b5fa0

FlashChip ch=9 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55c49ee10b00 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7069254
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=596788 START seq=7 cmd=0x55c49ee10c40 finishEv=0x55c475579b70
      t=674808 FINISH seq=7 cmd=0x55c49ee10c40 finishEv=0x55c475579b70
      t=784199 START seq=8 cmd=0x55c49ee10b50 finishEv=0x55c475161b10
      t=1999199 FINISH seq=8 cmd=0x55c49ee10b50 finishEv=0x55c475161b10
      t=3225090 START seq=9 cmd=0x55c49aa59ba0 finishEv=0x55c475468d70
      t=3303110 FINISH seq=9 cmd=0x55c49aa59ba0 finishEv=0x55c475468d70
      t=3323951 START seq=10 cmd=0x55c49ee10b50 finishEv=0x55c47564e110
      t=4538951 FINISH seq=10 cmd=0x55c49ee10b50 finishEv=0x55c47564e110
      t=5854254 START seq=11 cmd=0x55c49ee10b00 finishEv=0x55c475167840
      t=5867167 SUSPEND seq=11 cmd=0x55c49ee10b00 finishEv=0x55c475167840

FlashChip ch=10 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55c49ee0c220 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8404175
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=705528 START seq=2 cmd=0x55c49aa557b0 finishEv=0x55c4752257d0
      t=783548 FINISH seq=2 cmd=0x55c49aa557b0 finishEv=0x55c4752257d0
      t=2109671 START seq=3 cmd=0x55c49ee10c90 finishEv=0x55c47511a200
      t=3324671 FINISH seq=3 cmd=0x55c49ee10c90 finishEv=0x55c47511a200
      t=3329721 START seq=4 cmd=0x55c49ee0ea10 finishEv=0x55c4752d98a0
      t=3392741 FINISH seq=4 cmd=0x55c49ee0ea10 finishEv=0x55c4752d98a0
      t=4643582 START seq=5 cmd=0x55c49ee10dd0 finishEv=0x55c4755bc1d0
      t=5858582 FINISH seq=5 cmd=0x55c49ee10dd0 finishEv=0x55c4755bc1d0
      t=7189175 START seq=6 cmd=0x55c49ee0c220 finishEv=0x55c4751858a0
      t=7199776 SUSPEND seq=6 cmd=0x55c49ee0c220 finishEv=0x55c4751858a0

FlashChip ch=10 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55c49aa55490 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10954528
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4544721 START seq=4 cmd=0x55c49aa59ba0 finishEv=0x55c4753c0260
      t=4622741 FINISH seq=4 cmd=0x55c49aa59ba0 finishEv=0x55c4753c0260
      t=4654183 START seq=5 cmd=0x55c49ee10c90 finishEv=0x55c47516d570
      t=5869183 FINISH seq=5 cmd=0x55c49ee10c90 finishEv=0x55c47516d570
      t=7199776 START seq=6 cmd=0x55c49aa55490 finishEv=0x55c4756d3340
      t=8414776 FINISH seq=6 cmd=0x55c49aa55490 finishEv=0x55c4756d3340
      t=9640667 START seq=7 cmd=0x55c49aa55490 finishEv=0x55c475421220
      t=9718687 FINISH seq=7 cmd=0x55c49aa55490 finishEv=0x55c475421220
      t=9739528 START seq=8 cmd=0x55c49aa55490 finishEv=0x55c47525f7d0
      t=9870403 SUSPEND seq=8 cmd=0x55c49aa55490 finishEv=0x55c47525f7d0

FlashChip ch=11 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55c49ee128d0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8388455
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=685048 START seq=2 cmd=0x55c49ee10b50 finishEv=0x55c475518670
      t=763068 FINISH seq=2 cmd=0x55c49ee10b50 finishEv=0x55c475518670
      t=2113420 START seq=3 cmd=0x55c49aa69c10 finishEv=0x55c4754e2120
      t=3328420 FINISH seq=3 cmd=0x55c49aa69c10 finishEv=0x55c4754e2120
      t=3329071 START seq=4 cmd=0x55c49aa5e140 finishEv=0x55c475169400
      t=3407091 FINISH seq=4 cmd=0x55c49aa5e140 finishEv=0x55c475169400
      t=4653823 START seq=5 cmd=0x55c49ee0e740 finishEv=0x55c4756d3340
      t=5868823 FINISH seq=5 cmd=0x55c49ee0e740 finishEv=0x55c4756d3340
      t=7173455 START seq=6 cmd=0x55c49ee128d0 finishEv=0x55c4754923b0
      t=7184568 SUSPEND seq=6 cmd=0x55c49ee128d0 finishEv=0x55c4754923b0

FlashChip ch=11 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55c49ee0e790 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=11050306
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4554962 START seq=4 cmd=0x55c49ee0e790 finishEv=0x55c4752d9960
      t=4632982 FINISH seq=4 cmd=0x55c49ee0e790 finishEv=0x55c4752d9960
      t=4664424 START seq=5 cmd=0x55c49aa69c10 finishEv=0x55c4751e2510
      t=5879424 FINISH seq=5 cmd=0x55c49aa69c10 finishEv=0x55c4751e2510
      t=7295554 START seq=6 cmd=0x55c49ee0e790 finishEv=0x55c475210f90
      t=8510554 FINISH seq=6 cmd=0x55c49ee0e790 finishEv=0x55c475210f90
      t=9736445 START seq=7 cmd=0x55c49ee0e790 finishEv=0x55c47545c480
      t=9814465 FINISH seq=7 cmd=0x55c49ee0e790 finishEv=0x55c47545c480
      t=9835306 START seq=8 cmd=0x55c49ee0e790 finishEv=0x55c4754d57f0
      t=9870403 SUSPEND seq=8 cmd=0x55c49ee0e790 finishEv=0x55c4754d57f0

FlashChip ch=12 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55c49aa553f0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8358969
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=600899 START seq=2 cmd=0x55c49aa55850 finishEv=0x55c4753460d0
      t=678919 FINISH seq=2 cmd=0x55c49aa55850 finishEv=0x55c4753460d0
      t=1925361 START seq=3 cmd=0x55c49ee10d30 finishEv=0x55c4752861f0
      t=3140361 FINISH seq=3 cmd=0x55c49ee10d30 finishEv=0x55c4752861f0
      t=4454802 START seq=4 cmd=0x55c49ee10b00 finishEv=0x55c4754e2120
      t=4532822 FINISH seq=4 cmd=0x55c49ee10b00 finishEv=0x55c4754e2120
      t=4619217 START seq=5 cmd=0x55c49ee0c2c0 finishEv=0x55c475278ee0
      t=5834217 FINISH seq=5 cmd=0x55c49ee0c2c0 finishEv=0x55c475278ee0
      t=7143969 START seq=6 cmd=0x55c49aa553f0 finishEv=0x55c4751ca000
      t=7189175 SUSPEND seq=6 cmd=0x55c49aa553f0 finishEv=0x55c4751ca000

FlashChip ch=12 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55c49aa45a10 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5408622
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=167308 START seq=1 cmd=0x55c49ee0e790 finishEv=0x55c47520b2c0
      t=245328 FINISH seq=1 cmd=0x55c49ee0e790 finishEv=0x55c47520b2c0
      t=344408 START seq=2 cmd=0x55c49ee0e790 finishEv=0x55c475499590
      t=422428 FINISH seq=2 cmd=0x55c49ee0e790 finishEv=0x55c475499590
      t=1668870 START seq=3 cmd=0x55c49aa50c80 finishEv=0x55c4751f2990
      t=2883870 FINISH seq=3 cmd=0x55c49aa50c80 finishEv=0x55c4751f2990
      t=4193622 START seq=4 cmd=0x55c49aa45a10 finishEv=0x55c4753f0b40
      t=4497991 SUSPEND seq=4 cmd=0x55c49aa45a10 finishEv=0x55c4753f0b40

FlashChip ch=13 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55c49ee10c90 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8395459
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=644378 START seq=2 cmd=0x55c49aa5eb70 finishEv=0x55c475573660
      t=722398 FINISH seq=2 cmd=0x55c49aa5eb70 finishEv=0x55c475573660
      t=1968840 START seq=3 cmd=0x55c49aa558f0 finishEv=0x55c47564e110
      t=3183840 FINISH seq=3 cmd=0x55c49aa558f0 finishEv=0x55c47564e110
      t=4498281 START seq=4 cmd=0x55c49ee10dd0 finishEv=0x55c4755793f0
      t=4576301 FINISH seq=4 cmd=0x55c49ee10dd0 finishEv=0x55c4755793f0
      t=4640707 START seq=5 cmd=0x55c49aa5eb70 finishEv=0x55c4751551c0
      t=5855707 FINISH seq=5 cmd=0x55c49aa5eb70 finishEv=0x55c4751551c0
      t=7180459 START seq=6 cmd=0x55c49ee10c90 finishEv=0x55c4750ee5f0
      t=7191643 SUSPEND seq=6 cmd=0x55c49ee10c90 finishEv=0x55c4750ee5f0

FlashChip ch=13 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55c49aa50c80 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5414102
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x55c49ee0e740 finishEv=0x55c47528b1a0
      t=225568 FINISH seq=1 cmd=0x55c49ee0e740 finishEv=0x55c47528b1a0
      t=334888 START seq=2 cmd=0x55c49ee12920 finishEv=0x55c4753c0260
      t=412908 FINISH seq=2 cmd=0x55c49ee12920 finishEv=0x55c4753c0260
      t=1659350 START seq=3 cmd=0x55c49aa558a0 finishEv=0x55c475421220
      t=2874350 FINISH seq=3 cmd=0x55c49aa558a0 finishEv=0x55c475421220
      t=4199102 START seq=4 cmd=0x55c49aa50c80 finishEv=0x55c4752ba880
      t=4519481 SUSPEND seq=4 cmd=0x55c49aa50c80 finishEv=0x55c4752ba880

FlashChip ch=14 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55c49ee10dd0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8405409
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=619138 START seq=2 cmd=0x55c49ee10ba0 finishEv=0x55c4755917a0
      t=697158 FINISH seq=2 cmd=0x55c49ee10ba0 finishEv=0x55c4755917a0
      t=1943600 START seq=3 cmd=0x55c49ee0e790 finishEv=0x55c475493910
      t=3158600 FINISH seq=3 cmd=0x55c49ee0e790 finishEv=0x55c475493910
      t=4458041 START seq=4 cmd=0x55c49ee10d30 finishEv=0x55c4752861f0
      t=4536061 FINISH seq=4 cmd=0x55c49ee10d30 finishEv=0x55c4752861f0
      t=4650657 START seq=5 cmd=0x55c49aa59ba0 finishEv=0x55c475505f50
      t=5865657 FINISH seq=5 cmd=0x55c49aa59ba0 finishEv=0x55c475505f50
      t=7190409 START seq=6 cmd=0x55c49ee10dd0 finishEv=0x55c475419660
      t=7193575 SUSPEND seq=6 cmd=0x55c49ee10dd0 finishEv=0x55c475419660

FlashChip ch=14 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55c49aa558a0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5418862
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x55c49aa521e0 finishEv=0x55c47523b9a0
      t=240568 FINISH seq=1 cmd=0x55c49aa521e0 finishEv=0x55c47523b9a0
      t=339648 START seq=2 cmd=0x55c49aa521e0 finishEv=0x55c475101e70
      t=417668 FINISH seq=2 cmd=0x55c49aa521e0 finishEv=0x55c475101e70
      t=1664110 START seq=3 cmd=0x55c49aa69c60 finishEv=0x55c47562f0a0
      t=2879110 FINISH seq=3 cmd=0x55c49aa69c60 finishEv=0x55c47562f0a0
      t=4203862 START seq=4 cmd=0x55c49aa558a0 finishEv=0x55c4751313d0
      t=4529431 SUSPEND seq=4 cmd=0x55c49aa558a0 finishEv=0x55c4751313d0

FlashChip ch=15 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55c483fb6a70 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=6987263
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=520348 START seq=7 cmd=0x55c49ee0e790 finishEv=0x55c4751b0270
      t=583368 FINISH seq=7 cmd=0x55c49ee0e790 finishEv=0x55c4751b0270
      t=697879 START seq=8 cmd=0x55c49ee10d30 finishEv=0x55c47549f2c0
      t=1912879 FINISH seq=8 cmd=0x55c49ee10d30 finishEv=0x55c47549f2c0
      t=3138770 START seq=9 cmd=0x55c49ee10b00 finishEv=0x55c475169400
      t=3216790 FINISH seq=9 cmd=0x55c49ee10b00 finishEv=0x55c475169400
      t=3237631 START seq=10 cmd=0x55c49aa55440 finishEv=0x55c475623b80
      t=4452631 FINISH seq=10 cmd=0x55c49aa55440 finishEv=0x55c475623b80
      t=5772263 START seq=11 cmd=0x55c483fb6a70 finishEv=0x55c4752d98a0
      t=5822812 SUSPEND seq=11 cmd=0x55c483fb6a70 finishEv=0x55c4752d98a0

FlashChip ch=15 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55c49ee10a10 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=4094471
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=78758 START seq=1 cmd=0x55c49ee0ea10 finishEv=0x55c4753762f0
      t=156778 FINISH seq=1 cmd=0x55c49ee0ea10 finishEv=0x55c4753762f0
      t=240858 START seq=2 cmd=0x55c49ee0ea10 finishEv=0x55c4751afc70
      t=318878 FINISH seq=2 cmd=0x55c49ee0ea10 finishEv=0x55c4751afc70
      t=428269 START seq=3 cmd=0x55c49ee10a60 finishEv=0x55c4752afd10
      t=1643269 FINISH seq=3 cmd=0x55c49ee10a60 finishEv=0x55c4752afd10
      t=2879471 START seq=4 cmd=0x55c49ee10a10 finishEv=0x55c4753a6f70
      t=2879471 SUSPEND seq=4 cmd=0x55c49ee10a10 finishEv=0x55c4753a6f70


### H1 PHY outstanding die dump (sim_time=8600000001000)

unmatched_finish_events=0

FlashChip ch=0 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5611b0b46920 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3308590
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x5611b0b40270 finishEv=0x56118714ea40
      t=585968 FINISH seq=1 cmd=0x5611b0b40270 finishEv=0x56118714ea40
      t=680288 START seq=2 cmd=0x5611b0b46920 finishEv=0x56119fbb6a30
      t=758308 FINISH seq=2 cmd=0x5611b0b46920 finishEv=0x56119fbb6a30
      t=2093590 START seq=3 cmd=0x5611b0b46920 finishEv=0x561186e7f380
      t=2883870 SUSPEND seq=3 cmd=0x5611b0b46920 finishEv=0x561186e7f380

FlashChip ch=0 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5611b0b402c0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8383695
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=695578 START seq=2 cmd=0x5611b0b44c90 finishEv=0x561186e9b840
      t=773598 FINISH seq=2 cmd=0x5611b0b44c90 finishEv=0x561186e9b840
      t=2104191 START seq=3 cmd=0x5611b0b44d80 finishEv=0x561187234280
      t=3319191 FINISH seq=3 cmd=0x5611b0b44d80 finishEv=0x561187234280
      t=4545082 START seq=4 cmd=0x5611b0b44bf0 finishEv=0x561186e95b10
      t=4608102 FINISH seq=4 cmd=0x5611b0b44bf0 finishEv=0x561186e95b10
      t=4628943 START seq=5 cmd=0x5611b0b44b50 finishEv=0x5611872c57a0
      t=5843943 FINISH seq=5 cmd=0x5611b0b44b50 finishEv=0x5611872c57a0
      t=7168695 START seq=6 cmd=0x5611b0b402c0 finishEv=0x5611871d32c0
      t=7208284 SUSPEND seq=6 cmd=0x5611b0b402c0 finishEv=0x5611871d32c0

FlashChip ch=1 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5611b0b40270 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3329431
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x5611b0b46920 finishEv=0x5611870f4260
      t=585968 FINISH seq=1 cmd=0x5611b0b46920 finishEv=0x5611870f4260
      t=695288 START seq=2 cmd=0x5611b0b468d0 finishEv=0x561186e653d0
      t=773308 FINISH seq=2 cmd=0x5611b0b468d0 finishEv=0x561186e653d0
      t=2114431 START seq=3 cmd=0x5611b0b40270 finishEv=0x561186f597d0
      t=3138480 SUSPEND seq=3 cmd=0x5611b0b40270 finishEv=0x561186f597d0

FlashChip ch=1 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5611ac78dba0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8406919
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=680578 START seq=2 cmd=0x5611b0b40270 finishEv=0x561187326640
      t=758598 FINISH seq=2 cmd=0x5611b0b40270 finishEv=0x561187326640
      t=2005040 START seq=3 cmd=0x5611b0b44dd0 finishEv=0x561187265d40
      t=3220040 FINISH seq=3 cmd=0x5611b0b44dd0 finishEv=0x561187265d40
      t=4553306 START seq=4 cmd=0x5611b0b44c90 finishEv=0x561186eb3b70
      t=4631326 FINISH seq=4 cmd=0x5611b0b44c90 finishEv=0x561186eb3b70
      t=4652167 START seq=5 cmd=0x5611b0b44d30 finishEv=0x561187265d40
      t=5867167 FINISH seq=5 cmd=0x5611b0b44d30 finishEv=0x561187265d40
      t=7191919 START seq=6 cmd=0x5611ac78dba0 finishEv=0x5611870f4260
      t=7208284 SUSPEND seq=6 cmd=0x5611ac78dba0 finishEv=0x5611870f4260

FlashChip ch=2 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5611ac7897b0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5611ac79dc10 finishEv=0x561186f87d70
      t=319598 FINISH seq=4 cmd=0x5611ac79dc10 finishEv=0x561186f87d70
      t=340368 START seq=5 cmd=0x5611ac79dc10 finishEv=0x561186e3a940
      t=403388 FINISH seq=5 cmd=0x5611ac79dc10 finishEv=0x561186e3a940
      t=424158 START seq=6 cmd=0x5611b0b46920 finishEv=0x561186f57670
      t=487178 FINISH seq=6 cmd=0x5611b0b46920 finishEv=0x561186f57670
      t=606738 START seq=7 cmd=0x5611b0b44d80 finishEv=0x561186e95b10
      t=684758 FINISH seq=7 cmd=0x5611b0b44d80 finishEv=0x561186e95b10
      t=814629 START seq=8 cmd=0x5611ac7897b0 finishEv=0x561187276f60
      t=1643269 SUSPEND seq=8 cmd=0x5611ac7897b0 finishEv=0x561187276f60

FlashChip ch=3 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5611b0b429c0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2034749
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5611b0b46920 finishEv=0x5611873c4600
      t=319598 FINISH seq=4 cmd=0x5611b0b46920 finishEv=0x5611873c4600
      t=340368 START seq=5 cmd=0x5611b0b44a60 finishEv=0x561187093420
      t=403388 FINISH seq=5 cmd=0x5611b0b44a60 finishEv=0x561187093420
      t=424158 START seq=6 cmd=0x5611b0b46880 finishEv=0x56118722e550
      t=487178 FINISH seq=6 cmd=0x5611b0b46880 finishEv=0x56118722e550
      t=606738 START seq=7 cmd=0x5611ac792140 finishEv=0x56118721beb0
      t=684758 FINISH seq=7 cmd=0x5611ac792140 finishEv=0x56118721beb0
      t=819749 START seq=8 cmd=0x5611b0b429c0 finishEv=0x56118730e290
      t=1648749 SUSPEND seq=8 cmd=0x5611b0b429c0 finishEv=0x56118730e290

FlashChip ch=4 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5611ac797ab0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5611b0b426a0 finishEv=0x5611872dced0
      t=319598 FINISH seq=4 cmd=0x5611b0b426a0 finishEv=0x5611872dced0
      t=340368 START seq=5 cmd=0x5611b0b44ab0 finishEv=0x5611873391e0
      t=403388 FINISH seq=5 cmd=0x5611b0b44ab0 finishEv=0x5611873391e0
      t=424158 START seq=6 cmd=0x5611b0b42830 finishEv=0x561187308560
      t=487178 FINISH seq=6 cmd=0x5611b0b42830 finishEv=0x561187308560
      t=606738 START seq=7 cmd=0x5611b0b429c0 finishEv=0x5611a81d5540
      t=684758 FINISH seq=7 cmd=0x5611b0b429c0 finishEv=0x5611a81d5540
      t=814629 START seq=8 cmd=0x5611ac797ab0 finishEv=0x561186facbe0
      t=1653509 SUSPEND seq=8 cmd=0x5611ac797ab0 finishEv=0x561186facbe0

FlashChip ch=4 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5611ac792140 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10973637
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=3354671 START seq=4 cmd=0x5611b0b44ce0 finishEv=0x561187216120
      t=3432691 FINISH seq=4 cmd=0x5611b0b44ce0 finishEv=0x561187216120
      t=4679133 START seq=5 cmd=0x5611b0b42970 finishEv=0x561186eb98a0
      t=5894133 FINISH seq=5 cmd=0x5611b0b42970 finishEv=0x561186eb98a0
      t=7218885 START seq=6 cmd=0x5611ac792140 finishEv=0x5611870e6a30
      t=8433885 FINISH seq=6 cmd=0x5611ac792140 finishEv=0x5611870e6a30
      t=8434175 START seq=7 cmd=0x5611ac792140 finishEv=0x561187407340
      t=8512195 FINISH seq=7 cmd=0x5611ac792140 finishEv=0x561187407340
      t=9758637 START seq=8 cmd=0x5611ac792140 finishEv=0x561186ea1570
      t=9870403 SUSPEND seq=8 cmd=0x5611ac792140 finishEv=0x561186ea1570

FlashChip ch=5 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5611b0b44c40 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2004389
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5611b0b44ba0 finishEv=0x561186fe3d10
      t=319598 FINISH seq=4 cmd=0x5611b0b44ba0 finishEv=0x561186fe3d10
      t=340368 START seq=5 cmd=0x5611b0b44b00 finishEv=0x561186ee3c70
      t=403388 FINISH seq=5 cmd=0x5611b0b44b00 finishEv=0x561186ee3c70
      t=424158 START seq=6 cmd=0x5611ac797ab0 finishEv=0x56118727dad0
      t=487178 FINISH seq=6 cmd=0x5611ac797ab0 finishEv=0x56118727dad0
      t=581498 START seq=7 cmd=0x5611b0b44d30 finishEv=0x561186e0a380
      t=659518 FINISH seq=7 cmd=0x5611b0b44d30 finishEv=0x561186e0a380
      t=789389 START seq=8 cmd=0x5611b0b44c40 finishEv=0x5611871a2b00
      t=1658269 SUSPEND seq=8 cmd=0x5611b0b44c40 finishEv=0x5611871a2b00

FlashChip ch=5 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5611b0b42740 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10933397
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4555032 START seq=4 cmd=0x5611ac79dc10 finishEv=0x561186e891c0
      t=4618052 FINISH seq=4 cmd=0x5611ac79dc10 finishEv=0x561186e891c0
      t=4638893 START seq=5 cmd=0x5611ac789490 finishEv=0x561187093420
      t=5853893 FINISH seq=5 cmd=0x5611ac789490 finishEv=0x561187093420
      t=7178645 START seq=6 cmd=0x5611b0b42740 finishEv=0x561187239f50
      t=8393645 FINISH seq=6 cmd=0x5611b0b42740 finishEv=0x561187239f50
      t=9619536 START seq=7 cmd=0x5611b0b42740 finishEv=0x561187239f50
      t=9697556 FINISH seq=7 cmd=0x5611b0b42740 finishEv=0x561187239f50
      t=9718397 START seq=8 cmd=0x5611b0b42740 finishEv=0x56118700ca00
      t=9870403 SUSPEND seq=8 cmd=0x5611b0b42740 finishEv=0x56118700ca00

FlashChip ch=6 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5611b0b42830 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2025520
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5611b0b44bf0 finishEv=0x5611870aa2f0
      t=319598 FINISH seq=4 cmd=0x5611b0b44bf0 finishEv=0x5611870aa2f0
      t=340368 START seq=5 cmd=0x5611b0b467e0 finishEv=0x561186f3f2c0
      t=403388 FINISH seq=5 cmd=0x5611b0b467e0 finishEv=0x561186f3f2c0
      t=424158 START seq=6 cmd=0x5611b0b40220 finishEv=0x5611872bfa70
      t=487178 FINISH seq=6 cmd=0x5611b0b40220 finishEv=0x5611872bfa70
      t=606738 START seq=7 cmd=0x5611ac797ab0 finishEv=0x561186f14950
      t=684758 FINISH seq=7 cmd=0x5611ac797ab0 finishEv=0x561186f14950
      t=810520 START seq=8 cmd=0x5611b0b42830 finishEv=0x56118721beb0
      t=1912879 SUSPEND seq=8 cmd=0x5611b0b42830 finishEv=0x56118721beb0

FlashChip ch=6 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5611b0b44bf0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7077768
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x5611ac79dc10 finishEv=0x561186ee4270
      t=685048 FINISH seq=7 cmd=0x5611ac79dc10 finishEv=0x561186ee4270
      t=789679 START seq=8 cmd=0x5611b0b44bf0 finishEv=0x561186e4e200
      t=2004679 FINISH seq=8 cmd=0x5611b0b44bf0 finishEv=0x561186e4e200
      t=3239155 START seq=9 cmd=0x5611b0b44b50 finishEv=0x5611872c57a0
      t=3302175 FINISH seq=9 cmd=0x5611b0b44b50 finishEv=0x5611872c57a0
      t=3323016 START seq=10 cmd=0x5611ac789490 finishEv=0x561186ee3c70
      t=4538016 FINISH seq=10 cmd=0x5611ac789490 finishEv=0x561186ee3c70
      t=5862768 START seq=11 cmd=0x5611b0b44bf0 finishEv=0x561186eb3b70
      t=5862768 SUSPEND seq=11 cmd=0x5611b0b44bf0 finishEv=0x561186eb3b70

FlashChip ch=7 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5611ac7893a0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7044233
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=597438 START seq=7 cmd=0x5611b0b44dd0 finishEv=0x5611872649c0
      t=660458 FINISH seq=7 cmd=0x5611b0b44dd0 finishEv=0x5611872649c0
      t=769849 START seq=8 cmd=0x5611b0b427e0 finishEv=0x561187404b20
      t=1984849 FINISH seq=8 cmd=0x5611b0b427e0 finishEv=0x561187404b20
      t=3205620 START seq=9 cmd=0x5611b0b402c0 finishEv=0x5611870fff60
      t=3283640 FINISH seq=9 cmd=0x5611b0b402c0 finishEv=0x5611870fff60
      t=3304481 START seq=10 cmd=0x5611ac7898f0 finishEv=0x5611872adb70
      t=4519481 FINISH seq=10 cmd=0x5611ac7898f0 finishEv=0x5611872adb70
      t=5829233 START seq=11 cmd=0x5611ac7893a0 finishEv=0x561187154260
      t=5858582 SUSPEND seq=11 cmd=0x5611ac7893a0 finishEv=0x561187154260

FlashChip ch=8 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5611b0b44d80 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7054183
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x5611b0b42970 finishEv=0x56118727ccf0
      t=670048 FINISH seq=7 cmd=0x5611b0b42970 finishEv=0x56118727ccf0
      t=774679 START seq=8 cmd=0x5611b0b44dd0 finishEv=0x5611870fff60
      t=1989679 FINISH seq=8 cmd=0x5611b0b44dd0 finishEv=0x5611870fff60
      t=3215570 START seq=9 cmd=0x5611ac789490 finishEv=0x561186e95b10
      t=3293590 FINISH seq=9 cmd=0x5611ac789490 finishEv=0x561186e95b10
      t=3314431 START seq=10 cmd=0x5611b0b402c0 finishEv=0x5611872c57a0
      t=4529431 FINISH seq=10 cmd=0x5611b0b402c0 finishEv=0x5611872c57a0
      t=5839183 START seq=11 cmd=0x5611b0b44d80 finishEv=0x561186ee9fa0
      t=5865657 SUSPEND seq=11 cmd=0x5611b0b44d80 finishEv=0x561186ee9fa0

FlashChip ch=9 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5611b0b44b00 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7069254
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=596788 START seq=7 cmd=0x5611b0b44c40 finishEv=0x5611872adb70
      t=674808 FINISH seq=7 cmd=0x5611b0b44c40 finishEv=0x5611872adb70
      t=784199 START seq=8 cmd=0x5611b0b44b50 finishEv=0x561186e95b10
      t=1999199 FINISH seq=8 cmd=0x5611b0b44b50 finishEv=0x561186e95b10
      t=3225090 START seq=9 cmd=0x5611ac78dba0 finishEv=0x56118719cd70
      t=3303110 FINISH seq=9 cmd=0x5611ac78dba0 finishEv=0x56118719cd70
      t=3323951 START seq=10 cmd=0x5611b0b44b50 finishEv=0x561187382110
      t=4538951 FINISH seq=10 cmd=0x5611b0b44b50 finishEv=0x561187382110
      t=5854254 START seq=11 cmd=0x5611b0b44b00 finishEv=0x561186e9b840
      t=5867167 SUSPEND seq=11 cmd=0x5611b0b44b00 finishEv=0x561186e9b840

FlashChip ch=10 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5611b0b40220 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8404175
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=705528 START seq=2 cmd=0x5611ac7897b0 finishEv=0x561186f597d0
      t=783548 FINISH seq=2 cmd=0x5611ac7897b0 finishEv=0x561186f597d0
      t=2109671 START seq=3 cmd=0x5611b0b44c90 finishEv=0x561186e4e200
      t=3324671 FINISH seq=3 cmd=0x5611b0b44c90 finishEv=0x561186e4e200
      t=3329721 START seq=4 cmd=0x5611b0b42a10 finishEv=0x56118700d8a0
      t=3392741 FINISH seq=4 cmd=0x5611b0b42a10 finishEv=0x56118700d8a0
      t=4643582 START seq=5 cmd=0x5611b0b44dd0 finishEv=0x5611872f01d0
      t=5858582 FINISH seq=5 cmd=0x5611b0b44dd0 finishEv=0x5611872f01d0
      t=7189175 START seq=6 cmd=0x5611b0b40220 finishEv=0x561186eb98a0
      t=7199776 SUSPEND seq=6 cmd=0x5611b0b40220 finishEv=0x561186eb98a0

FlashChip ch=10 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5611ac789490 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10954528
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4544721 START seq=4 cmd=0x5611ac78dba0 finishEv=0x5611870f4260
      t=4622741 FINISH seq=4 cmd=0x5611ac78dba0 finishEv=0x5611870f4260
      t=4654183 START seq=5 cmd=0x5611b0b44c90 finishEv=0x561186ea1570
      t=5869183 FINISH seq=5 cmd=0x5611b0b44c90 finishEv=0x561186ea1570
      t=7199776 START seq=6 cmd=0x5611ac789490 finishEv=0x561187407340
      t=8414776 FINISH seq=6 cmd=0x5611ac789490 finishEv=0x561187407340
      t=9640667 START seq=7 cmd=0x5611ac789490 finishEv=0x561187155220
      t=9718687 FINISH seq=7 cmd=0x5611ac789490 finishEv=0x561187155220
      t=9739528 START seq=8 cmd=0x5611ac789490 finishEv=0x561186f937d0
      t=9870403 SUSPEND seq=8 cmd=0x5611ac789490 finishEv=0x561186f937d0

FlashChip ch=11 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5611b0b468d0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8388455
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=685048 START seq=2 cmd=0x5611b0b44b50 finishEv=0x56118724c670
      t=763068 FINISH seq=2 cmd=0x5611b0b44b50 finishEv=0x56118724c670
      t=2113420 START seq=3 cmd=0x5611ac79dc10 finishEv=0x561187216120
      t=3328420 FINISH seq=3 cmd=0x5611ac79dc10 finishEv=0x561187216120
      t=3329071 START seq=4 cmd=0x5611ac792140 finishEv=0x561186e9d400
      t=3407091 FINISH seq=4 cmd=0x5611ac792140 finishEv=0x561186e9d400
      t=4653823 START seq=5 cmd=0x5611b0b42740 finishEv=0x561187407340
      t=5868823 FINISH seq=5 cmd=0x5611b0b42740 finishEv=0x561187407340
      t=7173455 START seq=6 cmd=0x5611b0b468d0 finishEv=0x5611871c63b0
      t=7184568 SUSPEND seq=6 cmd=0x5611b0b468d0 finishEv=0x5611871c63b0

FlashChip ch=11 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5611b0b42790 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=11050306
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4554962 START seq=4 cmd=0x5611b0b42790 finishEv=0x56118700d960
      t=4632982 FINISH seq=4 cmd=0x5611b0b42790 finishEv=0x56118700d960
      t=4664424 START seq=5 cmd=0x5611ac79dc10 finishEv=0x561186f16510
      t=5879424 FINISH seq=5 cmd=0x5611ac79dc10 finishEv=0x561186f16510
      t=7295554 START seq=6 cmd=0x5611b0b42790 finishEv=0x561186f44f90
      t=8510554 FINISH seq=6 cmd=0x5611b0b42790 finishEv=0x561186f44f90
      t=9736445 START seq=7 cmd=0x5611b0b42790 finishEv=0x561187190480
      t=9814465 FINISH seq=7 cmd=0x5611b0b42790 finishEv=0x561187190480
      t=9835306 START seq=8 cmd=0x5611b0b42790 finishEv=0x5611872097f0
      t=9870403 SUSPEND seq=8 cmd=0x5611b0b42790 finishEv=0x5611872097f0

FlashChip ch=12 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5611ac7893f0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8358969
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=600899 START seq=2 cmd=0x5611ac789850 finishEv=0x56118707a0d0
      t=678919 FINISH seq=2 cmd=0x5611ac789850 finishEv=0x56118707a0d0
      t=1925361 START seq=3 cmd=0x5611b0b44d30 finishEv=0x561186fba1f0
      t=3140361 FINISH seq=3 cmd=0x5611b0b44d30 finishEv=0x561186fba1f0
      t=4454802 START seq=4 cmd=0x5611b0b44b00 finishEv=0x561187216120
      t=4532822 FINISH seq=4 cmd=0x5611b0b44b00 finishEv=0x561187216120
      t=4619217 START seq=5 cmd=0x5611b0b402c0 finishEv=0x561186facee0
      t=5834217 FINISH seq=5 cmd=0x5611b0b402c0 finishEv=0x561186facee0
      t=7143969 START seq=6 cmd=0x5611ac7893f0 finishEv=0x561186efe000
      t=7189175 SUSPEND seq=6 cmd=0x5611ac7893f0 finishEv=0x561186efe000

FlashChip ch=12 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5611ac779a10 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5408622
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=167308 START seq=1 cmd=0x5611b0b42790 finishEv=0x561186f3f2c0
      t=245328 FINISH seq=1 cmd=0x5611b0b42790 finishEv=0x561186f3f2c0
      t=344408 START seq=2 cmd=0x5611b0b42790 finishEv=0x5611871cd590
      t=422428 FINISH seq=2 cmd=0x5611b0b42790 finishEv=0x5611871cd590
      t=1668870 START seq=3 cmd=0x5611ac784c80 finishEv=0x561186f26990
      t=2883870 FINISH seq=3 cmd=0x5611ac784c80 finishEv=0x561186f26990
      t=4193622 START seq=4 cmd=0x5611ac779a10 finishEv=0x561187124b40
      t=4497991 SUSPEND seq=4 cmd=0x5611ac779a10 finishEv=0x561187124b40

FlashChip ch=13 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5611b0b44c90 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8395459
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=644378 START seq=2 cmd=0x5611ac792b70 finishEv=0x5611872a7660
      t=722398 FINISH seq=2 cmd=0x5611ac792b70 finishEv=0x5611872a7660
      t=1968840 START seq=3 cmd=0x5611ac7898f0 finishEv=0x561187382110
      t=3183840 FINISH seq=3 cmd=0x5611ac7898f0 finishEv=0x561187382110
      t=4498281 START seq=4 cmd=0x5611b0b44dd0 finishEv=0x5611872ad3f0
      t=4576301 FINISH seq=4 cmd=0x5611b0b44dd0 finishEv=0x5611872ad3f0
      t=4640707 START seq=5 cmd=0x5611ac792b70 finishEv=0x561186e891c0
      t=5855707 FINISH seq=5 cmd=0x5611ac792b70 finishEv=0x561186e891c0
      t=7180459 START seq=6 cmd=0x5611b0b44c90 finishEv=0x561186e225f0
      t=7191643 SUSPEND seq=6 cmd=0x5611b0b44c90 finishEv=0x561186e225f0

FlashChip ch=13 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5611ac784c80 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5414102
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x5611b0b42740 finishEv=0x561186fbf1a0
      t=225568 FINISH seq=1 cmd=0x5611b0b42740 finishEv=0x561186fbf1a0
      t=334888 START seq=2 cmd=0x5611b0b46920 finishEv=0x5611870f4260
      t=412908 FINISH seq=2 cmd=0x5611b0b46920 finishEv=0x5611870f4260
      t=1659350 START seq=3 cmd=0x5611ac7898a0 finishEv=0x561187155220
      t=2874350 FINISH seq=3 cmd=0x5611ac7898a0 finishEv=0x561187155220
      t=4199102 START seq=4 cmd=0x5611ac784c80 finishEv=0x561186fee880
      t=4519481 SUSPEND seq=4 cmd=0x5611ac784c80 finishEv=0x561186fee880

FlashChip ch=14 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5611b0b44dd0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8405409
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=619138 START seq=2 cmd=0x5611b0b44ba0 finishEv=0x5611872c57a0
      t=697158 FINISH seq=2 cmd=0x5611b0b44ba0 finishEv=0x5611872c57a0
      t=1943600 START seq=3 cmd=0x5611b0b42790 finishEv=0x5611871c7910
      t=3158600 FINISH seq=3 cmd=0x5611b0b42790 finishEv=0x5611871c7910
      t=4458041 START seq=4 cmd=0x5611b0b44d30 finishEv=0x561186fba1f0
      t=4536061 FINISH seq=4 cmd=0x5611b0b44d30 finishEv=0x561186fba1f0
      t=4650657 START seq=5 cmd=0x5611ac78dba0 finishEv=0x561187239f50
      t=5865657 FINISH seq=5 cmd=0x5611ac78dba0 finishEv=0x561187239f50
      t=7190409 START seq=6 cmd=0x5611b0b44dd0 finishEv=0x56118714d660
      t=7193575 SUSPEND seq=6 cmd=0x5611b0b44dd0 finishEv=0x56118714d660

FlashChip ch=14 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5611ac7898a0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5418862
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x5611ac7861e0 finishEv=0x561186f6f9a0
      t=240568 FINISH seq=1 cmd=0x5611ac7861e0 finishEv=0x561186f6f9a0
      t=339648 START seq=2 cmd=0x5611ac7861e0 finishEv=0x561186e35e70
      t=417668 FINISH seq=2 cmd=0x5611ac7861e0 finishEv=0x561186e35e70
      t=1664110 START seq=3 cmd=0x5611ac79dc60 finishEv=0x5611873630a0
      t=2879110 FINISH seq=3 cmd=0x5611ac79dc60 finishEv=0x5611873630a0
      t=4203862 START seq=4 cmd=0x5611ac7898a0 finishEv=0x561186e653d0
      t=4529431 SUSPEND seq=4 cmd=0x5611ac7898a0 finishEv=0x561186e653d0

FlashChip ch=15 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x561195ceaa70 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=6987263
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=520348 START seq=7 cmd=0x5611b0b42790 finishEv=0x561186ee4270
      t=583368 FINISH seq=7 cmd=0x5611b0b42790 finishEv=0x561186ee4270
      t=697879 START seq=8 cmd=0x5611b0b44d30 finishEv=0x5611871d32c0
      t=1912879 FINISH seq=8 cmd=0x5611b0b44d30 finishEv=0x5611871d32c0
      t=3138770 START seq=9 cmd=0x5611b0b44b00 finishEv=0x561186e9d400
      t=3216790 FINISH seq=9 cmd=0x5611b0b44b00 finishEv=0x561186e9d400
      t=3237631 START seq=10 cmd=0x5611ac789440 finishEv=0x561187357b80
      t=4452631 FINISH seq=10 cmd=0x5611ac789440 finishEv=0x561187357b80
      t=5772263 START seq=11 cmd=0x561195ceaa70 finishEv=0x56118700d8a0
      t=5822812 SUSPEND seq=11 cmd=0x561195ceaa70 finishEv=0x56118700d8a0

FlashChip ch=15 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5611b0b44a10 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=4094471
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=78758 START seq=1 cmd=0x5611b0b42a10 finishEv=0x5611870aa2f0
      t=156778 FINISH seq=1 cmd=0x5611b0b42a10 finishEv=0x5611870aa2f0
      t=240858 START seq=2 cmd=0x5611b0b42a10 finishEv=0x561186ee3c70
      t=318878 FINISH seq=2 cmd=0x5611b0b42a10 finishEv=0x561186ee3c70
      t=428269 START seq=3 cmd=0x5611b0b44a60 finishEv=0x561186fe3d10
      t=1643269 FINISH seq=3 cmd=0x5611b0b44a60 finishEv=0x561186fe3d10
      t=2879471 START seq=4 cmd=0x5611b0b44a10 finishEv=0x5611870daf70
      t=2879471 SUSPEND seq=4 cmd=0x5611b0b44a10 finishEv=0x5611870daf70


### H1 PHY outstanding die dump (sim_time=8600000001000)

unmatched_finish_events=0

FlashChip ch=0 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x562254dd7920 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3308590
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x562254dd1270 finishEv=0x56222b3dfa40
      t=585968 FINISH seq=1 cmd=0x562254dd1270 finishEv=0x56222b3dfa40
      t=680288 START seq=2 cmd=0x562254dd7920 finishEv=0x562243e47a30
      t=758308 FINISH seq=2 cmd=0x562254dd7920 finishEv=0x562243e47a30
      t=2093590 START seq=3 cmd=0x562254dd7920 finishEv=0x56222b110380
      t=2883870 SUSPEND seq=3 cmd=0x562254dd7920 finishEv=0x56222b110380

FlashChip ch=0 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x562254dd12c0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8383695
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=695578 START seq=2 cmd=0x562254dd5c90 finishEv=0x56222b12c840
      t=773598 FINISH seq=2 cmd=0x562254dd5c90 finishEv=0x56222b12c840
      t=2104191 START seq=3 cmd=0x562254dd5d80 finishEv=0x56222b4c5280
      t=3319191 FINISH seq=3 cmd=0x562254dd5d80 finishEv=0x56222b4c5280
      t=4545082 START seq=4 cmd=0x562254dd5bf0 finishEv=0x56222b126b10
      t=4608102 FINISH seq=4 cmd=0x562254dd5bf0 finishEv=0x56222b126b10
      t=4628943 START seq=5 cmd=0x562254dd5b50 finishEv=0x56222b5567a0
      t=5843943 FINISH seq=5 cmd=0x562254dd5b50 finishEv=0x56222b5567a0
      t=7168695 START seq=6 cmd=0x562254dd12c0 finishEv=0x56222b4642c0
      t=7208284 SUSPEND seq=6 cmd=0x562254dd12c0 finishEv=0x56222b4642c0

FlashChip ch=1 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x562254dd1270 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3329431
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x562254dd7920 finishEv=0x56222b385260
      t=585968 FINISH seq=1 cmd=0x562254dd7920 finishEv=0x56222b385260
      t=695288 START seq=2 cmd=0x562254dd78d0 finishEv=0x56222b0f63d0
      t=773308 FINISH seq=2 cmd=0x562254dd78d0 finishEv=0x56222b0f63d0
      t=2114431 START seq=3 cmd=0x562254dd1270 finishEv=0x56222b1ea7d0
      t=3138480 SUSPEND seq=3 cmd=0x562254dd1270 finishEv=0x56222b1ea7d0

FlashChip ch=1 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x562250a1eba0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8406919
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=680578 START seq=2 cmd=0x562254dd1270 finishEv=0x56222b5b7640
      t=758598 FINISH seq=2 cmd=0x562254dd1270 finishEv=0x56222b5b7640
      t=2005040 START seq=3 cmd=0x562254dd5dd0 finishEv=0x56222b4f6d40
      t=3220040 FINISH seq=3 cmd=0x562254dd5dd0 finishEv=0x56222b4f6d40
      t=4553306 START seq=4 cmd=0x562254dd5c90 finishEv=0x56222b144b70
      t=4631326 FINISH seq=4 cmd=0x562254dd5c90 finishEv=0x56222b144b70
      t=4652167 START seq=5 cmd=0x562254dd5d30 finishEv=0x56222b4f6d40
      t=5867167 FINISH seq=5 cmd=0x562254dd5d30 finishEv=0x56222b4f6d40
      t=7191919 START seq=6 cmd=0x562250a1eba0 finishEv=0x56222b385260
      t=7208284 SUSPEND seq=6 cmd=0x562250a1eba0 finishEv=0x56222b385260

FlashChip ch=2 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x562250a1a7b0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x562250a2ec10 finishEv=0x56222b218d70
      t=319598 FINISH seq=4 cmd=0x562250a2ec10 finishEv=0x56222b218d70
      t=340368 START seq=5 cmd=0x562250a2ec10 finishEv=0x56222b0cb940
      t=403388 FINISH seq=5 cmd=0x562250a2ec10 finishEv=0x56222b0cb940
      t=424158 START seq=6 cmd=0x562254dd7920 finishEv=0x56222b1e8670
      t=487178 FINISH seq=6 cmd=0x562254dd7920 finishEv=0x56222b1e8670
      t=606738 START seq=7 cmd=0x562254dd5d80 finishEv=0x56222b126b10
      t=684758 FINISH seq=7 cmd=0x562254dd5d80 finishEv=0x56222b126b10
      t=814629 START seq=8 cmd=0x562250a1a7b0 finishEv=0x56222b507f60
      t=1643269 SUSPEND seq=8 cmd=0x562250a1a7b0 finishEv=0x56222b507f60

FlashChip ch=3 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x562254dd39c0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2034749
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x562254dd7920 finishEv=0x56222b655600
      t=319598 FINISH seq=4 cmd=0x562254dd7920 finishEv=0x56222b655600
      t=340368 START seq=5 cmd=0x562254dd5a60 finishEv=0x56222b324420
      t=403388 FINISH seq=5 cmd=0x562254dd5a60 finishEv=0x56222b324420
      t=424158 START seq=6 cmd=0x562254dd7880 finishEv=0x56222b4bf550
      t=487178 FINISH seq=6 cmd=0x562254dd7880 finishEv=0x56222b4bf550
      t=606738 START seq=7 cmd=0x562250a23140 finishEv=0x56222b4aceb0
      t=684758 FINISH seq=7 cmd=0x562250a23140 finishEv=0x56222b4aceb0
      t=819749 START seq=8 cmd=0x562254dd39c0 finishEv=0x56222b59f290
      t=1648749 SUSPEND seq=8 cmd=0x562254dd39c0 finishEv=0x56222b59f290

FlashChip ch=4 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x562250a28ab0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x562254dd36a0 finishEv=0x56222b56ded0
      t=319598 FINISH seq=4 cmd=0x562254dd36a0 finishEv=0x56222b56ded0
      t=340368 START seq=5 cmd=0x562254dd5ab0 finishEv=0x56222b5ca1e0
      t=403388 FINISH seq=5 cmd=0x562254dd5ab0 finishEv=0x56222b5ca1e0
      t=424158 START seq=6 cmd=0x562254dd3830 finishEv=0x56222b599560
      t=487178 FINISH seq=6 cmd=0x562254dd3830 finishEv=0x56222b599560
      t=606738 START seq=7 cmd=0x562254dd39c0 finishEv=0x56224c466540
      t=684758 FINISH seq=7 cmd=0x562254dd39c0 finishEv=0x56224c466540
      t=814629 START seq=8 cmd=0x562250a28ab0 finishEv=0x56222b23dbe0
      t=1653509 SUSPEND seq=8 cmd=0x562250a28ab0 finishEv=0x56222b23dbe0

FlashChip ch=4 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x562250a23140 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10973637
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=3354671 START seq=4 cmd=0x562254dd5ce0 finishEv=0x56222b4a7120
      t=3432691 FINISH seq=4 cmd=0x562254dd5ce0 finishEv=0x56222b4a7120
      t=4679133 START seq=5 cmd=0x562254dd3970 finishEv=0x56222b14a8a0
      t=5894133 FINISH seq=5 cmd=0x562254dd3970 finishEv=0x56222b14a8a0
      t=7218885 START seq=6 cmd=0x562250a23140 finishEv=0x56222b377a30
      t=8433885 FINISH seq=6 cmd=0x562250a23140 finishEv=0x56222b377a30
      t=8434175 START seq=7 cmd=0x562250a23140 finishEv=0x56222b698340
      t=8512195 FINISH seq=7 cmd=0x562250a23140 finishEv=0x56222b698340
      t=9758637 START seq=8 cmd=0x562250a23140 finishEv=0x56222b132570
      t=9870403 SUSPEND seq=8 cmd=0x562250a23140 finishEv=0x56222b132570

FlashChip ch=5 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x562254dd5c40 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2004389
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x562254dd5ba0 finishEv=0x56222b274d10
      t=319598 FINISH seq=4 cmd=0x562254dd5ba0 finishEv=0x56222b274d10
      t=340368 START seq=5 cmd=0x562254dd5b00 finishEv=0x56222b174c70
      t=403388 FINISH seq=5 cmd=0x562254dd5b00 finishEv=0x56222b174c70
      t=424158 START seq=6 cmd=0x562250a28ab0 finishEv=0x56222b50ead0
      t=487178 FINISH seq=6 cmd=0x562250a28ab0 finishEv=0x56222b50ead0
      t=581498 START seq=7 cmd=0x562254dd5d30 finishEv=0x56222b09b380
      t=659518 FINISH seq=7 cmd=0x562254dd5d30 finishEv=0x56222b09b380
      t=789389 START seq=8 cmd=0x562254dd5c40 finishEv=0x56222b433b00
      t=1658269 SUSPEND seq=8 cmd=0x562254dd5c40 finishEv=0x56222b433b00

FlashChip ch=5 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x562254dd3740 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10933397
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4555032 START seq=4 cmd=0x562250a2ec10 finishEv=0x56222b11a1c0
      t=4618052 FINISH seq=4 cmd=0x562250a2ec10 finishEv=0x56222b11a1c0
      t=4638893 START seq=5 cmd=0x562250a1a490 finishEv=0x56222b324420
      t=5853893 FINISH seq=5 cmd=0x562250a1a490 finishEv=0x56222b324420
      t=7178645 START seq=6 cmd=0x562254dd3740 finishEv=0x56222b4caf50
      t=8393645 FINISH seq=6 cmd=0x562254dd3740 finishEv=0x56222b4caf50
      t=9619536 START seq=7 cmd=0x562254dd3740 finishEv=0x56222b4caf50
      t=9697556 FINISH seq=7 cmd=0x562254dd3740 finishEv=0x56222b4caf50
      t=9718397 START seq=8 cmd=0x562254dd3740 finishEv=0x56222b29da00
      t=9870403 SUSPEND seq=8 cmd=0x562254dd3740 finishEv=0x56222b29da00

FlashChip ch=6 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x562254dd3830 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2025520
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x562254dd5bf0 finishEv=0x56222b33b2f0
      t=319598 FINISH seq=4 cmd=0x562254dd5bf0 finishEv=0x56222b33b2f0
      t=340368 START seq=5 cmd=0x562254dd77e0 finishEv=0x56222b1d02c0
      t=403388 FINISH seq=5 cmd=0x562254dd77e0 finishEv=0x56222b1d02c0
      t=424158 START seq=6 cmd=0x562254dd1220 finishEv=0x56222b550a70
      t=487178 FINISH seq=6 cmd=0x562254dd1220 finishEv=0x56222b550a70
      t=606738 START seq=7 cmd=0x562250a28ab0 finishEv=0x56222b1a5950
      t=684758 FINISH seq=7 cmd=0x562250a28ab0 finishEv=0x56222b1a5950
      t=810520 START seq=8 cmd=0x562254dd3830 finishEv=0x56222b4aceb0
      t=1912879 SUSPEND seq=8 cmd=0x562254dd3830 finishEv=0x56222b4aceb0

FlashChip ch=6 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x562254dd5bf0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7077768
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x562250a2ec10 finishEv=0x56222b175270
      t=685048 FINISH seq=7 cmd=0x562250a2ec10 finishEv=0x56222b175270
      t=789679 START seq=8 cmd=0x562254dd5bf0 finishEv=0x56222b0df200
      t=2004679 FINISH seq=8 cmd=0x562254dd5bf0 finishEv=0x56222b0df200
      t=3239155 START seq=9 cmd=0x562254dd5b50 finishEv=0x56222b5567a0
      t=3302175 FINISH seq=9 cmd=0x562254dd5b50 finishEv=0x56222b5567a0
      t=3323016 START seq=10 cmd=0x562250a1a490 finishEv=0x56222b174c70
      t=4538016 FINISH seq=10 cmd=0x562250a1a490 finishEv=0x56222b174c70
      t=5862768 START seq=11 cmd=0x562254dd5bf0 finishEv=0x56222b144b70
      t=5862768 SUSPEND seq=11 cmd=0x562254dd5bf0 finishEv=0x56222b144b70

FlashChip ch=7 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x562250a1a3a0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7044233
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=597438 START seq=7 cmd=0x562254dd5dd0 finishEv=0x56222b4f59c0
      t=660458 FINISH seq=7 cmd=0x562254dd5dd0 finishEv=0x56222b4f59c0
      t=769849 START seq=8 cmd=0x562254dd37e0 finishEv=0x56222b695b20
      t=1984849 FINISH seq=8 cmd=0x562254dd37e0 finishEv=0x56222b695b20
      t=3205620 START seq=9 cmd=0x562254dd12c0 finishEv=0x56222b390f60
      t=3283640 FINISH seq=9 cmd=0x562254dd12c0 finishEv=0x56222b390f60
      t=3304481 START seq=10 cmd=0x562250a1a8f0 finishEv=0x56222b53eb70
      t=4519481 FINISH seq=10 cmd=0x562250a1a8f0 finishEv=0x56222b53eb70
      t=5829233 START seq=11 cmd=0x562250a1a3a0 finishEv=0x56222b3e5260
      t=5858582 SUSPEND seq=11 cmd=0x562250a1a3a0 finishEv=0x56222b3e5260

FlashChip ch=8 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x562254dd5d80 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7054183
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x562254dd3970 finishEv=0x56222b50dcf0
      t=670048 FINISH seq=7 cmd=0x562254dd3970 finishEv=0x56222b50dcf0
      t=774679 START seq=8 cmd=0x562254dd5dd0 finishEv=0x56222b390f60
      t=1989679 FINISH seq=8 cmd=0x562254dd5dd0 finishEv=0x56222b390f60
      t=3215570 START seq=9 cmd=0x562250a1a490 finishEv=0x56222b126b10
      t=3293590 FINISH seq=9 cmd=0x562250a1a490 finishEv=0x56222b126b10
      t=3314431 START seq=10 cmd=0x562254dd12c0 finishEv=0x56222b5567a0
      t=4529431 FINISH seq=10 cmd=0x562254dd12c0 finishEv=0x56222b5567a0
      t=5839183 START seq=11 cmd=0x562254dd5d80 finishEv=0x56222b17afa0
      t=5865657 SUSPEND seq=11 cmd=0x562254dd5d80 finishEv=0x56222b17afa0

FlashChip ch=9 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x562254dd5b00 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7069254
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=596788 START seq=7 cmd=0x562254dd5c40 finishEv=0x56222b53eb70
      t=674808 FINISH seq=7 cmd=0x562254dd5c40 finishEv=0x56222b53eb70
      t=784199 START seq=8 cmd=0x562254dd5b50 finishEv=0x56222b126b10
      t=1999199 FINISH seq=8 cmd=0x562254dd5b50 finishEv=0x56222b126b10
      t=3225090 START seq=9 cmd=0x562250a1eba0 finishEv=0x56222b42dd70
      t=3303110 FINISH seq=9 cmd=0x562250a1eba0 finishEv=0x56222b42dd70
      t=3323951 START seq=10 cmd=0x562254dd5b50 finishEv=0x56222b613110
      t=4538951 FINISH seq=10 cmd=0x562254dd5b50 finishEv=0x56222b613110
      t=5854254 START seq=11 cmd=0x562254dd5b00 finishEv=0x56222b12c840
      t=5867167 SUSPEND seq=11 cmd=0x562254dd5b00 finishEv=0x56222b12c840

FlashChip ch=10 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x562254dd1220 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8404175
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=705528 START seq=2 cmd=0x562250a1a7b0 finishEv=0x56222b1ea7d0
      t=783548 FINISH seq=2 cmd=0x562250a1a7b0 finishEv=0x56222b1ea7d0
      t=2109671 START seq=3 cmd=0x562254dd5c90 finishEv=0x56222b0df200
      t=3324671 FINISH seq=3 cmd=0x562254dd5c90 finishEv=0x56222b0df200
      t=3329721 START seq=4 cmd=0x562254dd3a10 finishEv=0x56222b29e8a0
      t=3392741 FINISH seq=4 cmd=0x562254dd3a10 finishEv=0x56222b29e8a0
      t=4643582 START seq=5 cmd=0x562254dd5dd0 finishEv=0x56222b5811d0
      t=5858582 FINISH seq=5 cmd=0x562254dd5dd0 finishEv=0x56222b5811d0
      t=7189175 START seq=6 cmd=0x562254dd1220 finishEv=0x56222b14a8a0
      t=7199776 SUSPEND seq=6 cmd=0x562254dd1220 finishEv=0x56222b14a8a0

FlashChip ch=10 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x562250a1a490 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10954528
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4544721 START seq=4 cmd=0x562250a1eba0 finishEv=0x56222b385260
      t=4622741 FINISH seq=4 cmd=0x562250a1eba0 finishEv=0x56222b385260
      t=4654183 START seq=5 cmd=0x562254dd5c90 finishEv=0x56222b132570
      t=5869183 FINISH seq=5 cmd=0x562254dd5c90 finishEv=0x56222b132570
      t=7199776 START seq=6 cmd=0x562250a1a490 finishEv=0x56222b698340
      t=8414776 FINISH seq=6 cmd=0x562250a1a490 finishEv=0x56222b698340
      t=9640667 START seq=7 cmd=0x562250a1a490 finishEv=0x56222b3e6220
      t=9718687 FINISH seq=7 cmd=0x562250a1a490 finishEv=0x56222b3e6220
      t=9739528 START seq=8 cmd=0x562250a1a490 finishEv=0x56222b2247d0
      t=9870403 SUSPEND seq=8 cmd=0x562250a1a490 finishEv=0x56222b2247d0

FlashChip ch=11 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x562254dd78d0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8388455
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=685048 START seq=2 cmd=0x562254dd5b50 finishEv=0x56222b4dd670
      t=763068 FINISH seq=2 cmd=0x562254dd5b50 finishEv=0x56222b4dd670
      t=2113420 START seq=3 cmd=0x562250a2ec10 finishEv=0x56222b4a7120
      t=3328420 FINISH seq=3 cmd=0x562250a2ec10 finishEv=0x56222b4a7120
      t=3329071 START seq=4 cmd=0x562250a23140 finishEv=0x56222b12e400
      t=3407091 FINISH seq=4 cmd=0x562250a23140 finishEv=0x56222b12e400
      t=4653823 START seq=5 cmd=0x562254dd3740 finishEv=0x56222b698340
      t=5868823 FINISH seq=5 cmd=0x562254dd3740 finishEv=0x56222b698340
      t=7173455 START seq=6 cmd=0x562254dd78d0 finishEv=0x56222b4573b0
      t=7184568 SUSPEND seq=6 cmd=0x562254dd78d0 finishEv=0x56222b4573b0

FlashChip ch=11 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x562254dd3790 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=11050306
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4554962 START seq=4 cmd=0x562254dd3790 finishEv=0x56222b29e960
      t=4632982 FINISH seq=4 cmd=0x562254dd3790 finishEv=0x56222b29e960
      t=4664424 START seq=5 cmd=0x562250a2ec10 finishEv=0x56222b1a7510
      t=5879424 FINISH seq=5 cmd=0x562250a2ec10 finishEv=0x56222b1a7510
      t=7295554 START seq=6 cmd=0x562254dd3790 finishEv=0x56222b1d5f90
      t=8510554 FINISH seq=6 cmd=0x562254dd3790 finishEv=0x56222b1d5f90
      t=9736445 START seq=7 cmd=0x562254dd3790 finishEv=0x56222b421480
      t=9814465 FINISH seq=7 cmd=0x562254dd3790 finishEv=0x56222b421480
      t=9835306 START seq=8 cmd=0x562254dd3790 finishEv=0x56222b49a7f0
      t=9870403 SUSPEND seq=8 cmd=0x562254dd3790 finishEv=0x56222b49a7f0

FlashChip ch=12 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x562250a1a3f0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8358969
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=600899 START seq=2 cmd=0x562250a1a850 finishEv=0x56222b30b0d0
      t=678919 FINISH seq=2 cmd=0x562250a1a850 finishEv=0x56222b30b0d0
      t=1925361 START seq=3 cmd=0x562254dd5d30 finishEv=0x56222b24b1f0
      t=3140361 FINISH seq=3 cmd=0x562254dd5d30 finishEv=0x56222b24b1f0
      t=4454802 START seq=4 cmd=0x562254dd5b00 finishEv=0x56222b4a7120
      t=4532822 FINISH seq=4 cmd=0x562254dd5b00 finishEv=0x56222b4a7120
      t=4619217 START seq=5 cmd=0x562254dd12c0 finishEv=0x56222b23dee0
      t=5834217 FINISH seq=5 cmd=0x562254dd12c0 finishEv=0x56222b23dee0
      t=7143969 START seq=6 cmd=0x562250a1a3f0 finishEv=0x56222b18f000
      t=7189175 SUSPEND seq=6 cmd=0x562250a1a3f0 finishEv=0x56222b18f000

FlashChip ch=12 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x562250a0aa10 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5408622
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=167308 START seq=1 cmd=0x562254dd3790 finishEv=0x56222b1d02c0
      t=245328 FINISH seq=1 cmd=0x562254dd3790 finishEv=0x56222b1d02c0
      t=344408 START seq=2 cmd=0x562254dd3790 finishEv=0x56222b45e590
      t=422428 FINISH seq=2 cmd=0x562254dd3790 finishEv=0x56222b45e590
      t=1668870 START seq=3 cmd=0x562250a15c80 finishEv=0x56222b1b7990
      t=2883870 FINISH seq=3 cmd=0x562250a15c80 finishEv=0x56222b1b7990
      t=4193622 START seq=4 cmd=0x562250a0aa10 finishEv=0x56222b3b5b40
      t=4497991 SUSPEND seq=4 cmd=0x562250a0aa10 finishEv=0x56222b3b5b40

FlashChip ch=13 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x562254dd5c90 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8395459
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=644378 START seq=2 cmd=0x562250a23b70 finishEv=0x56222b538660
      t=722398 FINISH seq=2 cmd=0x562250a23b70 finishEv=0x56222b538660
      t=1968840 START seq=3 cmd=0x562250a1a8f0 finishEv=0x56222b613110
      t=3183840 FINISH seq=3 cmd=0x562250a1a8f0 finishEv=0x56222b613110
      t=4498281 START seq=4 cmd=0x562254dd5dd0 finishEv=0x56222b53e3f0
      t=4576301 FINISH seq=4 cmd=0x562254dd5dd0 finishEv=0x56222b53e3f0
      t=4640707 START seq=5 cmd=0x562250a23b70 finishEv=0x56222b11a1c0
      t=5855707 FINISH seq=5 cmd=0x562250a23b70 finishEv=0x56222b11a1c0
      t=7180459 START seq=6 cmd=0x562254dd5c90 finishEv=0x56222b0b35f0
      t=7191643 SUSPEND seq=6 cmd=0x562254dd5c90 finishEv=0x56222b0b35f0

FlashChip ch=13 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x562250a15c80 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5414102
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x562254dd3740 finishEv=0x56222b2501a0
      t=225568 FINISH seq=1 cmd=0x562254dd3740 finishEv=0x56222b2501a0
      t=334888 START seq=2 cmd=0x562254dd7920 finishEv=0x56222b385260
      t=412908 FINISH seq=2 cmd=0x562254dd7920 finishEv=0x56222b385260
      t=1659350 START seq=3 cmd=0x562250a1a8a0 finishEv=0x56222b3e6220
      t=2874350 FINISH seq=3 cmd=0x562250a1a8a0 finishEv=0x56222b3e6220
      t=4199102 START seq=4 cmd=0x562250a15c80 finishEv=0x56222b27f880
      t=4519481 SUSPEND seq=4 cmd=0x562250a15c80 finishEv=0x56222b27f880

FlashChip ch=14 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x562254dd5dd0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8405409
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=619138 START seq=2 cmd=0x562254dd5ba0 finishEv=0x56222b5567a0
      t=697158 FINISH seq=2 cmd=0x562254dd5ba0 finishEv=0x56222b5567a0
      t=1943600 START seq=3 cmd=0x562254dd3790 finishEv=0x56222b458910
      t=3158600 FINISH seq=3 cmd=0x562254dd3790 finishEv=0x56222b458910
      t=4458041 START seq=4 cmd=0x562254dd5d30 finishEv=0x56222b24b1f0
      t=4536061 FINISH seq=4 cmd=0x562254dd5d30 finishEv=0x56222b24b1f0
      t=4650657 START seq=5 cmd=0x562250a1eba0 finishEv=0x56222b4caf50
      t=5865657 FINISH seq=5 cmd=0x562250a1eba0 finishEv=0x56222b4caf50
      t=7190409 START seq=6 cmd=0x562254dd5dd0 finishEv=0x56222b3de660
      t=7193575 SUSPEND seq=6 cmd=0x562254dd5dd0 finishEv=0x56222b3de660

FlashChip ch=14 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x562250a1a8a0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5418862
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x562250a171e0 finishEv=0x56222b2009a0
      t=240568 FINISH seq=1 cmd=0x562250a171e0 finishEv=0x56222b2009a0
      t=339648 START seq=2 cmd=0x562250a171e0 finishEv=0x56222b0c6e70
      t=417668 FINISH seq=2 cmd=0x562250a171e0 finishEv=0x56222b0c6e70
      t=1664110 START seq=3 cmd=0x562250a2ec60 finishEv=0x56222b5f40a0
      t=2879110 FINISH seq=3 cmd=0x562250a2ec60 finishEv=0x56222b5f40a0
      t=4203862 START seq=4 cmd=0x562250a1a8a0 finishEv=0x56222b0f63d0
      t=4529431 SUSPEND seq=4 cmd=0x562250a1a8a0 finishEv=0x56222b0f63d0

FlashChip ch=15 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x562239f7ba70 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=6987263
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=520348 START seq=7 cmd=0x562254dd3790 finishEv=0x56222b175270
      t=583368 FINISH seq=7 cmd=0x562254dd3790 finishEv=0x56222b175270
      t=697879 START seq=8 cmd=0x562254dd5d30 finishEv=0x56222b4642c0
      t=1912879 FINISH seq=8 cmd=0x562254dd5d30 finishEv=0x56222b4642c0
      t=3138770 START seq=9 cmd=0x562254dd5b00 finishEv=0x56222b12e400
      t=3216790 FINISH seq=9 cmd=0x562254dd5b00 finishEv=0x56222b12e400
      t=3237631 START seq=10 cmd=0x562250a1a440 finishEv=0x56222b5e8b80
      t=4452631 FINISH seq=10 cmd=0x562250a1a440 finishEv=0x56222b5e8b80
      t=5772263 START seq=11 cmd=0x562239f7ba70 finishEv=0x56222b29e8a0
      t=5822812 SUSPEND seq=11 cmd=0x562239f7ba70 finishEv=0x56222b29e8a0

FlashChip ch=15 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x562254dd5a10 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=4094471
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=78758 START seq=1 cmd=0x562254dd3a10 finishEv=0x56222b33b2f0
      t=156778 FINISH seq=1 cmd=0x562254dd3a10 finishEv=0x56222b33b2f0
      t=240858 START seq=2 cmd=0x562254dd3a10 finishEv=0x56222b174c70
      t=318878 FINISH seq=2 cmd=0x562254dd3a10 finishEv=0x56222b174c70
      t=428269 START seq=3 cmd=0x562254dd5a60 finishEv=0x56222b274d10
      t=1643269 FINISH seq=3 cmd=0x562254dd5a60 finishEv=0x56222b274d10
      t=2879471 START seq=4 cmd=0x562254dd5a10 finishEv=0x56222b36bf70
      t=2879471 SUSPEND seq=4 cmd=0x562254dd5a10 finishEv=0x56222b36bf70


### H1 PHY outstanding die dump (sim_time=8600000001000)

unmatched_finish_events=0

FlashChip ch=0 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55979085f920 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3308590
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x559790859270 finishEv=0x559766e67a40
      t=585968 FINISH seq=1 cmd=0x559790859270 finishEv=0x559766e67a40
      t=680288 START seq=2 cmd=0x55979085f920 finishEv=0x55977f8cfa30
      t=758308 FINISH seq=2 cmd=0x55979085f920 finishEv=0x55977f8cfa30
      t=2093590 START seq=3 cmd=0x55979085f920 finishEv=0x559766b98380
      t=2883870 SUSPEND seq=3 cmd=0x55979085f920 finishEv=0x559766b98380

FlashChip ch=0 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5597908592c0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8383695
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=695578 START seq=2 cmd=0x55979085dc90 finishEv=0x559766bb4840
      t=773598 FINISH seq=2 cmd=0x55979085dc90 finishEv=0x559766bb4840
      t=2104191 START seq=3 cmd=0x55979085dd80 finishEv=0x559766f4d280
      t=3319191 FINISH seq=3 cmd=0x55979085dd80 finishEv=0x559766f4d280
      t=4545082 START seq=4 cmd=0x55979085dbf0 finishEv=0x559766baeb10
      t=4608102 FINISH seq=4 cmd=0x55979085dbf0 finishEv=0x559766baeb10
      t=4628943 START seq=5 cmd=0x55979085db50 finishEv=0x559766fde7a0
      t=5843943 FINISH seq=5 cmd=0x55979085db50 finishEv=0x559766fde7a0
      t=7168695 START seq=6 cmd=0x5597908592c0 finishEv=0x559766eec2c0
      t=7208284 SUSPEND seq=6 cmd=0x5597908592c0 finishEv=0x559766eec2c0

FlashChip ch=1 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559790859270 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3329431
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x55979085f920 finishEv=0x559766e0d260
      t=585968 FINISH seq=1 cmd=0x55979085f920 finishEv=0x559766e0d260
      t=695288 START seq=2 cmd=0x55979085f8d0 finishEv=0x559766b7e3d0
      t=773308 FINISH seq=2 cmd=0x55979085f8d0 finishEv=0x559766b7e3d0
      t=2114431 START seq=3 cmd=0x559790859270 finishEv=0x559766c727d0
      t=3138480 SUSPEND seq=3 cmd=0x559790859270 finishEv=0x559766c727d0

FlashChip ch=1 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55978c4a6ba0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8406919
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=680578 START seq=2 cmd=0x559790859270 finishEv=0x55976703f640
      t=758598 FINISH seq=2 cmd=0x559790859270 finishEv=0x55976703f640
      t=2005040 START seq=3 cmd=0x55979085ddd0 finishEv=0x559766f7ed40
      t=3220040 FINISH seq=3 cmd=0x55979085ddd0 finishEv=0x559766f7ed40
      t=4553306 START seq=4 cmd=0x55979085dc90 finishEv=0x559766bccb70
      t=4631326 FINISH seq=4 cmd=0x55979085dc90 finishEv=0x559766bccb70
      t=4652167 START seq=5 cmd=0x55979085dd30 finishEv=0x559766f7ed40
      t=5867167 FINISH seq=5 cmd=0x55979085dd30 finishEv=0x559766f7ed40
      t=7191919 START seq=6 cmd=0x55978c4a6ba0 finishEv=0x559766e0d260
      t=7208284 SUSPEND seq=6 cmd=0x55978c4a6ba0 finishEv=0x559766e0d260

FlashChip ch=2 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55978c4a27b0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55978c4b6c10 finishEv=0x559766ca0d70
      t=319598 FINISH seq=4 cmd=0x55978c4b6c10 finishEv=0x559766ca0d70
      t=340368 START seq=5 cmd=0x55978c4b6c10 finishEv=0x559766b53940
      t=403388 FINISH seq=5 cmd=0x55978c4b6c10 finishEv=0x559766b53940
      t=424158 START seq=6 cmd=0x55979085f920 finishEv=0x559766c70670
      t=487178 FINISH seq=6 cmd=0x55979085f920 finishEv=0x559766c70670
      t=606738 START seq=7 cmd=0x55979085dd80 finishEv=0x559766baeb10
      t=684758 FINISH seq=7 cmd=0x55979085dd80 finishEv=0x559766baeb10
      t=814629 START seq=8 cmd=0x55978c4a27b0 finishEv=0x559766f8ff60
      t=1643269 SUSPEND seq=8 cmd=0x55978c4a27b0 finishEv=0x559766f8ff60

FlashChip ch=3 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55979085b9c0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2034749
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55979085f920 finishEv=0x5597670dd600
      t=319598 FINISH seq=4 cmd=0x55979085f920 finishEv=0x5597670dd600
      t=340368 START seq=5 cmd=0x55979085da60 finishEv=0x559766dac420
      t=403388 FINISH seq=5 cmd=0x55979085da60 finishEv=0x559766dac420
      t=424158 START seq=6 cmd=0x55979085f880 finishEv=0x559766f47550
      t=487178 FINISH seq=6 cmd=0x55979085f880 finishEv=0x559766f47550
      t=606738 START seq=7 cmd=0x55978c4ab140 finishEv=0x559766f34eb0
      t=684758 FINISH seq=7 cmd=0x55978c4ab140 finishEv=0x559766f34eb0
      t=819749 START seq=8 cmd=0x55979085b9c0 finishEv=0x559767027290
      t=1648749 SUSPEND seq=8 cmd=0x55979085b9c0 finishEv=0x559767027290

FlashChip ch=4 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55978c4b0ab0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55979085b6a0 finishEv=0x559766ff5ed0
      t=319598 FINISH seq=4 cmd=0x55979085b6a0 finishEv=0x559766ff5ed0
      t=340368 START seq=5 cmd=0x55979085dab0 finishEv=0x5597670521e0
      t=403388 FINISH seq=5 cmd=0x55979085dab0 finishEv=0x5597670521e0
      t=424158 START seq=6 cmd=0x55979085b830 finishEv=0x559767021560
      t=487178 FINISH seq=6 cmd=0x55979085b830 finishEv=0x559767021560
      t=606738 START seq=7 cmd=0x55979085b9c0 finishEv=0x559787eee540
      t=684758 FINISH seq=7 cmd=0x55979085b9c0 finishEv=0x559787eee540
      t=814629 START seq=8 cmd=0x55978c4b0ab0 finishEv=0x559766cc5be0
      t=1653509 SUSPEND seq=8 cmd=0x55978c4b0ab0 finishEv=0x559766cc5be0

FlashChip ch=4 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55978c4ab140 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10973637
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=3354671 START seq=4 cmd=0x55979085dce0 finishEv=0x559766f2f120
      t=3432691 FINISH seq=4 cmd=0x55979085dce0 finishEv=0x559766f2f120
      t=4679133 START seq=5 cmd=0x55979085b970 finishEv=0x559766bd28a0
      t=5894133 FINISH seq=5 cmd=0x55979085b970 finishEv=0x559766bd28a0
      t=7218885 START seq=6 cmd=0x55978c4ab140 finishEv=0x559766dffa30
      t=8433885 FINISH seq=6 cmd=0x55978c4ab140 finishEv=0x559766dffa30
      t=8434175 START seq=7 cmd=0x55978c4ab140 finishEv=0x559767120340
      t=8512195 FINISH seq=7 cmd=0x55978c4ab140 finishEv=0x559767120340
      t=9758637 START seq=8 cmd=0x55978c4ab140 finishEv=0x559766bba570
      t=9870403 SUSPEND seq=8 cmd=0x55978c4ab140 finishEv=0x559766bba570

FlashChip ch=5 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55979085dc40 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2004389
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55979085dba0 finishEv=0x559766cfcd10
      t=319598 FINISH seq=4 cmd=0x55979085dba0 finishEv=0x559766cfcd10
      t=340368 START seq=5 cmd=0x55979085db00 finishEv=0x559766bfcc70
      t=403388 FINISH seq=5 cmd=0x55979085db00 finishEv=0x559766bfcc70
      t=424158 START seq=6 cmd=0x55978c4b0ab0 finishEv=0x559766f96ad0
      t=487178 FINISH seq=6 cmd=0x55978c4b0ab0 finishEv=0x559766f96ad0
      t=581498 START seq=7 cmd=0x55979085dd30 finishEv=0x559766b23380
      t=659518 FINISH seq=7 cmd=0x55979085dd30 finishEv=0x559766b23380
      t=789389 START seq=8 cmd=0x55979085dc40 finishEv=0x559766ebbb00
      t=1658269 SUSPEND seq=8 cmd=0x55979085dc40 finishEv=0x559766ebbb00

FlashChip ch=5 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55979085b740 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10933397
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4555032 START seq=4 cmd=0x55978c4b6c10 finishEv=0x559766ba21c0
      t=4618052 FINISH seq=4 cmd=0x55978c4b6c10 finishEv=0x559766ba21c0
      t=4638893 START seq=5 cmd=0x55978c4a2490 finishEv=0x559766dac420
      t=5853893 FINISH seq=5 cmd=0x55978c4a2490 finishEv=0x559766dac420
      t=7178645 START seq=6 cmd=0x55979085b740 finishEv=0x559766f52f50
      t=8393645 FINISH seq=6 cmd=0x55979085b740 finishEv=0x559766f52f50
      t=9619536 START seq=7 cmd=0x55979085b740 finishEv=0x559766f52f50
      t=9697556 FINISH seq=7 cmd=0x55979085b740 finishEv=0x559766f52f50
      t=9718397 START seq=8 cmd=0x55979085b740 finishEv=0x559766d25a00
      t=9870403 SUSPEND seq=8 cmd=0x55979085b740 finishEv=0x559766d25a00

FlashChip ch=6 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55979085b830 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2025520
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55979085dbf0 finishEv=0x559766dc32f0
      t=319598 FINISH seq=4 cmd=0x55979085dbf0 finishEv=0x559766dc32f0
      t=340368 START seq=5 cmd=0x55979085f7e0 finishEv=0x559766c582c0
      t=403388 FINISH seq=5 cmd=0x55979085f7e0 finishEv=0x559766c582c0
      t=424158 START seq=6 cmd=0x559790859220 finishEv=0x559766fd8a70
      t=487178 FINISH seq=6 cmd=0x559790859220 finishEv=0x559766fd8a70
      t=606738 START seq=7 cmd=0x55978c4b0ab0 finishEv=0x559766c2d950
      t=684758 FINISH seq=7 cmd=0x55978c4b0ab0 finishEv=0x559766c2d950
      t=810520 START seq=8 cmd=0x55979085b830 finishEv=0x559766f34eb0
      t=1912879 SUSPEND seq=8 cmd=0x55979085b830 finishEv=0x559766f34eb0

FlashChip ch=6 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55979085dbf0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7077768
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x55978c4b6c10 finishEv=0x559766bfd270
      t=685048 FINISH seq=7 cmd=0x55978c4b6c10 finishEv=0x559766bfd270
      t=789679 START seq=8 cmd=0x55979085dbf0 finishEv=0x559766b67200
      t=2004679 FINISH seq=8 cmd=0x55979085dbf0 finishEv=0x559766b67200
      t=3239155 START seq=9 cmd=0x55979085db50 finishEv=0x559766fde7a0
      t=3302175 FINISH seq=9 cmd=0x55979085db50 finishEv=0x559766fde7a0
      t=3323016 START seq=10 cmd=0x55978c4a2490 finishEv=0x559766bfcc70
      t=4538016 FINISH seq=10 cmd=0x55978c4a2490 finishEv=0x559766bfcc70
      t=5862768 START seq=11 cmd=0x55979085dbf0 finishEv=0x559766bccb70
      t=5862768 SUSPEND seq=11 cmd=0x55979085dbf0 finishEv=0x559766bccb70

FlashChip ch=7 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55978c4a23a0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7044233
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=597438 START seq=7 cmd=0x55979085ddd0 finishEv=0x559766f7d9c0
      t=660458 FINISH seq=7 cmd=0x55979085ddd0 finishEv=0x559766f7d9c0
      t=769849 START seq=8 cmd=0x55979085b7e0 finishEv=0x55976711db20
      t=1984849 FINISH seq=8 cmd=0x55979085b7e0 finishEv=0x55976711db20
      t=3205620 START seq=9 cmd=0x5597908592c0 finishEv=0x559766e18f60
      t=3283640 FINISH seq=9 cmd=0x5597908592c0 finishEv=0x559766e18f60
      t=3304481 START seq=10 cmd=0x55978c4a28f0 finishEv=0x559766fc6b70
      t=4519481 FINISH seq=10 cmd=0x55978c4a28f0 finishEv=0x559766fc6b70
      t=5829233 START seq=11 cmd=0x55978c4a23a0 finishEv=0x559766e6d260
      t=5858582 SUSPEND seq=11 cmd=0x55978c4a23a0 finishEv=0x559766e6d260

FlashChip ch=8 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55979085dd80 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7054183
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x55979085b970 finishEv=0x559766f95cf0
      t=670048 FINISH seq=7 cmd=0x55979085b970 finishEv=0x559766f95cf0
      t=774679 START seq=8 cmd=0x55979085ddd0 finishEv=0x559766e18f60
      t=1989679 FINISH seq=8 cmd=0x55979085ddd0 finishEv=0x559766e18f60
      t=3215570 START seq=9 cmd=0x55978c4a2490 finishEv=0x559766baeb10
      t=3293590 FINISH seq=9 cmd=0x55978c4a2490 finishEv=0x559766baeb10
      t=3314431 START seq=10 cmd=0x5597908592c0 finishEv=0x559766fde7a0
      t=4529431 FINISH seq=10 cmd=0x5597908592c0 finishEv=0x559766fde7a0
      t=5839183 START seq=11 cmd=0x55979085dd80 finishEv=0x559766c02fa0
      t=5865657 SUSPEND seq=11 cmd=0x55979085dd80 finishEv=0x559766c02fa0

FlashChip ch=9 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55979085db00 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7069254
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=596788 START seq=7 cmd=0x55979085dc40 finishEv=0x559766fc6b70
      t=674808 FINISH seq=7 cmd=0x55979085dc40 finishEv=0x559766fc6b70
      t=784199 START seq=8 cmd=0x55979085db50 finishEv=0x559766baeb10
      t=1999199 FINISH seq=8 cmd=0x55979085db50 finishEv=0x559766baeb10
      t=3225090 START seq=9 cmd=0x55978c4a6ba0 finishEv=0x559766eb5d70
      t=3303110 FINISH seq=9 cmd=0x55978c4a6ba0 finishEv=0x559766eb5d70
      t=3323951 START seq=10 cmd=0x55979085db50 finishEv=0x55976709b110
      t=4538951 FINISH seq=10 cmd=0x55979085db50 finishEv=0x55976709b110
      t=5854254 START seq=11 cmd=0x55979085db00 finishEv=0x559766bb4840
      t=5867167 SUSPEND seq=11 cmd=0x55979085db00 finishEv=0x559766bb4840

FlashChip ch=10 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559790859220 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8404175
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=705528 START seq=2 cmd=0x55978c4a27b0 finishEv=0x559766c727d0
      t=783548 FINISH seq=2 cmd=0x55978c4a27b0 finishEv=0x559766c727d0
      t=2109671 START seq=3 cmd=0x55979085dc90 finishEv=0x559766b67200
      t=3324671 FINISH seq=3 cmd=0x55979085dc90 finishEv=0x559766b67200
      t=3329721 START seq=4 cmd=0x55979085ba10 finishEv=0x559766d268a0
      t=3392741 FINISH seq=4 cmd=0x55979085ba10 finishEv=0x559766d268a0
      t=4643582 START seq=5 cmd=0x55979085ddd0 finishEv=0x5597670091d0
      t=5858582 FINISH seq=5 cmd=0x55979085ddd0 finishEv=0x5597670091d0
      t=7189175 START seq=6 cmd=0x559790859220 finishEv=0x559766bd28a0
      t=7199776 SUSPEND seq=6 cmd=0x559790859220 finishEv=0x559766bd28a0

FlashChip ch=10 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55978c4a2490 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10954528
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4544721 START seq=4 cmd=0x55978c4a6ba0 finishEv=0x559766e0d260
      t=4622741 FINISH seq=4 cmd=0x55978c4a6ba0 finishEv=0x559766e0d260
      t=4654183 START seq=5 cmd=0x55979085dc90 finishEv=0x559766bba570
      t=5869183 FINISH seq=5 cmd=0x55979085dc90 finishEv=0x559766bba570
      t=7199776 START seq=6 cmd=0x55978c4a2490 finishEv=0x559767120340
      t=8414776 FINISH seq=6 cmd=0x55978c4a2490 finishEv=0x559767120340
      t=9640667 START seq=7 cmd=0x55978c4a2490 finishEv=0x559766e6e220
      t=9718687 FINISH seq=7 cmd=0x55978c4a2490 finishEv=0x559766e6e220
      t=9739528 START seq=8 cmd=0x55978c4a2490 finishEv=0x559766cac7d0
      t=9870403 SUSPEND seq=8 cmd=0x55978c4a2490 finishEv=0x559766cac7d0

FlashChip ch=11 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55979085f8d0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8388455
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=685048 START seq=2 cmd=0x55979085db50 finishEv=0x559766f65670
      t=763068 FINISH seq=2 cmd=0x55979085db50 finishEv=0x559766f65670
      t=2113420 START seq=3 cmd=0x55978c4b6c10 finishEv=0x559766f2f120
      t=3328420 FINISH seq=3 cmd=0x55978c4b6c10 finishEv=0x559766f2f120
      t=3329071 START seq=4 cmd=0x55978c4ab140 finishEv=0x559766bb6400
      t=3407091 FINISH seq=4 cmd=0x55978c4ab140 finishEv=0x559766bb6400
      t=4653823 START seq=5 cmd=0x55979085b740 finishEv=0x559767120340
      t=5868823 FINISH seq=5 cmd=0x55979085b740 finishEv=0x559767120340
      t=7173455 START seq=6 cmd=0x55979085f8d0 finishEv=0x559766edf3b0
      t=7184568 SUSPEND seq=6 cmd=0x55979085f8d0 finishEv=0x559766edf3b0

FlashChip ch=11 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55979085b790 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=11050306
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4554962 START seq=4 cmd=0x55979085b790 finishEv=0x559766d26960
      t=4632982 FINISH seq=4 cmd=0x55979085b790 finishEv=0x559766d26960
      t=4664424 START seq=5 cmd=0x55978c4b6c10 finishEv=0x559766c2f510
      t=5879424 FINISH seq=5 cmd=0x55978c4b6c10 finishEv=0x559766c2f510
      t=7295554 START seq=6 cmd=0x55979085b790 finishEv=0x559766c5df90
      t=8510554 FINISH seq=6 cmd=0x55979085b790 finishEv=0x559766c5df90
      t=9736445 START seq=7 cmd=0x55979085b790 finishEv=0x559766ea9480
      t=9814465 FINISH seq=7 cmd=0x55979085b790 finishEv=0x559766ea9480
      t=9835306 START seq=8 cmd=0x55979085b790 finishEv=0x559766f227f0
      t=9870403 SUSPEND seq=8 cmd=0x55979085b790 finishEv=0x559766f227f0

FlashChip ch=12 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55978c4a23f0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8358969
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=600899 START seq=2 cmd=0x55978c4a2850 finishEv=0x559766d930d0
      t=678919 FINISH seq=2 cmd=0x55978c4a2850 finishEv=0x559766d930d0
      t=1925361 START seq=3 cmd=0x55979085dd30 finishEv=0x559766cd31f0
      t=3140361 FINISH seq=3 cmd=0x55979085dd30 finishEv=0x559766cd31f0
      t=4454802 START seq=4 cmd=0x55979085db00 finishEv=0x559766f2f120
      t=4532822 FINISH seq=4 cmd=0x55979085db00 finishEv=0x559766f2f120
      t=4619217 START seq=5 cmd=0x5597908592c0 finishEv=0x559766cc5ee0
      t=5834217 FINISH seq=5 cmd=0x5597908592c0 finishEv=0x559766cc5ee0
      t=7143969 START seq=6 cmd=0x55978c4a23f0 finishEv=0x559766c17000
      t=7189175 SUSPEND seq=6 cmd=0x55978c4a23f0 finishEv=0x559766c17000

FlashChip ch=12 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55978c492a10 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5408622
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=167308 START seq=1 cmd=0x55979085b790 finishEv=0x559766c582c0
      t=245328 FINISH seq=1 cmd=0x55979085b790 finishEv=0x559766c582c0
      t=344408 START seq=2 cmd=0x55979085b790 finishEv=0x559766ee6590
      t=422428 FINISH seq=2 cmd=0x55979085b790 finishEv=0x559766ee6590
      t=1668870 START seq=3 cmd=0x55978c49dc80 finishEv=0x559766c3f990
      t=2883870 FINISH seq=3 cmd=0x55978c49dc80 finishEv=0x559766c3f990
      t=4193622 START seq=4 cmd=0x55978c492a10 finishEv=0x559766e3db40
      t=4497991 SUSPEND seq=4 cmd=0x55978c492a10 finishEv=0x559766e3db40

FlashChip ch=13 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55979085dc90 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8395459
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=644378 START seq=2 cmd=0x55978c4abb70 finishEv=0x559766fc0660
      t=722398 FINISH seq=2 cmd=0x55978c4abb70 finishEv=0x559766fc0660
      t=1968840 START seq=3 cmd=0x55978c4a28f0 finishEv=0x55976709b110
      t=3183840 FINISH seq=3 cmd=0x55978c4a28f0 finishEv=0x55976709b110
      t=4498281 START seq=4 cmd=0x55979085ddd0 finishEv=0x559766fc63f0
      t=4576301 FINISH seq=4 cmd=0x55979085ddd0 finishEv=0x559766fc63f0
      t=4640707 START seq=5 cmd=0x55978c4abb70 finishEv=0x559766ba21c0
      t=5855707 FINISH seq=5 cmd=0x55978c4abb70 finishEv=0x559766ba21c0
      t=7180459 START seq=6 cmd=0x55979085dc90 finishEv=0x559766b3b5f0
      t=7191643 SUSPEND seq=6 cmd=0x55979085dc90 finishEv=0x559766b3b5f0

FlashChip ch=13 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55978c49dc80 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5414102
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x55979085b740 finishEv=0x559766cd81a0
      t=225568 FINISH seq=1 cmd=0x55979085b740 finishEv=0x559766cd81a0
      t=334888 START seq=2 cmd=0x55979085f920 finishEv=0x559766e0d260
      t=412908 FINISH seq=2 cmd=0x55979085f920 finishEv=0x559766e0d260
      t=1659350 START seq=3 cmd=0x55978c4a28a0 finishEv=0x559766e6e220
      t=2874350 FINISH seq=3 cmd=0x55978c4a28a0 finishEv=0x559766e6e220
      t=4199102 START seq=4 cmd=0x55978c49dc80 finishEv=0x559766d07880
      t=4519481 SUSPEND seq=4 cmd=0x55978c49dc80 finishEv=0x559766d07880

FlashChip ch=14 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55979085ddd0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8405409
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=619138 START seq=2 cmd=0x55979085dba0 finishEv=0x559766fde7a0
      t=697158 FINISH seq=2 cmd=0x55979085dba0 finishEv=0x559766fde7a0
      t=1943600 START seq=3 cmd=0x55979085b790 finishEv=0x559766ee0910
      t=3158600 FINISH seq=3 cmd=0x55979085b790 finishEv=0x559766ee0910
      t=4458041 START seq=4 cmd=0x55979085dd30 finishEv=0x559766cd31f0
      t=4536061 FINISH seq=4 cmd=0x55979085dd30 finishEv=0x559766cd31f0
      t=4650657 START seq=5 cmd=0x55978c4a6ba0 finishEv=0x559766f52f50
      t=5865657 FINISH seq=5 cmd=0x55978c4a6ba0 finishEv=0x559766f52f50
      t=7190409 START seq=6 cmd=0x55979085ddd0 finishEv=0x559766e66660
      t=7193575 SUSPEND seq=6 cmd=0x55979085ddd0 finishEv=0x559766e66660

FlashChip ch=14 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55978c4a28a0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5418862
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x55978c49f1e0 finishEv=0x559766c889a0
      t=240568 FINISH seq=1 cmd=0x55978c49f1e0 finishEv=0x559766c889a0
      t=339648 START seq=2 cmd=0x55978c49f1e0 finishEv=0x559766b4ee70
      t=417668 FINISH seq=2 cmd=0x55978c49f1e0 finishEv=0x559766b4ee70
      t=1664110 START seq=3 cmd=0x55978c4b6c60 finishEv=0x55976707c0a0
      t=2879110 FINISH seq=3 cmd=0x55978c4b6c60 finishEv=0x55976707c0a0
      t=4203862 START seq=4 cmd=0x55978c4a28a0 finishEv=0x559766b7e3d0
      t=4529431 SUSPEND seq=4 cmd=0x55978c4a28a0 finishEv=0x559766b7e3d0

FlashChip ch=15 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559775a03a70 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=6987263
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=520348 START seq=7 cmd=0x55979085b790 finishEv=0x559766bfd270
      t=583368 FINISH seq=7 cmd=0x55979085b790 finishEv=0x559766bfd270
      t=697879 START seq=8 cmd=0x55979085dd30 finishEv=0x559766eec2c0
      t=1912879 FINISH seq=8 cmd=0x55979085dd30 finishEv=0x559766eec2c0
      t=3138770 START seq=9 cmd=0x55979085db00 finishEv=0x559766bb6400
      t=3216790 FINISH seq=9 cmd=0x55979085db00 finishEv=0x559766bb6400
      t=3237631 START seq=10 cmd=0x55978c4a2440 finishEv=0x559767070b80
      t=4452631 FINISH seq=10 cmd=0x55978c4a2440 finishEv=0x559767070b80
      t=5772263 START seq=11 cmd=0x559775a03a70 finishEv=0x559766d268a0
      t=5822812 SUSPEND seq=11 cmd=0x559775a03a70 finishEv=0x559766d268a0

FlashChip ch=15 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55979085da10 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=4094471
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=78758 START seq=1 cmd=0x55979085ba10 finishEv=0x559766dc32f0
      t=156778 FINISH seq=1 cmd=0x55979085ba10 finishEv=0x559766dc32f0
      t=240858 START seq=2 cmd=0x55979085ba10 finishEv=0x559766bfcc70
      t=318878 FINISH seq=2 cmd=0x55979085ba10 finishEv=0x559766bfcc70
      t=428269 START seq=3 cmd=0x55979085da60 finishEv=0x559766cfcd10
      t=1643269 FINISH seq=3 cmd=0x55979085da60 finishEv=0x559766cfcd10
      t=2879471 START seq=4 cmd=0x55979085da10 finishEv=0x559766df3f70
      t=2879471 SUSPEND seq=4 cmd=0x55979085da10 finishEv=0x559766df3f70


### H1 PHY outstanding die dump (sim_time=99983334750)

unmatched_finish_events=0

FlashChip ch=0 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5634a6fe1880 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3351253
    SuspendedCMD code=PROGRAM_MP DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x5634cc0db5b0 finishEv=0x5634bf3c0600
      t=585968 FINISH seq=1 cmd=0x5634cc0db5b0 finishEv=0x5634bf3c0600
      t=680578 START seq=2 cmd=0x5634a6fe1880 finishEv=0x5634a68b4210
      t=758598 FINISH seq=2 cmd=0x5634a6fe1880 finishEv=0x5634a68b4210
      t=2136253 START seq=3 cmd=0x5634a6fe1880 finishEv=0x5634a6a33880
      t=2894926 SUSPEND seq=3 cmd=0x5634a6fe1880 finishEv=0x5634a6a33880

FlashChip ch=0 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5634a6fe7a60 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=5869348
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=581788 START seq=7 cmd=0x5634cc0be700 finishEv=0x5634a6b7fcd0
      t=659808 FINISH seq=7 cmd=0x5634cc0be700 finishEv=0x5634a6b7fcd0
      t=789389 START seq=8 cmd=0x5634a6fe7a10 finishEv=0x5634a6b61fe0
      t=2004389 FINISH seq=8 cmd=0x5634a6fe7a10 finishEv=0x5634a6b61fe0
      t=2004679 START seq=9 cmd=0x5634a6fe7a10 finishEv=0x5634a6792110
      t=2082699 FINISH seq=9 cmd=0x5634a6fe7a10 finishEv=0x5634a6792110
      t=3428747 START seq=10 cmd=0x5634a6fe7a60 finishEv=0x5634a68197f0
      t=4643747 FINISH seq=10 cmd=0x5634a6fe7a60 finishEv=0x5634a68197f0
      t=4654348 START seq=11 cmd=0x5634a6fe7a60 finishEv=0x5634a6767da0
      t=4664588 SUSPEND seq=11 cmd=0x5634a6fe7a60 finishEv=0x5634a6767da0

FlashChip ch=1 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5634a6fe1830 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3350727
    SuspendedCMD code=PROGRAM_MP DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x5634cc0b0bc0 finishEv=0x5634a6897370
      t=585968 FINISH seq=1 cmd=0x5634cc0b0bc0 finishEv=0x5634a6897370
      t=711659 START seq=2 cmd=0x5634cc0be750 finishEv=0x5634a68609c0
      t=789679 FINISH seq=2 cmd=0x5634cc0be750 finishEv=0x5634a68609c0
      t=2135727 START seq=3 cmd=0x5634a6fe1830 finishEv=0x5634a687dea0
      t=3093877 SUSPEND seq=3 cmd=0x5634a6fe1830 finishEv=0x5634a687dea0

FlashChip ch=1 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5634cc459eb0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=5807564
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=617268 START seq=7 cmd=0x5634a6fe7b40 finishEv=0x5634a6714550
      t=680288 FINISH seq=7 cmd=0x5634a6fe7b40 finishEv=0x5634a6714550
      t=701129 START seq=8 cmd=0x5634cc0b7050 finishEv=0x5634a69149f0
      t=1916129 FINISH seq=8 cmd=0x5634cc0b7050 finishEv=0x5634a69149f0
      t=3194552 START seq=9 cmd=0x5634cc459eb0 finishEv=0x5634a6ae6550
      t=3272572 FINISH seq=9 cmd=0x5634cc459eb0 finishEv=0x5634a6ae6550
      t=3293413 START seq=10 cmd=0x5634cc459eb0 finishEv=0x5634a6adaaf0
      t=4508413 FINISH seq=10 cmd=0x5634cc459eb0 finishEv=0x5634a6adaaf0
      t=4592564 START seq=11 cmd=0x5634cc459eb0 finishEv=0x5634a6a43a20
      t=4664588 SUSPEND seq=11 cmd=0x5634cc459eb0 finishEv=0x5634a6a43a20

FlashChip ch=2 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5634cc0dc100 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2010520
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5634cc0b08f0 finishEv=0x5634a6c9ca70
      t=319598 FINISH seq=4 cmd=0x5634cc0b08f0 finishEv=0x5634a6c9ca70
      t=340368 START seq=5 cmd=0x5634cc0b08f0 finishEv=0x5634a68ae4e0
      t=403388 FINISH seq=5 cmd=0x5634cc0b08f0 finishEv=0x5634a68ae4e0
      t=424158 START seq=6 cmd=0x5634cc0b0bc0 finishEv=0x5634a6743f90
      t=487178 FINISH seq=6 cmd=0x5634cc0b0bc0 finishEv=0x5634a6743f90
      t=606738 START seq=7 cmd=0x5634cc0b2160 finishEv=0x5634a68b4210
      t=669758 FINISH seq=7 cmd=0x5634cc0b2160 finishEv=0x5634a68b4210
      t=795520 START seq=8 cmd=0x5634cc0dc100 finishEv=0x5634a6a5d570
      t=1654325 SUSPEND seq=8 cmd=0x5634cc0dc100 finishEv=0x5634a6a5d570

FlashChip ch=2 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5634a6ccdbf0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=5854638
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x5634cc0b0bc0 finishEv=0x5634a680c300
      t=670048 FINISH seq=7 cmd=0x5634cc0b0bc0 finishEv=0x5634a680c300
      t=774679 START seq=8 cmd=0x5634cc0b0850 finishEv=0x5634c5178380
      t=1989679 FINISH seq=8 cmd=0x5634cc0b0850 finishEv=0x5634c5178380
      t=1989969 START seq=9 cmd=0x5634cc0b0850 finishEv=0x5634a67abc40
      t=2067989 FINISH seq=9 cmd=0x5634cc0b0850 finishEv=0x5634a67abc40
      t=3325487 START seq=10 cmd=0x5634a6ccdbf0 finishEv=0x5634a68297e0
      t=4540487 FINISH seq=10 cmd=0x5634a6ccdbf0 finishEv=0x5634a68297e0
      t=4639638 START seq=11 cmd=0x5634a6ccdbf0 finishEv=0x5634a67bc460
      t=4664588 SUSPEND seq=11 cmd=0x5634a6ccdbf0 finishEv=0x5634a67bc460

FlashChip ch=3 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5634cc0b08a0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2019749
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5634cc0be750 finishEv=0x5634a66f5290
      t=319598 FINISH seq=4 cmd=0x5634cc0be750 finishEv=0x5634a66f5290
      t=340368 START seq=5 cmd=0x5634a6fe7930 finishEv=0x5634a68cdd40
      t=403388 FINISH seq=5 cmd=0x5634a6fe7930 finishEv=0x5634a68cdd40
      t=424158 START seq=6 cmd=0x5634a6fe7a10 finishEv=0x5634c5178380
      t=487178 FINISH seq=6 cmd=0x5634a6fe7a10 finishEv=0x5634c5178380
      t=606738 START seq=7 cmd=0x5634cc0db600 finishEv=0x5634a66d06d0
      t=684758 FINISH seq=7 cmd=0x5634cc0db600 finishEv=0x5634a66d06d0
      t=804749 START seq=8 cmd=0x5634cc0b08a0 finishEv=0x5634a67818d0
      t=1654325 SUSPEND seq=8 cmd=0x5634cc0b08a0 finishEv=0x5634a67818d0

FlashChip ch=3 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5634cc0b86d0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=5890189
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x5634cc0db5b0 finishEv=0x5634a69630d0
      t=685048 FINISH seq=7 cmd=0x5634cc0db5b0 finishEv=0x5634a69630d0
      t=815350 START seq=8 cmd=0x5634cc0b86d0 finishEv=0x5634a687dea0
      t=2030350 FINISH seq=8 cmd=0x5634cc0b86d0 finishEv=0x5634a687dea0
      t=2030640 START seq=9 cmd=0x5634cc0b86d0 finishEv=0x5634a686d680
      t=2108660 FINISH seq=9 cmd=0x5634cc0b86d0 finishEv=0x5634a686d680
      t=3449588 START seq=10 cmd=0x5634cc0b86d0 finishEv=0x5634a69ef9c0
      t=4664588 FINISH seq=10 cmd=0x5634cc0b86d0 finishEv=0x5634a69ef9c0
      t=4675189 START seq=11 cmd=0x5634cc0b86d0 finishEv=0x5634a6ab1400
      t=4690644 SUSPEND seq=11 cmd=0x5634cc0b86d0 finishEv=0x5634a6ab1400

FlashChip ch=4 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5634cc0b2160 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=1983909
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5634cc0be7a0 finishEv=0x5634a6a1f3e0
      t=319598 FINISH seq=4 cmd=0x5634cc0be7a0 finishEv=0x5634a6a1f3e0
      t=340368 START seq=5 cmd=0x5634a6fe16f0 finishEv=0x5634a6c4c570
      t=403388 FINISH seq=5 cmd=0x5634a6fe16f0 finishEv=0x5634a6c4c570
      t=424158 START seq=6 cmd=0x5634cc0b0a30 finishEv=0x5634a6bdb030
      t=487178 FINISH seq=6 cmd=0x5634cc0b0a30 finishEv=0x5634a6bdb030
      t=581498 START seq=7 cmd=0x5634cc0b0850 finishEv=0x5634a68197f0
      t=659518 FINISH seq=7 cmd=0x5634cc0b0850 finishEv=0x5634a68197f0
      t=768909 START seq=8 cmd=0x5634cc0b2160 finishEv=0x5634a6bed050
      t=1654325 SUSPEND seq=8 cmd=0x5634cc0b2160 finishEv=0x5634a6bed050

FlashChip ch=4 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5634cc0b0850 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=5869709
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=596788 START seq=7 cmd=0x5634cc0dccb0 finishEv=0x5634a68ae4e0
      t=674808 FINISH seq=7 cmd=0x5634cc0dccb0 finishEv=0x5634a68ae4e0
      t=789750 START seq=8 cmd=0x5634a6fe1880 finishEv=0x5634a6b11ac0
      t=2004750 FINISH seq=8 cmd=0x5634a6fe1880 finishEv=0x5634a6b11ac0
      t=2005040 START seq=9 cmd=0x5634a6fe1880 finishEv=0x5634a6922400
      t=2083060 FINISH seq=9 cmd=0x5634a6fe1880 finishEv=0x5634a6922400
      t=3429108 START seq=10 cmd=0x5634cc0b0850 finishEv=0x5634a66ea200
      t=4644108 FINISH seq=10 cmd=0x5634cc0b0850 finishEv=0x5634a66ea200
      t=4654709 START seq=11 cmd=0x5634cc0b0850 finishEv=0x5634a6bed050
      t=4690644 SUSPEND seq=11 cmd=0x5634cc0b0850 finishEv=0x5634a6bed050

FlashChip ch=5 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5634a6fe7980 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2004389
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5634cc0be7f0 finishEv=0x5634a68fddc0
      t=319598 FINISH seq=4 cmd=0x5634cc0be7f0 finishEv=0x5634a68fddc0
      t=340368 START seq=5 cmd=0x5634cc0b5bf0 finishEv=0x5634a6883b70
      t=403388 FINISH seq=5 cmd=0x5634cc0b5bf0 finishEv=0x5634a6883b70
      t=424158 START seq=6 cmd=0x5634cc0b0940 finishEv=0x5634a6be09f0
      t=487178 FINISH seq=6 cmd=0x5634cc0b0940 finishEv=0x5634a6be09f0
      t=606738 START seq=7 cmd=0x5634cc0b08f0 finishEv=0x5634c5178380
      t=684758 FINISH seq=7 cmd=0x5634cc0b08f0 finishEv=0x5634c5178380
      t=789389 START seq=8 cmd=0x5634a6fe7980 finishEv=0x5634a6791ab0
      t=1654325 SUSPEND seq=8 cmd=0x5634a6fe7980 finishEv=0x5634a6791ab0

FlashChip ch=5 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5634a6fe7a10 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=5890189
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x5634a6fe7a10 finishEv=0x5634a698a2f0
      t=685048 FINISH seq=7 cmd=0x5634a6fe7a10 finishEv=0x5634a698a2f0
      t=810230 START seq=8 cmd=0x5634a6fe1830 finishEv=0x5634a6971a20
      t=2025230 FINISH seq=8 cmd=0x5634a6fe1830 finishEv=0x5634a6971a20
      t=2025520 START seq=9 cmd=0x5634a6fe1830 finishEv=0x5634a66ea200
      t=2103540 FINISH seq=9 cmd=0x5634a6fe1830 finishEv=0x5634a66ea200
      t=3449588 START seq=10 cmd=0x5634a6fe7a10 finishEv=0x5634a675b740
      t=4664588 FINISH seq=10 cmd=0x5634a6fe7a10 finishEv=0x5634a675b740
      t=4675189 START seq=11 cmd=0x5634a6fe7a10 finishEv=0x5634a6b48470
      t=5508228 SUSPEND seq=11 cmd=0x5634a6fe7a10 finishEv=0x5634a6b48470

FlashChip ch=6 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5634cc0b5bf0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=1998909
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5634cc0b86d0 finishEv=0x5634a694b8e0
      t=319598 FINISH seq=4 cmd=0x5634cc0b86d0 finishEv=0x5634a694b8e0
      t=340368 START seq=5 cmd=0x5634a6fe1880 finishEv=0x5634a68609c0
      t=403388 FINISH seq=5 cmd=0x5634a6fe1880 finishEv=0x5634a68609c0
      t=424158 START seq=6 cmd=0x5634cc0b27e0 finishEv=0x5634a68db230
      t=487178 FINISH seq=6 cmd=0x5634cc0b27e0 finishEv=0x5634a68db230
      t=596498 START seq=7 cmd=0x5634a6fe7980 finishEv=0x5634a6cbf290
      t=674518 FINISH seq=7 cmd=0x5634a6fe7980 finishEv=0x5634a6cbf290
      t=783909 START seq=8 cmd=0x5634cc0b5bf0 finishEv=0x5634a6897370
      t=1654325 SUSPEND seq=8 cmd=0x5634cc0b5bf0 finishEv=0x5634a6897370

FlashChip ch=6 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5634cc0b0800 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=5834158
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=581788 START seq=7 cmd=0x5634cc0b0940 finishEv=0x5634a6b61fe0
      t=659808 FINISH seq=7 cmd=0x5634cc0b0940 finishEv=0x5634a6b61fe0
      t=754199 START seq=8 cmd=0x5634cc0b0800 finishEv=0x5634a69b2960
      t=1969199 FINISH seq=8 cmd=0x5634cc0b0800 finishEv=0x5634a69b2960
      t=3206146 START seq=9 cmd=0x5634cc0b0800 finishEv=0x5634a6a190b0
      t=3284166 FINISH seq=9 cmd=0x5634cc0b0800 finishEv=0x5634a6a190b0
      t=3305007 START seq=10 cmd=0x5634cc0b0800 finishEv=0x5634a69149f0
      t=4520007 FINISH seq=10 cmd=0x5634cc0b0800 finishEv=0x5634a69149f0
      t=4619158 START seq=11 cmd=0x5634cc0b0800 finishEv=0x5634a68c05a0
      t=5508228 SUSPEND seq=11 cmd=0x5634cc0b0800 finishEv=0x5634a68c05a0

FlashChip ch=7 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5634cc0db5b0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2009509
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5634a6fe1740 finishEv=0x5634a6873950
      t=319598 FINISH seq=4 cmd=0x5634a6fe1740 finishEv=0x5634a6873950
      t=340368 START seq=5 cmd=0x5634cc0b0a80 finishEv=0x5634a66e2130
      t=403388 FINISH seq=5 cmd=0x5634cc0b0a80 finishEv=0x5634a66e2130
      t=424158 START seq=6 cmd=0x5634cc0b86d0 finishEv=0x5634a6953c80
      t=487178 FINISH seq=6 cmd=0x5634cc0b86d0 finishEv=0x5634a6953c80
      t=611858 START seq=7 cmd=0x5634cc0b27e0 finishEv=0x5634a69149f0
      t=689878 FINISH seq=7 cmd=0x5634cc0b27e0 finishEv=0x5634a69149f0
      t=794509 START seq=8 cmd=0x5634cc0db5b0 finishEv=0x5634a67d5f90
      t=1654325 SUSPEND seq=8 cmd=0x5634cc0db5b0 finishEv=0x5634a67d5f90

FlashChip ch=7 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5634cc0b72d0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=5890189
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=612148 START seq=7 cmd=0x5634cc0dc100 finishEv=0x5634a69b2960
      t=690168 FINISH seq=7 cmd=0x5634cc0dc100 finishEv=0x5634a69b2960
      t=815350 START seq=8 cmd=0x5634cc0db600 finishEv=0x5634a6ae6550
      t=2030350 FINISH seq=8 cmd=0x5634cc0db600 finishEv=0x5634a6ae6550
      t=2030640 START seq=9 cmd=0x5634cc0db600 finishEv=0x5634a6971a20
      t=2108660 FINISH seq=9 cmd=0x5634cc0db600 finishEv=0x5634a6971a20
      t=3449588 START seq=10 cmd=0x5634cc0b72d0 finishEv=0x5634a67d41f0
      t=4664588 FINISH seq=10 cmd=0x5634cc0b72d0 finishEv=0x5634a67d41f0
      t=4675189 START seq=11 cmd=0x5634cc0b72d0 finishEv=0x5634a67abc40
      t=5728115 SUSPEND seq=11 cmd=0x5634cc0b72d0 finishEv=0x5634a67abc40

FlashChip ch=8 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5634cc0b6f60 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5634a6fe1790 finishEv=0x5634a6c768e0
      t=319598 FINISH seq=4 cmd=0x5634a6fe1790 finishEv=0x5634a6c768e0
      t=340368 START seq=5 cmd=0x5634cc0b0ad0 finishEv=0x5634a6c9ca70
      t=403388 FINISH seq=5 cmd=0x5634cc0b0ad0 finishEv=0x5634a6c9ca70
      t=424158 START seq=6 cmd=0x5634a6fe1740 finishEv=0x5634a68ae4e0
      t=487178 FINISH seq=6 cmd=0x5634a6fe1740 finishEv=0x5634a68ae4e0
      t=606738 START seq=7 cmd=0x5634cc0b86d0 finishEv=0x5634a68db230
      t=684758 FINISH seq=7 cmd=0x5634cc0b86d0 finishEv=0x5634a68db230
      t=814629 START seq=8 cmd=0x5634cc0b6f60 finishEv=0x5634a6b55980
      t=1669325 SUSPEND seq=8 cmd=0x5634cc0b6f60 finishEv=0x5634a6b55980

FlashChip ch=9 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5634cc0be7f0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=1979149
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5634a6fe17e0 finishEv=0x5634a6743f90
      t=319598 FINISH seq=4 cmd=0x5634a6fe17e0 finishEv=0x5634a6743f90
      t=340368 START seq=5 cmd=0x5634cc0db510 finishEv=0x5634a66f5290
      t=403388 FINISH seq=5 cmd=0x5634cc0db510 finishEv=0x5634a66f5290
      t=424158 START seq=6 cmd=0x5634a6fe1790 finishEv=0x5634a68cdd40
      t=487178 FINISH seq=6 cmd=0x5634a6fe1790 finishEv=0x5634a68cdd40
      t=606738 START seq=7 cmd=0x5634a6fe1740 finishEv=0x5634bf3c0600
      t=669758 FINISH seq=7 cmd=0x5634a6fe1740 finishEv=0x5634bf3c0600
      t=764149 START seq=8 cmd=0x5634cc0be7f0 finishEv=0x5634a6714550
      t=1669325 SUSPEND seq=8 cmd=0x5634cc0be7f0 finishEv=0x5634a6714550

FlashChip ch=10 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5634cc0b2d60 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2015280
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5634a6fe1830 finishEv=0x5634a6c4c570
      t=319598 FINISH seq=4 cmd=0x5634a6fe1830 finishEv=0x5634a6c4c570
      t=340368 START seq=5 cmd=0x5634cc0db560 finishEv=0x5634a6ab0da0
      t=403388 FINISH seq=5 cmd=0x5634cc0db560 finishEv=0x5634a6ab0da0
      t=424158 START seq=6 cmd=0x5634a6fe17e0 finishEv=0x5634a6c4c570
      t=487178 FINISH seq=6 cmd=0x5634a6fe17e0 finishEv=0x5634a6c4c570
      t=606738 START seq=7 cmd=0x5634a6fe1790 finishEv=0x5634a6897370
      t=684758 FINISH seq=7 cmd=0x5634a6fe1790 finishEv=0x5634a6897370
      t=800280 START seq=8 cmd=0x5634cc0b2d60 finishEv=0x5634a6b2b610
      t=1868276 SUSPEND seq=8 cmd=0x5634cc0b2d60 finishEv=0x5634a6b2b610

FlashChip ch=11 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5634cc0b6ec0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8389797
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=664568 START seq=2 cmd=0x5634cc0b0800 finishEv=0x5634a673e8c0
      t=727588 FINISH seq=2 cmd=0x5634cc0b0800 finishEv=0x5634a673e8c0
      t=2079477 START seq=3 cmd=0x5634a6fe7a60 finishEv=0x5634a66ddba0
      t=3294477 FINISH seq=3 cmd=0x5634a6fe7a60 finishEv=0x5634a66ddba0
      t=3315703 START seq=4 cmd=0x5634a6fe7a60 finishEv=0x5634a69b2960
      t=3393723 FINISH seq=4 cmd=0x5634a6fe7a60 finishEv=0x5634a69b2960
      t=4728715 START seq=5 cmd=0x5634a7567ce0 finishEv=0x5634a6abe8f0
      t=5943715 FINISH seq=5 cmd=0x5634a7567ce0 finishEv=0x5634a6abe8f0
      t=7174797 START seq=6 cmd=0x5634cc0b6ec0 finishEv=0x5634a6836c50
      t=7174797 SUSPEND seq=6 cmd=0x5634cc0b6ec0 finishEv=0x5634a6836c50

FlashChip ch=12 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5634cc0be7a0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=4209077
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=167308 START seq=1 cmd=0x5634cc0b0940 finishEv=0x5634a6a06ab0
      t=245328 FINISH seq=1 cmd=0x5634cc0b0940 finishEv=0x5634a6a06ab0
      t=344408 START seq=2 cmd=0x5634a6fe18d0 finishEv=0x5634a6743f90
      t=422428 FINISH seq=2 cmd=0x5634a6fe18d0 finishEv=0x5634a6743f90
      t=1679926 START seq=3 cmd=0x5634cc0be7a0 finishEv=0x5634a66f5290
      t=2894926 FINISH seq=3 cmd=0x5634cc0be7a0 finishEv=0x5634a66f5290
      t=2994077 START seq=4 cmd=0x5634cc0be7a0 finishEv=0x5634a6b61fe0
      t=3365437 SUSPEND seq=4 cmd=0x5634cc0be7a0 finishEv=0x5634a6b61fe0

FlashChip ch=13 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5634a6fe7930 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=4194077
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=167308 START seq=1 cmd=0x5634cc0b0b70 finishEv=0x5634a6883b70
      t=230328 FINISH seq=1 cmd=0x5634cc0b0b70 finishEv=0x5634a6883b70
      t=329408 START seq=2 cmd=0x5634cc0dccb0 finishEv=0x5634c0575d80
      t=407428 FINISH seq=2 cmd=0x5634cc0dccb0 finishEv=0x5634c0575d80
      t=1664926 START seq=3 cmd=0x5634a6fe7930 finishEv=0x5634a68b4210
      t=2879926 FINISH seq=3 cmd=0x5634a6fe7930 finishEv=0x5634a68b4210
      t=2979077 START seq=4 cmd=0x5634a6fe7930 finishEv=0x5634a66f5290
      t=3365437 SUSPEND seq=4 cmd=0x5634a6fe7930 finishEv=0x5634a66f5290


### H1 PHY outstanding die dump (sim_time=250000003570)

unmatched_finish_events=0

FlashChip ch=0 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x563046ff87c0 CommandFinishEvent=0 LiveFinishSequence=2 Expected_finish_time=3095800
    SuspendedCMD code=PROGRAM DieFinishSequence=2
    last 4 phy events (oldest first):
      t=540618 START seq=1 cmd=0x563046afc240 finishEv=0x5630216bfe40
      t=603638 FINISH seq=1 cmd=0x563046afc240 finishEv=0x5630216bfe40
      t=1880800 START seq=2 cmd=0x563046ff87c0 finishEv=0x5630212c5c80
      t=2875070 SUSPEND seq=2 cmd=0x563046ff87c0 finishEv=0x5630212c5c80

FlashChip ch=1 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x563046ff8680 CommandFinishEvent=0 LiveFinishSequence=2 Expected_finish_time=3095800
    SuspendedCMD code=PROGRAM DieFinishSequence=2
    last 4 phy events (oldest first):
      t=540618 START seq=1 cmd=0x563046ff87c0 finishEv=0x56302122d720
      t=603638 FINISH seq=1 cmd=0x563046ff87c0 finishEv=0x56302122d720
      t=1880800 START seq=2 cmd=0x563046ff8680 finishEv=0x56302137a1f0
      t=2875070 SUSPEND seq=2 cmd=0x563046ff8680 finishEv=0x56302137a1f0

FlashChip ch=2 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x563046ffcb40 CommandFinishEvent=0 LiveFinishSequence=7 Expected_finish_time=1859309
    SuspendedCMD code=PROGRAM DieFinishSequence=7
    last 10 phy events (oldest first):
      t=173438 START seq=3 cmd=0x563046ff8a40 finishEv=0x5630212360c0
      t=236458 FINISH seq=3 cmd=0x563046ff8a40 finishEv=0x5630212360c0
      t=277708 START seq=4 cmd=0x563046ffae70 finishEv=0x5630216b2970
      t=340728 FINISH seq=4 cmd=0x563046ffae70 finishEv=0x5630216b2970
      t=361498 START seq=5 cmd=0x563046ffac90 finishEv=0x5630216cf7d0
      t=424518 FINISH seq=5 cmd=0x563046ffac90 finishEv=0x5630216cf7d0
      t=445288 START seq=6 cmd=0x563046ffadd0 finishEv=0x5630215fe400
      t=508308 FINISH seq=6 cmd=0x563046ffadd0 finishEv=0x5630215fe400
      t=644309 START seq=7 cmd=0x563046ffcb40 finishEv=0x563021792b90
      t=1649469 SUSPEND seq=7 cmd=0x563046ffcb40 finishEv=0x563021792b90

FlashChip ch=2 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x563046afc330 CommandFinishEvent=0 LiveFinishSequence=5 Expected_finish_time=8218565
    SuspendedCMD code=PROGRAM DieFinishSequence=5
    last 10 phy events (oldest first):
      t=530668 START seq=1 cmd=0x563046afede0 finishEv=0x5630216edfc0
      t=593688 FINISH seq=1 cmd=0x563046afede0 finishEv=0x5630216edfc0
      t=1880511 START seq=2 cmd=0x563046afc3d0 finishEv=0x563021358820
      t=3095511 FINISH seq=2 cmd=0x563046afc3d0 finishEv=0x563021358820
      t=3169351 START seq=3 cmd=0x563046afc3d0 finishEv=0x5630214a2680
      t=3232371 FINISH seq=3 cmd=0x563046afc3d0 finishEv=0x5630214a2680
      t=4552363 START seq=4 cmd=0x563046ffca00 finishEv=0x5630212a7f70
      t=5767363 FINISH seq=4 cmd=0x563046ffca00 finishEv=0x5630212a7f70
      t=7003565 START seq=5 cmd=0x563046afc330 finishEv=0x56302161fdd0
      t=7003565 SUSPEND seq=5 cmd=0x563046afc330 finishEv=0x56302161fdd0

FlashChip ch=3 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x563046ff8810 CommandFinishEvent=0 LiveFinishSequence=7 Expected_finish_time=1864429
    SuspendedCMD code=PROGRAM DieFinishSequence=7
    last 10 phy events (oldest first):
      t=173438 START seq=3 cmd=0x563046ff88b0 finishEv=0x563021228bf0
      t=236458 FINISH seq=3 cmd=0x563046ff88b0 finishEv=0x563021228bf0
      t=282828 START seq=4 cmd=0x563046ffaec0 finishEv=0x5630211e4d30
      t=345848 FINISH seq=4 cmd=0x563046ffaec0 finishEv=0x5630211e4d30
      t=366618 START seq=5 cmd=0x5630223e8830 finishEv=0x56302166eab0
      t=429638 FINISH seq=5 cmd=0x5630223e8830 finishEv=0x56302166eab0
      t=450408 START seq=6 cmd=0x563046ffae20 finishEv=0x563021252f60
      t=513428 FINISH seq=6 cmd=0x563046ffae20 finishEv=0x563021252f60
      t=649429 START seq=7 cmd=0x563046ff8810 finishEv=0x5630216cf7d0
      t=1649469 SUSPEND seq=7 cmd=0x563046ff8810 finishEv=0x5630216cf7d0

FlashChip ch=3 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x563046afede0 CommandFinishEvent=0 LiveFinishSequence=12 Expected_finish_time=9547716
    SuspendedCMD code=PROGRAM DieFinishSequence=12
    last 10 phy events (oldest first):
      t=1875320 START seq=8 cmd=0x563046ff88b0 finishEv=0x5630212df7d0
      t=1938340 FINISH seq=8 cmd=0x563046ff88b0 finishEv=0x5630212df7d0
      t=3253212 START seq=9 cmd=0x563046afc3d0 finishEv=0x5630214c3970
      t=4468212 FINISH seq=9 cmd=0x563046afc3d0 finishEv=0x5630214c3970
      t=4468502 START seq=10 cmd=0x563046afc3d0 finishEv=0x563021646df0
      t=4546522 FINISH seq=10 cmd=0x563046afc3d0 finishEv=0x563021646df0
      t=5792964 START seq=11 cmd=0x563046ffabf0 finishEv=0x5630212a7f70
      t=7007964 FINISH seq=11 cmd=0x563046ffabf0 finishEv=0x5630212a7f70
      t=8332716 START seq=12 cmd=0x563046afede0 finishEv=0x563021264f60
      t=8333171 SUSPEND seq=12 cmd=0x563046afede0 finishEv=0x563021264f60

FlashChip ch=4 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x563046afc240 CommandFinishEvent=0 LiveFinishSequence=7 Expected_finish_time=1859309
    SuspendedCMD code=PROGRAM DieFinishSequence=7
    last 10 phy events (oldest first):
      t=173438 START seq=3 cmd=0x563046ff8900 finishEv=0x5630213681b0
      t=236458 FINISH seq=3 cmd=0x563046ff8900 finishEv=0x5630213681b0
      t=277708 START seq=4 cmd=0x563046afd7d0 finishEv=0x56302175a9e0
      t=340728 FINISH seq=4 cmd=0x563046afd7d0 finishEv=0x56302175a9e0
      t=361498 START seq=5 cmd=0x563046ff8900 finishEv=0x5630213e2a40
      t=424518 FINISH seq=5 cmd=0x563046ff8900 finishEv=0x5630213e2a40
      t=445288 START seq=6 cmd=0x563046ffafb0 finishEv=0x563021381d20
      t=508308 FINISH seq=6 cmd=0x563046ffafb0 finishEv=0x563021381d20
      t=644309 START seq=7 cmd=0x563046afc240 finishEv=0x56302163d8f0
      t=1649469 SUSPEND seq=7 cmd=0x563046afc240 finishEv=0x56302163d8f0

FlashChip ch=4 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x563046ffca00 CommandFinishEvent=0 LiveFinishSequence=5 Expected_finish_time=8218565
    SuspendedCMD code=PROGRAM DieFinishSequence=5
    last 10 phy events (oldest first):
      t=530668 START seq=1 cmd=0x563046ffae70 finishEv=0x56302123abf0
      t=593688 FINISH seq=1 cmd=0x563046ffae70 finishEv=0x56302123abf0
      t=1880511 START seq=2 cmd=0x563046ff8a40 finishEv=0x5630214ece30
      t=3095511 FINISH seq=2 cmd=0x563046ff8a40 finishEv=0x5630214ece30
      t=4394952 START seq=3 cmd=0x563046ffaec0 finishEv=0x5630212a7f70
      t=4457972 FINISH seq=3 cmd=0x563046ffaec0 finishEv=0x5630212a7f70
      t=4478813 START seq=4 cmd=0x5630223f9470 finishEv=0x5630213404f0
      t=5693813 FINISH seq=4 cmd=0x5630223f9470 finishEv=0x5630213404f0
      t=7003565 START seq=5 cmd=0x563046ffca00 finishEv=0x563021392520
      t=7003565 SUSPEND seq=5 cmd=0x563046ffca00 finishEv=0x563021392520

FlashChip ch=5 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x563046ffae70 CommandFinishEvent=0 LiveFinishSequence=7 Expected_finish_time=1859309
    SuspendedCMD code=PROGRAM DieFinishSequence=7
    last 10 phy events (oldest first):
      t=173438 START seq=3 cmd=0x563046ff8950 finishEv=0x5630211f2240
      t=236458 FINISH seq=3 cmd=0x563046ff8950 finishEv=0x5630211f2240
      t=277708 START seq=4 cmd=0x563046ffabf0 finishEv=0x5630214250c0
      t=340728 FINISH seq=4 cmd=0x563046ffabf0 finishEv=0x5630214250c0
      t=361498 START seq=5 cmd=0x563046ff88b0 finishEv=0x56302151ced0
      t=424518 FINISH seq=5 cmd=0x563046ff88b0 finishEv=0x56302151ced0
      t=445288 START seq=6 cmd=0x563046ff8810 finishEv=0x5630212360c0
      t=508308 FINISH seq=6 cmd=0x563046ff8810 finishEv=0x5630212360c0
      t=644309 START seq=7 cmd=0x563046ffae70 finishEv=0x5630214118c0
      t=1649469 SUSPEND seq=7 cmd=0x563046ffae70 finishEv=0x5630214118c0

FlashChip ch=5 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5630223f9470 CommandFinishEvent=0 LiveFinishSequence=5 Expected_finish_time=8218565
    SuspendedCMD code=PROGRAM DieFinishSequence=5
    last 10 phy events (oldest first):
      t=530668 START seq=1 cmd=0x563046afd7d0 finishEv=0x5630212360c0
      t=593688 FINISH seq=1 cmd=0x563046afd7d0 finishEv=0x5630212360c0
      t=1880511 START seq=2 cmd=0x563046ffaf10 finishEv=0x563021381d20
      t=3095511 FINISH seq=2 cmd=0x563046ffaf10 finishEv=0x563021381d20
      t=4394952 START seq=3 cmd=0x563046ff8a40 finishEv=0x56302162d2a0
      t=4457972 FINISH seq=3 cmd=0x563046ff8a40 finishEv=0x56302162d2a0
      t=4478813 START seq=4 cmd=0x563046ffaec0 finishEv=0x563021333000
      t=5693813 FINISH seq=4 cmd=0x563046ffaec0 finishEv=0x563021333000
      t=7003565 START seq=5 cmd=0x5630223f9470 finishEv=0x563021737850
      t=7003565 SUSPEND seq=5 cmd=0x5630223f9470 finishEv=0x563021737850

FlashChip ch=6 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x563046ffabf0 CommandFinishEvent=0 LiveFinishSequence=12 Expected_finish_time=9557956
    SuspendedCMD code=PROGRAM DieFinishSequence=12
    last 10 phy events (oldest first):
      t=3095801 START seq=8 cmd=0x563046afc4c0 finishEv=0x563021358820
      t=3158821 FINISH seq=8 cmd=0x563046afc4c0 finishEv=0x563021358820
      t=3179662 START seq=9 cmd=0x563046ffaf10 finishEv=0x563021522890
      t=4394662 FINISH seq=9 cmd=0x563046ffaf10 finishEv=0x563021522890
      t=5694103 START seq=10 cmd=0x563046ff8a40 finishEv=0x56302139f410
      t=5772123 FINISH seq=10 cmd=0x563046ff8a40 finishEv=0x56302139f410
      t=5803204 START seq=11 cmd=0x563022400100 finishEv=0x5630214a2680
      t=7018204 FINISH seq=11 cmd=0x563022400100 finishEv=0x5630214a2680
      t=8342956 START seq=12 cmd=0x563046ffabf0 finishEv=0x563021792b90
      t=8355631 SUSPEND seq=12 cmd=0x563046ffabf0 finishEv=0x563021792b90

FlashChip ch=7 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x563046afc3d0 CommandFinishEvent=0 LiveFinishSequence=12 Expected_finish_time=9568196
    SuspendedCMD code=PROGRAM DieFinishSequence=12
    last 10 phy events (oldest first):
      t=1875320 START seq=8 cmd=0x563046ffae20 finishEv=0x563021706550
      t=1938340 FINISH seq=8 cmd=0x563046ffae20 finishEv=0x563021706550
      t=3189902 START seq=9 cmd=0x563046afc4c0 finishEv=0x563021792b90
      t=4404902 FINISH seq=9 cmd=0x563046afc4c0 finishEv=0x563021792b90
      t=5704343 START seq=10 cmd=0x563046ffaf10 finishEv=0x56302137a1f0
      t=5782363 FINISH seq=10 cmd=0x563046ffaf10 finishEv=0x56302137a1f0
      t=5813444 START seq=11 cmd=0x563046aff2b0 finishEv=0x56302176e200
      t=7028444 FINISH seq=11 cmd=0x563046aff2b0 finishEv=0x56302176e200
      t=8353196 START seq=12 cmd=0x563046afc3d0 finishEv=0x5630216702b0
      t=8355631 SUSPEND seq=12 cmd=0x563046afc3d0 finishEv=0x5630216702b0

FlashChip ch=10 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x563046ffadd0 CommandFinishEvent=0 LiveFinishSequence=12 Expected_finish_time=9528772
    SuspendedCMD code=PROGRAM DieFinishSequence=12
    last 10 phy events (oldest first):
      t=1859599 START seq=8 cmd=0x563046ffadd0 finishEv=0x5630212a7f70
      t=1922619 FINISH seq=8 cmd=0x563046ffadd0 finishEv=0x5630212a7f70
      t=3242611 START seq=9 cmd=0x563046ffabf0 finishEv=0x5630211f6d70
      t=4457611 FINISH seq=9 cmd=0x563046ffabf0 finishEv=0x5630211f6d70
      t=4457901 START seq=10 cmd=0x563046ffabf0 finishEv=0x5630212df7d0
      t=4535921 FINISH seq=10 cmd=0x563046ffabf0 finishEv=0x5630212df7d0
      t=5789020 START seq=11 cmd=0x563046afd7d0 finishEv=0x5630216cf7d0
      t=7004020 FINISH seq=11 cmd=0x563046afd7d0 finishEv=0x5630216cf7d0
      t=8313772 START seq=12 cmd=0x563046ffadd0 finishEv=0x5630212df7d0
      t=8313772 SUSPEND seq=12 cmd=0x563046ffadd0 finishEv=0x5630212df7d0

FlashChip ch=11 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56301ef74e40 CommandFinishEvent=0 LiveFinishSequence=12 Expected_finish_time=9511875
    SuspendedCMD code=PROGRAM DieFinishSequence=12
    last 10 phy events (oldest first):
      t=3064720 START seq=8 cmd=0x563046ffcaa0 finishEv=0x5630212a6770
      t=3127740 FINISH seq=8 cmd=0x563046ffcaa0 finishEv=0x5630212a6770
      t=3237491 START seq=9 cmd=0x563046ffca00 finishEv=0x5630213269a0
      t=4452491 FINISH seq=9 cmd=0x563046ffca00 finishEv=0x5630213269a0
      t=4452781 START seq=10 cmd=0x563046ffca00 finishEv=0x5630215159a0
      t=4515801 FINISH seq=10 cmd=0x563046ffca00 finishEv=0x5630215159a0
      t=5757123 START seq=11 cmd=0x563046afc5b0 finishEv=0x5630216805b0
      t=6972123 FINISH seq=11 cmd=0x563046afc5b0 finishEv=0x5630216805b0
      t=8296875 START seq=12 cmd=0x56301ef74e40 finishEv=0x5630212b87b0
      t=8317716 SUSPEND seq=12 cmd=0x56301ef74e40 finishEv=0x5630212b87b0

FlashChip ch=12 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x563046ffc9b0 CommandFinishEvent=0 LiveFinishSequence=14 Expected_finish_time=10853028
    SuspendedCMD code=PROGRAM DieFinishSequence=14
    last 10 phy events (oldest first):
      t=5685264 START seq=10 cmd=0x563046ffc9b0 finishEv=0x563021522890
      t=5763284 FINISH seq=10 cmd=0x563046ffc9b0 finishEv=0x563021522890
      t=5784125 START seq=11 cmd=0x563046ffc9b0 finishEv=0x5630216bfe40
      t=6999125 FINISH seq=11 cmd=0x563046ffc9b0 finishEv=0x5630216bfe40
      t=7098276 START seq=12 cmd=0x563046ffc9b0 finishEv=0x5630215171a0
      t=8313276 FINISH seq=12 cmd=0x563046ffc9b0 finishEv=0x5630215171a0
      t=8313566 START seq=13 cmd=0x563046ffc9b0 finishEv=0x563021252f60
      t=8391586 FINISH seq=13 cmd=0x563046ffc9b0 finishEv=0x563021252f60
      t=9638028 START seq=14 cmd=0x563046ffc9b0 finishEv=0x5630211c0a00
      t=9870403 SUSPEND seq=14 cmd=0x563046ffc9b0 finishEv=0x5630211c0a00

FlashChip ch=12 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x563046ac7390 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5399822
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x563046ff8860 finishEv=0x56302154bd50
      t=225568 FINISH seq=1 cmd=0x563046ff8860 finishEv=0x56302154bd50
      t=340368 START seq=2 cmd=0x563046ffc9b0 finishEv=0x5630212d0ae0
      t=403388 FINISH seq=2 cmd=0x563046ffc9b0 finishEv=0x5630212d0ae0
      t=1660070 START seq=3 cmd=0x5630223d3400 finishEv=0x5630212fc630
      t=2875070 FINISH seq=3 cmd=0x5630223d3400 finishEv=0x5630212fc630
      t=4184822 START seq=4 cmd=0x563046ac7390 finishEv=0x563021515460
      t=4347932 SUSPEND seq=4 cmd=0x563046ac7390 finishEv=0x563021515460

FlashChip ch=13 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x563022400170 CommandFinishEvent=0 LiveFinishSequence=14 Expected_finish_time=10895383
    SuspendedCMD code=PROGRAM DieFinishSequence=14
    last 10 phy events (oldest first):
      t=4490962 START seq=10 cmd=0x563046afc4c0 finishEv=0x5630212108a0
      t=4568982 FINISH seq=10 cmd=0x563046afc4c0 finishEv=0x5630212108a0
      t=5826480 START seq=11 cmd=0x563022400170 finishEv=0x5630212dce90
      t=7041480 FINISH seq=11 cmd=0x563022400170 finishEv=0x5630212dce90
      t=7140631 START seq=12 cmd=0x563022400170 finishEv=0x563021663c50
      t=8355631 FINISH seq=12 cmd=0x563022400170 finishEv=0x563021663c50
      t=8355921 START seq=13 cmd=0x563022400170 finishEv=0x56302162d2a0
      t=8433941 FINISH seq=13 cmd=0x563022400170 finishEv=0x56302162d2a0
      t=9680383 START seq=14 cmd=0x563022400170 finishEv=0x56302162d2a0
      t=9870403 SUSPEND seq=14 cmd=0x563022400170 finishEv=0x56302162d2a0

FlashChip ch=13 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5630223d3400 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5399822
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x563046ff8770 finishEv=0x563021784cd0
      t=225568 FINISH seq=1 cmd=0x563046ff8770 finishEv=0x563021784cd0
      t=340368 START seq=2 cmd=0x563046ff89a0 finishEv=0x5630212ddfd0
      t=403388 FINISH seq=2 cmd=0x563046ff89a0 finishEv=0x5630212ddfd0
      t=1660070 START seq=3 cmd=0x5630223d34d0 finishEv=0x563021655c40
      t=2875070 FINISH seq=3 cmd=0x5630223d34d0 finishEv=0x563021655c40
      t=4184822 START seq=4 cmd=0x5630223d3400 finishEv=0x5630214d9360
      t=4390287 SUSPEND seq=4 cmd=0x5630223d3400 finishEv=0x5630214d9360

FlashChip ch=14 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x563046afc4c0 CommandFinishEvent=0 LiveFinishSequence=14 Expected_finish_time=10895383
    SuspendedCMD code=PROGRAM DieFinishSequence=14
    last 10 phy events (oldest first):
      t=4490962 START seq=10 cmd=0x5630223d3670 finishEv=0x5630212dce90
      t=4568982 FINISH seq=10 cmd=0x5630223d3670 finishEv=0x5630212dce90
      t=5826480 START seq=11 cmd=0x563046afc4c0 finishEv=0x5630213efb50
      t=7041480 FINISH seq=11 cmd=0x563046afc4c0 finishEv=0x5630213efb50
      t=7140631 START seq=12 cmd=0x563046afc4c0 finishEv=0x5630211a3520
      t=8355631 FINISH seq=12 cmd=0x563046afc4c0 finishEv=0x5630211a3520
      t=8355921 START seq=13 cmd=0x563046afc4c0 finishEv=0x563021609860
      t=8433941 FINISH seq=13 cmd=0x563046afc4c0 finishEv=0x563021609860
      t=9680383 START seq=14 cmd=0x563046afc4c0 finishEv=0x563021663c50
      t=9870403 SUSPEND seq=14 cmd=0x563046afc4c0 finishEv=0x563021663c50

FlashChip ch=14 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5630223d34d0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5399822
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x563046ff8720 finishEv=0x5630214863e0
      t=225568 FINISH seq=1 cmd=0x563046ff8720 finishEv=0x5630214863e0
      t=340368 START seq=2 cmd=0x563046ffcaf0 finishEv=0x563021357020
      t=403388 FINISH seq=2 cmd=0x563046ffcaf0 finishEv=0x563021357020
      t=1660070 START seq=3 cmd=0x5630223d35a0 finishEv=0x5630214c3970
      t=2875070 FINISH seq=3 cmd=0x5630223d35a0 finishEv=0x5630214c3970
      t=4184822 START seq=4 cmd=0x5630223d34d0 finishEv=0x56302150ab40
      t=4390287 SUSPEND seq=4 cmd=0x5630223d34d0 finishEv=0x56302150ab40

FlashChip ch=15 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x563046ffaf10 CommandFinishEvent=0 LiveFinishSequence=14 Expected_finish_time=10904878
    SuspendedCMD code=PROGRAM DieFinishSequence=14
    last 10 phy events (oldest first):
      t=4505577 START seq=10 cmd=0x563046afc380 finishEv=0x5630213efb50
      t=4583597 FINISH seq=10 cmd=0x563046afc380 finishEv=0x5630213efb50
      t=5924525 START seq=11 cmd=0x563046ffaf10 finishEv=0x56302162d2a0
      t=7139525 FINISH seq=11 cmd=0x563046ffaf10 finishEv=0x56302162d2a0
      t=7150126 START seq=12 cmd=0x563046ffaf10 finishEv=0x5630213269a0
      t=8365126 FINISH seq=12 cmd=0x563046ffaf10 finishEv=0x5630213269a0
      t=8365416 START seq=13 cmd=0x563046ffaf10 finishEv=0x5630215159a0
      t=8443436 FINISH seq=13 cmd=0x563046ffaf10 finishEv=0x5630215159a0
      t=9689878 START seq=14 cmd=0x563046ffaf10 finishEv=0x5630211a3520
      t=9870403 SUSPEND seq=14 cmd=0x563046ffaf10 finishEv=0x5630211a3520

FlashChip ch=15 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5630223d35a0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5399822
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x563046ff86d0 finishEv=0x563021418a60
      t=225568 FINISH seq=1 cmd=0x563046ff86d0 finishEv=0x563021418a60
      t=340368 START seq=2 cmd=0x563046ffcaa0 finishEv=0x563021358820
      t=403388 FINISH seq=2 cmd=0x563046ffcaa0 finishEv=0x563021358820
      t=1660070 START seq=3 cmd=0x5630223d3670 finishEv=0x5630214fd670
      t=2875070 FINISH seq=3 cmd=0x5630223d3670 finishEv=0x5630214fd670
      t=4184822 START seq=4 cmd=0x5630223d35a0 finishEv=0x56302135bc10
      t=4394662 SUSPEND seq=4 cmd=0x5630223d35a0 finishEv=0x56302135bc10


### H1 PHY outstanding die dump (sim_time=600000001544)

unmatched_finish_events=0

FlashChip ch=0 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ea4fcbab20 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3279116
    SuspendedCMD code=PROGRAM_MP DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x55ea4fcbaad0 finishEv=0x55ea2a65f560
      t=570968 FINISH seq=1 cmd=0x55ea4fcbaad0 finishEv=0x55ea2a65f560
      t=655048 START seq=2 cmd=0x55ea5082f2b0 finishEv=0x55ea2a4eadd0
      t=733068 FINISH seq=2 cmd=0x55ea5082f2b0 finishEv=0x55ea2a4eadd0
      t=2064116 START seq=3 cmd=0x55ea4fcbab20 finishEv=0x55ea2a6351f0
      t=2879110 SUSPEND seq=3 cmd=0x55ea4fcbab20 finishEv=0x55ea2a6351f0

FlashChip ch=1 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ea5082f120 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3309116
    SuspendedCMD code=PROGRAM_MP DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x55ea4fccf020 finishEv=0x55ea2a812dc0
      t=570968 FINISH seq=1 cmd=0x55ea4fccf020 finishEv=0x55ea2a812dc0
      t=670048 START seq=2 cmd=0x55ea4fcbaad0 finishEv=0x55ea2a54baf0
      t=748068 FINISH seq=2 cmd=0x55ea4fcbaad0 finishEv=0x55ea2a54baf0
      t=2094116 START seq=3 cmd=0x55ea5082f120 finishEv=0x55ea2aaa6c40
      t=2883870 SUSPEND seq=3 cmd=0x55ea5082f120 finishEv=0x55ea2aaa6c40

FlashChip ch=2 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ea4fccf1e0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2015280
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55ea5082efe0 finishEv=0x55ea2a850bf0
      t=319598 FINISH seq=4 cmd=0x55ea5082efe0 finishEv=0x55ea2a850bf0
      t=340368 START seq=5 cmd=0x55ea5082efe0 finishEv=0x55ea2a973350
      t=403388 FINISH seq=5 cmd=0x55ea5082efe0 finishEv=0x55ea2a973350
      t=424158 START seq=6 cmd=0x55ea4fccf020 finishEv=0x55ea2a8268a0
      t=487178 FINISH seq=6 cmd=0x55ea4fccf020 finishEv=0x55ea2a8268a0
      t=606738 START seq=7 cmd=0x55ea2aac1ad0 finishEv=0x55ea2a68f940
      t=684758 FINISH seq=7 cmd=0x55ea2aac1ad0 finishEv=0x55ea2a68f940
      t=800280 START seq=8 cmd=0x55ea4fccf1e0 finishEv=0x55ea2a716140
      t=1628269 SUSPEND seq=8 cmd=0x55ea4fccf1e0 finishEv=0x55ea2a716140

FlashChip ch=3 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ea50831740 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2009509
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55ea50833240 finishEv=0x55ea2a5b7670
      t=319598 FINISH seq=4 cmd=0x55ea50833240 finishEv=0x55ea2a5b7670
      t=340368 START seq=5 cmd=0x55ea4fccf070 finishEv=0x55ea2a5c4b40
      t=403388 FINISH seq=5 cmd=0x55ea4fccf070 finishEv=0x55ea2a5c4b40
      t=424158 START seq=6 cmd=0x55ea4fccf150 finishEv=0x55ea3f7a0c50
      t=487178 FINISH seq=6 cmd=0x55ea4fccf150 finishEv=0x55ea3f7a0c50
      t=581498 START seq=7 cmd=0x55ea508331a0 finishEv=0x55ea2a524ad0
      t=659518 FINISH seq=7 cmd=0x55ea508331a0 finishEv=0x55ea2a524ad0
      t=794509 START seq=8 cmd=0x55ea50831740 finishEv=0x55ea2a6351f0
      t=1643269 SUSPEND seq=8 cmd=0x55ea50831740 finishEv=0x55ea2a6351f0

FlashChip ch=4 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ea4fcb94f0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=1968909
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55ea50833290 finishEv=0x55ea2a59db20
      t=319598 FINISH seq=4 cmd=0x55ea50833290 finishEv=0x55ea2a59db20
      t=340368 START seq=5 cmd=0x55ea4fccf020 finishEv=0x55ea2a961330
      t=403388 FINISH seq=5 cmd=0x55ea4fccf020 finishEv=0x55ea2a961330
      t=424158 START seq=6 cmd=0x55ea5082f2b0 finishEv=0x55ea2aaaf5e0
      t=487178 FINISH seq=6 cmd=0x55ea5082f2b0 finishEv=0x55ea2aaaf5e0
      t=581498 START seq=7 cmd=0x55ea5082f490 finishEv=0x55ea2a59f320
      t=644518 FINISH seq=7 cmd=0x55ea5082f490 finishEv=0x55ea2a59f320
      t=753909 START seq=8 cmd=0x55ea4fcb94f0 finishEv=0x55ea2a7479c0
      t=1653509 SUSPEND seq=8 cmd=0x55ea4fcb94f0 finishEv=0x55ea2a7479c0

FlashChip ch=4 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ea4fcb9400 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7050310
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=596788 START seq=7 cmd=0x55ea5082f0d0 finishEv=0x55ea3f7a0c50
      t=674808 FINISH seq=7 cmd=0x55ea5082f0d0 finishEv=0x55ea3f7a0c50
      t=774750 START seq=8 cmd=0x55ea50831650 finishEv=0x55ea2a5c24a0
      t=1989750 FINISH seq=8 cmd=0x55ea50831650 finishEv=0x55ea2a5c24a0
      t=3215641 START seq=9 cmd=0x55ea5082efe0 finishEv=0x55ea2a91ec90
      t=3278661 FINISH seq=9 cmd=0x55ea5082efe0 finishEv=0x55ea2a91ec90
      t=3299502 START seq=10 cmd=0x55ea4fcb9400 finishEv=0x55ea2a575610
      t=4514502 FINISH seq=10 cmd=0x55ea4fcb9400 finishEv=0x55ea2a575610
      t=5835310 START seq=11 cmd=0x55ea4fcb9400 finishEv=0x55ea2a6de060
      t=5835765 SUSPEND seq=11 cmd=0x55ea4fcb9400 finishEv=0x55ea2a6de060

FlashChip ch=5 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ea4fcc7480 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2005040
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55ea5082f120 finishEv=0x55ea2a9e06d0
      t=319598 FINISH seq=4 cmd=0x55ea5082f120 finishEv=0x55ea2a9e06d0
      t=340368 START seq=5 cmd=0x55ea50831560 finishEv=0x55ea2a9b5d80
      t=403388 FINISH seq=5 cmd=0x55ea50831560 finishEv=0x55ea2a9b5d80
      t=424158 START seq=6 cmd=0x55ea5082f170 finishEv=0x55ea2a5c24a0
      t=487178 FINISH seq=6 cmd=0x55ea5082f170 finishEv=0x55ea2a5c24a0
      t=596498 START seq=7 cmd=0x55ea50831740 finishEv=0x55ea2a6351f0
      t=674518 FINISH seq=7 cmd=0x55ea50831740 finishEv=0x55ea2a6351f0
      t=790040 START seq=8 cmd=0x55ea4fcc7480 finishEv=0x55ea2a73f620
      t=1658269 SUSPEND seq=8 cmd=0x55ea4fcc7480 finishEv=0x55ea2a73f620

FlashChip ch=5 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ea50833240 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7044759
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=581788 START seq=7 cmd=0x55ea5082efe0 finishEv=0x55ea2aaaf5e0
      t=659808 FINISH seq=7 cmd=0x55ea5082efe0 finishEv=0x55ea2aaaf5e0
      t=769199 START seq=8 cmd=0x55ea2add46c0 finishEv=0x55ea2a64ed60
      t=1984199 FINISH seq=8 cmd=0x55ea2add46c0 finishEv=0x55ea2a64ed60
      t=3210090 START seq=9 cmd=0x55ea4fcb9400 finishEv=0x55ea2a708c70
      t=3273110 FINISH seq=9 cmd=0x55ea4fcb9400 finishEv=0x55ea2a708c70
      t=3293951 START seq=10 cmd=0x55ea50833240 finishEv=0x55ea2a716140
      t=4508951 FINISH seq=10 cmd=0x55ea50833240 finishEv=0x55ea2a716140
      t=5829759 START seq=11 cmd=0x55ea50833240 finishEv=0x55ea2a9c0bb0
      t=5844108 SUSPEND seq=11 cmd=0x55ea50833240 finishEv=0x55ea2a9c0bb0

FlashChip ch=6 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ea5082f0d0 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3314141
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x55ea508316f0 finishEv=0x55ea2a55b480
      t=585968 FINISH seq=1 cmd=0x55ea508316f0 finishEv=0x55ea2a55b480
      t=680578 START seq=2 cmd=0x55ea50831650 finishEv=0x55ea2a97e7b0
      t=743598 FINISH seq=2 cmd=0x55ea50831650 finishEv=0x55ea2a97e7b0
      t=2099141 START seq=3 cmd=0x55ea5082f0d0 finishEv=0x55ea2aa89dc0
      t=3179150 SUSPEND seq=3 cmd=0x55ea5082f0d0 finishEv=0x55ea2aa89dc0

FlashChip ch=7 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ea4fccf020 CommandFinishEvent=0 LiveFinishSequence=13 Expected_finish_time=9691715
    SuspendedCMD code=PROGRAM DieFinishSequence=13
    last 10 phy events (oldest first):
      t=1984199 START seq=9 cmd=0x55ea5082f170 finishEv=0x55ea2a64ed60
      t=2062219 FINISH seq=9 cmd=0x55ea5082f170 finishEv=0x55ea2a64ed60
      t=3402331 START seq=10 cmd=0x55ea4fcb9540 finishEv=0x55ea2aa9a940
      t=4617331 FINISH seq=10 cmd=0x55ea4fcb9540 finishEv=0x55ea2aa9a940
      t=4617621 START seq=11 cmd=0x55ea4fcb9540 finishEv=0x55ea2a9bbd20
      t=4695641 FINISH seq=11 cmd=0x55ea4fcb9540 finishEv=0x55ea2a9bbd20
      t=6030633 START seq=12 cmd=0x55ea2f308850 finishEv=0x55ea2aa89dc0
      t=7245633 FINISH seq=12 cmd=0x55ea2f308850 finishEv=0x55ea2aa89dc0
      t=8476715 START seq=13 cmd=0x55ea4fccf020 finishEv=0x55ea2a7bf250
      t=8556979 SUSPEND seq=13 cmd=0x55ea4fccf020 finishEv=0x55ea2a7bf250

FlashChip ch=8 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ea508331f0 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3339671
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x55ea4fcb9540 finishEv=0x55ea2a8268a0
      t=585968 FINISH seq=1 cmd=0x55ea4fcb9540 finishEv=0x55ea2a8268a0
      t=705528 START seq=2 cmd=0x55ea4fccf100 finishEv=0x55ea2aa777c0
      t=783548 FINISH seq=2 cmd=0x55ea4fccf100 finishEv=0x55ea2aa777c0
      t=2124671 START seq=3 cmd=0x55ea508331f0 finishEv=0x55ea2a59f320
      t=3214990 SUSPEND seq=3 cmd=0x55ea508331f0 finishEv=0x55ea2a59f320

FlashChip ch=8 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ea5081a5e0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=11008181
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4629816 START seq=4 cmd=0x55ea508316f0 finishEv=0x55ea2a7b9e70
      t=4707836 FINISH seq=4 cmd=0x55ea508316f0 finishEv=0x55ea2a7b9e70
      t=4728677 START seq=5 cmd=0x55ea4fcb9540 finishEv=0x55ea2aa89dc0
      t=5943677 FINISH seq=5 cmd=0x55ea4fcb9540 finishEv=0x55ea2aa89dc0
      t=7258118 START seq=6 cmd=0x55ea4fccf100 finishEv=0x55ea2a7bf250
      t=7321138 FINISH seq=6 cmd=0x55ea4fccf100 finishEv=0x55ea2a7bf250
      t=7341979 START seq=7 cmd=0x55ea5081a5e0 finishEv=0x55ea2a8fa2e0
      t=8556979 FINISH seq=7 cmd=0x55ea5081a5e0 finishEv=0x55ea2a8fa2e0
      t=9793181 START seq=8 cmd=0x55ea5081a5e0 finishEv=0x55ea2a7774c0
      t=9870403 SUSPEND seq=8 cmd=0x55ea5081a5e0 finishEv=0x55ea2a7774c0

FlashChip ch=9 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ea5082f3f0 CommandFinishEvent=0 LiveFinishSequence=15 Expected_finish_time=11012162
    SuspendedCMD code=PROGRAM DieFinishSequence=15
    last 10 phy events (oldest first):
      t=5844398 START seq=11 cmd=0x55ea4fccf100 finishEv=0x55ea2a677610
      t=5922418 FINISH seq=11 cmd=0x55ea4fccf100 finishEv=0x55ea2a677610
      t=6031809 START seq=12 cmd=0x55ea5082f3f0 finishEv=0x55ea2a6b5a80
      t=7246809 FINISH seq=12 cmd=0x55ea5082f3f0 finishEv=0x55ea2a6b5a80
      t=7257410 START seq=13 cmd=0x55ea5082f3f0 finishEv=0x55ea2a61d520
      t=8472410 FINISH seq=13 cmd=0x55ea5082f3f0 finishEv=0x55ea2a61d520
      t=9698301 START seq=14 cmd=0x55ea5082f3f0 finishEv=0x55ea2a55bae0
      t=9776321 FINISH seq=14 cmd=0x55ea5082f3f0 finishEv=0x55ea2a55bae0
      t=9797162 START seq=15 cmd=0x55ea5082f3f0 finishEv=0x55ea2a514290
      t=9870403 SUSPEND seq=15 cmd=0x55ea5082f3f0 finishEv=0x55ea2a514290

FlashChip ch=9 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ea4fcb9450 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8404701
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=685338 START seq=2 cmd=0x55ea50831600 finishEv=0x55ea2a5bc1a0
      t=748358 FINISH seq=2 cmd=0x55ea50831600 finishEv=0x55ea2a5bc1a0
      t=2015351 START seq=3 cmd=0x55ea4fcbaa80 finishEv=0x55ea2a4fa760
      t=3230351 FINISH seq=3 cmd=0x55ea4fcbaa80 finishEv=0x55ea2a4fa760
      t=4544792 START seq=4 cmd=0x55ea2f308850 finishEv=0x55ea2a55bae0
      t=4622812 FINISH seq=4 cmd=0x55ea2f308850 finishEv=0x55ea2a55bae0
      t=4649949 START seq=5 cmd=0x55ea4fcb94a0 finishEv=0x55ea2a6def00
      t=5864949 FINISH seq=5 cmd=0x55ea4fcb94a0 finishEv=0x55ea2a6def00
      t=7189701 START seq=6 cmd=0x55ea4fcb9450 finishEv=0x55ea2a55bae0
      t=7257828 SUSPEND seq=6 cmd=0x55ea4fcb9450 finishEv=0x55ea2a55bae0

FlashChip ch=10 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ea5082f440 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3328780
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x55ea4fcbaa80 finishEv=0x55ea2aaaf5e0
      t=570968 FINISH seq=1 cmd=0x55ea4fcbaa80 finishEv=0x55ea2aaaf5e0
      t=690528 START seq=2 cmd=0x55ea4fcbaa80 finishEv=0x55ea2a5857f0
      t=768548 FINISH seq=2 cmd=0x55ea4fcbaa80 finishEv=0x55ea2a5857f0
      t=2113780 START seq=3 cmd=0x55ea5082f440 finishEv=0x55ea2a7e41e0
      t=3220040 SUSPEND seq=3 cmd=0x55ea5082f440 finishEv=0x55ea2a7e41e0

FlashChip ch=10 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ea4fcb94a0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10953877
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4575512 START seq=4 cmd=0x55ea5082f3f0 finishEv=0x55ea2a4fa760
      t=4653532 FINISH seq=4 cmd=0x55ea5082f3f0 finishEv=0x55ea2a4fa760
      t=4674373 START seq=5 cmd=0x55ea2f308850 finishEv=0x55ea2a4fa760
      t=5889373 FINISH seq=5 cmd=0x55ea2f308850 finishEv=0x55ea2a4fa760
      t=7199125 START seq=6 cmd=0x55ea4fcb94a0 finishEv=0x55ea2a8268a0
      t=8414125 FINISH seq=6 cmd=0x55ea4fcb94a0 finishEv=0x55ea2a8268a0
      t=8414415 START seq=7 cmd=0x55ea4fcb94a0 finishEv=0x55ea2a574fb0
      t=8492435 FINISH seq=7 cmd=0x55ea4fcb94a0 finishEv=0x55ea2a574fb0
      t=9738877 START seq=8 cmd=0x55ea4fcb94a0 finishEv=0x55ea2a5d6330
      t=9870403 SUSPEND seq=8 cmd=0x55ea4fcb94a0 finishEv=0x55ea2a5d6330

FlashChip ch=11 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ea4fcb9540 CommandFinishEvent=0 LiveFinishSequence=15 Expected_finish_time=11046793
    SuspendedCMD code=PROGRAM DieFinishSequence=15
    last 10 phy events (oldest first):
      t=5834519 START seq=11 cmd=0x55ea4fccf020 finishEv=0x55ea2a54baf0
      t=5912539 FINISH seq=11 cmd=0x55ea4fccf020 finishEv=0x55ea2a54baf0
      t=6066440 START seq=12 cmd=0x55ea4fcb9540 finishEv=0x55ea2a671be0
      t=7281440 FINISH seq=12 cmd=0x55ea4fcb9540 finishEv=0x55ea2a671be0
      t=7292041 START seq=13 cmd=0x55ea4fcb9540 finishEv=0x55ea2a647890
      t=8507041 FINISH seq=13 cmd=0x55ea4fcb9540 finishEv=0x55ea2a647890
      t=9732932 START seq=14 cmd=0x55ea4fcb9540 finishEv=0x55ea2a6def60
      t=9810952 FINISH seq=14 cmd=0x55ea4fcb9540 finishEv=0x55ea2a6def60
      t=9831793 START seq=15 cmd=0x55ea4fcb9540 finishEv=0x55ea2a677610
      t=9870403 SUSPEND seq=15 cmd=0x55ea4fcb9540 finishEv=0x55ea2a677610

FlashChip ch=11 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ea4fcb9360 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7018053
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=561308 START seq=7 cmd=0x55ea4fcb94f0 finishEv=0x55ea2a64ed60
      t=624328 FINISH seq=7 cmd=0x55ea4fcb94f0 finishEv=0x55ea2a64ed60
      t=738549 START seq=8 cmd=0x55ea5082f030 finishEv=0x55ea2a961330
      t=1953549 FINISH seq=8 cmd=0x55ea5082f030 finishEv=0x55ea2a961330
      t=3179440 START seq=9 cmd=0x55ea4fccf020 finishEv=0x55ea2aa885c0
      t=3257460 FINISH seq=9 cmd=0x55ea4fccf020 finishEv=0x55ea2aa885c0
      t=3278301 START seq=10 cmd=0x55ea508315b0 finishEv=0x55ea2a55b480
      t=4493301 FINISH seq=10 cmd=0x55ea508315b0 finishEv=0x55ea2a55b480
      t=5803053 START seq=11 cmd=0x55ea4fcb9360 finishEv=0x55ea2a74caf0
      t=5861784 SUSPEND seq=11 cmd=0x55ea4fcb9360 finishEv=0x55ea2a74caf0

FlashChip ch=12 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ea5082f170 CommandFinishEvent=0 LiveFinishSequence=15 Expected_finish_time=11026707
    SuspendedCMD code=PROGRAM DieFinishSequence=15
    last 10 phy events (oldest first):
      t=5846283 START seq=11 cmd=0x55ea508315b0 finishEv=0x55ea2a5d6330
      t=5924303 FINISH seq=11 cmd=0x55ea508315b0 finishEv=0x55ea2a5d6330
      t=5945144 START seq=12 cmd=0x55ea508315b0 finishEv=0x55ea2a59f980
      t=7160144 FINISH seq=12 cmd=0x55ea508315b0 finishEv=0x55ea2a59f980
      t=7244295 START seq=13 cmd=0x55ea508315b0 finishEv=0x55ea2a4c4410
      t=8459295 FINISH seq=13 cmd=0x55ea508315b0 finishEv=0x55ea2a4c4410
      t=9712846 START seq=14 cmd=0x55ea5082f170 finishEv=0x55ea2a62a9f0
      t=9790866 FINISH seq=14 cmd=0x55ea5082f170 finishEv=0x55ea2a62a9f0
      t=9811707 START seq=15 cmd=0x55ea5082f170 finishEv=0x55ea2a649030
      t=9870403 SUSPEND seq=15 cmd=0x55ea5082f170 finishEv=0x55ea2a649030

FlashChip ch=12 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ea50833290 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5418862
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x55ea5082f170 finishEv=0x55ea2aa40df0
      t=240568 FINISH seq=1 cmd=0x55ea5082f170 finishEv=0x55ea2aa40df0
      t=339648 START seq=2 cmd=0x55ea50833240 finishEv=0x55ea2a843700
      t=417668 FINISH seq=2 cmd=0x55ea50833240 finishEv=0x55ea2a843700
      t=1664110 START seq=3 cmd=0x55ea4fccf150 finishEv=0x55ea2a95b000
      t=2879110 FINISH seq=3 cmd=0x55ea4fccf150 finishEv=0x55ea2a95b000
      t=4203862 START seq=4 cmd=0x55ea50833290 finishEv=0x55ea2a99e010
      t=4508951 SUSPEND seq=4 cmd=0x55ea50833290 finishEv=0x55ea2a99e010

FlashChip ch=13 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ea508331a0 CommandFinishEvent=0 LiveFinishSequence=15 Expected_finish_time=11029838
    SuspendedCMD code=PROGRAM DieFinishSequence=15
    last 10 phy events (oldest first):
      t=5862074 START seq=11 cmd=0x55ea508331a0 finishEv=0x55ea2a769f90
      t=5940094 FINISH seq=11 cmd=0x55ea508331a0 finishEv=0x55ea2a769f90
      t=5960935 START seq=12 cmd=0x55ea508331a0 finishEv=0x55ea2a61d520
      t=7175935 FINISH seq=12 cmd=0x55ea508331a0 finishEv=0x55ea2a61d520
      t=7275086 START seq=13 cmd=0x55ea508331a0 finishEv=0x55ea2aa89dc0
      t=8490086 FINISH seq=13 cmd=0x55ea508331a0 finishEv=0x55ea2aa89dc0
      t=9715977 START seq=14 cmd=0x55ea508331a0 finishEv=0x55ea2a61d520
      t=9793997 FINISH seq=14 cmd=0x55ea508331a0 finishEv=0x55ea2a61d520
      t=9814838 START seq=15 cmd=0x55ea508331a0 finishEv=0x55ea2a55bae0
      t=9870403 SUSPEND seq=15 cmd=0x55ea508331a0 finishEv=0x55ea2a55bae0

FlashChip ch=13 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ea4fccf150 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5423622
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=167308 START seq=1 cmd=0x55ea5082f3f0 finishEv=0x55ea2a618390
      t=245328 FINISH seq=1 cmd=0x55ea5082f3f0 finishEv=0x55ea2a618390
      t=344408 START seq=2 cmd=0x55ea5082f3f0 finishEv=0x55ea2a8268a0
      t=422428 FINISH seq=2 cmd=0x55ea5082f3f0 finishEv=0x55ea2a8268a0
      t=1668870 START seq=3 cmd=0x55ea2c1098a0 finishEv=0x55ea2a9a4bf0
      t=2883870 FINISH seq=3 cmd=0x55ea2c1098a0 finishEv=0x55ea2a9a4bf0
      t=4208622 START seq=4 cmd=0x55ea4fccf150 finishEv=0x55ea2a4d1280
      t=4514502 SUSPEND seq=4 cmd=0x55ea4fccf150 finishEv=0x55ea2a4d1280

FlashChip ch=14 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ea5082f1c0 CommandFinishEvent=0 LiveFinishSequence=15 Expected_finish_time=11040894
    SuspendedCMD code=PROGRAM DieFinishSequence=15
    last 10 phy events (oldest first):
      t=5873130 START seq=11 cmd=0x55ea5082f1c0 finishEv=0x55ea2a55bae0
      t=5951150 FINISH seq=11 cmd=0x55ea5082f1c0 finishEv=0x55ea2a55bae0
      t=5971991 START seq=12 cmd=0x55ea5082f1c0 finishEv=0x55ea2a6def60
      t=7186991 FINISH seq=12 cmd=0x55ea5082f1c0 finishEv=0x55ea2a6def60
      t=7286142 START seq=13 cmd=0x55ea5082f1c0 finishEv=0x55ea2a610ec0
      t=8501142 FINISH seq=13 cmd=0x55ea5082f1c0 finishEv=0x55ea2a610ec0
      t=9727033 START seq=14 cmd=0x55ea5082f1c0 finishEv=0x55ea2a4e4210
      t=9805053 FINISH seq=14 cmd=0x55ea5082f1c0 finishEv=0x55ea2a4e4210
      t=9825894 START seq=15 cmd=0x55ea5082f1c0 finishEv=0x55ea2a6006a0
      t=9870403 SUSPEND seq=15 cmd=0x55ea5082f1c0 finishEv=0x55ea2a6006a0

FlashChip ch=14 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ea2c082df0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5408622
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=167308 START seq=1 cmd=0x55ea5082f440 finishEv=0x55ea2a961330
      t=245328 FINISH seq=1 cmd=0x55ea5082f440 finishEv=0x55ea2a961330
      t=329408 START seq=2 cmd=0x55ea5082f440 finishEv=0x55ea2a5d44d0
      t=407428 FINISH seq=2 cmd=0x55ea5082f440 finishEv=0x55ea2a5d44d0
      t=1653870 START seq=3 cmd=0x55ea50833290 finishEv=0x55ea2a89f2f0
      t=2868870 FINISH seq=3 cmd=0x55ea50833290 finishEv=0x55ea2a89f2f0
      t=4193622 START seq=4 cmd=0x55ea2c082df0 finishEv=0x55ea2a8dc5d0
      t=4525558 SUSPEND seq=4 cmd=0x55ea2c082df0 finishEv=0x55ea2a8dc5d0

FlashChip ch=15 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ea50831600 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7013319
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=535348 START seq=7 cmd=0x55ea4fcb94a0 finishEv=0x55ea2aa6b760
      t=613368 FINISH seq=7 cmd=0x55ea4fcb94a0 finishEv=0x55ea2aa6b760
      t=712879 START seq=8 cmd=0x55ea5082f3f0 finishEv=0x55ea2a91ec90
      t=1927879 FINISH seq=8 cmd=0x55ea5082f3f0 finishEv=0x55ea2a91ec90
      t=3153770 START seq=9 cmd=0x55ea508315b0 finishEv=0x55ea2a9fed30
      t=3231790 FINISH seq=9 cmd=0x55ea508315b0 finishEv=0x55ea2a9fed30
      t=3252631 START seq=10 cmd=0x55ea50831600 finishEv=0x55ea2a4fadc0
      t=4467631 FINISH seq=10 cmd=0x55ea50831600 finishEv=0x55ea2a4fadc0
      t=5798319 START seq=11 cmd=0x55ea50831600 finishEv=0x55ea2a585e50
      t=5824709 SUSPEND seq=11 cmd=0x55ea50831600 finishEv=0x55ea2a585e50

FlashChip ch=15 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ea508316a0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=4079471
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=78758 START seq=1 cmd=0x55ea5082f490 finishEv=0x55ea2a8505f0
      t=156778 FINISH seq=1 cmd=0x55ea5082f490 finishEv=0x55ea2a8505f0
      t=240858 START seq=2 cmd=0x55ea5082f490 finishEv=0x55ea2a97e7b0
      t=318878 FINISH seq=2 cmd=0x55ea5082f490 finishEv=0x55ea2a97e7b0
      t=413269 START seq=3 cmd=0x55ea5082f080 finishEv=0x55ea2a5d44d0
      t=1628269 FINISH seq=3 cmd=0x55ea5082f080 finishEv=0x55ea2a5d44d0
      t=2864471 START seq=4 cmd=0x55ea508316a0 finishEv=0x55ea2a507c30
      t=2868870 SUSPEND seq=4 cmd=0x55ea508316a0 finishEv=0x55ea2a507c30


### H1 PHY outstanding die dump (sim_time=1500000002818)

unmatched_finish_events=0

FlashChip ch=0 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55aa5239f4d0 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3308590
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x55aa53f7e5b0 finishEv=0x55aa2cffa210
      t=585968 FINISH seq=1 cmd=0x55aa53f7e5b0 finishEv=0x55aa2cffa210
      t=680288 START seq=2 cmd=0x55aa5239f4d0 finishEv=0x55aa2d2ac840
      t=758308 FINISH seq=2 cmd=0x55aa5239f4d0 finishEv=0x55aa2d2ac840
      t=2093590 START seq=3 cmd=0x55aa5239f4d0 finishEv=0x55aa2d076f50
      t=2879110 SUSPEND seq=3 cmd=0x55aa5239f4d0 finishEv=0x55aa2d076f50

FlashChip ch=1 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55aa523a1dc0 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3313060
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x55aa53f809d0 finishEv=0x55aa2d150f40
      t=585968 FINISH seq=1 cmd=0x55aa53f809d0 finishEv=0x55aa2d150f40
      t=685048 START seq=2 cmd=0x55aa53f7e5b0 finishEv=0x55aa2d2b7ac0
      t=763068 FINISH seq=2 cmd=0x55aa53f7e5b0 finishEv=0x55aa2d2b7ac0
      t=2098060 START seq=3 cmd=0x55aa523a1dc0 finishEv=0x55aa2d010aa0
      t=3143600 SUSPEND seq=3 cmd=0x55aa523a1dc0 finishEv=0x55aa2d010aa0

FlashChip ch=2 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55aa53f78a60 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=1983909
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55aa53f80230 finishEv=0x55aa2d3490c0
      t=319598 FINISH seq=4 cmd=0x55aa53f80230 finishEv=0x55aa2d3490c0
      t=340368 START seq=5 cmd=0x55aa53f80230 finishEv=0x55aa2d2b7ac0
      t=403388 FINISH seq=5 cmd=0x55aa53f80230 finishEv=0x55aa2d2b7ac0
      t=424158 START seq=6 cmd=0x55aa53f809d0 finishEv=0x55aa2d194ca0
      t=487178 FINISH seq=6 cmd=0x55aa53f809d0 finishEv=0x55aa2d194ca0
      t=581498 START seq=7 cmd=0x55aa53f83060 finishEv=0x55aa2d35b7a0
      t=659518 FINISH seq=7 cmd=0x55aa53f83060 finishEv=0x55aa2d35b7a0
      t=768909 START seq=8 cmd=0x55aa53f78a60 finishEv=0x55aa2d263d70
      t=1638509 SUSPEND seq=8 cmd=0x55aa53f78a60 finishEv=0x55aa2d263d70

FlashChip ch=3 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55aa53f78ab0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2030640
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55aa53f78b50 finishEv=0x55aa50da0e50
      t=319598 FINISH seq=4 cmd=0x55aa53f78b50 finishEv=0x55aa50da0e50
      t=340368 START seq=5 cmd=0x55aa53f82cf0 finishEv=0x55aa2d49a5e0
      t=403388 FINISH seq=5 cmd=0x55aa53f82cf0 finishEv=0x55aa2d49a5e0
      t=424158 START seq=6 cmd=0x55aa53f82de0 finishEv=0x55aa2d459700
      t=487178 FINISH seq=6 cmd=0x55aa53f82de0 finishEv=0x55aa2d459700
      t=606738 START seq=7 cmd=0x55aa53f80930 finishEv=0x55aa2d2bc7d0
      t=684758 FINISH seq=7 cmd=0x55aa53f80930 finishEv=0x55aa2d2bc7d0
      t=815640 START seq=8 cmd=0x55aa53f78ab0 finishEv=0x55aa2cf380b0
      t=1643269 SUSPEND seq=8 cmd=0x55aa53f78ab0 finishEv=0x55aa2cf380b0

FlashChip ch=4 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55aa53f82f20 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=1990040
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55aa53f80890 finishEv=0x55aa2d459700
      t=319598 FINISH seq=4 cmd=0x55aa53f80890 finishEv=0x55aa2d459700
      t=340368 START seq=5 cmd=0x55aa53f82d40 finishEv=0x55aa2d33c640
      t=403388 FINISH seq=5 cmd=0x55aa53f82d40 finishEv=0x55aa2d33c640
      t=424158 START seq=6 cmd=0x55aa53f80ac0 finishEv=0x55aa2d17c1f0
      t=487178 FINISH seq=6 cmd=0x55aa53f80ac0 finishEv=0x55aa2d17c1f0
      t=596498 START seq=7 cmd=0x55aa53f78b50 finishEv=0x55aa2d263d70
      t=674518 FINISH seq=7 cmd=0x55aa53f78b50 finishEv=0x55aa2d263d70
      t=775040 START seq=8 cmd=0x55aa53f82f20 finishEv=0x55aa2d1e25e0
      t=1643269 SUSPEND seq=8 cmd=0x55aa53f82f20 finishEv=0x55aa2d1e25e0

FlashChip ch=4 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55aa53f80840 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7048703
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=581788 START seq=7 cmd=0x55aa53f82ca0 finishEv=0x55aa2d49a5e0
      t=644808 FINISH seq=7 cmd=0x55aa53f82ca0 finishEv=0x55aa2d49a5e0
      t=754199 START seq=8 cmd=0x55aa53f80c50 finishEv=0x55aa2d256440
      t=1969199 FINISH seq=8 cmd=0x55aa53f80c50 finishEv=0x55aa2d256440
      t=3195090 START seq=9 cmd=0x55aa5239f430 finishEv=0x55aa2d1d6040
      t=3273110 FINISH seq=9 cmd=0x55aa5239f430 finishEv=0x55aa2d1d6040
      t=3293951 START seq=10 cmd=0x55aa53f82e30 finishEv=0x55aa2cf081b0
      t=4508951 FINISH seq=10 cmd=0x55aa53f82e30 finishEv=0x55aa2cf081b0
      t=5833703 START seq=11 cmd=0x55aa53f80840 finishEv=0x55aa2d133620
      t=5838463 SUSPEND seq=11 cmd=0x55aa53f80840 finishEv=0x55aa2d133620

FlashChip ch=5 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55aa53f83060 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=1983909
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55aa53f82e30 finishEv=0x55aa2cfa4c20
      t=319598 FINISH seq=4 cmd=0x55aa53f82e30 finishEv=0x55aa2cfa4c20
      t=340368 START seq=5 cmd=0x55aa53f82d90 finishEv=0x55aa2d4151d0
      t=403388 FINISH seq=5 cmd=0x55aa53f82d90 finishEv=0x55aa2d4151d0
      t=424158 START seq=6 cmd=0x55aa53f80980 finishEv=0x55aa2d09d990
      t=487178 FINISH seq=6 cmd=0x55aa53f80980 finishEv=0x55aa2d09d990
      t=581498 START seq=7 cmd=0x55aa53f82fc0 finishEv=0x55aa2d120060
      t=659518 FINISH seq=7 cmd=0x55aa53f82fc0 finishEv=0x55aa2d120060
      t=768909 START seq=8 cmd=0x55aa53f83060 finishEv=0x55aa2d2b5ae0
      t=1653509 SUSPEND seq=8 cmd=0x55aa53f83060 finishEv=0x55aa2d2b5ae0

FlashChip ch=5 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55aa5239f430 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10923157
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4529792 START seq=4 cmd=0x55aa53f82ed0 finishEv=0x55aa2d08eea0
      t=4607812 FINISH seq=4 cmd=0x55aa53f82ed0 finishEv=0x55aa2d08eea0
      t=4628653 START seq=5 cmd=0x55aa53f80ca0 finishEv=0x55aa2d0dfa50
      t=5843653 FINISH seq=5 cmd=0x55aa53f80ca0 finishEv=0x55aa2d0dfa50
      t=7168405 START seq=6 cmd=0x55aa5239f430 finishEv=0x55aa2cf668f0
      t=8383405 FINISH seq=6 cmd=0x55aa5239f430 finishEv=0x55aa2cf668f0
      t=9609296 START seq=7 cmd=0x55aa5239f430 finishEv=0x55aa2d109cf0
      t=9687316 FINISH seq=7 cmd=0x55aa5239f430 finishEv=0x55aa2d109cf0
      t=9708157 START seq=8 cmd=0x55aa5239f430 finishEv=0x55aa2d170f70
      t=9870403 SUSPEND seq=8 cmd=0x55aa5239f430 finishEv=0x55aa2d170f70

FlashChip ch=6 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55aa53f80980 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2025520
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55aa53f82e80 finishEv=0x55aa2d091300
      t=319598 FINISH seq=4 cmd=0x55aa53f82e80 finishEv=0x55aa2d091300
      t=340368 START seq=5 cmd=0x55aa53f7e600 finishEv=0x55aa2cfaa590
      t=403388 FINISH seq=5 cmd=0x55aa53f7e600 finishEv=0x55aa2cfaa590
      t=424158 START seq=6 cmd=0x55aa523a1f50 finishEv=0x55aa2d2e6240
      t=487178 FINISH seq=6 cmd=0x55aa523a1f50 finishEv=0x55aa2d2e6240
      t=606738 START seq=7 cmd=0x55aa53f80980 finishEv=0x55aa2d464050
      t=684758 FINISH seq=7 cmd=0x55aa53f80980 finishEv=0x55aa2d464050
      t=810520 START seq=8 cmd=0x55aa53f80980 finishEv=0x55aa2cf668f0
      t=1917999 SUSPEND seq=8 cmd=0x55aa53f80980 finishEv=0x55aa2cf668f0

FlashChip ch=6 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55aa53f82ca0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10936791
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4558426 START seq=4 cmd=0x55aa2d503c70 finishEv=0x55aa2cf06950
      t=4636446 FINISH seq=4 cmd=0x55aa2d503c70 finishEv=0x55aa2cf06950
      t=4657287 START seq=5 cmd=0x55aa53f82e80 finishEv=0x55aa2cf7f400
      t=5872287 FINISH seq=5 cmd=0x55aa53f82e80 finishEv=0x55aa2cf7f400
      t=7182039 START seq=6 cmd=0x55aa53f82ca0 finishEv=0x55aa2cfc7f10
      t=8397039 FINISH seq=6 cmd=0x55aa53f82ca0 finishEv=0x55aa2cfc7f10
      t=9622930 START seq=7 cmd=0x55aa53f82ca0 finishEv=0x55aa2d3a8ee0
      t=9700950 FINISH seq=7 cmd=0x55aa53f82ca0 finishEv=0x55aa2d3a8ee0
      t=9721791 START seq=8 cmd=0x55aa53f82ca0 finishEv=0x55aa2cfc7f10
      t=9870403 SUSPEND seq=8 cmd=0x55aa53f82ca0 finishEv=0x55aa2cfc7f10

FlashChip ch=7 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55aa53f80c50 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7063703
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=601908 START seq=7 cmd=0x55aa523a1f50 finishEv=0x55aa2d33c640
      t=679928 FINISH seq=7 cmd=0x55aa523a1f50 finishEv=0x55aa2d33c640
      t=789319 START seq=8 cmd=0x55aa53f78b50 finishEv=0x55aa2d010aa0
      t=2004319 FINISH seq=8 cmd=0x55aa53f78b50 finishEv=0x55aa2d010aa0
      t=3225090 START seq=9 cmd=0x55aa53f82ed0 finishEv=0x55aa2d330550
      t=3288110 FINISH seq=9 cmd=0x55aa53f82ed0 finishEv=0x55aa2d330550
      t=3308951 START seq=10 cmd=0x55aa53f82fc0 finishEv=0x55aa2d180f00
      t=4523951 FINISH seq=10 cmd=0x55aa53f82fc0 finishEv=0x55aa2d180f00
      t=5848703 START seq=11 cmd=0x55aa53f80c50 finishEv=0x55aa2d3cdb60
      t=5848703 SUSPEND seq=11 cmd=0x55aa53f80c50 finishEv=0x55aa2d3cdb60

FlashChip ch=8 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55aa53f78b00 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3328780
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x55aa5239f4d0 finishEv=0x55aa2d194ca0
      t=585968 FINISH seq=1 cmd=0x55aa5239f4d0 finishEv=0x55aa2d194ca0
      t=705528 START seq=2 cmd=0x55aa53f809d0 finishEv=0x55aa2d17c1f0
      t=768548 FINISH seq=2 cmd=0x55aa53f809d0 finishEv=0x55aa2d17c1f0
      t=2113780 START seq=3 cmd=0x55aa53f78b00 finishEv=0x55aa2d500a30
      t=3209800 SUSPEND seq=3 cmd=0x55aa53f78b00 finishEv=0x55aa2d500a30

FlashChip ch=8 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55aa5239f3e0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10953877
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4575512 START seq=4 cmd=0x55aa53f78b50 finishEv=0x55aa2d199a10
      t=4653532 FINISH seq=4 cmd=0x55aa53f78b50 finishEv=0x55aa2d199a10
      t=4674373 START seq=5 cmd=0x55aa2d503c70 finishEv=0x55aa2d065700
      t=5889373 FINISH seq=5 cmd=0x55aa2d503c70 finishEv=0x55aa2d065700
      t=7199125 START seq=6 cmd=0x55aa5239f3e0 finishEv=0x55aa2d0a20a0
      t=8414125 FINISH seq=6 cmd=0x55aa5239f3e0 finishEv=0x55aa2d0a20a0
      t=9640016 START seq=7 cmd=0x55aa5239f3e0 finishEv=0x55aa2cfc7f10
      t=9718036 FINISH seq=7 cmd=0x55aa5239f3e0 finishEv=0x55aa2cfc7f10
      t=9738877 START seq=8 cmd=0x55aa5239f3e0 finishEv=0x55aa2d1d7360
      t=9870403 SUSPEND seq=8 cmd=0x55aa5239f3e0 finishEv=0x55aa2d1d7360

FlashChip ch=9 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55aa53f82e30 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7048703
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=581788 START seq=7 cmd=0x55aa53f82ed0 finishEv=0x55aa2d2ca0a0
      t=659808 FINISH seq=7 cmd=0x55aa53f82ed0 finishEv=0x55aa2d2ca0a0
      t=769199 START seq=8 cmd=0x55aa53f82fc0 finishEv=0x55aa2cf7f400
      t=1984199 FINISH seq=8 cmd=0x55aa53f82fc0 finishEv=0x55aa2cf7f400
      t=3210090 START seq=9 cmd=0x55aa53f80c50 finishEv=0x55aa2d054f00
      t=3288110 FINISH seq=9 cmd=0x55aa53f80c50 finishEv=0x55aa2d054f00
      t=3308951 START seq=10 cmd=0x55aa5239f430 finishEv=0x55aa2d0231a0
      t=4523951 FINISH seq=10 cmd=0x55aa5239f430 finishEv=0x55aa2d0231a0
      t=5833703 START seq=11 cmd=0x55aa53f82e30 finishEv=0x55aa2d054f00
      t=5858582 SUSPEND seq=11 cmd=0x55aa53f82e30 finishEv=0x55aa2d054f00

FlashChip ch=10 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55aa53f7e5b0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8410530
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=685048 START seq=2 cmd=0x55aa523a1dc0 finishEv=0x55aa2d273dc0
      t=763068 FINISH seq=2 cmd=0x55aa523a1dc0 finishEv=0x55aa2d273dc0
      t=2104191 START seq=3 cmd=0x55aa53f82e80 finishEv=0x55aa2cf55990
      t=3319191 FINISH seq=3 cmd=0x55aa53f82e80 finishEv=0x55aa2cf55990
      t=3319481 START seq=4 cmd=0x55aa53f82e80 finishEv=0x55aa2cf668f0
      t=3397501 FINISH seq=4 cmd=0x55aa53f82e80 finishEv=0x55aa2cf668f0
      t=4732493 START seq=5 cmd=0x55aa53f78b50 finishEv=0x55aa2d22c990
      t=5947493 FINISH seq=5 cmd=0x55aa53f78b50 finishEv=0x55aa2d22c990
      t=7195530 START seq=6 cmd=0x55aa53f7e5b0 finishEv=0x55aa2cf06950
      t=7195530 SUSPEND seq=6 cmd=0x55aa53f7e5b0 finishEv=0x55aa2cf06950

FlashChip ch=10 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55aa53f7e600 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7063703
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=581788 START seq=7 cmd=0x55aa53f82f20 finishEv=0x55aa2d2ac840
      t=659808 FINISH seq=7 cmd=0x55aa53f82f20 finishEv=0x55aa2d2ac840
      t=769199 START seq=8 cmd=0x55aa53f82ed0 finishEv=0x55aa2d34de30
      t=1984199 FINISH seq=8 cmd=0x55aa53f82ed0 finishEv=0x55aa2d34de30
      t=3210090 START seq=9 cmd=0x55aa53f82fc0 finishEv=0x55aa2cfd5800
      t=3288110 FINISH seq=9 cmd=0x55aa53f82fc0 finishEv=0x55aa2cfd5800
      t=3308951 START seq=10 cmd=0x55aa53f80c50 finishEv=0x55aa2d0d20c0
      t=4523951 FINISH seq=10 cmd=0x55aa53f80c50 finishEv=0x55aa2d0d20c0
      t=5848703 START seq=11 cmd=0x55aa53f7e600 finishEv=0x55aa2d180f00
      t=5858943 SUSPEND seq=11 cmd=0x55aa53f7e600 finishEv=0x55aa2d180f00

FlashChip ch=11 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55aa53f80930 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7038103
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=561308 START seq=7 cmd=0x55aa5239f430 finishEv=0x55aa2d500a30
      t=639328 FINISH seq=7 cmd=0x55aa5239f430 finishEv=0x55aa2d500a30
      t=743599 START seq=8 cmd=0x55aa53f80c00 finishEv=0x55aa2d09d990
      t=1958599 FINISH seq=8 cmd=0x55aa53f80c00 finishEv=0x55aa2d09d990
      t=3184490 START seq=9 cmd=0x55aa53f82e30 finishEv=0x55aa2d256440
      t=3262510 FINISH seq=9 cmd=0x55aa53f82e30 finishEv=0x55aa2d256440
      t=3283351 START seq=10 cmd=0x55aa53f80840 finishEv=0x55aa2d0057c0
      t=4498351 FINISH seq=10 cmd=0x55aa53f80840 finishEv=0x55aa2d0057c0
      t=5823103 START seq=11 cmd=0x55aa53f80930 finishEv=0x55aa2cfffb80
      t=5872287 SUSPEND seq=11 cmd=0x55aa53f80930 finishEv=0x55aa2cfffb80

FlashChip ch=12 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55aa52361c90 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8374329
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=623898 START seq=2 cmd=0x55aa53f80840 finishEv=0x55aa2d140f50
      t=701918 FINISH seq=2 cmd=0x55aa53f80840 finishEv=0x55aa2d140f50
      t=1948360 START seq=3 cmd=0x55aa53f80ac0 finishEv=0x55aa2cfd5800
      t=3163360 FINISH seq=3 cmd=0x55aa53f80ac0 finishEv=0x55aa2cfd5800
      t=4477801 START seq=4 cmd=0x55aa53f7e600 finishEv=0x55aa2d256440
      t=4555821 FINISH seq=4 cmd=0x55aa53f7e600 finishEv=0x55aa2d256440
      t=4619577 START seq=5 cmd=0x55aa5239f430 finishEv=0x55aa2d04e450
      t=5834577 FINISH seq=5 cmd=0x55aa5239f430 finishEv=0x55aa2d04e450
      t=7159329 START seq=6 cmd=0x55aa52361c90 finishEv=0x55aa2d011640
      t=7194808 SUSPEND seq=6 cmd=0x55aa52361c90 finishEv=0x55aa2d011640

FlashChip ch=12 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55aa53f80890 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5408622
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=167308 START seq=1 cmd=0x55aa53f809d0 finishEv=0x55aa2d33c640
      t=245328 FINISH seq=1 cmd=0x55aa53f809d0 finishEv=0x55aa2d33c640
      t=329408 START seq=2 cmd=0x55aa53f809d0 finishEv=0x55aa2d0bacf0
      t=407428 FINISH seq=2 cmd=0x55aa53f809d0 finishEv=0x55aa2d0bacf0
      t=1653870 START seq=3 cmd=0x55aa53f83010 finishEv=0x55aa2cfc9710
      t=2868870 FINISH seq=3 cmd=0x55aa53f83010 finishEv=0x55aa2cfc9710
      t=4193622 START seq=4 cmd=0x55aa53f80890 finishEv=0x55aa2d35b7a0
      t=4498351 SUSPEND seq=4 cmd=0x55aa53f80890 finishEv=0x55aa2d35b7a0

FlashChip ch=13 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55aa30293220 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5408622
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=167308 START seq=1 cmd=0x55aa53f80c00 finishEv=0x55aa2cfa4c20
      t=230328 FINISH seq=1 cmd=0x55aa53f80c00 finishEv=0x55aa2cfa4c20
      t=329408 START seq=2 cmd=0x55aa53f80c00 finishEv=0x55aa2d01d1d0
      t=407428 FINISH seq=2 cmd=0x55aa53f80c00 finishEv=0x55aa2d01d1d0
      t=1653870 START seq=3 cmd=0x55aa53f80890 finishEv=0x55aa2d15e890
      t=2868870 FINISH seq=3 cmd=0x55aa53f80890 finishEv=0x55aa2d15e890
      t=4193622 START seq=4 cmd=0x55aa30293220 finishEv=0x55aa2d0ec4d0
      t=4508951 SUSPEND seq=4 cmd=0x55aa30293220 finishEv=0x55aa2d0ec4d0

FlashChip ch=14 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55aa523f40c0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=6982503
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=530588 START seq=7 cmd=0x55aa5239f3e0 finishEv=0x55aa2d4151d0
      t=608608 FINISH seq=7 cmd=0x55aa5239f3e0 finishEv=0x55aa2d4151d0
      t=702999 START seq=8 cmd=0x55aa53f80ac0 finishEv=0x55aa2d3413b0
      t=1917999 FINISH seq=8 cmd=0x55aa53f80ac0 finishEv=0x55aa2d3413b0
      t=3143890 START seq=9 cmd=0x55aa53f7e600 finishEv=0x55aa2d08eea0
      t=3206910 FINISH seq=9 cmd=0x55aa53f7e600 finishEv=0x55aa2d08eea0
      t=3227751 START seq=10 cmd=0x55aa5239f2f0 finishEv=0x55aa2d0c1200
      t=4442751 FINISH seq=10 cmd=0x55aa5239f2f0 finishEv=0x55aa2d0c1200
      t=5767503 START seq=11 cmd=0x55aa523f40c0 finishEv=0x55aa2d24b160
      t=5812502 SUSPEND seq=11 cmd=0x55aa523f40c0 finishEv=0x55aa2d24b160

FlashChip ch=14 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55aa53f82f70 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=4089711
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=78758 START seq=1 cmd=0x55aa53f80c50 finishEv=0x55aa2d3113d0
      t=141778 FINISH seq=1 cmd=0x55aa53f80c50 finishEv=0x55aa2d3113d0
      t=251098 START seq=2 cmd=0x55aa53f82fc0 finishEv=0x55aa2d09d990
      t=329118 FINISH seq=2 cmd=0x55aa53f82fc0 finishEv=0x55aa2d09d990
      t=423509 START seq=3 cmd=0x55aa53f808e0 finishEv=0x55aa2cff3100
      t=1638509 FINISH seq=3 cmd=0x55aa53f808e0 finishEv=0x55aa2cff3100
      t=2874711 START seq=4 cmd=0x55aa53f82f70 finishEv=0x55aa2d0bacf0
      t=2874711 SUSPEND seq=4 cmd=0x55aa53f82f70 finishEv=0x55aa2d0bacf0

FlashChip ch=15 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55aa53f83010 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5418862
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x55aa53f80840 finishEv=0x55aa2d359fa0
      t=240568 FINISH seq=1 cmd=0x55aa53f80840 finishEv=0x55aa2d359fa0
      t=339648 START seq=2 cmd=0x55aa53f80840 finishEv=0x55aa2d2ab040
      t=417668 FINISH seq=2 cmd=0x55aa53f80840 finishEv=0x55aa2d2ab040
      t=1664110 START seq=3 cmd=0x55aa523a5430 finishEv=0x55aa2d02fc20
      t=2879110 FINISH seq=3 cmd=0x55aa523a5430 finishEv=0x55aa2d02fc20
      t=4203862 START seq=4 cmd=0x55aa53f83010 finishEv=0x55aa2d128460
      t=4523951 SUSPEND seq=4 cmd=0x55aa53f83010 finishEv=0x55aa2d128460


### H1 PHY outstanding die dump (sim_time=2899983336164)

unmatched_finish_events=0

FlashChip ch=0 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55bdfc726040 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3283060
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x55bdfc723a20 finishEv=0x55bdfbfc01d0
      t=570968 FINISH seq=1 cmd=0x55bdfc723a20 finishEv=0x55bdfbfc01d0
      t=655048 START seq=2 cmd=0x55bdfc725c80 finishEv=0x55bdfc23b340
      t=733068 FINISH seq=2 cmd=0x55bdfc725c80 finishEv=0x55bdfc23b340
      t=2068060 START seq=3 cmd=0x55bdfc726040 finishEv=0x55bdfc210910
      t=2868870 SUSPEND seq=3 cmd=0x55bdfc726040 finishEv=0x55bdfc210910

FlashChip ch=1 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55bdfc7260e0 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3329431
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x55bdfc7260e0 finishEv=0x55bdfc130f10
      t=585968 FINISH seq=1 cmd=0x55bdfc7260e0 finishEv=0x55bdfc130f10
      t=695288 START seq=2 cmd=0x55be20df57b0 finishEv=0x55bdfc407170
      t=773308 FINISH seq=2 cmd=0x55be20df57b0 finishEv=0x55bdfc407170
      t=2114431 START seq=3 cmd=0x55bdfc7260e0 finishEv=0x55bdfc3a06c0
      t=2883870 SUSPEND seq=3 cmd=0x55bdfc7260e0 finishEv=0x55bdfc3a06c0

FlashChip ch=2 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55be20e06f40 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=1983909
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55bdfc725c30 finishEv=0x55bdfc149200
      t=319598 FINISH seq=4 cmd=0x55bdfc725c30 finishEv=0x55bdfc149200
      t=340368 START seq=5 cmd=0x55bdfc725c30 finishEv=0x55bdfbe06b20
      t=403388 FINISH seq=5 cmd=0x55bdfc725c30 finishEv=0x55bdfbe06b20
      t=424158 START seq=6 cmd=0x55bdfc7260e0 finishEv=0x55be174b7a10
      t=487178 FINISH seq=6 cmd=0x55bdfc7260e0 finishEv=0x55be174b7a10
      t=581498 START seq=7 cmd=0x55be20e26a80 finishEv=0x55bdfc3a63f0
      t=659518 FINISH seq=7 cmd=0x55be20e26a80 finishEv=0x55bdfc3a63f0
      t=768909 START seq=8 cmd=0x55be20e06f40 finishEv=0x55bdfc1434d0
      t=1638509 SUSPEND seq=8 cmd=0x55be20e06f40 finishEv=0x55bdfc1434d0

FlashChip ch=3 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55be20e26a80 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=1983909
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55be20e08a90 finishEv=0x55bdfbf6adf0
      t=319598 FINISH seq=4 cmd=0x55be20e08a90 finishEv=0x55bdfbf6adf0
      t=340368 START seq=5 cmd=0x55be20e269f0 finishEv=0x55bdfbe18010
      t=403388 FINISH seq=5 cmd=0x55be20e269f0 finishEv=0x55bdfbe18010
      t=424158 START seq=6 cmd=0x55be20e26ad0 finishEv=0x55bdfc161590
      t=487178 FINISH seq=6 cmd=0x55be20e26ad0 finishEv=0x55bdfc161590
      t=581498 START seq=7 cmd=0x55be20e089f0 finishEv=0x55bdfc002cf0
      t=659518 FINISH seq=7 cmd=0x55be20e089f0 finishEv=0x55bdfc002cf0
      t=768909 START seq=8 cmd=0x55be20e26a80 finishEv=0x55bdfc100870
      t=1643269 SUSPEND seq=8 cmd=0x55be20e26a80 finishEv=0x55bdfc100870

FlashChip ch=4 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55bdfc725d70 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2005040
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55be20e08ae0 finishEv=0x55bdfc099fa0
      t=319598 FINISH seq=4 cmd=0x55be20e08ae0 finishEv=0x55bdfc099fa0
      t=340368 START seq=5 cmd=0x55be20e269a0 finishEv=0x55bdfc1e6ef0
      t=403388 FINISH seq=5 cmd=0x55be20e269a0 finishEv=0x55bdfc1e6ef0
      t=424158 START seq=6 cmd=0x55bdfc725fa0 finishEv=0x55bdfc0dcae0
      t=487178 FINISH seq=6 cmd=0x55bdfc725fa0 finishEv=0x55bdfc0dcae0
      t=596498 START seq=7 cmd=0x55be20e08a90 finishEv=0x55bdfc1e6ef0
      t=674518 FINISH seq=7 cmd=0x55be20e08a90 finishEv=0x55bdfc1e6ef0
      t=790040 START seq=8 cmd=0x55bdfc725d70 finishEv=0x55bdfbed9ab0
      t=1643269 SUSPEND seq=8 cmd=0x55bdfc725d70 finishEv=0x55bdfbed9ab0

FlashChip ch=4 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55be20df8ff0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7063703
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=581788 START seq=7 cmd=0x55bdfc727f50 finishEv=0x55bdfbf59660
      t=659808 FINISH seq=7 cmd=0x55bdfc727f50 finishEv=0x55bdfbf59660
      t=769199 START seq=8 cmd=0x55bdfc725e60 finishEv=0x55bdfc0b2190
      t=1984199 FINISH seq=8 cmd=0x55bdfc725e60 finishEv=0x55bdfc0b2190
      t=3210090 START seq=9 cmd=0x55bdfc40dc70 finishEv=0x55bdfc235610
      t=3288110 FINISH seq=9 cmd=0x55bdfc40dc70 finishEv=0x55bdfc235610
      t=3397501 START seq=10 cmd=0x55bdfc727f50 finishEv=0x55bdfc31af60
      t=4612501 FINISH seq=10 cmd=0x55bdfc727f50 finishEv=0x55bdfc31af60
      t=5848703 START seq=11 cmd=0x55be20df8ff0 finishEv=0x55bdfbe91000
      t=5873103 SUSPEND seq=11 cmd=0x55be20df8ff0 finishEv=0x55bdfbe91000

FlashChip ch=5 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55bdfc725dc0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=1994149
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55bdfc725d20 finishEv=0x55bdfc1e0350
      t=319598 FINISH seq=4 cmd=0x55bdfc725d20 finishEv=0x55bdfc1e0350
      t=340368 START seq=5 cmd=0x55be20e237b0 finishEv=0x55bdfc3be940
      t=403388 FINISH seq=5 cmd=0x55be20e237b0 finishEv=0x55bdfc3be940
      t=424158 START seq=6 cmd=0x55bdfc725dc0 finishEv=0x55bdfc3fb710
      t=487178 FINISH seq=6 cmd=0x55bdfc725dc0 finishEv=0x55bdfc3fb710
      t=581498 START seq=7 cmd=0x55bdfc725e60 finishEv=0x55bdfc222fd0
      t=659518 FINISH seq=7 cmd=0x55bdfc725e60 finishEv=0x55bdfc222fd0
      t=779149 START seq=8 cmd=0x55bdfc725dc0 finishEv=0x55bdfc222fd0
      t=1658269 SUSPEND seq=8 cmd=0x55bdfc725dc0 finishEv=0x55bdfc222fd0

FlashChip ch=5 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55be20df8cd0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7054254
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=596788 START seq=7 cmd=0x55bdfc725c30 finishEv=0x55bdfbe18010
      t=674808 FINISH seq=7 cmd=0x55bdfc725c30 finishEv=0x55bdfbe18010
      t=789750 START seq=8 cmd=0x55be20df8ff0 finishEv=0x55bdfbf3aa10
      t=2004750 FINISH seq=8 cmd=0x55be20df8ff0 finishEv=0x55bdfbf3aa10
      t=3230641 START seq=9 cmd=0x55bdfc727f50 finishEv=0x55bdfc10d420
      t=3293661 FINISH seq=9 cmd=0x55bdfc727f50 finishEv=0x55bdfc10d420
      t=3388052 START seq=10 cmd=0x55be20df8ff0 finishEv=0x55bdfc388390
      t=4603052 FINISH seq=10 cmd=0x55be20df8ff0 finishEv=0x55bdfc388390
      t=5839254 START seq=11 cmd=0x55be20df8cd0 finishEv=0x55bdfc197b40
      t=5879133 SUSPEND seq=11 cmd=0x55be20df8cd0 finishEv=0x55bdfc197b40

FlashChip ch=6 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55be20e06e00 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3283060
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x55be20e06f40 finishEv=0x55bdfbf59660
      t=570968 FINISH seq=1 cmd=0x55be20e06f40 finishEv=0x55bdfbf59660
      t=655048 START seq=2 cmd=0x55be20e06f40 finishEv=0x55bdfc271990
      t=733068 FINISH seq=2 cmd=0x55be20e06f40 finishEv=0x55bdfc271990
      t=2068060 START seq=3 cmd=0x55be20e06e00 finishEv=0x55bdfbea9350
      t=3174416 SUSPEND seq=3 cmd=0x55be20e06e00 finishEv=0x55bdfbea9350

FlashChip ch=6 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55be20e06ef0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=11081397
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=3363641 START seq=4 cmd=0x55be20e06ea0 finishEv=0x55bdfc315050
      t=3441661 FINISH seq=4 cmd=0x55be20e06ea0 finishEv=0x55bdfc315050
      t=4688103 START seq=5 cmd=0x55be00f28440 finishEv=0x55bdfbfde0b0
      t=5903103 FINISH seq=5 cmd=0x55be00f28440 finishEv=0x55bdfbfde0b0
      t=7227855 START seq=6 cmd=0x55be20dc57c0 finishEv=0x55bdfbff63c0
      t=8442855 FINISH seq=6 cmd=0x55be20dc57c0 finishEv=0x55bdfbff63c0
      t=9767536 START seq=7 cmd=0x55be20e06ef0 finishEv=0x55bdfbed3e40
      t=9845556 FINISH seq=7 cmd=0x55be20e06ef0 finishEv=0x55bdfbed3e40
      t=9866397 START seq=8 cmd=0x55be20e06ef0 finishEv=0x55bdfc1491a0
      t=9870403 SUSPEND seq=8 cmd=0x55be20e06ef0 finishEv=0x55bdfc1491a0

FlashChip ch=7 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55be20dfab20 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3323660
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x55bdfc725e10 finishEv=0x55bdfc3b2d60
      t=585968 FINISH seq=1 cmd=0x55bdfc725e10 finishEv=0x55bdfc3b2d60
      t=710648 START seq=2 cmd=0x55bdfc725fa0 finishEv=0x55bdfc130f10
      t=773668 FINISH seq=2 cmd=0x55bdfc725fa0 finishEv=0x55bdfc130f10
      t=2108660 START seq=3 cmd=0x55be20dfab20 finishEv=0x55bdfc12b480
      t=3174416 SUSPEND seq=3 cmd=0x55be20dfab20 finishEv=0x55bdfc12b480

FlashChip ch=7 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55be20e03c70 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7104734
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=612148 START seq=7 cmd=0x55bdfc725fa0 finishEv=0x55bdfc2b4330
      t=690168 FINISH seq=7 cmd=0x55bdfc725fa0 finishEv=0x55bdfc2b4330
      t=815350 START seq=8 cmd=0x55be20e06e50 finishEv=0x55bdfc2dec80
      t=2030350 FINISH seq=8 cmd=0x55be20e06e50 finishEv=0x55bdfc2dec80
      t=2030640 START seq=9 cmd=0x55be20e06e50 finishEv=0x55bdfbefe5b0
      t=2108660 FINISH seq=9 cmd=0x55be20e06e50 finishEv=0x55bdfbefe5b0
      t=3438532 START seq=10 cmd=0x55bdfc725e10 finishEv=0x55bdfbfde0b0
      t=4653532 FINISH seq=10 cmd=0x55bdfc725e10 finishEv=0x55bdfbfde0b0
      t=5889734 START seq=11 cmd=0x55be20e03c70 finishEv=0x55bdfc228ca0
      t=5889734 SUSPEND seq=11 cmd=0x55be20e03c70 finishEv=0x55bdfc228ca0

FlashChip ch=8 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55bdfc725fa0 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3328780
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x55be20df8ff0 finishEv=0x55be174b7a10
      t=585968 FINISH seq=1 cmd=0x55be20df8ff0 finishEv=0x55be174b7a10
      t=705528 START seq=2 cmd=0x55be20df8ff0 finishEv=0x55bdfc07bdc0
      t=768548 FINISH seq=2 cmd=0x55be20df8ff0 finishEv=0x55bdfc07bdc0
      t=2113780 START seq=3 cmd=0x55bdfc725fa0 finishEv=0x55be174b7a10
      t=3184656 SUSPEND seq=3 cmd=0x55bdfc725fa0 finishEv=0x55be174b7a10

FlashChip ch=8 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55bdfc725e10 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7104734
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x55be20df8ff0 finishEv=0x55bdfc1a9ec0
      t=685048 FINISH seq=7 cmd=0x55be20df8ff0 finishEv=0x55bdfc1a9ec0
      t=810230 START seq=8 cmd=0x55bdfc7260e0 finishEv=0x55bdfc2a8870
      t=2025230 FINISH seq=8 cmd=0x55bdfc7260e0 finishEv=0x55bdfc2a8870
      t=2025520 START seq=9 cmd=0x55bdfc7260e0 finishEv=0x55bdfbf042e0
      t=2088540 FINISH seq=9 cmd=0x55bdfc7260e0 finishEv=0x55bdfbf042e0
      t=3349982 START seq=10 cmd=0x55be20e06ef0 finishEv=0x55bdfc0b2190
      t=4564982 FINISH seq=10 cmd=0x55be20e06ef0 finishEv=0x55bdfc0b2190
      t=5889734 START seq=11 cmd=0x55bdfc725e10 finishEv=0x55bdfc0d0190
      t=5903103 SUSPEND seq=11 cmd=0x55bdfc725e10 finishEv=0x55bdfc0d0190

FlashChip ch=9 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55be20e08a90 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3328780
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x55be20df57b0 finishEv=0x55bdfc161590
      t=585968 FINISH seq=1 cmd=0x55be20df57b0 finishEv=0x55bdfc161590
      t=705528 START seq=2 cmd=0x55bdfc725e10 finishEv=0x55bdfc05ced0
      t=768548 FINISH seq=2 cmd=0x55bdfc725e10 finishEv=0x55bdfc05ced0
      t=2113780 START seq=3 cmd=0x55be20e08a90 finishEv=0x55bdfc081a90
      t=3184656 SUSPEND seq=3 cmd=0x55be20e08a90 finishEv=0x55bdfc081a90

FlashChip ch=10 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55bdfc725c80 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3343780
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x55be20dfab20 finishEv=0x55bdfc0dcae0
      t=585968 FINISH seq=1 cmd=0x55be20dfab20 finishEv=0x55bdfc0dcae0
      t=705528 START seq=2 cmd=0x55bdfc7260e0 finishEv=0x55bdfc1798a0
      t=783548 FINISH seq=2 cmd=0x55bdfc7260e0 finishEv=0x55bdfc1798a0
      t=2128780 START seq=3 cmd=0x55bdfc725c80 finishEv=0x55bdfbefe5b0
      t=3209800 SUSPEND seq=3 cmd=0x55bdfc725c80 finishEv=0x55bdfbefe5b0

FlashChip ch=10 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55be20e26b60 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7129974
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x55bdfc7260e0 finishEv=0x55bdfc29c000
      t=685048 FINISH seq=7 cmd=0x55bdfc7260e0 finishEv=0x55bdfc29c000
      t=825230 START seq=8 cmd=0x55be20e089f0 finishEv=0x55bdfc23b340
      t=2040230 FINISH seq=8 cmd=0x55be20e089f0 finishEv=0x55bdfc23b340
      t=2040520 START seq=9 cmd=0x55be20e089f0 finishEv=0x55bdfbe18010
      t=2118540 FINISH seq=9 cmd=0x55be20e089f0 finishEv=0x55bdfbe18010
      t=3375222 START seq=10 cmd=0x55bdfc725d20 finishEv=0x55bdfc2ae600
      t=4590222 FINISH seq=10 cmd=0x55bdfc725d20 finishEv=0x55bdfc2ae600
      t=5914974 START seq=11 cmd=0x55be20e26b60 finishEv=0x55bdfc057380
      t=5914974 SUSPEND seq=11 cmd=0x55be20e26b60 finishEv=0x55bdfc057380

FlashChip ch=11 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55bdfc726090 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3328420
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=487468 START seq=1 cmd=0x55bdfc725c80 finishEv=0x55bdfc149200
      t=565488 FINISH seq=1 cmd=0x55bdfc725c80 finishEv=0x55bdfc149200
      t=685048 START seq=2 cmd=0x55bdfc723a20 finishEv=0x55bdfbfc01d0
      t=763068 FINISH seq=2 cmd=0x55bdfc723a20 finishEv=0x55bdfbfc01d0
      t=2113420 START seq=3 cmd=0x55bdfc726090 finishEv=0x55bdfc2dec80
      t=3215351 SUSPEND seq=3 cmd=0x55bdfc726090 finishEv=0x55bdfc2dec80

FlashChip ch=12 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55be187db840 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=5772718
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=535348 START seq=7 cmd=0x55bdfc726090 finishEv=0x55bdfc0b2190
      t=598368 FINISH seq=7 cmd=0x55bdfc726090 finishEv=0x55bdfc0b2190
      t=692759 START seq=8 cmd=0x55be20df8f50 finishEv=0x55bdfc2cc680
      t=1907759 FINISH seq=8 cmd=0x55be20df8f50 finishEv=0x55bdfc2cc680
      t=3144706 START seq=9 cmd=0x55be20df8f50 finishEv=0x55bdfc09fc70
      t=3222726 FINISH seq=9 cmd=0x55be20df8f50 finishEv=0x55bdfc09fc70
      t=3332117 START seq=10 cmd=0x55bdfc724e80 finishEv=0x55bdfc38e0c0
      t=4547117 FINISH seq=10 cmd=0x55bdfc724e80 finishEv=0x55bdfc38e0c0
      t=4557718 START seq=11 cmd=0x55be187db840 finishEv=0x55bdfbf59660
      t=4677502 SUSPEND seq=11 cmd=0x55be187db840 finishEv=0x55bdfbf59660

FlashChip ch=12 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55be20e08ae0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5393622
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=167308 START seq=1 cmd=0x55bdfc725e10 finishEv=0x55bdfc1f8680
      t=230328 FINISH seq=1 cmd=0x55bdfc725e10 finishEv=0x55bdfc1f8680
      t=329408 START seq=2 cmd=0x55bdfc725e10 finishEv=0x55bdfbfc01d0
      t=407428 FINISH seq=2 cmd=0x55bdfc725e10 finishEv=0x55bdfbfc01d0
      t=1653870 START seq=3 cmd=0x55be20e26ad0 finishEv=0x55bdfbf83240
      t=2868870 FINISH seq=3 cmd=0x55be20e26ad0 finishEv=0x55bdfbf83240
      t=4178622 START seq=4 cmd=0x55be20e08ae0 finishEv=0x55bdfbe4f470
      t=4183021 SUSPEND seq=4 cmd=0x55be20e08ae0 finishEv=0x55bdfbe4f470

FlashChip ch=13 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55be20e0b800 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5388862
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x55bdfc725dc0 finishEv=0x55bdfc1e7010
      t=240568 FINISH seq=1 cmd=0x55bdfc725dc0 finishEv=0x55bdfc1e7010
      t=339648 START seq=2 cmd=0x55be20e08a90 finishEv=0x55bdfc026aa0
      t=402668 FINISH seq=2 cmd=0x55be20e08a90 finishEv=0x55bdfc026aa0
      t=1649110 START seq=3 cmd=0x55be20e08ae0 finishEv=0x55be187de9d0
      t=2864110 FINISH seq=3 cmd=0x55be20e08ae0 finishEv=0x55be187de9d0
      t=4173862 START seq=4 cmd=0x55be20e0b800 finishEv=0x55bdfbe18010
      t=4547117 SUSPEND seq=4 cmd=0x55be20e0b800 finishEv=0x55bdfbe18010

FlashChip ch=14 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55bdfc725ff0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5408622
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=167308 START seq=1 cmd=0x55bdfc726090 finishEv=0x55bdfc11e910
      t=245328 FINISH seq=1 cmd=0x55bdfc726090 finishEv=0x55bdfc11e910
      t=344408 START seq=2 cmd=0x55bdfc726090 finishEv=0x55bdfc204f70
      t=422428 FINISH seq=2 cmd=0x55bdfc726090 finishEv=0x55bdfc204f70
      t=1668870 START seq=3 cmd=0x55be20df7cb0 finishEv=0x55bdfc17f5d0
      t=2883870 FINISH seq=3 cmd=0x55be20df7cb0 finishEv=0x55bdfc17f5d0
      t=4193622 START seq=4 cmd=0x55bdfc725ff0 finishEv=0x55bdfbf89e80
      t=4562117 SUSPEND seq=4 cmd=0x55bdfc725ff0 finishEv=0x55bdfbf89e80

FlashChip ch=15 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55be20e26ad0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5408622
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=167308 START seq=1 cmd=0x55bdfc7260e0 finishEv=0x55be174b7a10
      t=245328 FINISH seq=1 cmd=0x55bdfc7260e0 finishEv=0x55be174b7a10
      t=329408 START seq=2 cmd=0x55bdfc7260e0 finishEv=0x55bdfc235610
      t=407428 FINISH seq=2 cmd=0x55bdfc7260e0 finishEv=0x55bdfc235610
      t=1653870 START seq=3 cmd=0x55bdfc725ff0 finishEv=0x55bdfc136be0
      t=2868870 FINISH seq=3 cmd=0x55bdfc725ff0 finishEv=0x55bdfc136be0
      t=4193622 START seq=4 cmd=0x55be20e26ad0 finishEv=0x55bdfbe24880
      t=4572718 SUSPEND seq=4 cmd=0x55be20e26ad0 finishEv=0x55bdfbe24880


### H1 PHY outstanding die dump (sim_time=8600000001000)

unmatched_finish_events=0

FlashChip ch=0 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55cfd693a590 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3308590
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x55cfd6933f80 finishEv=0x55cfacce16f0
      t=585968 FINISH seq=1 cmd=0x55cfd6933f80 finishEv=0x55cfacce16f0
      t=680288 START seq=2 cmd=0x55cfd693a590 finishEv=0x55cfacffb1b0
      t=758308 FINISH seq=2 cmd=0x55cfd693a590 finishEv=0x55cfacffb1b0
      t=2093590 START seq=3 cmd=0x55cfd693a590 finishEv=0x55cfad17db50
      t=2883870 SUSPEND seq=3 cmd=0x55cfd693a590 finishEv=0x55cfad17db50

FlashChip ch=0 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55cfd69364f0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8383695
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=695578 START seq=2 cmd=0x55cfd6938950 finishEv=0x55cfacc62790
      t=773598 FINISH seq=2 cmd=0x55cfd6938950 finishEv=0x55cfacc62790
      t=2104191 START seq=3 cmd=0x55cfd6936310 finishEv=0x55cfacf44e70
      t=3319191 FINISH seq=3 cmd=0x55cfd6936310 finishEv=0x55cfacf44e70
      t=4545082 START seq=4 cmd=0x55cfd69388b0 finishEv=0x55cfad042d40
      t=4608102 FINISH seq=4 cmd=0x55cfd69388b0 finishEv=0x55cfad042d40
      t=4628943 START seq=5 cmd=0x55cfd6938810 finishEv=0x55cfacf1f800
      t=5843943 FINISH seq=5 cmd=0x55cfd6938810 finishEv=0x55cfacf1f800
      t=7168695 START seq=6 cmd=0x55cfd69364f0 finishEv=0x55cfaccf2570
      t=7208284 SUSPEND seq=6 cmd=0x55cfd69364f0 finishEv=0x55cfaccf2570

FlashChip ch=1 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55cfd6933f80 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3329431
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x55cfd693a590 finishEv=0x55cfacf02e80
      t=585968 FINISH seq=1 cmd=0x55cfd693a590 finishEv=0x55cfacf02e80
      t=695288 START seq=2 cmd=0x55cfd693a540 finishEv=0x55cfacdb05c0
      t=773308 FINISH seq=2 cmd=0x55cfd693a540 finishEv=0x55cfacdb05c0
      t=2114431 START seq=3 cmd=0x55cfd6933f80 finishEv=0x55cfad05a970
      t=3138480 SUSPEND seq=3 cmd=0x55cfd6933f80 finishEv=0x55cfad05a970

FlashChip ch=1 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55cfd2585c50 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8406919
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=680578 START seq=2 cmd=0x55cfd6933f80 finishEv=0x55cfacf4ffa0
      t=758598 FINISH seq=2 cmd=0x55cfd6933f80 finishEv=0x55cfacf4ffa0
      t=2005040 START seq=3 cmd=0x55cfd6938a90 finishEv=0x55cfad08b010
      t=3220040 FINISH seq=3 cmd=0x55cfd6938a90 finishEv=0x55cfad08b010
      t=4553306 START seq=4 cmd=0x55cfd6938950 finishEv=0x55cfad066b50
      t=4631326 FINISH seq=4 cmd=0x55cfd6938950 finishEv=0x55cfad066b50
      t=4652167 START seq=5 cmd=0x55cfd69389f0 finishEv=0x55cfad0ec7b0
      t=5867167 FINISH seq=5 cmd=0x55cfd69389f0 finishEv=0x55cfad0ec7b0
      t=7191919 START seq=6 cmd=0x55cfd2585c50 finishEv=0x55cfacf02e80
      t=7208284 SUSPEND seq=6 cmd=0x55cfd2585c50 finishEv=0x55cfacf02e80

FlashChip ch=2 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55cfd693e3c0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55cfd257b730 finishEv=0x55cfacd42bf0
      t=319598 FINISH seq=4 cmd=0x55cfd257b730 finishEv=0x55cfacd42bf0
      t=340368 START seq=5 cmd=0x55cfd257b730 finishEv=0x55cfacc002d0
      t=403388 FINISH seq=5 cmd=0x55cfd257b730 finishEv=0x55cfacc002d0
      t=424158 START seq=6 cmd=0x55cfd693a590 finishEv=0x55cface7c920
      t=487178 FINISH seq=6 cmd=0x55cfd693a590 finishEv=0x55cface7c920
      t=606738 START seq=7 cmd=0x55cfd6936310 finishEv=0x55cfad042d40
      t=684758 FINISH seq=7 cmd=0x55cfd6936310 finishEv=0x55cfad042d40
      t=814629 START seq=8 cmd=0x55cfd693e3c0 finishEv=0x55cfad054be0
      t=1643269 SUSPEND seq=8 cmd=0x55cfd693e3c0 finishEv=0x55cfad054be0

FlashChip ch=3 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55cfd6936680 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2034749
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55cfd693a590 finishEv=0x55cfad1168c0
      t=319598 FINISH seq=4 cmd=0x55cfd693a590 finishEv=0x55cfad1168c0
      t=340368 START seq=5 cmd=0x55cfd6938720 finishEv=0x55cfad1f4da0
      t=403388 FINISH seq=5 cmd=0x55cfd6938720 finishEv=0x55cfad1f4da0
      t=424158 START seq=6 cmd=0x55cfd693a4f0 finishEv=0x55cfacd6d3c0
      t=487178 FINISH seq=6 cmd=0x55cfd693a4f0 finishEv=0x55cfacd6d3c0
      t=606738 START seq=7 cmd=0x55cfd6938a40 finishEv=0x55cface75e10
      t=684758 FINISH seq=7 cmd=0x55cfd6938a40 finishEv=0x55cface75e10
      t=819749 START seq=8 cmd=0x55cfd6936680 finishEv=0x55cfad0067f0
      t=1648749 SUSPEND seq=8 cmd=0x55cfd6936680 finishEv=0x55cfad0067f0

FlashChip ch=4 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55cfd258d470 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55cfd69363b0 finishEv=0x55cfad11cf50
      t=319598 FINISH seq=4 cmd=0x55cfd69363b0 finishEv=0x55cfad11cf50
      t=340368 START seq=5 cmd=0x55cfd6938770 finishEv=0x55cfad0bc650
      t=403388 FINISH seq=5 cmd=0x55cfd6938770 finishEv=0x55cfad0bc650
      t=424158 START seq=6 cmd=0x55cfd6936540 finishEv=0x55cfacfc3540
      t=487178 FINISH seq=6 cmd=0x55cfd6936540 finishEv=0x55cfacfc3540
      t=606738 START seq=7 cmd=0x55cfd6936680 finishEv=0x55cfacfe2e60
      t=684758 FINISH seq=7 cmd=0x55cfd6936680 finishEv=0x55cfacfe2e60
      t=814629 START seq=8 cmd=0x55cfd258d470 finishEv=0x55cfad0ebeb0
      t=1653509 SUSPEND seq=8 cmd=0x55cfd258d470 finishEv=0x55cfad0ebeb0

FlashChip ch=4 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55cfd6938a40 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10973637
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=3354671 START seq=4 cmd=0x55cfd69389a0 finishEv=0x55cfacff3d40
      t=3432691 FINISH seq=4 cmd=0x55cfd69389a0 finishEv=0x55cfacff3d40
      t=4679133 START seq=5 cmd=0x55cfd6936630 finishEv=0x55cfacf44e70
      t=5894133 FINISH seq=5 cmd=0x55cfd6936630 finishEv=0x55cfacf44e70
      t=7218885 START seq=6 cmd=0x55cfd6938a40 finishEv=0x55cfaccc7c20
      t=8433885 FINISH seq=6 cmd=0x55cfd6938a40 finishEv=0x55cfaccc7c20
      t=8434175 START seq=7 cmd=0x55cfd6938a40 finishEv=0x55cfad042620
      t=8512195 FINISH seq=7 cmd=0x55cfd6938a40 finishEv=0x55cfad042620
      t=9758637 START seq=8 cmd=0x55cfd6938a40 finishEv=0x55cfacf128d0
      t=9870403 SUSPEND seq=8 cmd=0x55cfd6938a40 finishEv=0x55cfacf128d0

FlashChip ch=5 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55cfd6938900 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2004389
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55cfd6938860 finishEv=0x55cfad165560
      t=319598 FINISH seq=4 cmd=0x55cfd6938860 finishEv=0x55cfad165560
      t=340368 START seq=5 cmd=0x55cfd69387c0 finishEv=0x55cfad078df0
      t=403388 FINISH seq=5 cmd=0x55cfd69387c0 finishEv=0x55cfad078df0
      t=424158 START seq=6 cmd=0x55cfd258d470 finishEv=0x55cfad0610c0
      t=487178 FINISH seq=6 cmd=0x55cfd258d470 finishEv=0x55cfad0610c0
      t=581498 START seq=7 cmd=0x55cfd69389f0 finishEv=0x55cfacbfa600
      t=659518 FINISH seq=7 cmd=0x55cfd69389f0 finishEv=0x55cfacbfa600
      t=789389 START seq=8 cmd=0x55cfd6938900 finishEv=0x55cfacdfcc80
      t=1658269 SUSPEND seq=8 cmd=0x55cfd6938900 finishEv=0x55cfacdfcc80

FlashChip ch=5 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55cfd6936450 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10933397
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4555032 START seq=4 cmd=0x55cfd257b730 finishEv=0x55cfad08b010
      t=4618052 FINISH seq=4 cmd=0x55cfd257b730 finishEv=0x55cfad08b010
      t=4638893 START seq=5 cmd=0x55cfd257f470 finishEv=0x55cfad1f4da0
      t=5853893 FINISH seq=5 cmd=0x55cfd257f470 finishEv=0x55cfad1f4da0
      t=7178645 START seq=6 cmd=0x55cfd6936450 finishEv=0x55cfad017b90
      t=8393645 FINISH seq=6 cmd=0x55cfd6936450 finishEv=0x55cfad017b90
      t=9619536 START seq=7 cmd=0x55cfd6936450 finishEv=0x55cfad017b90
      t=9697556 FINISH seq=7 cmd=0x55cfd6936450 finishEv=0x55cfad017b90
      t=9718397 START seq=8 cmd=0x55cfd6936450 finishEv=0x55cfacdc0c70
      t=9870403 SUSPEND seq=8 cmd=0x55cfd6936450 finishEv=0x55cfacdc0c70

FlashChip ch=6 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55cfd6936540 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2025520
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55cfd69388b0 finishEv=0x55cfaccc9960
      t=319598 FINISH seq=4 cmd=0x55cfd69388b0 finishEv=0x55cfaccc9960
      t=340368 START seq=5 cmd=0x55cfd693a450 finishEv=0x55cfacc4a0c0
      t=403388 FINISH seq=5 cmd=0x55cfd693a450 finishEv=0x55cfacc4a0c0
      t=424158 START seq=6 cmd=0x55cfd6933f30 finishEv=0x55cfacf7a9d0
      t=487178 FINISH seq=6 cmd=0x55cfd6933f30 finishEv=0x55cfacf7a9d0
      t=606738 START seq=7 cmd=0x55cfd258d470 finishEv=0x55cfacdbb120
      t=684758 FINISH seq=7 cmd=0x55cfd258d470 finishEv=0x55cfacdbb120
      t=810520 START seq=8 cmd=0x55cfd6936540 finishEv=0x55cface75e10
      t=1912879 SUSPEND seq=8 cmd=0x55cfd6936540 finishEv=0x55cface75e10

FlashChip ch=6 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55cfd69388b0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7077768
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x55cfd257b730 finishEv=0x55cfacf4aed0
      t=685048 FINISH seq=7 cmd=0x55cfd257b730 finishEv=0x55cfacf4aed0
      t=789679 START seq=8 cmd=0x55cfd69388b0 finishEv=0x55cfacf0dec0
      t=2004679 FINISH seq=8 cmd=0x55cfd69388b0 finishEv=0x55cfacf0dec0
      t=3239155 START seq=9 cmd=0x55cfd6938810 finishEv=0x55cfacf1f800
      t=3302175 FINISH seq=9 cmd=0x55cfd6938810 finishEv=0x55cfacf1f800
      t=3323016 START seq=10 cmd=0x55cfd257f470 finishEv=0x55cfad078df0
      t=4538016 FINISH seq=10 cmd=0x55cfd257f470 finishEv=0x55cfad078df0
      t=5862768 START seq=11 cmd=0x55cfd69388b0 finishEv=0x55cfad066b50
      t=5862768 SUSPEND seq=11 cmd=0x55cfd69388b0 finishEv=0x55cfad066b50

FlashChip ch=7 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55cfd257f380 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7044233
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=597438 START seq=7 cmd=0x55cfd6938a90 finishEv=0x55cfacebe900
      t=660458 FINISH seq=7 cmd=0x55cfd6938a90 finishEv=0x55cfacebe900
      t=769849 START seq=8 cmd=0x55cfd69386d0 finishEv=0x55cfad011e60
      t=1984849 FINISH seq=8 cmd=0x55cfd69386d0 finishEv=0x55cfad011e60
      t=3205620 START seq=9 cmd=0x55cfd69364f0 finishEv=0x55cfad12f7f0
      t=3283640 FINISH seq=9 cmd=0x55cfd69364f0 finishEv=0x55cfad12f7f0
      t=3304481 START seq=10 cmd=0x55cfd257f8d0 finishEv=0x55cfacc8d740
      t=4519481 FINISH seq=10 cmd=0x55cfd257f8d0 finishEv=0x55cfacc8d740
      t=5829233 START seq=11 cmd=0x55cfd257f380 finishEv=0x55cfacf31e20
      t=5858582 SUSPEND seq=11 cmd=0x55cfd257f380 finishEv=0x55cfacf31e20

FlashChip ch=8 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55cfd6936310 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7054183
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x55cfd6936630 finishEv=0x55cfaced6c50
      t=670048 FINISH seq=7 cmd=0x55cfd6936630 finishEv=0x55cfaced6c50
      t=774679 START seq=8 cmd=0x55cfd6938a90 finishEv=0x55cfad12f7f0
      t=1989679 FINISH seq=8 cmd=0x55cfd6938a90 finishEv=0x55cfad12f7f0
      t=3215570 START seq=9 cmd=0x55cfd257f470 finishEv=0x55cfad042d40
      t=3293590 FINISH seq=9 cmd=0x55cfd257f470 finishEv=0x55cfad042d40
      t=3314431 START seq=10 cmd=0x55cfd69364f0 finishEv=0x55cfacf1f800
      t=4529431 FINISH seq=10 cmd=0x55cfd69364f0 finishEv=0x55cfacf1f800
      t=5839183 START seq=11 cmd=0x55cfd6936310 finishEv=0x55cfad060d60
      t=5865657 SUSPEND seq=11 cmd=0x55cfd6936310 finishEv=0x55cfad060d60

FlashChip ch=9 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55cfd25459e0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7069254
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=596788 START seq=7 cmd=0x55cfd6938900 finishEv=0x55cfacc8d740
      t=674808 FINISH seq=7 cmd=0x55cfd6938900 finishEv=0x55cfacc8d740
      t=784199 START seq=8 cmd=0x55cfd6938810 finishEv=0x55cfad042d40
      t=1999199 FINISH seq=8 cmd=0x55cfd6938810 finishEv=0x55cfad042d40
      t=3225090 START seq=9 cmd=0x55cfd2585c50 finishEv=0x55cface57d90
      t=3303110 FINISH seq=9 cmd=0x55cfd2585c50 finishEv=0x55cface57d90
      t=3323951 START seq=10 cmd=0x55cfd6938810 finishEv=0x55cfacc750f0
      t=4538951 FINISH seq=10 cmd=0x55cfd6938810 finishEv=0x55cfacc750f0
      t=5854254 START seq=11 cmd=0x55cfd25459e0 finishEv=0x55cfacc62790
      t=5867167 SUSPEND seq=11 cmd=0x55cfd25459e0 finishEv=0x55cfacc62790

FlashChip ch=10 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55cfd6933f30 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8404175
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=705528 START seq=2 cmd=0x55cfd693e3c0 finishEv=0x55cfad05a970
      t=783548 FINISH seq=2 cmd=0x55cfd693e3c0 finishEv=0x55cfad05a970
      t=2109671 START seq=3 cmd=0x55cfd6938950 finishEv=0x55cfacf0dec0
      t=3324671 FINISH seq=3 cmd=0x55cfd6938950 finishEv=0x55cfacf0dec0
      t=3329721 START seq=4 cmd=0x55cfd69366d0 finishEv=0x55cfad0bb750
      t=3392741 FINISH seq=4 cmd=0x55cfd69366d0 finishEv=0x55cfad0bb750
      t=4643582 START seq=5 cmd=0x55cfd6938a90 finishEv=0x55cfacfab110
      t=5858582 FINISH seq=5 cmd=0x55cfd6938a90 finishEv=0x55cfacfab110
      t=7189175 START seq=6 cmd=0x55cfd6933f30 finishEv=0x55cfacf44e70
      t=7199776 SUSPEND seq=6 cmd=0x55cfd6933f30 finishEv=0x55cfacf44e70

FlashChip ch=10 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55cfd257f470 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10954528
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4544721 START seq=4 cmd=0x55cfd2585c50 finishEv=0x55cfacf02e80
      t=4622741 FINISH seq=4 cmd=0x55cfd2585c50 finishEv=0x55cfacf02e80
      t=4654183 START seq=5 cmd=0x55cfd6938950 finishEv=0x55cfad005e30
      t=5869183 FINISH seq=5 cmd=0x55cfd6938950 finishEv=0x55cfad005e30
      t=7199776 START seq=6 cmd=0x55cfd257f470 finishEv=0x55cfad042620
      t=8414776 FINISH seq=6 cmd=0x55cfd257f470 finishEv=0x55cfad042620
      t=9640667 START seq=7 cmd=0x55cfd257f470 finishEv=0x55cfacd289a0
      t=9718687 FINISH seq=7 cmd=0x55cfd257f470 finishEv=0x55cfacd289a0
      t=9739528 START seq=8 cmd=0x55cfd257f470 finishEv=0x55cfacd916d0
      t=9870403 SUSPEND seq=8 cmd=0x55cfd257f470 finishEv=0x55cfacd916d0

FlashChip ch=11 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55cfd693a540 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8388455
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=685048 START seq=2 cmd=0x55cfd6938810 finishEv=0x55cface8e200
      t=763068 FINISH seq=2 cmd=0x55cfd6938810 finishEv=0x55cface8e200
      t=2113420 START seq=3 cmd=0x55cfd257b730 finishEv=0x55cfacff3d40
      t=3328420 FINISH seq=3 cmd=0x55cfd257b730 finishEv=0x55cfacff3d40
      t=3329071 START seq=4 cmd=0x55cfd6938a40 finishEv=0x55cface2e860
      t=3407091 FINISH seq=4 cmd=0x55cfd6938a40 finishEv=0x55cface2e860
      t=4653823 START seq=5 cmd=0x55cfd6936450 finishEv=0x55cfad042620
      t=5868823 FINISH seq=5 cmd=0x55cfd6936450 finishEv=0x55cfad042620
      t=7173455 START seq=6 cmd=0x55cfd693a540 finishEv=0x55cfacee2110
      t=7184568 SUSPEND seq=6 cmd=0x55cfd693a540 finishEv=0x55cfacee2110

FlashChip ch=11 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55cfd6938810 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=11050306
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4554962 START seq=4 cmd=0x55cfd69364a0 finishEv=0x55cfad11c5f0
      t=4632982 FINISH seq=4 cmd=0x55cfd69364a0 finishEv=0x55cfad11c5f0
      t=4664424 START seq=5 cmd=0x55cfd257b730 finishEv=0x55cfacc19f80
      t=5879424 FINISH seq=5 cmd=0x55cfd257b730 finishEv=0x55cfacc19f80
      t=7295554 START seq=6 cmd=0x55cfd6938810 finishEv=0x55cfacd0a8a0
      t=8510554 FINISH seq=6 cmd=0x55cfd6938810 finishEv=0x55cfacd0a8a0
      t=9736445 START seq=7 cmd=0x55cfd6938810 finishEv=0x55cfacf44e70
      t=9814465 FINISH seq=7 cmd=0x55cfd6938810 finishEv=0x55cfacf44e70
      t=9835306 START seq=8 cmd=0x55cfd6938810 finishEv=0x55cfacfcefa0
      t=9870403 SUSPEND seq=8 cmd=0x55cfd6938810 finishEv=0x55cfacfcefa0

FlashChip ch=12 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55cfd257f3d0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8358969
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=600899 START seq=2 cmd=0x55cfd257f830 finishEv=0x55cface57d30
      t=678919 FINISH seq=2 cmd=0x55cfd257f830 finishEv=0x55cface57d30
      t=1925361 START seq=3 cmd=0x55cfd69389f0 finishEv=0x55cfacef5af0
      t=3140361 FINISH seq=3 cmd=0x55cfd69389f0 finishEv=0x55cfacef5af0
      t=4454802 START seq=4 cmd=0x55cfd25459e0 finishEv=0x55cfacff3d40
      t=4532822 FINISH seq=4 cmd=0x55cfd25459e0 finishEv=0x55cfacff3d40
      t=4619217 START seq=5 cmd=0x55cfd69364f0 finishEv=0x55cfad0d3ae0
      t=5834217 FINISH seq=5 cmd=0x55cfd69364f0 finishEv=0x55cfad0d3ae0
      t=7143969 START seq=6 cmd=0x55cfd257f3d0 finishEv=0x55cfaccf82a0
      t=7189175 SUSPEND seq=6 cmd=0x55cfd257f3d0 finishEv=0x55cfaccf82a0

FlashChip ch=12 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55cfb837ca30 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5408622
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=167308 START seq=1 cmd=0x55cfd69364a0 finishEv=0x55cfacc4a0c0
      t=245328 FINISH seq=1 cmd=0x55cfd69364a0 finishEv=0x55cfacc4a0c0
      t=344408 START seq=2 cmd=0x55cfd69364a0 finishEv=0x55cface884d0
      t=422428 FINISH seq=2 cmd=0x55cfd69364a0 finishEv=0x55cface884d0
      t=1668870 START seq=3 cmd=0x55cfc0099510 finishEv=0x55cfacc55940
      t=2883870 FINISH seq=3 cmd=0x55cfc0099510 finishEv=0x55cfacc55940
      t=4193622 START seq=4 cmd=0x55cfb837ca30 finishEv=0x55cfacce7960
      t=4497991 SUSPEND seq=4 cmd=0x55cfb837ca30 finishEv=0x55cfacce7960

FlashChip ch=13 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55cfd6938950 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8395459
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=644378 START seq=2 cmd=0x55cfd2588cc0 finishEv=0x55cfad085280
      t=722398 FINISH seq=2 cmd=0x55cfd2588cc0 finishEv=0x55cfad085280
      t=1968840 START seq=3 cmd=0x55cfd257f8d0 finishEv=0x55cfacc750f0
      t=3183840 FINISH seq=3 cmd=0x55cfd257f8d0 finishEv=0x55cfacc750f0
      t=4498281 START seq=4 cmd=0x55cfd6938a90 finishEv=0x55cfacf07410
      t=4576301 FINISH seq=4 cmd=0x55cfd6938a90 finishEv=0x55cfacf07410
      t=4640707 START seq=5 cmd=0x55cfd2588cc0 finishEv=0x55cfad08b010
      t=5855707 FINISH seq=5 cmd=0x55cfd2588cc0 finishEv=0x55cfad08b010
      t=7180459 START seq=6 cmd=0x55cfd6938950 finishEv=0x55cfacd66a30
      t=7191643 SUSPEND seq=6 cmd=0x55cfd6938950 finishEv=0x55cfacd66a30

FlashChip ch=13 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55cfc0099510 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5414102
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x55cfd6936450 finishEv=0x55cfad1f0270
      t=225568 FINISH seq=1 cmd=0x55cfd6936450 finishEv=0x55cfad1f0270
      t=334888 START seq=2 cmd=0x55cfd693a590 finishEv=0x55cfacf02e80
      t=412908 FINISH seq=2 cmd=0x55cfd693a590 finishEv=0x55cfacf02e80
      t=1659350 START seq=3 cmd=0x55cfd257f880 finishEv=0x55cfacd78c40
      t=2874350 FINISH seq=3 cmd=0x55cfd257f880 finishEv=0x55cfacd78c40
      t=4199102 START seq=4 cmd=0x55cfc0099510 finishEv=0x55cfacdb4130
      t=4519481 SUSPEND seq=4 cmd=0x55cfc0099510 finishEv=0x55cfacdb4130

FlashChip ch=14 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55cfd6938a90 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8405409
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=619138 START seq=2 cmd=0x55cfd6938860 finishEv=0x55cfacf1f800
      t=697158 FINISH seq=2 cmd=0x55cfd6938860 finishEv=0x55cfacf1f800
      t=1943600 START seq=3 cmd=0x55cfd69364a0 finishEv=0x55cfacd78a00
      t=3158600 FINISH seq=3 cmd=0x55cfd69364a0 finishEv=0x55cfacd78a00
      t=4458041 START seq=4 cmd=0x55cfd69389f0 finishEv=0x55cfacef5af0
      t=4536061 FINISH seq=4 cmd=0x55cfd69389f0 finishEv=0x55cfacef5af0
      t=4650657 START seq=5 cmd=0x55cfd2585c50 finishEv=0x55cfad017b90
      t=5865657 FINISH seq=5 cmd=0x55cfd2585c50 finishEv=0x55cfad017b90
      t=7190409 START seq=6 cmd=0x55cfd6938a90 finishEv=0x55cfacf8c100
      t=7193575 SUSPEND seq=6 cmd=0x55cfd6938a90 finishEv=0x55cfacf8c100

FlashChip ch=14 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55cfd257f880 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5418862
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x55cfd6936360 finishEv=0x55cfad19b4f0
      t=240568 FINISH seq=1 cmd=0x55cfd6936360 finishEv=0x55cfad19b4f0
      t=339648 START seq=2 cmd=0x55cfd6936360 finishEv=0x55cfad0fe9f0
      t=417668 FINISH seq=2 cmd=0x55cfd6936360 finishEv=0x55cfad0fe9f0
      t=1664110 START seq=3 cmd=0x55cfd6933fd0 finishEv=0x55cfacd78a60
      t=2879110 FINISH seq=3 cmd=0x55cfd6933fd0 finishEv=0x55cfacd78a60
      t=4203862 START seq=4 cmd=0x55cfd257f880 finishEv=0x55cfacdb05c0
      t=4529431 SUSPEND seq=4 cmd=0x55cfd257f880 finishEv=0x55cfacdb05c0

FlashChip ch=15 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55cfd2856e50 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=6987263
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=520348 START seq=7 cmd=0x55cfd69364a0 finishEv=0x55cfacf4aed0
      t=583368 FINISH seq=7 cmd=0x55cfd69364a0 finishEv=0x55cfacf4aed0
      t=697879 START seq=8 cmd=0x55cfd69389f0 finishEv=0x55cface2d3c0
      t=1912879 FINISH seq=8 cmd=0x55cfd69389f0 finishEv=0x55cface2d3c0
      t=3138770 START seq=9 cmd=0x55cfd25459e0 finishEv=0x55cface2e860
      t=3216790 FINISH seq=9 cmd=0x55cfd25459e0 finishEv=0x55cface2e860
      t=3237631 START seq=10 cmd=0x55cfd257f420 finishEv=0x55cface5f980
      t=4452631 FINISH seq=10 cmd=0x55cfd257f420 finishEv=0x55cface5f980
      t=5772263 START seq=11 cmd=0x55cfd2856e50 finishEv=0x55cfad0bb750
      t=5822812 SUSPEND seq=11 cmd=0x55cfd2856e50 finishEv=0x55cfad0bb750

FlashChip ch=15 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55cfd257ad20 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=4094471
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=78758 START seq=1 cmd=0x55cfd69366d0 finishEv=0x55cfaccc9960
      t=156778 FINISH seq=1 cmd=0x55cfd69366d0 finishEv=0x55cfaccc9960
      t=240858 START seq=2 cmd=0x55cfd69366d0 finishEv=0x55cfad078df0
      t=318878 FINISH seq=2 cmd=0x55cfd69366d0 finishEv=0x55cfad078df0
      t=428269 START seq=3 cmd=0x55cfd6938720 finishEv=0x55cfad165560
      t=1643269 FINISH seq=3 cmd=0x55cfd6938720 finishEv=0x55cfad165560
      t=2879471 START seq=4 cmd=0x55cfd257ad20 finishEv=0x55cfacdc6790
      t=2879471 SUSPEND seq=4 cmd=0x55cfd257ad20 finishEv=0x55cfacdc6790


### H1 PHY outstanding die dump (sim_time=8600000001000)

unmatched_finish_events=0

FlashChip ch=0 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5585806adbd0 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3308590
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x5585806a7340 finishEv=0x558556aa17b0
      t=585968 FINISH seq=1 cmd=0x5585806a7340 finishEv=0x558556aa17b0
      t=680288 START seq=2 cmd=0x5585806adbd0 finishEv=0x55856f71da40
      t=758308 FINISH seq=2 cmd=0x5585806adbd0 finishEv=0x55856f71da40
      t=2093590 START seq=3 cmd=0x5585806adbd0 finishEv=0x558556c7fb00
      t=2883870 SUSPEND seq=3 cmd=0x5585806adbd0 finishEv=0x558556c7fb00

FlashChip ch=0 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5585806ac020 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8383695
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=695578 START seq=2 cmd=0x5585806abf30 finishEv=0x558556b25170
      t=773598 FINISH seq=2 cmd=0x5585806abf30 finishEv=0x558556b25170
      t=2104191 START seq=3 cmd=0x55857c2fc5d0 finishEv=0x558556e815e0
      t=3319191 FINISH seq=3 cmd=0x55857c2fc5d0 finishEv=0x558556e815e0
      t=4545082 START seq=4 cmd=0x5585806abe90 finishEv=0x558556b07090
      t=4608102 FINISH seq=4 cmd=0x5585806abe90 finishEv=0x558556b07090
      t=4628943 START seq=5 cmd=0x5585806abdf0 finishEv=0x558556f6ba50
      t=5843943 FINISH seq=5 cmd=0x5585806abdf0 finishEv=0x558556f6ba50
      t=7168695 START seq=6 cmd=0x5585806ac020 finishEv=0x558556e5ce90
      t=7208284 SUSPEND seq=6 cmd=0x5585806ac020 finishEv=0x558556e5ce90

FlashChip ch=1 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5585806a7340 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3329431
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x5585806adbd0 finishEv=0x558556d71560
      t=585968 FINISH seq=1 cmd=0x5585806adbd0 finishEv=0x558556d71560
      t=695288 START seq=2 cmd=0x5585806adb80 finishEv=0x558556abe600
      t=773308 FINISH seq=2 cmd=0x5585806adb80 finishEv=0x558556abe600
      t=2114431 START seq=3 cmd=0x5585806a7340 finishEv=0x558556cec550
      t=3138480 SUSPEND seq=3 cmd=0x5585806a7340 finishEv=0x558556cec550

FlashChip ch=1 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55857c304f60 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8406919
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=680578 START seq=2 cmd=0x5585806a7340 finishEv=0x558556c61d00
      t=758598 FINISH seq=2 cmd=0x5585806a7340 finishEv=0x558556c61d00
      t=2005040 START seq=3 cmd=0x5585806ac070 finishEv=0x558556d4d330
      t=3220040 FINISH seq=3 cmd=0x5585806ac070 finishEv=0x558556d4d330
      t=4553306 START seq=4 cmd=0x5585806abf30 finishEv=0x558556b3d4a0
      t=4631326 FINISH seq=4 cmd=0x5585806abf30 finishEv=0x558556b3d4a0
      t=4652167 START seq=5 cmd=0x5585806abfd0 finishEv=0x558556d4d330
      t=5867167 FINISH seq=5 cmd=0x5585806abfd0 finishEv=0x558556d4d330
      t=7191919 START seq=6 cmd=0x55857c304f60 finishEv=0x558556d71560
      t=7208284 SUSPEND seq=6 cmd=0x55857c304f60 finishEv=0x558556d71560

FlashChip ch=2 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55857c312db0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5585806a9800 finishEv=0x5585569a9100
      t=319598 FINISH seq=4 cmd=0x5585806a9800 finishEv=0x5585569a9100
      t=340368 START seq=5 cmd=0x5585806a9800 finishEv=0x558556a32e10
      t=403388 FINISH seq=5 cmd=0x5585806a9800 finishEv=0x558556a32e10
      t=424158 START seq=6 cmd=0x5585806adbd0 finishEv=0x558556bb0a40
      t=487178 FINISH seq=6 cmd=0x5585806adbd0 finishEv=0x558556bb0a40
      t=606738 START seq=7 cmd=0x55857c2fc5d0 finishEv=0x558556b07090
      t=684758 FINISH seq=7 cmd=0x55857c2fc5d0 finishEv=0x558556b07090
      t=814629 START seq=8 cmd=0x55857c312db0 finishEv=0x558556e3ecd0
      t=1643269 SUSPEND seq=8 cmd=0x55857c312db0 finishEv=0x558556e3ecd0

FlashChip ch=3 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5585806a9c60 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2034749
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5585806adbd0 finishEv=0x558556cfde60
      t=319598 FINISH seq=4 cmd=0x5585806adbd0 finishEv=0x558556cfde60
      t=340368 START seq=5 cmd=0x5585806abd00 finishEv=0x558556d0a810
      t=403388 FINISH seq=5 cmd=0x5585806abd00 finishEv=0x558556d0a810
      t=424158 START seq=6 cmd=0x5585806adb30 finishEv=0x558556ee2360
      t=487178 FINISH seq=6 cmd=0x5585806adb30 finishEv=0x558556ee2360
      t=606738 START seq=7 cmd=0x55857c2f9420 finishEv=0x558556ed60c0
      t=684758 FINISH seq=7 cmd=0x55857c2f9420 finishEv=0x558556ed60c0
      t=819749 START seq=8 cmd=0x5585806a9c60 finishEv=0x558556f1f350
      t=1648749 SUSPEND seq=8 cmd=0x5585806a9c60 finishEv=0x558556f1f350

FlashChip ch=4 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55857c2fe4d0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5585806a98f0 finishEv=0x558556bab3c0
      t=319598 FINISH seq=4 cmd=0x5585806a98f0 finishEv=0x558556bab3c0
      t=340368 START seq=5 cmd=0x5585806abd50 finishEv=0x5585569a35b0
      t=403388 FINISH seq=5 cmd=0x5585806abd50 finishEv=0x5585569a35b0
      t=424158 START seq=6 cmd=0x5585806a9a80 finishEv=0x558556c499d0
      t=487178 FINISH seq=6 cmd=0x5585806a9a80 finishEv=0x558556c499d0
      t=606738 START seq=7 cmd=0x5585806a9c60 finishEv=0x558577d3c550
      t=684758 FINISH seq=7 cmd=0x5585806a9c60 finishEv=0x558577d3c550
      t=814629 START seq=8 cmd=0x55857c2fe4d0 finishEv=0x558556a63550
      t=1653509 SUSPEND seq=8 cmd=0x55857c2fe4d0 finishEv=0x558556a63550

FlashChip ch=4 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55857c2f9420 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10973637
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=3354671 START seq=4 cmd=0x5585806abf80 finishEv=0x558556df6260
      t=3432691 FINISH seq=4 cmd=0x5585806abf80 finishEv=0x558556df6260
      t=4679133 START seq=5 cmd=0x5585806a9c10 finishEv=0x558556b2aea0
      t=5894133 FINISH seq=5 cmd=0x5585806a9c10 finishEv=0x558556b2aea0
      t=7218885 START seq=6 cmd=0x55857c2f9420 finishEv=0x558556d3ffe0
      t=8433885 FINISH seq=6 cmd=0x55857c2f9420 finishEv=0x558556d3ffe0
      t=8434175 START seq=7 cmd=0x55857c2f9420 finishEv=0x558556c8b7d0
      t=8512195 FINISH seq=7 cmd=0x55857c2f9420 finishEv=0x558556c8b7d0
      t=9758637 START seq=8 cmd=0x55857c2f9420 finishEv=0x558556b12b50
      t=9870403 SUSPEND seq=8 cmd=0x55857c2f9420 finishEv=0x558556b12b50

FlashChip ch=5 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5585806abee0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2004389
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5585806abe40 finishEv=0x558556a0f430
      t=319598 FINISH seq=4 cmd=0x5585806abe40 finishEv=0x558556a0f430
      t=340368 START seq=5 cmd=0x5585806abda0 finishEv=0x55855699ce00
      t=403388 FINISH seq=5 cmd=0x5585806abda0 finishEv=0x55855699ce00
      t=424158 START seq=6 cmd=0x55857c2fe4d0 finishEv=0x558556d778f0
      t=487178 FINISH seq=6 cmd=0x55857c2fe4d0 finishEv=0x558556d778f0
      t=581498 START seq=7 cmd=0x5585806abfd0 finishEv=0x558556a7b8e0
      t=659518 FINISH seq=7 cmd=0x5585806abfd0 finishEv=0x558556a7b8e0
      t=789389 START seq=8 cmd=0x5585806abee0 finishEv=0x558556e14380
      t=1658269 SUSPEND seq=8 cmd=0x5585806abee0 finishEv=0x558556e14380

FlashChip ch=5 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5585806a9990 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10933397
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4555032 START seq=4 cmd=0x5585806a9800 finishEv=0x558556afa760
      t=4618052 FINISH seq=4 cmd=0x5585806a9800 finishEv=0x558556afa760
      t=4638893 START seq=5 cmd=0x55857c2f04d0 finishEv=0x558556d0a810
      t=5853893 FINISH seq=5 cmd=0x55857c2f04d0 finishEv=0x558556d0a810
      t=7178645 START seq=6 cmd=0x5585806a9990 finishEv=0x558556e7af50
      t=8393645 FINISH seq=6 cmd=0x5585806a9990 finishEv=0x558556e7af50
      t=9619536 START seq=7 cmd=0x5585806a9990 finishEv=0x558556e7af50
      t=9697556 FINISH seq=7 cmd=0x5585806a9990 finishEv=0x558556e7af50
      t=9718397 START seq=8 cmd=0x5585806a9990 finishEv=0x558556c7e120
      t=9870403 SUSPEND seq=8 cmd=0x5585806a9990 finishEv=0x558556c7e120

FlashChip ch=6 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5585806a9a80 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2025520
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5585806abe90 finishEv=0x558556f4f8b0
      t=319598 FINISH seq=4 cmd=0x5585806abe90 finishEv=0x558556f4f8b0
      t=340368 START seq=5 cmd=0x5585806ada90 finishEv=0x558556b98670
      t=403388 FINISH seq=5 cmd=0x5585806ada90 finishEv=0x558556b98670
      t=424158 START seq=6 cmd=0x5585806abcb0 finishEv=0x558556f35700
      t=487178 FINISH seq=6 cmd=0x5585806abcb0 finishEv=0x558556f35700
      t=606738 START seq=7 cmd=0x55857c2fe4d0 finishEv=0x558556b85fb0
      t=684758 FINISH seq=7 cmd=0x55857c2fe4d0 finishEv=0x558556b85fb0
      t=810520 START seq=8 cmd=0x5585806a9a80 finishEv=0x558556ed60c0
      t=1912879 SUSPEND seq=8 cmd=0x5585806a9a80 finishEv=0x558556ed60c0

FlashChip ch=6 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5585806abe90 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7077768
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x5585806a9800 finishEv=0x558556b6dc60
      t=685048 FINISH seq=7 cmd=0x5585806a9800 finishEv=0x558556b6dc60
      t=789679 START seq=8 cmd=0x5585806abe90 finishEv=0x558556b24b70
      t=2004679 FINISH seq=8 cmd=0x5585806abe90 finishEv=0x558556b24b70
      t=3239155 START seq=9 cmd=0x5585806abdf0 finishEv=0x558556f6ba50
      t=3302175 FINISH seq=9 cmd=0x5585806abdf0 finishEv=0x558556f6ba50
      t=3323016 START seq=10 cmd=0x55857c2f04d0 finishEv=0x55855699ce00
      t=4538016 FINISH seq=10 cmd=0x55857c2f04d0 finishEv=0x55855699ce00
      t=5862768 START seq=11 cmd=0x5585806abe90 finishEv=0x558556b3d4a0
      t=5862768 SUSPEND seq=11 cmd=0x5585806abe90 finishEv=0x558556b3d4a0

FlashChip ch=7 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55857c2f03e0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7044233
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=597438 START seq=7 cmd=0x5585806ac070 finishEv=0x558556f06740
      t=660458 FINISH seq=7 cmd=0x5585806ac070 finishEv=0x558556f06740
      t=769849 START seq=8 cmd=0x5585806a9850 finishEv=0x558556d0a510
      t=1984849 FINISH seq=8 cmd=0x5585806a9850 finishEv=0x558556d0a510
      t=3205620 START seq=9 cmd=0x5585806ac020 finishEv=0x558556b99f30
      t=3283640 FINISH seq=9 cmd=0x5585806ac020 finishEv=0x558556b99f30
      t=3304481 START seq=10 cmd=0x55857c2f0930 finishEv=0x558556d7dfb0
      t=4519481 FINISH seq=10 cmd=0x55857c2f0930 finishEv=0x558556d7dfb0
      t=5829233 START seq=11 cmd=0x55857c2f03e0 finishEv=0x558556d1c090
      t=5858582 SUSPEND seq=11 cmd=0x55857c2f03e0 finishEv=0x558556d1c090

FlashChip ch=8 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55857c2fc5d0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7054183
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x5585806a9c10 finishEv=0x558556f1eab0
      t=670048 FINISH seq=7 cmd=0x5585806a9c10 finishEv=0x558556f1eab0
      t=774679 START seq=8 cmd=0x5585806ac070 finishEv=0x558556b99f30
      t=1989679 FINISH seq=8 cmd=0x5585806ac070 finishEv=0x558556b99f30
      t=3215570 START seq=9 cmd=0x55857c2f04d0 finishEv=0x558556b07090
      t=3293590 FINISH seq=9 cmd=0x55857c2f04d0 finishEv=0x558556b07090
      t=3314431 START seq=10 cmd=0x5585806ac020 finishEv=0x558556f6ba50
      t=4529431 FINISH seq=10 cmd=0x5585806ac020 finishEv=0x558556f6ba50
      t=5839183 START seq=11 cmd=0x55857c2fc5d0 finishEv=0x558556b5b600
      t=5865657 SUSPEND seq=11 cmd=0x55857c2fc5d0 finishEv=0x558556b5b600

FlashChip ch=9 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5585806abda0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7069254
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=596788 START seq=7 cmd=0x5585806abee0 finishEv=0x558556d7dfb0
      t=674808 FINISH seq=7 cmd=0x5585806abee0 finishEv=0x558556d7dfb0
      t=784199 START seq=8 cmd=0x5585806abdf0 finishEv=0x558556b07090
      t=1999199 FINISH seq=8 cmd=0x5585806abdf0 finishEv=0x558556b07090
      t=3225090 START seq=9 cmd=0x55857c304f60 finishEv=0x558556e26a00
      t=3303110 FINISH seq=9 cmd=0x55857c304f60 finishEv=0x558556e26a00
      t=3323951 START seq=10 cmd=0x5585806abdf0 finishEv=0x5585569b6150
      t=4538951 FINISH seq=10 cmd=0x5585806abdf0 finishEv=0x5585569b6150
      t=5854254 START seq=11 cmd=0x5585806abda0 finishEv=0x558556b25170
      t=5867167 SUSPEND seq=11 cmd=0x5585806abda0 finishEv=0x558556b25170

FlashChip ch=10 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5585806abcb0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8404175
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=705528 START seq=2 cmd=0x55857c312db0 finishEv=0x558556cec550
      t=783548 FINISH seq=2 cmd=0x55857c312db0 finishEv=0x558556cec550
      t=2109671 START seq=3 cmd=0x5585806abf30 finishEv=0x558556b24b70
      t=3324671 FINISH seq=3 cmd=0x5585806abf30 finishEv=0x558556b24b70
      t=3329721 START seq=4 cmd=0x5585806a9cb0 finishEv=0x558556d4d3f0
      t=3392741 FINISH seq=4 cmd=0x5585806a9cb0 finishEv=0x558556d4d3f0
      t=4643582 START seq=5 cmd=0x5585806ac070 finishEv=0x558556f65d20
      t=5858582 FINISH seq=5 cmd=0x5585806ac070 finishEv=0x558556f65d20
      t=7189175 START seq=6 cmd=0x5585806abcb0 finishEv=0x558556b2aea0
      t=7199776 SUSPEND seq=6 cmd=0x5585806abcb0 finishEv=0x558556b2aea0

FlashChip ch=10 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55857c2f04d0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10954528
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4544721 START seq=4 cmd=0x55857c304f60 finishEv=0x558556d71560
      t=4622741 FINISH seq=4 cmd=0x55857c304f60 finishEv=0x558556d71560
      t=4654183 START seq=5 cmd=0x5585806abf30 finishEv=0x558556b12b50
      t=5869183 FINISH seq=5 cmd=0x5585806abf30 finishEv=0x558556b12b50
      t=7199776 START seq=6 cmd=0x55857c2f04d0 finishEv=0x558556c8b7d0
      t=8414776 FINISH seq=6 cmd=0x55857c2f04d0 finishEv=0x558556c8b7d0
      t=9640667 START seq=7 cmd=0x55857c2f04d0 finishEv=0x558556ad19b0
      t=9718687 FINISH seq=7 cmd=0x55857c2f04d0 finishEv=0x558556ad19b0
      t=9739528 START seq=8 cmd=0x55857c2f04d0 finishEv=0x558556bd47d0
      t=9870403 SUSPEND seq=8 cmd=0x55857c2f04d0 finishEv=0x558556bd47d0

FlashChip ch=11 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5585806adb80 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8388455
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=685048 START seq=2 cmd=0x5585806abdf0 finishEv=0x558556eee410
      t=763068 FINISH seq=2 cmd=0x5585806abdf0 finishEv=0x558556eee410
      t=2113420 START seq=3 cmd=0x5585806a9800 finishEv=0x558556df6260
      t=3328420 FINISH seq=3 cmd=0x5585806a9800 finishEv=0x558556df6260
      t=3329071 START seq=4 cmd=0x55857c2f9420 finishEv=0x558556b81fc0
      t=3407091 FINISH seq=4 cmd=0x55857c2f9420 finishEv=0x558556b81fc0
      t=4653823 START seq=5 cmd=0x5585806a9990 finishEv=0x558556c8b7d0
      t=5868823 FINISH seq=5 cmd=0x5585806a9990 finishEv=0x558556c8b7d0
      t=7173455 START seq=6 cmd=0x5585806adb80 finishEv=0x558556def0e0
      t=7184568 SUSPEND seq=6 cmd=0x5585806adb80 finishEv=0x558556def0e0

FlashChip ch=11 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5585806a99e0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=11050306
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4554962 START seq=4 cmd=0x5585806a99e0 finishEv=0x558556adc660
      t=4632982 FINISH seq=4 cmd=0x5585806a99e0 finishEv=0x558556adc660
      t=4664424 START seq=5 cmd=0x5585806a9800 finishEv=0x5585569ce5e0
      t=5879424 FINISH seq=5 cmd=0x5585806a9800 finishEv=0x5585569ce5e0
      t=7295554 START seq=6 cmd=0x5585806a99e0 finishEv=0x558556b55810
      t=8510554 FINISH seq=6 cmd=0x5585806a99e0 finishEv=0x558556b55810
      t=9736445 START seq=7 cmd=0x5585806a99e0 finishEv=0x558556e01d20
      t=9814465 FINISH seq=7 cmd=0x5585806a99e0 finishEv=0x558556e01d20
      t=9835306 START seq=8 cmd=0x5585806a99e0 finishEv=0x558556e32400
      t=9870403 SUSPEND seq=8 cmd=0x5585806a99e0 finishEv=0x558556e32400

FlashChip ch=12 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55857c2f0430 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8358969
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=600899 START seq=2 cmd=0x55857c2f0890 finishEv=0x558556c5a230
      t=678919 FINISH seq=2 cmd=0x55857c2f0890 finishEv=0x558556c5a230
      t=1925361 START seq=3 cmd=0x5585806abfd0 finishEv=0x558556e030a0
      t=3140361 FINISH seq=3 cmd=0x5585806abfd0 finishEv=0x558556e030a0
      t=4454802 START seq=4 cmd=0x5585806abda0 finishEv=0x558556df6260
      t=4532822 FINISH seq=4 cmd=0x5585806abda0 finishEv=0x558556df6260
      t=4619217 START seq=5 cmd=0x5585806ac020 finishEv=0x558556c36810
      t=5834217 FINISH seq=5 cmd=0x5585806ac020 finishEv=0x558556c36810
      t=7143969 START seq=6 cmd=0x55857c2f0430 finishEv=0x558556d96620
      t=7189175 SUSPEND seq=6 cmd=0x55857c2f0430 finishEv=0x558556d96620

FlashChip ch=12 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55857c2ebab0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5408622
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=167308 START seq=1 cmd=0x5585806a99e0 finishEv=0x558556b98670
      t=245328 FINISH seq=1 cmd=0x5585806a99e0 finishEv=0x558556b98670
      t=344408 START seq=2 cmd=0x5585806a99e0 finishEv=0x558556e57160
      t=422428 FINISH seq=2 cmd=0x5585806a99e0 finishEv=0x558556e57160
      t=1668870 START seq=3 cmd=0x55857c2f4ef0 finishEv=0x558556b98070
      t=2883870 FINISH seq=3 cmd=0x55857c2f4ef0 finishEv=0x558556b98070
      t=4193622 START seq=4 cmd=0x55857c2ebab0 finishEv=0x558556ebe870
      t=4497991 SUSPEND seq=4 cmd=0x55857c2ebab0 finishEv=0x558556ebe870

FlashChip ch=13 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5585806abf30 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8395459
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=644378 START seq=2 cmd=0x55857c2f9e50 finishEv=0x558556e6f490
      t=722398 FINISH seq=2 cmd=0x55857c2f9e50 finishEv=0x558556e6f490
      t=1968840 START seq=3 cmd=0x55857c2f0930 finishEv=0x5585569b6150
      t=3183840 FINISH seq=3 cmd=0x55857c2f0930 finishEv=0x5585569b6150
      t=4498281 START seq=4 cmd=0x5585806ac070 finishEv=0x558556f53720
      t=4576301 FINISH seq=4 cmd=0x5585806ac070 finishEv=0x558556f53720
      t=4640707 START seq=5 cmd=0x55857c2f9e50 finishEv=0x558556afa760
      t=5855707 FINISH seq=5 cmd=0x55857c2f9e50 finishEv=0x558556afa760
      t=7180459 START seq=6 cmd=0x5585806abf30 finishEv=0x558556a1aaa0
      t=7191643 SUSPEND seq=6 cmd=0x5585806abf30 finishEv=0x558556a1aaa0

FlashChip ch=13 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55857c2f4ef0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5414102
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x5585806a9990 finishEv=0x558556aab920
      t=225568 FINISH seq=1 cmd=0x5585806a9990 finishEv=0x558556aab920
      t=334888 START seq=2 cmd=0x5585806adbd0 finishEv=0x558556d71560
      t=412908 FINISH seq=2 cmd=0x5585806adbd0 finishEv=0x558556d71560
      t=1659350 START seq=3 cmd=0x55857c2f08e0 finishEv=0x558556ad19b0
      t=2874350 FINISH seq=3 cmd=0x55857c2f08e0 finishEv=0x558556ad19b0
      t=4199102 START seq=4 cmd=0x55857c2f4ef0 finishEv=0x558556be6d90
      t=4519481 SUSPEND seq=4 cmd=0x55857c2f4ef0 finishEv=0x558556be6d90

FlashChip ch=14 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5585806ac070 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8405409
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=619138 START seq=2 cmd=0x5585806abe40 finishEv=0x558556f6ba50
      t=697158 FINISH seq=2 cmd=0x5585806abe40 finishEv=0x558556f6ba50
      t=1943600 START seq=3 cmd=0x5585806a99e0 finishEv=0x558556e2d810
      t=3158600 FINISH seq=3 cmd=0x5585806a99e0 finishEv=0x558556e2d810
      t=4458041 START seq=4 cmd=0x5585806abfd0 finishEv=0x558556e030a0
      t=4536061 FINISH seq=4 cmd=0x5585806abfd0 finishEv=0x558556e030a0
      t=4650657 START seq=5 cmd=0x55857c304f60 finishEv=0x558556e7af50
      t=5865657 FINISH seq=5 cmd=0x55857c304f60 finishEv=0x558556e7af50
      t=7190409 START seq=6 cmd=0x5585806ac070 finishEv=0x558556da6c70
      t=7193575 SUSPEND seq=6 cmd=0x5585806ac070 finishEv=0x558556da6c70

FlashChip ch=14 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55857c2f08e0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5418862
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x5585806a98a0 finishEv=0x558556bc8d70
      t=240568 FINISH seq=1 cmd=0x5585806a98a0 finishEv=0x558556bc8d70
      t=339648 START seq=2 cmd=0x5585806a98a0 finishEv=0x558556b0c820
      t=417668 FINISH seq=2 cmd=0x5585806a98a0 finishEv=0x558556b0c820
      t=1664110 START seq=3 cmd=0x5585806a84e0 finishEv=0x5585569a9700
      t=2879110 FINISH seq=3 cmd=0x5585806a84e0 finishEv=0x5585569a9700
      t=4203862 START seq=4 cmd=0x55857c2f08e0 finishEv=0x558556abe600
      t=4529431 SUSPEND seq=4 cmd=0x55857c2f08e0 finishEv=0x558556abe600

FlashChip ch=15 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55856757cc10 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=6987263
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=520348 START seq=7 cmd=0x5585806a99e0 finishEv=0x558556b6dc60
      t=583368 FINISH seq=7 cmd=0x5585806a99e0 finishEv=0x558556b6dc60
      t=697879 START seq=8 cmd=0x5585806abfd0 finishEv=0x558556e5ce90
      t=1912879 FINISH seq=8 cmd=0x5585806abfd0 finishEv=0x558556e5ce90
      t=3138770 START seq=9 cmd=0x5585806abda0 finishEv=0x558556b81fc0
      t=3216790 FINISH seq=9 cmd=0x5585806abda0 finishEv=0x558556b81fc0
      t=3237631 START seq=10 cmd=0x55857c2f0480 finishEv=0x5585569bf9f0
      t=4452631 FINISH seq=10 cmd=0x55857c2f0480 finishEv=0x5585569bf9f0
      t=5772263 START seq=11 cmd=0x55856757cc10 finishEv=0x558556d4d3f0
      t=5822812 SUSPEND seq=11 cmd=0x55856757cc10 finishEv=0x558556d4d3f0

FlashChip ch=15 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5585806a9a30 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=4094471
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=78758 START seq=1 cmd=0x5585806a9cb0 finishEv=0x558556f4f8b0
      t=156778 FINISH seq=1 cmd=0x5585806a9cb0 finishEv=0x558556f4f8b0
      t=240858 START seq=2 cmd=0x5585806a9cb0 finishEv=0x55855699ce00
      t=318878 FINISH seq=2 cmd=0x5585806a9cb0 finishEv=0x55855699ce00
      t=428269 START seq=3 cmd=0x5585806abd00 finishEv=0x558556a0f430
      t=1643269 FINISH seq=3 cmd=0x5585806abd00 finishEv=0x558556a0f430
      t=2879471 START seq=4 cmd=0x5585806a9a30 finishEv=0x558556d7d110
      t=2879471 SUSPEND seq=4 cmd=0x5585806a9a30 finishEv=0x558556d7d110


### H1 PHY outstanding die dump (sim_time=99983334750)

unmatched_finish_events=0

FlashChip ch=0 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559ae34e5730 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3351253
    SuspendedCMD code=PROGRAM_MP DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x559ae35c9ad0 finishEv=0x559ad67f26a0
      t=585968 FINISH seq=1 cmd=0x559ae35c9ad0 finishEv=0x559ad67f26a0
      t=680578 START seq=2 cmd=0x559ae34e5730 finishEv=0x559abdba2100
      t=758598 FINISH seq=2 cmd=0x559ae34e5730 finishEv=0x559abdba2100
      t=2136253 START seq=3 cmd=0x559ae34e5730 finishEv=0x559abdb390a0
      t=2894926 SUSPEND seq=3 cmd=0x559ae34e5730 finishEv=0x559abdb390a0

FlashChip ch=0 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559abe419610 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=5869348
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=581788 START seq=7 cmd=0x559ae34ea770 finishEv=0x559abdcbbec0
      t=659808 FINISH seq=7 cmd=0x559ae34ea770 finishEv=0x559abdcbbec0
      t=789389 START seq=8 cmd=0x559ae34e5cf0 finishEv=0x559abdc9f040
      t=2004389 FINISH seq=8 cmd=0x559ae34e5cf0 finishEv=0x559abdc9f040
      t=2004679 START seq=9 cmd=0x559ae34e5cf0 finishEv=0x559abe073730
      t=2082699 FINISH seq=9 cmd=0x559ae34e5cf0 finishEv=0x559abe073730
      t=3428747 START seq=10 cmd=0x559abe419610 finishEv=0x559abe06dd70
      t=4643747 FINISH seq=10 cmd=0x559abe419610 finishEv=0x559abe06dd70
      t=4654348 START seq=11 cmd=0x559abe419610 finishEv=0x559abe0493e0
      t=4664588 SUSPEND seq=11 cmd=0x559abe419610 finishEv=0x559abe0493e0

FlashChip ch=1 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559ae350dbc0 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3350727
    SuspendedCMD code=PROGRAM_MP DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x559ae34e2de0 finishEv=0x559abdb50d70
      t=585968 FINISH seq=1 cmd=0x559ae34e2de0 finishEv=0x559abdb50d70
      t=711659 START seq=2 cmd=0x559ae350d990 finishEv=0x559abe0cea90
      t=789679 FINISH seq=2 cmd=0x559ae350d990 finishEv=0x559abe0cea90
      t=2135727 START seq=3 cmd=0x559ae350dbc0 finishEv=0x559abe03bed0
      t=3093877 SUSPEND seq=3 cmd=0x559ae350dbc0 finishEv=0x559abe03bed0

FlashChip ch=1 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559abea29e30 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=5807564
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=617268 START seq=7 cmd=0x559abe419530 finishEv=0x559abdfe86c0
      t=680288 FINISH seq=7 cmd=0x559abe419530 finishEv=0x559abdfe86c0
      t=701129 START seq=8 cmd=0x559ae34e90f0 finishEv=0x559abdd46a10
      t=1916129 FINISH seq=8 cmd=0x559ae34e90f0 finishEv=0x559abdd46a10
      t=3194552 START seq=9 cmd=0x559abea29e30 finishEv=0x559abdf18570
      t=3272572 FINISH seq=9 cmd=0x559abea29e30 finishEv=0x559abdf18570
      t=3293413 START seq=10 cmd=0x559abea29e30 finishEv=0x559abdbc3590
      t=4508413 FINISH seq=10 cmd=0x559abea29e30 finishEv=0x559abdbc3590
      t=4592564 START seq=11 cmd=0x559abea29e30 finishEv=0x559abddb4000
      t=4664588 SUSPEND seq=11 cmd=0x559abea29e30 finishEv=0x559abddb4000

FlashChip ch=2 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559ae34f16c0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2010520
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x559ae34e2b10 finishEv=0x559abdd5f280
      t=319598 FINISH seq=4 cmd=0x559ae34e2b10 finishEv=0x559abdd5f280
      t=340368 START seq=5 cmd=0x559ae34e2b10 finishEv=0x559abded0dc0
      t=403388 FINISH seq=5 cmd=0x559ae34e2b10 finishEv=0x559abded0dc0
      t=424158 START seq=6 cmd=0x559ae34e2de0 finishEv=0x559abdb59150
      t=487178 FINISH seq=6 cmd=0x559ae34e2de0 finishEv=0x559abdb59150
      t=606738 START seq=7 cmd=0x559ae350db70 finishEv=0x559abdba2100
      t=669758 FINISH seq=7 cmd=0x559ae350db70 finishEv=0x559abdba2100
      t=795520 START seq=8 cmd=0x559ae34f16c0 finishEv=0x559abdb38a40
      t=1654325 SUSPEND seq=8 cmd=0x559ae34f16c0 finishEv=0x559abdb38a40

FlashChip ch=2 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559ae35c98a0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=5854638
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x559abe419580 finishEv=0x559abdeb8a50
      t=670048 FINISH seq=7 cmd=0x559abe419580 finishEv=0x559abdeb8a50
      t=774679 START seq=8 cmd=0x559ae34e2a70 finishEv=0x559adc5aa420
      t=1989679 FINISH seq=8 cmd=0x559ae34e2a70 finishEv=0x559adc5aa420
      t=1989969 START seq=9 cmd=0x559ae34e2a70 finishEv=0x559abe07fd90
      t=2067989 FINISH seq=9 cmd=0x559ae34e2a70 finishEv=0x559abe07fd90
      t=3325487 START seq=10 cmd=0x559ae35c98a0 finishEv=0x559abdba6c30
      t=4540487 FINISH seq=10 cmd=0x559ae35c98a0 finishEv=0x559abdba6c30
      t=4639638 START seq=11 cmd=0x559ae35c98a0 finishEv=0x559abe090590
      t=4664588 SUSPEND seq=11 cmd=0x559ae35c98a0 finishEv=0x559abe090590

FlashChip ch=3 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559ae350d8f0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2019749
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x559ae350d990 finishEv=0x559abdd6c770
      t=319598 FINISH seq=4 cmd=0x559ae350d990 finishEv=0x559abdd6c770
      t=340368 START seq=5 cmd=0x559ae350d940 finishEv=0x559abdc3cb20
      t=403388 FINISH seq=5 cmd=0x559ae350d940 finishEv=0x559abdc3cb20
      t=424158 START seq=6 cmd=0x559abe419580 finishEv=0x559adc5aa420
      t=487178 FINISH seq=6 cmd=0x559abe419580 finishEv=0x559adc5aa420
      t=606738 START seq=7 cmd=0x559ae34f2010 finishEv=0x559abdfa4800
      t=684758 FINISH seq=7 cmd=0x559ae34f2010 finishEv=0x559abdfa4800
      t=804749 START seq=8 cmd=0x559ae350d8f0 finishEv=0x559abe066240
      t=1654325 SUSPEND seq=8 cmd=0x559ae350d8f0 finishEv=0x559abe066240

FlashChip ch=3 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559ae350da80 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=5890189
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x559ae34e2ac0 finishEv=0x559abdd950f0
      t=685048 FINISH seq=7 cmd=0x559ae34e2ac0 finishEv=0x559abdd950f0
      t=815350 START seq=8 cmd=0x559ae350da80 finishEv=0x559abe03bed0
      t=2030350 FINISH seq=8 cmd=0x559ae350da80 finishEv=0x559abe03bed0
      t=2030640 START seq=9 cmd=0x559ae350da80 finishEv=0x559abdd60a80
      t=2108660 FINISH seq=9 cmd=0x559ae350da80 finishEv=0x559abdd60a80
      t=3449588 START seq=10 cmd=0x559ae350da80 finishEv=0x559abdd973d0
      t=4664588 FINISH seq=10 cmd=0x559ae350da80 finishEv=0x559abdd973d0
      t=4675189 START seq=11 cmd=0x559ae350da80 finishEv=0x559abdbddc60
      t=4690644 SUSPEND seq=11 cmd=0x559ae350da80 finishEv=0x559abdbddc60

FlashChip ch=4 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559ae350db70 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=1983909
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x559ae350d9e0 finishEv=0x559abde40c00
      t=319598 FINISH seq=4 cmd=0x559ae350d9e0 finishEv=0x559abde40c00
      t=340368 START seq=5 cmd=0x559ae350d8a0 finishEv=0x559abdd42420
      t=403388 FINISH seq=5 cmd=0x559ae350d8a0 finishEv=0x559abdd42420
      t=424158 START seq=6 cmd=0x559ae34e2c50 finishEv=0x559abdd78dd0
      t=487178 FINISH seq=6 cmd=0x559ae34e2c50 finishEv=0x559abdd78dd0
      t=581498 START seq=7 cmd=0x559ae34e2a70 finishEv=0x559abe06dd70
      t=659518 FINISH seq=7 cmd=0x559ae34e2a70 finishEv=0x559abe06dd70
      t=768909 START seq=8 cmd=0x559ae350db70 finishEv=0x559abdd36710
      t=1654325 SUSPEND seq=8 cmd=0x559ae350db70 finishEv=0x559abdd36710

FlashChip ch=4 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559ae34e2a70 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=5869709
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=596788 START seq=7 cmd=0x559ae34e29d0 finishEv=0x559abded0dc0
      t=674808 FINISH seq=7 cmd=0x559ae34e29d0 finishEv=0x559abded0dc0
      t=789750 START seq=8 cmd=0x559ae34e5730 finishEv=0x559abdc4b810
      t=2004750 FINISH seq=8 cmd=0x559ae34e5730 finishEv=0x559abdc4b810
      t=2005040 START seq=9 cmd=0x559ae34e5730 finishEv=0x559abdec5f60
      t=2083060 FINISH seq=9 cmd=0x559ae34e5730 finishEv=0x559abdec5f60
      t=3429108 START seq=10 cmd=0x559ae34e2a70 finishEv=0x559abdfbe350
      t=4644108 FINISH seq=10 cmd=0x559ae34e2a70 finishEv=0x559abdfbe350
      t=4654709 START seq=11 cmd=0x559ae34e2a70 finishEv=0x559abdd36710
      t=4690644 SUSPEND seq=11 cmd=0x559ae34e2a70 finishEv=0x559abdd36710

FlashChip ch=5 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559ae35c9ad0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2004389
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x559ae350da30 finishEv=0x559abdd0ba50
      t=319598 FINISH seq=4 cmd=0x559ae350da30 finishEv=0x559abdd0ba50
      t=340368 START seq=5 cmd=0x559ae350d8f0 finishEv=0x559abdc8b840
      t=403388 FINISH seq=5 cmd=0x559ae350d8f0 finishEv=0x559abdc8b840
      t=424158 START seq=6 cmd=0x559ae34e2b60 finishEv=0x559abdd1cbe0
      t=487178 FINISH seq=6 cmd=0x559ae34e2b60 finishEv=0x559abdd1cbe0
      t=606738 START seq=7 cmd=0x559ae34e2b10 finishEv=0x559adc5aa420
      t=684758 FINISH seq=7 cmd=0x559ae34e2b10 finishEv=0x559adc5aa420
      t=789389 START seq=8 cmd=0x559ae35c9ad0 finishEv=0x559abdfe6ec0
      t=1654325 SUSPEND seq=8 cmd=0x559ae35c9ad0 finishEv=0x559abdfe6ec0

FlashChip ch=5 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559ae34e5cf0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=5890189
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x559ae34e5cf0 finishEv=0x559abdf6de30
      t=685048 FINISH seq=7 cmd=0x559ae34e5cf0 finishEv=0x559abdf6de30
      t=810230 START seq=8 cmd=0x559ae350dbc0 finishEv=0x559abdf879a0
      t=2025230 FINISH seq=8 cmd=0x559ae350dbc0 finishEv=0x559abdf879a0
      t=2025520 START seq=9 cmd=0x559ae350dbc0 finishEv=0x559abdfbe350
      t=2103540 FINISH seq=9 cmd=0x559ae350dbc0 finishEv=0x559abdfbe350
      t=3449588 START seq=10 cmd=0x559ae34e5cf0 finishEv=0x559abe02f870
      t=4664588 FINISH seq=10 cmd=0x559ae34e5cf0 finishEv=0x559abe02f870
      t=4675189 START seq=11 cmd=0x559ae34e5cf0 finishEv=0x559abdc85510
      t=5508228 SUSPEND seq=11 cmd=0x559ae34e5cf0 finishEv=0x559abdc85510

FlashChip ch=6 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559ae350d9e0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=1998909
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x559ae350da80 finishEv=0x559abddfcbd0
      t=319598 FINISH seq=4 cmd=0x559ae350da80 finishEv=0x559abddfcbd0
      t=340368 START seq=5 cmd=0x559ae350d850 finishEv=0x559abe0cea90
      t=403388 FINISH seq=5 cmd=0x559ae350d850 finishEv=0x559abe0cea90
      t=424158 START seq=6 cmd=0x559ae34e2cf0 finishEv=0x559abe00d050
      t=487178 FINISH seq=6 cmd=0x559ae34e2cf0 finishEv=0x559abe00d050
      t=596498 START seq=7 cmd=0x559ae35c9ad0 finishEv=0x559abdf0d110
      t=674518 FINISH seq=7 cmd=0x559ae35c9ad0 finishEv=0x559abdf0d110
      t=783909 START seq=8 cmd=0x559ae350d9e0 finishEv=0x559abdb50d70
      t=1654325 SUSPEND seq=8 cmd=0x559ae350d9e0 finishEv=0x559abdb50d70

FlashChip ch=6 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559ae34e2a20 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=5834158
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=581788 START seq=7 cmd=0x559ae34e2b60 finishEv=0x559abdc9f040
      t=659808 FINISH seq=7 cmd=0x559ae34e2b60 finishEv=0x559abdc9f040
      t=754199 START seq=8 cmd=0x559ae34e2a20 finishEv=0x559abdf43ae0
      t=1969199 FINISH seq=8 cmd=0x559ae34e2a20 finishEv=0x559abdf43ae0
      t=3206146 START seq=9 cmd=0x559ae34e2a20 finishEv=0x559abdd89690
      t=3284166 FINISH seq=9 cmd=0x559ae34e2a20 finishEv=0x559abdd89690
      t=3305007 START seq=10 cmd=0x559ae34e2a20 finishEv=0x559abdd46a10
      t=4520007 FINISH seq=10 cmd=0x559ae34e2a20 finishEv=0x559abdd46a10
      t=4619158 START seq=11 cmd=0x559ae34e2a20 finishEv=0x559abdc30b80
      t=5508228 SUSPEND seq=11 cmd=0x559ae34e2a20 finishEv=0x559abdc30b80

FlashChip ch=7 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559ae34e2ac0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2009509
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x559ae350dad0 finishEv=0x559abdc99310
      t=319598 FINISH seq=4 cmd=0x559ae350dad0 finishEv=0x559abdc99310
      t=340368 START seq=5 cmd=0x559ae34e2ca0 finishEv=0x559abdc56070
      t=403388 FINISH seq=5 cmd=0x559ae34e2ca0 finishEv=0x559abdc56070
      t=424158 START seq=6 cmd=0x559ae350da80 finishEv=0x559abde89bd0
      t=487178 FINISH seq=6 cmd=0x559ae350da80 finishEv=0x559abde89bd0
      t=611858 START seq=7 cmd=0x559ae34e2cf0 finishEv=0x559abdd46a10
      t=689878 FINISH seq=7 cmd=0x559ae34e2cf0 finishEv=0x559abdd46a10
      t=794509 START seq=8 cmd=0x559ae34e2ac0 finishEv=0x559abe0b6760
      t=1654325 SUSPEND seq=8 cmd=0x559ae34e2ac0 finishEv=0x559abe0b6760

FlashChip ch=7 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559ae34e9370 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=5890189
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=612148 START seq=7 cmd=0x559ae34f16c0 finishEv=0x559abdf43ae0
      t=690168 FINISH seq=7 cmd=0x559ae34f16c0 finishEv=0x559abdf43ae0
      t=815350 START seq=8 cmd=0x559ae34f2010 finishEv=0x559abdf18570
      t=2030350 FINISH seq=8 cmd=0x559ae34f2010 finishEv=0x559abdf18570
      t=2030640 START seq=9 cmd=0x559ae34f2010 finishEv=0x559abdf879a0
      t=2108660 FINISH seq=9 cmd=0x559ae34f2010 finishEv=0x559abdf879a0
      t=3449588 START seq=10 cmd=0x559ae34e9370 finishEv=0x559abdc06210
      t=4664588 FINISH seq=10 cmd=0x559ae34e9370 finishEv=0x559abdc06210
      t=4675189 START seq=11 cmd=0x559ae34e9370 finishEv=0x559abe07fd90
      t=5728115 SUSPEND seq=11 cmd=0x559ae34e9370 finishEv=0x559abe07fd90

FlashChip ch=8 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559ae34e9000 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x559ae34e91e0 finishEv=0x559abdd59010
      t=319598 FINISH seq=4 cmd=0x559ae34e91e0 finishEv=0x559abdd59010
      t=340368 START seq=5 cmd=0x559ae35c99e0 finishEv=0x559abdd5f280
      t=403388 FINISH seq=5 cmd=0x559ae35c99e0 finishEv=0x559abdd5f280
      t=424158 START seq=6 cmd=0x559ae350dad0 finishEv=0x559abded0dc0
      t=487178 FINISH seq=6 cmd=0x559ae350dad0 finishEv=0x559abded0dc0
      t=606738 START seq=7 cmd=0x559ae350da80 finishEv=0x559abe00d050
      t=684758 FINISH seq=7 cmd=0x559ae350da80 finishEv=0x559abe00d050
      t=814629 START seq=8 cmd=0x559ae34e9000 finishEv=0x559abdc929e0
      t=1669325 SUSPEND seq=8 cmd=0x559ae34e9000 finishEv=0x559abdc929e0

FlashChip ch=9 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559ae350da30 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=1979149
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x559ae35d4910 finishEv=0x559abdb59150
      t=319598 FINISH seq=4 cmd=0x559ae35d4910 finishEv=0x559abdb59150
      t=340368 START seq=5 cmd=0x559ae35c9a30 finishEv=0x559abdd6c770
      t=403388 FINISH seq=5 cmd=0x559ae35c9a30 finishEv=0x559abdd6c770
      t=424158 START seq=6 cmd=0x559ae34e91e0 finishEv=0x559abdc3cb20
      t=487178 FINISH seq=6 cmd=0x559ae34e91e0 finishEv=0x559abdc3cb20
      t=606738 START seq=7 cmd=0x559ae350dad0 finishEv=0x559ad67f26a0
      t=669758 FINISH seq=7 cmd=0x559ae350dad0 finishEv=0x559ad67f26a0
      t=764149 START seq=8 cmd=0x559ae350da30 finishEv=0x559abdfe86c0
      t=1669325 SUSPEND seq=8 cmd=0x559ae350da30 finishEv=0x559abdfe86c0

FlashChip ch=10 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559ae34e2ca0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2015280
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x559ae350dbc0 finishEv=0x559abdd42420
      t=319598 FINISH seq=4 cmd=0x559ae350dbc0 finishEv=0x559abdd42420
      t=340368 START seq=5 cmd=0x559ae35c9a80 finishEv=0x559abdb89dd0
      t=403388 FINISH seq=5 cmd=0x559ae35c9a80 finishEv=0x559abdb89dd0
      t=424158 START seq=6 cmd=0x559ae35d4910 finishEv=0x559abdd42420
      t=487178 FINISH seq=6 cmd=0x559ae35d4910 finishEv=0x559abdd42420
      t=606738 START seq=7 cmd=0x559ae34e91e0 finishEv=0x559abdb50d70
      t=684758 FINISH seq=7 cmd=0x559ae34e91e0 finishEv=0x559abdb50d70
      t=800280 START seq=8 cmd=0x559ae34e2ca0 finishEv=0x559abdc68670
      t=1868276 SUSPEND seq=8 cmd=0x559ae34e2ca0 finishEv=0x559abdc68670

FlashChip ch=11 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559ae34e8f60 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8389797
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=664568 START seq=2 cmd=0x559ae34e2a20 finishEv=0x559abe012a10
      t=727588 FINISH seq=2 cmd=0x559ae34e2a20 finishEv=0x559abe012a10
      t=2079477 START seq=3 cmd=0x559abe419610 finishEv=0x559abdfb1cf0
      t=3294477 FINISH seq=3 cmd=0x559abe419610 finishEv=0x559abdfb1cf0
      t=3315703 START seq=4 cmd=0x559abe419610 finishEv=0x559abdf43ae0
      t=3393723 FINISH seq=4 cmd=0x559abe419610 finishEv=0x559abdf43ae0
      t=4728715 START seq=5 cmd=0x559ae358b210 finishEv=0x559abdbee480
      t=5943715 FINISH seq=5 cmd=0x559ae358b210 finishEv=0x559abdbee480
      t=7174797 START seq=6 cmd=0x559ae34e8f60 finishEv=0x559abdc5b7a0
      t=7174797 SUSPEND seq=6 cmd=0x559ae34e8f60 finishEv=0x559abdc5b7a0

FlashChip ch=12 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559ae3511bc0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=4209077
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=167308 START seq=1 cmd=0x559ae34e2b60 finishEv=0x559abe07d990
      t=245328 FINISH seq=1 cmd=0x559ae34e2b60 finishEv=0x559abe07d990
      t=344408 START seq=2 cmd=0x559ae350db20 finishEv=0x559abdb59150
      t=422428 FINISH seq=2 cmd=0x559ae350db20 finishEv=0x559abdb59150
      t=1679926 START seq=3 cmd=0x559ae3511bc0 finishEv=0x559abdd6c770
      t=2894926 FINISH seq=3 cmd=0x559ae3511bc0 finishEv=0x559abdd6c770
      t=2994077 START seq=4 cmd=0x559ae3511bc0 finishEv=0x559abdc9f040
      t=3365437 SUSPEND seq=4 cmd=0x559ae3511bc0 finishEv=0x559abdc9f040

FlashChip ch=13 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559ae350d940 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=4194077
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=167308 START seq=1 cmd=0x559ae34e2d90 finishEv=0x559abdc8b840
      t=230328 FINISH seq=1 cmd=0x559ae34e2d90 finishEv=0x559abdc8b840
      t=329408 START seq=2 cmd=0x559ae34e29d0 finishEv=0x559ad79a7e20
      t=407428 FINISH seq=2 cmd=0x559ae34e29d0 finishEv=0x559ad79a7e20
      t=1664926 START seq=3 cmd=0x559ae350d940 finishEv=0x559abdba2100
      t=2879926 FINISH seq=3 cmd=0x559ae350d940 finishEv=0x559abdba2100
      t=2979077 START seq=4 cmd=0x559ae350d940 finishEv=0x559abdd6c770
      t=3365437 SUSPEND seq=4 cmd=0x559ae350d940 finishEv=0x559abdd6c770


### H1 PHY outstanding die dump (sim_time=99983334750)

unmatched_finish_events=0

FlashChip ch=3 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x563f6d0ef0e0 CommandFinishEvent=0 LiveFinishSequence=853 Expected_finish_time=25447604455
    SuspendedCMD code=ERASE DieFinishSequence=853
    last 10 phy events (oldest first):
      t=25432712432 START seq=849 cmd=0x563f6d0ef0e0 finishEv=0x563f47aabb80
      t=25433927432 FINISH seq=849 cmd=0x563f6d0ef0e0 finishEv=0x563f47aabb80
      t=25433938033 START seq=850 cmd=0x563f6d0ef0e0 finishEv=0x563f47c674a0
      t=25435153033 FINISH seq=850 cmd=0x563f6d0ef0e0 finishEv=0x563f47c674a0
      t=25435163634 START seq=851 cmd=0x563f6d0ef0e0 finishEv=0x563f47b67ef0
      t=25436378634 FINISH seq=851 cmd=0x563f6d0ef0e0 finishEv=0x563f47b67ef0
      t=25436389235 START seq=852 cmd=0x563f6d0ef0e0 finishEv=0x563f47c674a0
      t=25437604235 FINISH seq=852 cmd=0x563f6d0ef0e0 finishEv=0x563f47c674a0
      t=25437604455 START seq=853 cmd=0x563f6d0ef0e0 finishEv=0x563f47b67ef0
      t=25437604455 SUSPEND seq=853 cmd=0x563f6d0ef0e0 finishEv=0x563f47b67ef0

FlashChip ch=6 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x563f6d0f6380 CommandFinishEvent=0 LiveFinishSequence=980 Expected_finish_time=25552739949
    SuspendedCMD code=ERASE DieFinishSequence=980
    last 10 phy events (oldest first):
      t=25537847926 START seq=976 cmd=0x563f47d1c8b0 finishEv=0x563f479b5290
      t=25539062926 FINISH seq=976 cmd=0x563f47d1c8b0 finishEv=0x563f479b5290
      t=25539073527 START seq=977 cmd=0x563f6d0f6380 finishEv=0x563f47ca9670
      t=25540288527 FINISH seq=977 cmd=0x563f6d0f6380 finishEv=0x563f47ca9670
      t=25540299128 START seq=978 cmd=0x563f6d0f6380 finishEv=0x563f479b5290
      t=25541514128 FINISH seq=978 cmd=0x563f6d0f6380 finishEv=0x563f479b5290
      t=25541524729 START seq=979 cmd=0x563f6d0f6380 finishEv=0x563f47ca9670
      t=25542739729 FINISH seq=979 cmd=0x563f6d0f6380 finishEv=0x563f47ca9670
      t=25542739949 START seq=980 cmd=0x563f6d0f6380 finishEv=0x563f479b5290
      t=25542739949 SUSPEND seq=980 cmd=0x563f6d0f6380 finishEv=0x563f479b5290

FlashChip ch=11 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x563f6d0f63d0 CommandFinishEvent=0 LiveFinishSequence=1009 Expected_finish_time=25805720009
    SuspendedCMD code=ERASE DieFinishSequence=1009
    last 10 phy events (oldest first):
      t=25790827986 START seq=1005 cmd=0x563f47d1b7c0 finishEv=0x563f4782b4e0
      t=25792042986 FINISH seq=1005 cmd=0x563f47d1b7c0 finishEv=0x563f4782b4e0
      t=25792053587 START seq=1006 cmd=0x563f6d0f63d0 finishEv=0x563f479ba060
      t=25793268587 FINISH seq=1006 cmd=0x563f6d0f63d0 finishEv=0x563f479ba060
      t=25793279188 START seq=1007 cmd=0x563f6d0f63d0 finishEv=0x563f4782b4e0
      t=25794494188 FINISH seq=1007 cmd=0x563f6d0f63d0 finishEv=0x563f4782b4e0
      t=25794504789 START seq=1008 cmd=0x563f6d0f63d0 finishEv=0x563f479ba060
      t=25795719789 FINISH seq=1008 cmd=0x563f6d0f63d0 finishEv=0x563f479ba060
      t=25795720009 START seq=1009 cmd=0x563f6d0f63d0 finishEv=0x563f4782b4e0
      t=25795720009 SUSPEND seq=1009 cmd=0x563f6d0f63d0 finishEv=0x563f4782b4e0

FlashChip ch=12 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x563f6d0f6860 CommandFinishEvent=0 LiveFinishSequence=991 Expected_finish_time=25547510053
    SuspendedCMD code=ERASE DieFinishSequence=991
    last 10 phy events (oldest first):
      t=25532618030 START seq=987 cmd=0x563f47d1c8b0 finishEv=0x563f478ee180
      t=25533833030 FINISH seq=987 cmd=0x563f47d1c8b0 finishEv=0x563f478ee180
      t=25533843631 START seq=988 cmd=0x563f47d1c8b0 finishEv=0x563f47bb70d0
      t=25535058631 FINISH seq=988 cmd=0x563f47d1c8b0 finishEv=0x563f47bb70d0
      t=25535069232 START seq=989 cmd=0x563f47d1c8b0 finishEv=0x563f478ee180
      t=25536284232 FINISH seq=989 cmd=0x563f47d1c8b0 finishEv=0x563f478ee180
      t=25536294833 START seq=990 cmd=0x563f6d0f6860 finishEv=0x563f47bb70d0
      t=25537509833 FINISH seq=990 cmd=0x563f6d0f6860 finishEv=0x563f47bb70d0
      t=25537510053 START seq=991 cmd=0x563f6d0f6860 finishEv=0x563f478ee180
      t=25537510053 SUSPEND seq=991 cmd=0x563f6d0f6860 finishEv=0x563f478ee180

FlashChip ch=15 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x563f47d20cf0 CommandFinishEvent=0 LiveFinishSequence=982 Expected_finish_time=25572048438
    SuspendedCMD code=ERASE DieFinishSequence=982
    last 10 phy events (oldest first):
      t=25557156415 START seq=978 cmd=0x563f47d1c8b0 finishEv=0x563f47d04840
      t=25558371415 FINISH seq=978 cmd=0x563f47d1c8b0 finishEv=0x563f47d04840
      t=25558382016 START seq=979 cmd=0x563f47d20cf0 finishEv=0x563f47cc0de0
      t=25559597016 FINISH seq=979 cmd=0x563f47d20cf0 finishEv=0x563f47cc0de0
      t=25559607617 START seq=980 cmd=0x563f47d20cf0 finishEv=0x563f47d04840
      t=25560822617 FINISH seq=980 cmd=0x563f47d20cf0 finishEv=0x563f47d04840
      t=25560833218 START seq=981 cmd=0x563f47d20cf0 finishEv=0x563f47cc0de0
      t=25562048218 FINISH seq=981 cmd=0x563f47d20cf0 finishEv=0x563f47cc0de0
      t=25562048438 START seq=982 cmd=0x563f47d20cf0 finishEv=0x563f47d04840
      t=25562048438 SUSPEND seq=982 cmd=0x563f47d20cf0 finishEv=0x563f47d04840

FlashChip ch=15 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x563f47d205d0 CommandFinishEvent=0 LiveFinishSequence=1027 Expected_finish_time=25817094544
    SuspendedCMD code=ERASE DieFinishSequence=1027
    last 10 phy events (oldest first):
      t=25802202521 START seq=1023 cmd=0x563f47d1b7c0 finishEv=0x563f478c1fb0
      t=25803417521 FINISH seq=1023 cmd=0x563f47d1b7c0 finishEv=0x563f478c1fb0
      t=25803428122 START seq=1024 cmd=0x563f47d205d0 finishEv=0x563f47aa1ce0
      t=25804643122 FINISH seq=1024 cmd=0x563f47d205d0 finishEv=0x563f47aa1ce0
      t=25804653723 START seq=1025 cmd=0x563f47d205d0 finishEv=0x563f478c1fb0
      t=25805868723 FINISH seq=1025 cmd=0x563f47d205d0 finishEv=0x563f478c1fb0
      t=25805879324 START seq=1026 cmd=0x563f47d205d0 finishEv=0x563f47aa1ce0
      t=25807094324 FINISH seq=1026 cmd=0x563f47d205d0 finishEv=0x563f47aa1ce0
      t=25807094544 START seq=1027 cmd=0x563f47d205d0 finishEv=0x563f478c1fb0
      t=25807094544 SUSPEND seq=1027 cmd=0x563f47d205d0 finishEv=0x563f478c1fb0


### H1 PHY outstanding die dump (sim_time=8600000001000)

unmatched_finish_events=0

FlashChip ch=0 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55993121fbd0 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3308590
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x559931219340 finishEv=0x5599076137b0
      t=585968 FINISH seq=1 cmd=0x559931219340 finishEv=0x5599076137b0
      t=680288 START seq=2 cmd=0x55993121fbd0 finishEv=0x55992028fa40
      t=758308 FINISH seq=2 cmd=0x55993121fbd0 finishEv=0x55992028fa40
      t=2093590 START seq=3 cmd=0x55993121fbd0 finishEv=0x5599077f1b00
      t=2883870 SUSPEND seq=3 cmd=0x55993121fbd0 finishEv=0x5599077f1b00

FlashChip ch=0 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55993121e020 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8383695
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=695578 START seq=2 cmd=0x55993121df30 finishEv=0x559907697170
      t=773598 FINISH seq=2 cmd=0x55993121df30 finishEv=0x559907697170
      t=2104191 START seq=3 cmd=0x55992ce6e5d0 finishEv=0x5599079f35e0
      t=3319191 FINISH seq=3 cmd=0x55992ce6e5d0 finishEv=0x5599079f35e0
      t=4545082 START seq=4 cmd=0x55993121de90 finishEv=0x559907679090
      t=4608102 FINISH seq=4 cmd=0x55993121de90 finishEv=0x559907679090
      t=4628943 START seq=5 cmd=0x55993121ddf0 finishEv=0x559907adda50
      t=5843943 FINISH seq=5 cmd=0x55993121ddf0 finishEv=0x559907adda50
      t=7168695 START seq=6 cmd=0x55993121e020 finishEv=0x5599079cee90
      t=7208284 SUSPEND seq=6 cmd=0x55993121e020 finishEv=0x5599079cee90

FlashChip ch=1 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559931219340 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3329431
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x55993121fbd0 finishEv=0x5599078e3560
      t=585968 FINISH seq=1 cmd=0x55993121fbd0 finishEv=0x5599078e3560
      t=695288 START seq=2 cmd=0x55993121fb80 finishEv=0x559907630600
      t=773308 FINISH seq=2 cmd=0x55993121fb80 finishEv=0x559907630600
      t=2114431 START seq=3 cmd=0x559931219340 finishEv=0x55990785e550
      t=3138480 SUSPEND seq=3 cmd=0x559931219340 finishEv=0x55990785e550

FlashChip ch=1 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55992ce76f60 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8406919
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=680578 START seq=2 cmd=0x559931219340 finishEv=0x5599077d3d00
      t=758598 FINISH seq=2 cmd=0x559931219340 finishEv=0x5599077d3d00
      t=2005040 START seq=3 cmd=0x55993121e070 finishEv=0x5599078bf330
      t=3220040 FINISH seq=3 cmd=0x55993121e070 finishEv=0x5599078bf330
      t=4553306 START seq=4 cmd=0x55993121df30 finishEv=0x5599076af4a0
      t=4631326 FINISH seq=4 cmd=0x55993121df30 finishEv=0x5599076af4a0
      t=4652167 START seq=5 cmd=0x55993121dfd0 finishEv=0x5599078bf330
      t=5867167 FINISH seq=5 cmd=0x55993121dfd0 finishEv=0x5599078bf330
      t=7191919 START seq=6 cmd=0x55992ce76f60 finishEv=0x5599078e3560
      t=7208284 SUSPEND seq=6 cmd=0x55992ce76f60 finishEv=0x5599078e3560

FlashChip ch=2 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55992ce84db0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55993121b800 finishEv=0x55990751b100
      t=319598 FINISH seq=4 cmd=0x55993121b800 finishEv=0x55990751b100
      t=340368 START seq=5 cmd=0x55993121b800 finishEv=0x5599075a4e10
      t=403388 FINISH seq=5 cmd=0x55993121b800 finishEv=0x5599075a4e10
      t=424158 START seq=6 cmd=0x55993121fbd0 finishEv=0x559907722a40
      t=487178 FINISH seq=6 cmd=0x55993121fbd0 finishEv=0x559907722a40
      t=606738 START seq=7 cmd=0x55992ce6e5d0 finishEv=0x559907679090
      t=684758 FINISH seq=7 cmd=0x55992ce6e5d0 finishEv=0x559907679090
      t=814629 START seq=8 cmd=0x55992ce84db0 finishEv=0x5599079b0cd0
      t=1643269 SUSPEND seq=8 cmd=0x55992ce84db0 finishEv=0x5599079b0cd0

FlashChip ch=3 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55993121bc60 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2034749
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55993121fbd0 finishEv=0x55990786fe60
      t=319598 FINISH seq=4 cmd=0x55993121fbd0 finishEv=0x55990786fe60
      t=340368 START seq=5 cmd=0x55993121dd00 finishEv=0x55990787c810
      t=403388 FINISH seq=5 cmd=0x55993121dd00 finishEv=0x55990787c810
      t=424158 START seq=6 cmd=0x55993121fb30 finishEv=0x559907a54360
      t=487178 FINISH seq=6 cmd=0x55993121fb30 finishEv=0x559907a54360
      t=606738 START seq=7 cmd=0x55992ce6b420 finishEv=0x559907a480c0
      t=684758 FINISH seq=7 cmd=0x55992ce6b420 finishEv=0x559907a480c0
      t=819749 START seq=8 cmd=0x55993121bc60 finishEv=0x559907a91350
      t=1648749 SUSPEND seq=8 cmd=0x55993121bc60 finishEv=0x559907a91350

FlashChip ch=4 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55992ce704d0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55993121b8f0 finishEv=0x55990771d3c0
      t=319598 FINISH seq=4 cmd=0x55993121b8f0 finishEv=0x55990771d3c0
      t=340368 START seq=5 cmd=0x55993121dd50 finishEv=0x5599075155b0
      t=403388 FINISH seq=5 cmd=0x55993121dd50 finishEv=0x5599075155b0
      t=424158 START seq=6 cmd=0x55993121ba80 finishEv=0x5599077bb9d0
      t=487178 FINISH seq=6 cmd=0x55993121ba80 finishEv=0x5599077bb9d0
      t=606738 START seq=7 cmd=0x55993121bc60 finishEv=0x5599288ae550
      t=684758 FINISH seq=7 cmd=0x55993121bc60 finishEv=0x5599288ae550
      t=814629 START seq=8 cmd=0x55992ce704d0 finishEv=0x5599075d5550
      t=1653509 SUSPEND seq=8 cmd=0x55992ce704d0 finishEv=0x5599075d5550

FlashChip ch=4 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55992ce6b420 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10973637
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=3354671 START seq=4 cmd=0x55993121df80 finishEv=0x559907968260
      t=3432691 FINISH seq=4 cmd=0x55993121df80 finishEv=0x559907968260
      t=4679133 START seq=5 cmd=0x55993121bc10 finishEv=0x55990769cea0
      t=5894133 FINISH seq=5 cmd=0x55993121bc10 finishEv=0x55990769cea0
      t=7218885 START seq=6 cmd=0x55992ce6b420 finishEv=0x5599078b1fe0
      t=8433885 FINISH seq=6 cmd=0x55992ce6b420 finishEv=0x5599078b1fe0
      t=8434175 START seq=7 cmd=0x55992ce6b420 finishEv=0x5599077fd7d0
      t=8512195 FINISH seq=7 cmd=0x55992ce6b420 finishEv=0x5599077fd7d0
      t=9758637 START seq=8 cmd=0x55992ce6b420 finishEv=0x559907684b50
      t=9870403 SUSPEND seq=8 cmd=0x55992ce6b420 finishEv=0x559907684b50

FlashChip ch=5 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55993121dee0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2004389
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55993121de40 finishEv=0x559907581430
      t=319598 FINISH seq=4 cmd=0x55993121de40 finishEv=0x559907581430
      t=340368 START seq=5 cmd=0x55993121dda0 finishEv=0x55990750ee00
      t=403388 FINISH seq=5 cmd=0x55993121dda0 finishEv=0x55990750ee00
      t=424158 START seq=6 cmd=0x55992ce704d0 finishEv=0x5599078e98f0
      t=487178 FINISH seq=6 cmd=0x55992ce704d0 finishEv=0x5599078e98f0
      t=581498 START seq=7 cmd=0x55993121dfd0 finishEv=0x5599075ed8e0
      t=659518 FINISH seq=7 cmd=0x55993121dfd0 finishEv=0x5599075ed8e0
      t=789389 START seq=8 cmd=0x55993121dee0 finishEv=0x559907986380
      t=1658269 SUSPEND seq=8 cmd=0x55993121dee0 finishEv=0x559907986380

FlashChip ch=5 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55993121b990 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10933397
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4555032 START seq=4 cmd=0x55993121b800 finishEv=0x55990766c760
      t=4618052 FINISH seq=4 cmd=0x55993121b800 finishEv=0x55990766c760
      t=4638893 START seq=5 cmd=0x55992ce624d0 finishEv=0x55990787c810
      t=5853893 FINISH seq=5 cmd=0x55992ce624d0 finishEv=0x55990787c810
      t=7178645 START seq=6 cmd=0x55993121b990 finishEv=0x5599079ecf50
      t=8393645 FINISH seq=6 cmd=0x55993121b990 finishEv=0x5599079ecf50
      t=9619536 START seq=7 cmd=0x55993121b990 finishEv=0x5599079ecf50
      t=9697556 FINISH seq=7 cmd=0x55993121b990 finishEv=0x5599079ecf50
      t=9718397 START seq=8 cmd=0x55993121b990 finishEv=0x5599077f0120
      t=9870403 SUSPEND seq=8 cmd=0x55993121b990 finishEv=0x5599077f0120

FlashChip ch=6 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55993121ba80 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2025520
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55993121de90 finishEv=0x559907ac18b0
      t=319598 FINISH seq=4 cmd=0x55993121de90 finishEv=0x559907ac18b0
      t=340368 START seq=5 cmd=0x55993121fa90 finishEv=0x55990770a670
      t=403388 FINISH seq=5 cmd=0x55993121fa90 finishEv=0x55990770a670
      t=424158 START seq=6 cmd=0x55993121dcb0 finishEv=0x559907aa7700
      t=487178 FINISH seq=6 cmd=0x55993121dcb0 finishEv=0x559907aa7700
      t=606738 START seq=7 cmd=0x55992ce704d0 finishEv=0x5599076f7fb0
      t=684758 FINISH seq=7 cmd=0x55992ce704d0 finishEv=0x5599076f7fb0
      t=810520 START seq=8 cmd=0x55993121ba80 finishEv=0x559907a480c0
      t=1912879 SUSPEND seq=8 cmd=0x55993121ba80 finishEv=0x559907a480c0

FlashChip ch=6 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55993121de90 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7077768
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x55993121b800 finishEv=0x5599076dfc60
      t=685048 FINISH seq=7 cmd=0x55993121b800 finishEv=0x5599076dfc60
      t=789679 START seq=8 cmd=0x55993121de90 finishEv=0x559907696b70
      t=2004679 FINISH seq=8 cmd=0x55993121de90 finishEv=0x559907696b70
      t=3239155 START seq=9 cmd=0x55993121ddf0 finishEv=0x559907adda50
      t=3302175 FINISH seq=9 cmd=0x55993121ddf0 finishEv=0x559907adda50
      t=3323016 START seq=10 cmd=0x55992ce624d0 finishEv=0x55990750ee00
      t=4538016 FINISH seq=10 cmd=0x55992ce624d0 finishEv=0x55990750ee00
      t=5862768 START seq=11 cmd=0x55993121de90 finishEv=0x5599076af4a0
      t=5862768 SUSPEND seq=11 cmd=0x55993121de90 finishEv=0x5599076af4a0

FlashChip ch=7 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55992ce623e0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7044233
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=597438 START seq=7 cmd=0x55993121e070 finishEv=0x559907a78740
      t=660458 FINISH seq=7 cmd=0x55993121e070 finishEv=0x559907a78740
      t=769849 START seq=8 cmd=0x55993121b850 finishEv=0x55990787c510
      t=1984849 FINISH seq=8 cmd=0x55993121b850 finishEv=0x55990787c510
      t=3205620 START seq=9 cmd=0x55993121e020 finishEv=0x55990770bf30
      t=3283640 FINISH seq=9 cmd=0x55993121e020 finishEv=0x55990770bf30
      t=3304481 START seq=10 cmd=0x55992ce62930 finishEv=0x5599078effb0
      t=4519481 FINISH seq=10 cmd=0x55992ce62930 finishEv=0x5599078effb0
      t=5829233 START seq=11 cmd=0x55992ce623e0 finishEv=0x55990788e090
      t=5858582 SUSPEND seq=11 cmd=0x55992ce623e0 finishEv=0x55990788e090

FlashChip ch=8 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55992ce6e5d0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7054183
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x55993121bc10 finishEv=0x559907a90ab0
      t=670048 FINISH seq=7 cmd=0x55993121bc10 finishEv=0x559907a90ab0
      t=774679 START seq=8 cmd=0x55993121e070 finishEv=0x55990770bf30
      t=1989679 FINISH seq=8 cmd=0x55993121e070 finishEv=0x55990770bf30
      t=3215570 START seq=9 cmd=0x55992ce624d0 finishEv=0x559907679090
      t=3293590 FINISH seq=9 cmd=0x55992ce624d0 finishEv=0x559907679090
      t=3314431 START seq=10 cmd=0x55993121e020 finishEv=0x559907adda50
      t=4529431 FINISH seq=10 cmd=0x55993121e020 finishEv=0x559907adda50
      t=5839183 START seq=11 cmd=0x55992ce6e5d0 finishEv=0x5599076cd600
      t=5865657 SUSPEND seq=11 cmd=0x55992ce6e5d0 finishEv=0x5599076cd600

FlashChip ch=9 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55993121dda0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7069254
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=596788 START seq=7 cmd=0x55993121dee0 finishEv=0x5599078effb0
      t=674808 FINISH seq=7 cmd=0x55993121dee0 finishEv=0x5599078effb0
      t=784199 START seq=8 cmd=0x55993121ddf0 finishEv=0x559907679090
      t=1999199 FINISH seq=8 cmd=0x55993121ddf0 finishEv=0x559907679090
      t=3225090 START seq=9 cmd=0x55992ce76f60 finishEv=0x559907998a00
      t=3303110 FINISH seq=9 cmd=0x55992ce76f60 finishEv=0x559907998a00
      t=3323951 START seq=10 cmd=0x55993121ddf0 finishEv=0x559907528150
      t=4538951 FINISH seq=10 cmd=0x55993121ddf0 finishEv=0x559907528150
      t=5854254 START seq=11 cmd=0x55993121dda0 finishEv=0x559907697170
      t=5867167 SUSPEND seq=11 cmd=0x55993121dda0 finishEv=0x559907697170

FlashChip ch=10 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55993121dcb0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8404175
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=705528 START seq=2 cmd=0x55992ce84db0 finishEv=0x55990785e550
      t=783548 FINISH seq=2 cmd=0x55992ce84db0 finishEv=0x55990785e550
      t=2109671 START seq=3 cmd=0x55993121df30 finishEv=0x559907696b70
      t=3324671 FINISH seq=3 cmd=0x55993121df30 finishEv=0x559907696b70
      t=3329721 START seq=4 cmd=0x55993121bcb0 finishEv=0x5599078bf3f0
      t=3392741 FINISH seq=4 cmd=0x55993121bcb0 finishEv=0x5599078bf3f0
      t=4643582 START seq=5 cmd=0x55993121e070 finishEv=0x559907ad7d20
      t=5858582 FINISH seq=5 cmd=0x55993121e070 finishEv=0x559907ad7d20
      t=7189175 START seq=6 cmd=0x55993121dcb0 finishEv=0x55990769cea0
      t=7199776 SUSPEND seq=6 cmd=0x55993121dcb0 finishEv=0x55990769cea0

FlashChip ch=10 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55992ce624d0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10954528
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4544721 START seq=4 cmd=0x55992ce76f60 finishEv=0x5599078e3560
      t=4622741 FINISH seq=4 cmd=0x55992ce76f60 finishEv=0x5599078e3560
      t=4654183 START seq=5 cmd=0x55993121df30 finishEv=0x559907684b50
      t=5869183 FINISH seq=5 cmd=0x55993121df30 finishEv=0x559907684b50
      t=7199776 START seq=6 cmd=0x55992ce624d0 finishEv=0x5599077fd7d0
      t=8414776 FINISH seq=6 cmd=0x55992ce624d0 finishEv=0x5599077fd7d0
      t=9640667 START seq=7 cmd=0x55992ce624d0 finishEv=0x5599076439b0
      t=9718687 FINISH seq=7 cmd=0x55992ce624d0 finishEv=0x5599076439b0
      t=9739528 START seq=8 cmd=0x55992ce624d0 finishEv=0x5599077467d0
      t=9870403 SUSPEND seq=8 cmd=0x55992ce624d0 finishEv=0x5599077467d0

FlashChip ch=11 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55993121fb80 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8388455
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=685048 START seq=2 cmd=0x55993121ddf0 finishEv=0x559907a60410
      t=763068 FINISH seq=2 cmd=0x55993121ddf0 finishEv=0x559907a60410
      t=2113420 START seq=3 cmd=0x55993121b800 finishEv=0x559907968260
      t=3328420 FINISH seq=3 cmd=0x55993121b800 finishEv=0x559907968260
      t=3329071 START seq=4 cmd=0x55992ce6b420 finishEv=0x5599076f3fc0
      t=3407091 FINISH seq=4 cmd=0x55992ce6b420 finishEv=0x5599076f3fc0
      t=4653823 START seq=5 cmd=0x55993121b990 finishEv=0x5599077fd7d0
      t=5868823 FINISH seq=5 cmd=0x55993121b990 finishEv=0x5599077fd7d0
      t=7173455 START seq=6 cmd=0x55993121fb80 finishEv=0x5599079610e0
      t=7184568 SUSPEND seq=6 cmd=0x55993121fb80 finishEv=0x5599079610e0

FlashChip ch=11 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55993121b9e0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=11050306
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4554962 START seq=4 cmd=0x55993121b9e0 finishEv=0x55990764e660
      t=4632982 FINISH seq=4 cmd=0x55993121b9e0 finishEv=0x55990764e660
      t=4664424 START seq=5 cmd=0x55993121b800 finishEv=0x5599075405e0
      t=5879424 FINISH seq=5 cmd=0x55993121b800 finishEv=0x5599075405e0
      t=7295554 START seq=6 cmd=0x55993121b9e0 finishEv=0x5599076c7810
      t=8510554 FINISH seq=6 cmd=0x55993121b9e0 finishEv=0x5599076c7810
      t=9736445 START seq=7 cmd=0x55993121b9e0 finishEv=0x559907973d20
      t=9814465 FINISH seq=7 cmd=0x55993121b9e0 finishEv=0x559907973d20
      t=9835306 START seq=8 cmd=0x55993121b9e0 finishEv=0x5599079a4400
      t=9870403 SUSPEND seq=8 cmd=0x55993121b9e0 finishEv=0x5599079a4400

FlashChip ch=12 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55992ce62430 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8358969
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=600899 START seq=2 cmd=0x55992ce62890 finishEv=0x5599077cc230
      t=678919 FINISH seq=2 cmd=0x55992ce62890 finishEv=0x5599077cc230
      t=1925361 START seq=3 cmd=0x55993121dfd0 finishEv=0x5599079750a0
      t=3140361 FINISH seq=3 cmd=0x55993121dfd0 finishEv=0x5599079750a0
      t=4454802 START seq=4 cmd=0x55993121dda0 finishEv=0x559907968260
      t=4532822 FINISH seq=4 cmd=0x55993121dda0 finishEv=0x559907968260
      t=4619217 START seq=5 cmd=0x55993121e020 finishEv=0x5599077a8810
      t=5834217 FINISH seq=5 cmd=0x55993121e020 finishEv=0x5599077a8810
      t=7143969 START seq=6 cmd=0x55992ce62430 finishEv=0x559907908620
      t=7189175 SUSPEND seq=6 cmd=0x55992ce62430 finishEv=0x559907908620

FlashChip ch=12 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55992ce5dab0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5408622
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=167308 START seq=1 cmd=0x55993121b9e0 finishEv=0x55990770a670
      t=245328 FINISH seq=1 cmd=0x55993121b9e0 finishEv=0x55990770a670
      t=344408 START seq=2 cmd=0x55993121b9e0 finishEv=0x5599079c9160
      t=422428 FINISH seq=2 cmd=0x55993121b9e0 finishEv=0x5599079c9160
      t=1668870 START seq=3 cmd=0x55992ce66ef0 finishEv=0x55990770a070
      t=2883870 FINISH seq=3 cmd=0x55992ce66ef0 finishEv=0x55990770a070
      t=4193622 START seq=4 cmd=0x55992ce5dab0 finishEv=0x559907a30870
      t=4497991 SUSPEND seq=4 cmd=0x55992ce5dab0 finishEv=0x559907a30870

FlashChip ch=13 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55993121df30 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8395459
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=644378 START seq=2 cmd=0x55992ce6be50 finishEv=0x5599079e1490
      t=722398 FINISH seq=2 cmd=0x55992ce6be50 finishEv=0x5599079e1490
      t=1968840 START seq=3 cmd=0x55992ce62930 finishEv=0x559907528150
      t=3183840 FINISH seq=3 cmd=0x55992ce62930 finishEv=0x559907528150
      t=4498281 START seq=4 cmd=0x55993121e070 finishEv=0x559907ac5720
      t=4576301 FINISH seq=4 cmd=0x55993121e070 finishEv=0x559907ac5720
      t=4640707 START seq=5 cmd=0x55992ce6be50 finishEv=0x55990766c760
      t=5855707 FINISH seq=5 cmd=0x55992ce6be50 finishEv=0x55990766c760
      t=7180459 START seq=6 cmd=0x55993121df30 finishEv=0x55990758caa0
      t=7191643 SUSPEND seq=6 cmd=0x55993121df30 finishEv=0x55990758caa0

FlashChip ch=13 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55992ce66ef0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5414102
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x55993121b990 finishEv=0x55990761d920
      t=225568 FINISH seq=1 cmd=0x55993121b990 finishEv=0x55990761d920
      t=334888 START seq=2 cmd=0x55993121fbd0 finishEv=0x5599078e3560
      t=412908 FINISH seq=2 cmd=0x55993121fbd0 finishEv=0x5599078e3560
      t=1659350 START seq=3 cmd=0x55992ce628e0 finishEv=0x5599076439b0
      t=2874350 FINISH seq=3 cmd=0x55992ce628e0 finishEv=0x5599076439b0
      t=4199102 START seq=4 cmd=0x55992ce66ef0 finishEv=0x559907758d90
      t=4519481 SUSPEND seq=4 cmd=0x55992ce66ef0 finishEv=0x559907758d90

FlashChip ch=14 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55993121e070 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8405409
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=619138 START seq=2 cmd=0x55993121de40 finishEv=0x559907adda50
      t=697158 FINISH seq=2 cmd=0x55993121de40 finishEv=0x559907adda50
      t=1943600 START seq=3 cmd=0x55993121b9e0 finishEv=0x55990799f810
      t=3158600 FINISH seq=3 cmd=0x55993121b9e0 finishEv=0x55990799f810
      t=4458041 START seq=4 cmd=0x55993121dfd0 finishEv=0x5599079750a0
      t=4536061 FINISH seq=4 cmd=0x55993121dfd0 finishEv=0x5599079750a0
      t=4650657 START seq=5 cmd=0x55992ce76f60 finishEv=0x5599079ecf50
      t=5865657 FINISH seq=5 cmd=0x55992ce76f60 finishEv=0x5599079ecf50
      t=7190409 START seq=6 cmd=0x55993121e070 finishEv=0x559907918c70
      t=7193575 SUSPEND seq=6 cmd=0x55993121e070 finishEv=0x559907918c70

FlashChip ch=14 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55992ce628e0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5418862
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x55993121b8a0 finishEv=0x55990773ad70
      t=240568 FINISH seq=1 cmd=0x55993121b8a0 finishEv=0x55990773ad70
      t=339648 START seq=2 cmd=0x55993121b8a0 finishEv=0x55990767e820
      t=417668 FINISH seq=2 cmd=0x55993121b8a0 finishEv=0x55990767e820
      t=1664110 START seq=3 cmd=0x55993121a4e0 finishEv=0x55990751b700
      t=2879110 FINISH seq=3 cmd=0x55993121a4e0 finishEv=0x55990751b700
      t=4203862 START seq=4 cmd=0x55992ce628e0 finishEv=0x559907630600
      t=4529431 SUSPEND seq=4 cmd=0x55992ce628e0 finishEv=0x559907630600

FlashChip ch=15 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5599180eec10 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=6987263
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=520348 START seq=7 cmd=0x55993121b9e0 finishEv=0x5599076dfc60
      t=583368 FINISH seq=7 cmd=0x55993121b9e0 finishEv=0x5599076dfc60
      t=697879 START seq=8 cmd=0x55993121dfd0 finishEv=0x5599079cee90
      t=1912879 FINISH seq=8 cmd=0x55993121dfd0 finishEv=0x5599079cee90
      t=3138770 START seq=9 cmd=0x55993121dda0 finishEv=0x5599076f3fc0
      t=3216790 FINISH seq=9 cmd=0x55993121dda0 finishEv=0x5599076f3fc0
      t=3237631 START seq=10 cmd=0x55992ce62480 finishEv=0x5599075319f0
      t=4452631 FINISH seq=10 cmd=0x55992ce62480 finishEv=0x5599075319f0
      t=5772263 START seq=11 cmd=0x5599180eec10 finishEv=0x5599078bf3f0
      t=5822812 SUSPEND seq=11 cmd=0x5599180eec10 finishEv=0x5599078bf3f0

FlashChip ch=15 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55993121ba30 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=4094471
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=78758 START seq=1 cmd=0x55993121bcb0 finishEv=0x559907ac18b0
      t=156778 FINISH seq=1 cmd=0x55993121bcb0 finishEv=0x559907ac18b0
      t=240858 START seq=2 cmd=0x55993121bcb0 finishEv=0x55990750ee00
      t=318878 FINISH seq=2 cmd=0x55993121bcb0 finishEv=0x55990750ee00
      t=428269 START seq=3 cmd=0x55993121dd00 finishEv=0x559907581430
      t=1643269 FINISH seq=3 cmd=0x55993121dd00 finishEv=0x559907581430
      t=2879471 START seq=4 cmd=0x55993121ba30 finishEv=0x5599078ef110
      t=2879471 SUSPEND seq=4 cmd=0x55993121ba30 finishEv=0x5599078ef110


### H1 PHY outstanding die dump (sim_time=99983334750)

unmatched_finish_events=0

FlashChip ch=0 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ecc8b12a00 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3351253
    SuspendedCMD code=PROGRAM_MP DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x55ecedc08360 finishEv=0x55ecc83df210
      t=585968 FINISH seq=1 cmd=0x55ecedc08360 finishEv=0x55ecc83df210
      t=680578 START seq=2 cmd=0x55ecc8b12a00 finishEv=0x55ecc8777570
      t=758598 FINISH seq=2 cmd=0x55ecc8b12a00 finishEv=0x55ecc8777570
      t=2136253 START seq=3 cmd=0x55ecc8b12a00 finishEv=0x55ecc8215200
      t=2894926 SUSPEND seq=3 cmd=0x55ecc8b12a00 finishEv=0x55ecc8215200

FlashChip ch=0 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ecc8b12920 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=5869348
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=581788 START seq=7 cmd=0x55ecedbdd180 finishEv=0x55ecc830cf90
      t=659808 FINISH seq=7 cmd=0x55ecedbdd180 finishEv=0x55ecc830cf90
      t=789389 START seq=8 cmd=0x55ecedbdbb00 finishEv=0x55ecc82f3460
      t=2004389 FINISH seq=8 cmd=0x55ecedbdbb00 finishEv=0x55ecc82f3460
      t=2004679 START seq=9 cmd=0x55ecedbdbb00 finishEv=0x55ecc8718050
      t=2082699 FINISH seq=9 cmd=0x55ecedbdbb00 finishEv=0x55ecc8718050
      t=3428747 START seq=10 cmd=0x55ecc8b12920 finishEv=0x55ecc86a5310
      t=4643747 FINISH seq=10 cmd=0x55ecc8b12920 finishEv=0x55ecc86a5310
      t=4654348 START seq=11 cmd=0x55ecc8b12920 finishEv=0x55ecc86fe500
      t=4664588 SUSPEND seq=11 cmd=0x55ecc8b12920 finishEv=0x55ecc86fe500

FlashChip ch=1 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ecedbe2440 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3350727
    SuspendedCMD code=PROGRAM_MP DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x55ecedbdbb00 finishEv=0x55ecc875a6f0
      t=585968 FINISH seq=1 cmd=0x55ecedbdbb00 finishEv=0x55ecc875a6f0
      t=711659 START seq=2 cmd=0x55ecc8b0eb80 finishEv=0x55ecc8384820
      t=789679 FINISH seq=2 cmd=0x55ecc8b0eb80 finishEv=0x55ecc8384820
      t=2135727 START seq=3 cmd=0x55ecedbe2440 finishEv=0x55ecc8337300
      t=3093877 SUSPEND seq=3 cmd=0x55ecedbe2440 finishEv=0x55ecc8337300

FlashChip ch=1 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ecc9057590 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=5807564
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=617268 START seq=7 cmd=0x55ecedc08220 finishEv=0x55ecc86aacd0
      t=680288 FINISH seq=7 cmd=0x55ecedc08220 finishEv=0x55ecc86aacd0
      t=701129 START seq=8 cmd=0x55ecedc06630 finishEv=0x55ecc843f9f0
      t=1916129 FINISH seq=8 cmd=0x55ecedc06630 finishEv=0x55ecc843f9f0
      t=3194552 START seq=9 cmd=0x55ecc9057590 finishEv=0x55ecc8611550
      t=3272572 FINISH seq=9 cmd=0x55ecc9057590 finishEv=0x55ecc8611550
      t=3293413 START seq=10 cmd=0x55ecc9057590 finishEv=0x55ecc82bc570
      t=4508413 FINISH seq=10 cmd=0x55ecc9057590 finishEv=0x55ecc82bc570
      t=4592564 START seq=11 cmd=0x55ecc9057590 finishEv=0x55ecc84acfe0
      t=4664588 SUSPEND seq=11 cmd=0x55ecc9057590 finishEv=0x55ecc84acfe0

FlashChip ch=2 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ecedc06540 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2010520
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55ecedbdb830 finishEv=0x55ecc83a3d10
      t=319598 FINISH seq=4 cmd=0x55ecedbdb830 finishEv=0x55ecc83a3d10
      t=340368 START seq=5 cmd=0x55ecedbdb830 finishEv=0x55ecc83c8ca0
      t=403388 FINISH seq=5 cmd=0x55ecedbdb830 finishEv=0x55ecc83c8ca0
      t=424158 START seq=6 cmd=0x55ecedbdbb00 finishEv=0x55ecc8252130
      t=487178 FINISH seq=6 cmd=0x55ecedbdbb00 finishEv=0x55ecc8252130
      t=606738 START seq=7 cmd=0x55ecc8b12a00 finishEv=0x55ecc8777570
      t=669758 FINISH seq=7 cmd=0x55ecc8b12a00 finishEv=0x55ecc8777570
      t=795520 START seq=8 cmd=0x55ecedc06540 finishEv=0x55ecc83ec6e0
      t=1654325 SUSPEND seq=8 cmd=0x55ecedc06540 finishEv=0x55ecc83ec6e0

FlashChip ch=2 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ecedbf49f0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=5854638
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x55ecedbe3750 finishEv=0x55ecc856a880
      t=670048 FINISH seq=7 cmd=0x55ecedbe3750 finishEv=0x55ecc856a880
      t=774679 START seq=8 cmd=0x55ecedbdb790 finishEv=0x55ece6ca3400
      t=1989679 FINISH seq=8 cmd=0x55ecedbdb790 finishEv=0x55ece6ca3400
      t=1989969 START seq=9 cmd=0x55ecedbdb790 finishEv=0x55ecc8728850
      t=2067989 FINISH seq=9 cmd=0x55ecedbdb790 finishEv=0x55ecc8728850
      t=3325487 START seq=10 cmd=0x55ecedbf49f0 finishEv=0x55ecc87cd430
      t=4540487 FINISH seq=10 cmd=0x55ecedbf49f0 finishEv=0x55ecc87cd430
      t=4639638 START seq=11 cmd=0x55ecedbf49f0 finishEv=0x55ecc87423c0
      t=4664588 SUSPEND seq=11 cmd=0x55ecedbf49f0 finishEv=0x55ecc87423c0

FlashChip ch=3 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ecedc08360 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2019749
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55ecedbe3750 finishEv=0x55ecc820fa70
      t=319598 FINISH seq=4 cmd=0x55ecedbe3750 finishEv=0x55ecc820fa70
      t=340368 START seq=5 cmd=0x55ecedc06590 finishEv=0x55ecc87910a0
      t=403388 FINISH seq=5 cmd=0x55ecedc06590 finishEv=0x55ecc87910a0
      t=424158 START seq=6 cmd=0x55ecc8b128d0 finishEv=0x55ece6ca3400
      t=487178 FINISH seq=6 cmd=0x55ecc8b128d0 finishEv=0x55ece6ca3400
      t=606738 START seq=7 cmd=0x55ecedbe2440 finishEv=0x55ecc8666e10
      t=684758 FINISH seq=7 cmd=0x55ecedbe2440 finishEv=0x55ecc8666e10
      t=804749 START seq=8 cmd=0x55ecedc08360 finishEv=0x55ecc870b9f0
      t=1654325 SUSPEND seq=8 cmd=0x55ecedc08360 finishEv=0x55ecc870b9f0

FlashChip ch=3 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ecedc06810 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=5890189
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x55ecedc06680 finishEv=0x55ecc848e0d0
      t=685048 FINISH seq=7 cmd=0x55ecedc06680 finishEv=0x55ecc848e0d0
      t=815350 START seq=8 cmd=0x55ecedc06810 finishEv=0x55ecc8337300
      t=2030350 FINISH seq=8 cmd=0x55ecedc06810 finishEv=0x55ecc8337300
      t=2030640 START seq=9 cmd=0x55ecedc06810 finishEv=0x55ecc82d65e0
      t=2108660 FINISH seq=9 cmd=0x55ecedc06810 finishEv=0x55ecc82d65e0
      t=3449588 START seq=10 cmd=0x55ecedc06810 finishEv=0x55ecc84a8840
      t=4664588 FINISH seq=10 cmd=0x55ecedc06810 finishEv=0x55ecc84a8840
      t=4675189 START seq=11 cmd=0x55ecedc06810 finishEv=0x55ecc82bd110
      t=4690644 SUSPEND seq=11 cmd=0x55ecedc06810 finishEv=0x55ecc82bd110

FlashChip ch=4 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ecedc067c0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=1983909
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55ecedc066d0 finishEv=0x55ecc8539be0
      t=319598 FINISH seq=4 cmd=0x55ecedc066d0 finishEv=0x55ecc8539be0
      t=340368 START seq=5 cmd=0x55ecedc065e0 finishEv=0x55ecc836c4b0
      t=403388 FINISH seq=5 cmd=0x55ecedc065e0 finishEv=0x55ecc836c4b0
      t=424158 START seq=6 cmd=0x55ecedbdb970 finishEv=0x55ecc841e560
      t=487178 FINISH seq=6 cmd=0x55ecedbdb970 finishEv=0x55ecc841e560
      t=581498 START seq=7 cmd=0x55ecedbdb790 finishEv=0x55ecc86a5310
      t=659518 FINISH seq=7 cmd=0x55ecedbdb790 finishEv=0x55ecc86a5310
      t=768909 START seq=8 cmd=0x55ecedc067c0 finishEv=0x55ecc83bc040
      t=1654325 SUSPEND seq=8 cmd=0x55ecedc067c0 finishEv=0x55ecc83bc040

FlashChip ch=4 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ecedbdb790 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=5869709
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=596788 START seq=7 cmd=0x55ecedc0c8d0 finishEv=0x55ecc83c8ca0
      t=674808 FINISH seq=7 cmd=0x55ecedc0c8d0 finishEv=0x55ecc83c8ca0
      t=789750 START seq=8 cmd=0x55ecc8b12a00 finishEv=0x55ecc82758c0
      t=2004750 FINISH seq=8 cmd=0x55ecc8b12a00 finishEv=0x55ecc82758c0
      t=2005040 START seq=9 cmd=0x55ecc8b12a00 finishEv=0x55ecc857b080
      t=2083060 FINISH seq=9 cmd=0x55ecc8b12a00 finishEv=0x55ecc857b080
      t=3429108 START seq=10 cmd=0x55ecedbdb790 finishEv=0x55ecc8680980
      t=4644108 FINISH seq=10 cmd=0x55ecedbdb790 finishEv=0x55ecc8680980
      t=4654709 START seq=11 cmd=0x55ecedbdb790 finishEv=0x55ecc83bc040
      t=4690644 SUSPEND seq=11 cmd=0x55ecedbdb790 finishEv=0x55ecc83bc040

FlashChip ch=5 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ecedc08270 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2004389
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55ecedc06720 finishEv=0x55ecc841c760
      t=319598 FINISH seq=4 cmd=0x55ecedc06720 finishEv=0x55ecc841c760
      t=340368 START seq=5 cmd=0x55ecedc06630 finishEv=0x55ecc8384820
      t=403388 FINISH seq=5 cmd=0x55ecedc06630 finishEv=0x55ecc8384820
      t=424158 START seq=6 cmd=0x55ecedbdb880 finishEv=0x55ecc837e4f0
      t=487178 FINISH seq=6 cmd=0x55ecedbdb880 finishEv=0x55ecc837e4f0
      t=606738 START seq=7 cmd=0x55ecedbdb830 finishEv=0x55ece6ca3400
      t=684758 FINISH seq=7 cmd=0x55ecedbdb830 finishEv=0x55ece6ca3400
      t=789389 START seq=8 cmd=0x55ecedc08270 finishEv=0x55ecc82bcab0
      t=1654325 SUSPEND seq=8 cmd=0x55ecedc08270 finishEv=0x55ecc82bcab0

FlashChip ch=5 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ecedbdbb00 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=5890189
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x55ecedbdbb00 finishEv=0x55ecc862c2c0
      t=685048 FINISH seq=7 cmd=0x55ecedbdbb00 finishEv=0x55ecc862c2c0
      t=810230 START seq=8 cmd=0x55ecedbe2440 finishEv=0x55ecc8649fb0
      t=2025230 FINISH seq=8 cmd=0x55ecedbe2440 finishEv=0x55ecc8649fb0
      t=2025520 START seq=9 cmd=0x55ecedbe2440 finishEv=0x55ecc8680980
      t=2103540 FINISH seq=9 cmd=0x55ecedbe2440 finishEv=0x55ecc8680980
      t=3449588 START seq=10 cmd=0x55ecedbdbb00 finishEv=0x55ecc86edd00
      t=4664588 FINISH seq=10 cmd=0x55ecedbdbb00 finishEv=0x55ecc86edd00
      t=4675189 START seq=11 cmd=0x55ecedbdbb00 finishEv=0x55ecc83b4ea0
      t=5508228 SUSPEND seq=11 cmd=0x55ecedbdbb00 finishEv=0x55ecc83b4ea0

FlashChip ch=6 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ecedbdeb20 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=1998909
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55ecedc06770 finishEv=0x55ecc8249d50
      t=319598 FINISH seq=4 cmd=0x55ecedc06770 finishEv=0x55ecc8249d50
      t=340368 START seq=5 cmd=0x55ecedc06900 finishEv=0x55ecc86f99d0
      t=403388 FINISH seq=5 cmd=0x55ecedc06900 finishEv=0x55ecc86f99d0
      t=424158 START seq=6 cmd=0x55ecedbf19f0 finishEv=0x55ecc87a18e0
      t=487178 FINISH seq=6 cmd=0x55ecedbf19f0 finishEv=0x55ecc87a18e0
      t=596498 START seq=7 cmd=0x55ecedc08270 finishEv=0x55ecc85bef40
      t=674518 FINISH seq=7 cmd=0x55ecedc08270 finishEv=0x55ecc85bef40
      t=783909 START seq=8 cmd=0x55ecedbdeb20 finishEv=0x55ecc875a6f0
      t=1654325 SUSPEND seq=8 cmd=0x55ecedbdeb20 finishEv=0x55ecc875a6f0

FlashChip ch=6 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ecedbdb740 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=5834158
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=581788 START seq=7 cmd=0x55ecedbdb880 finishEv=0x55ecc82f3460
      t=659808 FINISH seq=7 cmd=0x55ecedbdb880 finishEv=0x55ecc82f3460
      t=754199 START seq=8 cmd=0x55ecedbdb740 finishEv=0x55ecc86060f0
      t=1969199 FINISH seq=8 cmd=0x55ecedbdb740 finishEv=0x55ecc86060f0
      t=3206146 START seq=9 cmd=0x55ecedbdb740 finishEv=0x55ecc8482670
      t=3284166 FINISH seq=9 cmd=0x55ecedbdb740 finishEv=0x55ecc8482670
      t=3305007 START seq=10 cmd=0x55ecedbdb740 finishEv=0x55ecc843f9f0
      t=4520007 FINISH seq=10 cmd=0x55ecedbdb740 finishEv=0x55ecc843f9f0
      t=4619158 START seq=11 cmd=0x55ecedbdb740 finishEv=0x55ecc8329b60
      t=5508228 SUSPEND seq=11 cmd=0x55ecedbdb740 finishEv=0x55ecc8329b60

FlashChip ch=7 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ecedc06680 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2009509
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55ecedc067c0 finishEv=0x55ecc83922f0
      t=319598 FINISH seq=4 cmd=0x55ecedc067c0 finishEv=0x55ecc83922f0
      t=340368 START seq=5 cmd=0x55ecedbdb9c0 finishEv=0x55ecc8451ff0
      t=403388 FINISH seq=5 cmd=0x55ecedbdb9c0 finishEv=0x55ecc8451ff0
      t=424158 START seq=6 cmd=0x55ecedc06770 finishEv=0x55ecc847ec80
      t=487178 FINISH seq=6 cmd=0x55ecedc06770 finishEv=0x55ecc847ec80
      t=611858 START seq=7 cmd=0x55ecedbf19f0 finishEv=0x55ecc843f9f0
      t=689878 FINISH seq=7 cmd=0x55ecedbf19f0 finishEv=0x55ecc843f9f0
      t=794509 START seq=8 cmd=0x55ecedc06680 finishEv=0x55ecc876c710
      t=1654325 SUSPEND seq=8 cmd=0x55ecedc06680 finishEv=0x55ecc876c710

FlashChip ch=7 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ecedbe20d0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=5890189
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=612148 START seq=7 cmd=0x55ecedc06540 finishEv=0x55ecc86060f0
      t=690168 FINISH seq=7 cmd=0x55ecedc06540 finishEv=0x55ecc86060f0
      t=815350 START seq=8 cmd=0x55ecedbdb830 finishEv=0x55ecc8611550
      t=2030350 FINISH seq=8 cmd=0x55ecedbdb830 finishEv=0x55ecc8611550
      t=2030640 START seq=9 cmd=0x55ecedbdb830 finishEv=0x55ecc8649fb0
      t=2108660 FINISH seq=9 cmd=0x55ecedbdb830 finishEv=0x55ecc8649fb0
      t=3449588 START seq=10 cmd=0x55ecedbe20d0 finishEv=0x55ecc82ff1f0
      t=4664588 FINISH seq=10 cmd=0x55ecedbe20d0 finishEv=0x55ecc82ff1f0
      t=4675189 START seq=11 cmd=0x55ecedbe20d0 finishEv=0x55ecc8728850
      t=5728115 SUSPEND seq=11 cmd=0x55ecedbe20d0 finishEv=0x55ecc8728850

FlashChip ch=8 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ecedbe1fe0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55ecedc06810 finishEv=0x55ecc8386020
      t=319598 FINISH seq=4 cmd=0x55ecedc06810 finishEv=0x55ecc8386020
      t=340368 START seq=5 cmd=0x55ecedbdba10 finishEv=0x55ecc83a3d10
      t=403388 FINISH seq=5 cmd=0x55ecedbdba10 finishEv=0x55ecc83a3d10
      t=424158 START seq=6 cmd=0x55ecedc067c0 finishEv=0x55ecc83c8ca0
      t=487178 FINISH seq=6 cmd=0x55ecedc067c0 finishEv=0x55ecc83c8ca0
      t=606738 START seq=7 cmd=0x55ecedc06770 finishEv=0x55ecc87a18e0
      t=684758 FINISH seq=7 cmd=0x55ecedc06770 finishEv=0x55ecc87a18e0
      t=814629 START seq=8 cmd=0x55ecedbe1fe0 finishEv=0x55ece0eeb680
      t=1669325 SUSPEND seq=8 cmd=0x55ecedbe1fe0 finishEv=0x55ece0eeb680

FlashChip ch=9 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ecedc06720 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=1979149
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55ecedbf4280 finishEv=0x55ecc8252130
      t=319598 FINISH seq=4 cmd=0x55ecedbf4280 finishEv=0x55ecc8252130
      t=340368 START seq=5 cmd=0x55ecedc082c0 finishEv=0x55ecc820fa70
      t=403388 FINISH seq=5 cmd=0x55ecedc082c0 finishEv=0x55ecc820fa70
      t=424158 START seq=6 cmd=0x55ecedc06810 finishEv=0x55ecc87910a0
      t=487178 FINISH seq=6 cmd=0x55ecedc06810 finishEv=0x55ecc87910a0
      t=606738 START seq=7 cmd=0x55ecedc067c0 finishEv=0x55ecc83df210
      t=669758 FINISH seq=7 cmd=0x55ecedc067c0 finishEv=0x55ecc83df210
      t=764149 START seq=8 cmd=0x55ecedc06720 finishEv=0x55ecc86aacd0
      t=1669325 SUSPEND seq=8 cmd=0x55ecedc06720 finishEv=0x55ecc86aacd0

FlashChip ch=10 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ecedbdb7e0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2015280
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x55ecc8b0eb80 finishEv=0x55ecc836c4b0
      t=319598 FINISH seq=4 cmd=0x55ecc8b0eb80 finishEv=0x55ecc836c4b0
      t=340368 START seq=5 cmd=0x55ecedc08310 finishEv=0x55ecc848fd50
      t=403388 FINISH seq=5 cmd=0x55ecedc08310 finishEv=0x55ecc848fd50
      t=424158 START seq=6 cmd=0x55ecedbf4280 finishEv=0x55ecc836c4b0
      t=487178 FINISH seq=6 cmd=0x55ecedbf4280 finishEv=0x55ecc836c4b0
      t=606738 START seq=7 cmd=0x55ecedc06810 finishEv=0x55ecc875a6f0
      t=684758 FINISH seq=7 cmd=0x55ecedc06810 finishEv=0x55ecc875a6f0
      t=800280 START seq=8 cmd=0x55ecedbdb7e0 finishEv=0x55ecc8292740
      t=1868276 SUSPEND seq=8 cmd=0x55ecedbdb7e0 finishEv=0x55ecc8292740

FlashChip ch=11 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ecedbe1f40 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8389797
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=664568 START seq=2 cmd=0x55ecedbdb740 finishEv=0x55ecc86d4190
      t=727588 FINISH seq=2 cmd=0x55ecedbdb740 finishEv=0x55ecc86d4190
      t=2079477 START seq=3 cmd=0x55ecc8b12920 finishEv=0x55ecc8673470
      t=3294477 FINISH seq=3 cmd=0x55ecc8b12920 finishEv=0x55ecc8673470
      t=3315703 START seq=4 cmd=0x55ecc8b12920 finishEv=0x55ecc86060f0
      t=3393723 FINISH seq=4 cmd=0x55ecc8b12920 finishEv=0x55ecc86060f0
      t=4728715 START seq=5 cmd=0x55ecedc84550 finishEv=0x55ecc82d6c40
      t=5943715 FINISH seq=5 cmd=0x55ecedc84550 finishEv=0x55ecc82d6c40
      t=7174797 START seq=6 cmd=0x55ecedbe1f40 finishEv=0x55ecc8354780
      t=7174797 SUSPEND seq=6 cmd=0x55ecedbe1f40 finishEv=0x55ecc8354780

FlashChip ch=12 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ecedc066d0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=4209077
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=167308 START seq=1 cmd=0x55ecedbdb880 finishEv=0x55ecc8776970
      t=245328 FINISH seq=1 cmd=0x55ecedbdb880 finishEv=0x55ecc8776970
      t=344408 START seq=2 cmd=0x55ecedc06860 finishEv=0x55ecc8252130
      t=422428 FINISH seq=2 cmd=0x55ecedc06860 finishEv=0x55ecc8252130
      t=1679926 START seq=3 cmd=0x55ecedc066d0 finishEv=0x55ecc820fa70
      t=2894926 FINISH seq=3 cmd=0x55ecedc066d0 finishEv=0x55ecc820fa70
      t=2994077 START seq=4 cmd=0x55ecedc066d0 finishEv=0x55ecc82f3460
      t=3365437 SUSPEND seq=4 cmd=0x55ecedc066d0 finishEv=0x55ecc82f3460

FlashChip ch=13 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55ecedc06590 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=4194077
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=167308 START seq=1 cmd=0x55ecedbdbab0 finishEv=0x55ecc8384820
      t=230328 FINISH seq=1 cmd=0x55ecedbdbab0 finishEv=0x55ecc8384820
      t=329408 START seq=2 cmd=0x55ecedc0c8d0 finishEv=0x55ece20a0e00
      t=407428 FINISH seq=2 cmd=0x55ecedc0c8d0 finishEv=0x55ece20a0e00
      t=1664926 START seq=3 cmd=0x55ecedc06590 finishEv=0x55ecc8777570
      t=2879926 FINISH seq=3 cmd=0x55ecedc06590 finishEv=0x55ecc8777570
      t=2979077 START seq=4 cmd=0x55ecedc06590 finishEv=0x55ecc820fa70
      t=3365437 SUSPEND seq=4 cmd=0x55ecedc06590 finishEv=0x55ecc820fa70


### H1 PHY outstanding die dump (sim_time=8600000001000)

unmatched_finish_events=0

FlashChip ch=0 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559fc1d338f0 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3308590
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x559fc1d2d2e0 finishEv=0x559f981273a0
      t=585968 FINISH seq=1 cmd=0x559fc1d2d2e0 finishEv=0x559f981273a0
      t=680288 START seq=2 cmd=0x559fc1d338f0 finishEv=0x559fb0da39d0
      t=758308 FINISH seq=2 cmd=0x559fc1d338f0 finishEv=0x559fb0da39d0
      t=2093590 START seq=3 cmd=0x559fc1d338f0 finishEv=0x559f983bbbb0
      t=2883870 SUSPEND seq=3 cmd=0x559fc1d338f0 finishEv=0x559f983bbbb0

FlashChip ch=0 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559fc1d355f0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8383695
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=695578 START seq=2 cmd=0x559fc1d31cb0 finishEv=0x559f980a0b10
      t=773598 FINISH seq=2 cmd=0x559fc1d31cb0 finishEv=0x559f980a0b10
      t=2104191 START seq=3 cmd=0x559fc1d2d330 finishEv=0x559f98365e70
      t=3319191 FINISH seq=3 cmd=0x559fc1d2d330 finishEv=0x559f98365e70
      t=4545082 START seq=4 cmd=0x559fc1d31c10 finishEv=0x559f9806a700
      t=4608102 FINISH seq=4 cmd=0x559fc1d31c10 finishEv=0x559f9806a700
      t=4628943 START seq=5 cmd=0x559fc1d31b70 finishEv=0x559f9855c0d0
      t=5843943 FINISH seq=5 cmd=0x559fc1d31b70 finishEv=0x559f9855c0d0
      t=7168695 START seq=6 cmd=0x559fc1d355f0 finishEv=0x559f98439610
      t=7208284 SUSPEND seq=6 cmd=0x559fc1d355f0 finishEv=0x559f98439610

FlashChip ch=1 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559fc1d2d2e0 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3329431
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x559fc1d338f0 finishEv=0x559f98133550
      t=585968 FINISH seq=1 cmd=0x559fc1d338f0 finishEv=0x559f98133550
      t=695288 START seq=2 cmd=0x559fc1d338a0 finishEv=0x559f98039fa0
      t=773308 FINISH seq=2 cmd=0x559fc1d338a0 finishEv=0x559f98039fa0
      t=2114431 START seq=3 cmd=0x559fc1d2d2e0 finishEv=0x559f983f1060
      t=3138480 SUSPEND seq=3 cmd=0x559fc1d2d2e0 finishEv=0x559f983f1060

FlashChip ch=1 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559fbd97cc40 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8406919
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=680578 START seq=2 cmd=0x559fc1d2d2e0 finishEv=0x559f9858c750
      t=758598 FINISH seq=2 cmd=0x559fc1d2d2e0 finishEv=0x559f9858c750
      t=2005040 START seq=3 cmd=0x559fc1d31df0 finishEv=0x559f983f1120
      t=3220040 FINISH seq=3 cmd=0x559fc1d31df0 finishEv=0x559f983f1120
      t=4553306 START seq=4 cmd=0x559fc1d31cb0 finishEv=0x559f980b8e80
      t=4631326 FINISH seq=4 cmd=0x559fc1d31cb0 finishEv=0x559f980b8e80
      t=4652167 START seq=5 cmd=0x559fc1d31d50 finishEv=0x559f983f1120
      t=5867167 FINISH seq=5 cmd=0x559fc1d31d50 finishEv=0x559f983f1120
      t=7191919 START seq=6 cmd=0x559fbd97cc40 finishEv=0x559f98133550
      t=7208284 SUSPEND seq=6 cmd=0x559fbd97cc40 finishEv=0x559f98133550

FlashChip ch=2 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559fc1d37720 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x559fbd972720 finishEv=0x559f98297890
      t=319598 FINISH seq=4 cmd=0x559fbd972720 finishEv=0x559f98297890
      t=340368 START seq=5 cmd=0x559fbd972720 finishEv=0x559f9800f590
      t=403388 FINISH seq=5 cmd=0x559fbd972720 finishEv=0x559f9800f590
      t=424158 START seq=6 cmd=0x559fc1d338f0 finishEv=0x559f9812c260
      t=487178 FINISH seq=6 cmd=0x559fc1d338f0 finishEv=0x559f9812c260
      t=606738 START seq=7 cmd=0x559fc1d2d330 finishEv=0x559f9806a700
      t=684758 FINISH seq=7 cmd=0x559fc1d2d330 finishEv=0x559f9806a700
      t=814629 START seq=8 cmd=0x559fc1d37720 finishEv=0x559f984030c0
      t=1643269 SUSPEND seq=8 cmd=0x559fc1d37720 finishEv=0x559f984030c0

FlashChip ch=3 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559fc1d2f9e0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2034749
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x559fc1d338f0 finishEv=0x559f980ae790
      t=319598 FINISH seq=4 cmd=0x559fc1d338f0 finishEv=0x559f980ae790
      t=340368 START seq=5 cmd=0x559fc1d31a80 finishEv=0x559f98445790
      t=403388 FINISH seq=5 cmd=0x559fc1d31a80 finishEv=0x559f98445790
      t=424158 START seq=6 cmd=0x559fc1d33850 finishEv=0x559f98383c30
      t=487178 FINISH seq=6 cmd=0x559fc1d33850 finishEv=0x559f98383c30
      t=606738 START seq=7 cmd=0x559fc1d31da0 finishEv=0x559f98482000
      t=684758 FINISH seq=7 cmd=0x559fc1d31da0 finishEv=0x559f98482000
      t=819749 START seq=8 cmd=0x559fc1d2f9e0 finishEv=0x559f9857a750
      t=1648749 SUSPEND seq=8 cmd=0x559fc1d2f9e0 finishEv=0x559f9857a750

FlashChip ch=4 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559fbd985010 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x559fc1d2f710 finishEv=0x559f984205c0
      t=319598 FINISH seq=4 cmd=0x559fc1d2f710 finishEv=0x559f984205c0
      t=340368 START seq=5 cmd=0x559fc1d31ad0 finishEv=0x559f98181c70
      t=403388 FINISH seq=5 cmd=0x559fc1d31ad0 finishEv=0x559f98181c70
      t=424158 START seq=6 cmd=0x559fc1d2f8a0 finishEv=0x559f9850d8b0
      t=487178 FINISH seq=6 cmd=0x559fc1d2f8a0 finishEv=0x559f9850d8b0
      t=606738 START seq=7 cmd=0x559fc1d2f9e0 finishEv=0x559fb93c24e0
      t=684758 FINISH seq=7 cmd=0x559fc1d2f9e0 finishEv=0x559fb93c24e0
      t=814629 START seq=8 cmd=0x559fbd985010 finishEv=0x559f983d31c0
      t=1653509 SUSPEND seq=8 cmd=0x559fbd985010 finishEv=0x559f983d31c0

FlashChip ch=4 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559fc1d31da0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10973637
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=3354671 START seq=4 cmd=0x559fc1d31d00 finishEv=0x559f983ba4d0
      t=3432691 FINISH seq=4 cmd=0x559fc1d31d00 finishEv=0x559f983ba4d0
      t=4679133 START seq=5 cmd=0x559fc1d2f990 finishEv=0x559f981e1610
      t=5894133 FINISH seq=5 cmd=0x559fc1d2f990 finishEv=0x559f981e1610
      t=7218885 START seq=6 cmd=0x559fc1d31da0 finishEv=0x559f9840ebe0
      t=8433885 FINISH seq=6 cmd=0x559fc1d31da0 finishEv=0x559f9840ebe0
      t=8434175 START seq=7 cmd=0x559fc1d31da0 finishEv=0x559f983902e0
      t=8512195 FINISH seq=7 cmd=0x559fc1d31da0 finishEv=0x559f983902e0
      t=9758637 START seq=8 cmd=0x559fc1d31da0 finishEv=0x559f981c91e0
      t=9870403 SUSPEND seq=8 cmd=0x559fc1d31da0 finishEv=0x559f981c91e0

FlashChip ch=5 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559fc1d31c60 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2004389
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x559fc1d31bc0 finishEv=0x559f98348850
      t=319598 FINISH seq=4 cmd=0x559fc1d31bc0 finishEv=0x559f98348850
      t=340368 START seq=5 cmd=0x559fc1d31b20 finishEv=0x559f981012f0
      t=403388 FINISH seq=5 cmd=0x559fc1d31b20 finishEv=0x559f981012f0
      t=424158 START seq=6 cmd=0x559fbd985010 finishEv=0x559f98225cd0
      t=487178 FINISH seq=6 cmd=0x559fbd985010 finishEv=0x559f98225cd0
      t=581498 START seq=7 cmd=0x559fc1d31d50 finishEv=0x559f9800f5f0
      t=659518 FINISH seq=7 cmd=0x559fc1d31d50 finishEv=0x559f9800f5f0
      t=789389 START seq=8 cmd=0x559fc1d31c60 finishEv=0x559f983f0ac0
      t=1658269 SUSPEND seq=8 cmd=0x559fc1d31c60 finishEv=0x559f983f0ac0

FlashChip ch=5 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559fc1d2f7b0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10933397
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4555032 START seq=4 cmd=0x559fbd972720 finishEv=0x559f981b0eb0
      t=4618052 FINISH seq=4 cmd=0x559fbd972720 finishEv=0x559f981b0eb0
      t=4638893 START seq=5 cmd=0x559fbd976460 finishEv=0x559f98445790
      t=5853893 FINISH seq=5 cmd=0x559fbd976460 finishEv=0x559f98445790
      t=7178645 START seq=6 cmd=0x559fc1d2f7b0 finishEv=0x559f9840eb80
      t=8393645 FINISH seq=6 cmd=0x559fc1d2f7b0 finishEv=0x559f9840eb80
      t=9619536 START seq=7 cmd=0x559fc1d2f7b0 finishEv=0x559f9840eb80
      t=9697556 FINISH seq=7 cmd=0x559fc1d2f7b0 finishEv=0x559f9840eb80
      t=9718397 START seq=8 cmd=0x559fc1d2f7b0 finishEv=0x559f9831c520
      t=9870403 SUSPEND seq=8 cmd=0x559fc1d2f7b0 finishEv=0x559f9831c520

FlashChip ch=6 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559fc1d2f8a0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2025520
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x559fc1d31c10 finishEv=0x559f9841aef0
      t=319598 FINISH seq=4 cmd=0x559fc1d31c10 finishEv=0x559f9841aef0
      t=340368 START seq=5 cmd=0x559fc1d337b0 finishEv=0x559f98113f30
      t=403388 FINISH seq=5 cmd=0x559fc1d337b0 finishEv=0x559f98113f30
      t=424158 START seq=6 cmd=0x559fc1d2d290 finishEv=0x559f984c4d40
      t=487178 FINISH seq=6 cmd=0x559fc1d2d290 finishEv=0x559f984c4d40
      t=606738 START seq=7 cmd=0x559fbd985010 finishEv=0x559f98119c60
      t=684758 FINISH seq=7 cmd=0x559fbd985010 finishEv=0x559f98119c60
      t=810520 START seq=8 cmd=0x559fc1d2f8a0 finishEv=0x559f98482000
      t=1912879 SUSPEND seq=8 cmd=0x559fc1d2f8a0 finishEv=0x559f98482000

FlashChip ch=6 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559fc1d31c10 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7077768
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x559fbd972720 finishEv=0x559f981018f0
      t=685048 FINISH seq=7 cmd=0x559fbd972720 finishEv=0x559f981018f0
      t=789679 START seq=8 cmd=0x559fc1d31c10 finishEv=0x559f98053570
      t=2004679 FINISH seq=8 cmd=0x559fc1d31c10 finishEv=0x559f98053570
      t=3239155 START seq=9 cmd=0x559fc1d31b70 finishEv=0x559f9855c0d0
      t=3302175 FINISH seq=9 cmd=0x559fc1d31b70 finishEv=0x559f9855c0d0
      t=3323016 START seq=10 cmd=0x559fbd976460 finishEv=0x559f981012f0
      t=4538016 FINISH seq=10 cmd=0x559fbd976460 finishEv=0x559f981012f0
      t=5862768 START seq=11 cmd=0x559fc1d31c10 finishEv=0x559f980b8e80
      t=5862768 SUSPEND seq=11 cmd=0x559fc1d31c10 finishEv=0x559f980b8e80

FlashChip ch=7 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559fbd976370 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7044233
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=597438 START seq=7 cmd=0x559fc1d31df0 finishEv=0x559f984b2740
      t=660458 FINISH seq=7 cmd=0x559fc1d31df0 finishEv=0x559f984b2740
      t=769849 START seq=8 cmd=0x559fc1d31a30 finishEv=0x559f980a8a60
      t=1984849 FINISH seq=8 cmd=0x559fc1d31a30 finishEv=0x559f980a8a60
      t=3205620 START seq=9 cmd=0x559fc1d355f0 finishEv=0x559f9816f7b0
      t=3283640 FINISH seq=9 cmd=0x559fc1d355f0 finishEv=0x559f9816f7b0
      t=3304481 START seq=10 cmd=0x559fbd9768c0 finishEv=0x559f982e1320
      t=4519481 FINISH seq=10 cmd=0x559fbd9768c0 finishEv=0x559f982e1320
      t=5829233 START seq=11 cmd=0x559fbd976370 finishEv=0x559f982f8670
      t=5858582 SUSPEND seq=11 cmd=0x559fbd976370 finishEv=0x559f982f8670

FlashChip ch=8 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559fc1d2d330 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7054183
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x559fc1d2f990 finishEv=0x559f984e2ea0
      t=670048 FINISH seq=7 cmd=0x559fc1d2f990 finishEv=0x559f984e2ea0
      t=774679 START seq=8 cmd=0x559fc1d31df0 finishEv=0x559f9816f7b0
      t=1989679 FINISH seq=8 cmd=0x559fc1d31df0 finishEv=0x559f9816f7b0
      t=3215570 START seq=9 cmd=0x559fbd976460 finishEv=0x559f9806a700
      t=3293590 FINISH seq=9 cmd=0x559fbd976460 finishEv=0x559f9806a700
      t=3314431 START seq=10 cmd=0x559fc1d355f0 finishEv=0x559f9855c0d0
      t=4529431 FINISH seq=10 cmd=0x559fc1d355f0 finishEv=0x559f9855c0d0
      t=5839183 START seq=11 cmd=0x559fc1d2d330 finishEv=0x559f98211d50
      t=5865657 SUSPEND seq=11 cmd=0x559fc1d2d330 finishEv=0x559f98211d50

FlashChip ch=9 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559fae339020 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7069254
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=596788 START seq=7 cmd=0x559fc1d31c60 finishEv=0x559f982e1320
      t=674808 FINISH seq=7 cmd=0x559fc1d31c60 finishEv=0x559f982e1320
      t=784199 START seq=8 cmd=0x559fc1d31b70 finishEv=0x559f9806a700
      t=1999199 FINISH seq=8 cmd=0x559fc1d31b70 finishEv=0x559f9806a700
      t=3225090 START seq=9 cmd=0x559fbd97cc40 finishEv=0x559f983a2100
      t=3303110 FINISH seq=9 cmd=0x559fbd97cc40 finishEv=0x559f983a2100
      t=3323951 START seq=10 cmd=0x559fc1d31b70 finishEv=0x559f984c5e80
      t=4538951 FINISH seq=10 cmd=0x559fc1d31b70 finishEv=0x559f984c5e80
      t=5854254 START seq=11 cmd=0x559fae339020 finishEv=0x559f980a0b10
      t=5867167 SUSPEND seq=11 cmd=0x559fae339020 finishEv=0x559f980a0b10

FlashChip ch=10 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559fc1d2d290 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8404175
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=705528 START seq=2 cmd=0x559fc1d37720 finishEv=0x559f983f1060
      t=783548 FINISH seq=2 cmd=0x559fc1d37720 finishEv=0x559f983f1060
      t=2109671 START seq=3 cmd=0x559fc1d31cb0 finishEv=0x559f98053570
      t=3324671 FINISH seq=3 cmd=0x559fc1d31cb0 finishEv=0x559f98053570
      t=3329721 START seq=4 cmd=0x559fc1d2fa30 finishEv=0x559f9814b600
      t=3392741 FINISH seq=4 cmd=0x559fc1d2fa30 finishEv=0x559f9814b600
      t=4643582 START seq=5 cmd=0x559fc1d31df0 finishEv=0x559f984f5500
      t=5858582 FINISH seq=5 cmd=0x559fc1d31df0 finishEv=0x559f984f5500
      t=7189175 START seq=6 cmd=0x559fc1d2d290 finishEv=0x559f981e1610
      t=7199776 SUSPEND seq=6 cmd=0x559fc1d2d290 finishEv=0x559f981e1610

FlashChip ch=10 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559fbd976460 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10954528
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4544721 START seq=4 cmd=0x559fbd97cc40 finishEv=0x559f98133550
      t=4622741 FINISH seq=4 cmd=0x559fbd97cc40 finishEv=0x559f98133550
      t=4654183 START seq=5 cmd=0x559fc1d31cb0 finishEv=0x559f981c91e0
      t=5869183 FINISH seq=5 cmd=0x559fc1d31cb0 finishEv=0x559f981c91e0
      t=7199776 START seq=6 cmd=0x559fbd976460 finishEv=0x559f983902e0
      t=8414776 FINISH seq=6 cmd=0x559fbd976460 finishEv=0x559f983902e0
      t=9640667 START seq=7 cmd=0x559fbd976460 finishEv=0x559f982bcb80
      t=9718687 FINISH seq=7 cmd=0x559fbd976460 finishEv=0x559f982bcb80
      t=9739528 START seq=8 cmd=0x559fbd976460 finishEv=0x559f982a32f0
      t=9870403 SUSPEND seq=8 cmd=0x559fbd976460 finishEv=0x559f982a32f0

FlashChip ch=11 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559fc1d338a0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8388455
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=685048 START seq=2 cmd=0x559fc1d31b70 finishEv=0x559f9849a390
      t=763068 FINISH seq=2 cmd=0x559fc1d31b70 finishEv=0x559f9849a390
      t=2113420 START seq=3 cmd=0x559fbd972720 finishEv=0x559f983ba4d0
      t=3328420 FINISH seq=3 cmd=0x559fbd972720 finishEv=0x559f983ba4d0
      t=3329071 START seq=4 cmd=0x559fc1d31da0 finishEv=0x559f981b2890
      t=3407091 FINISH seq=4 cmd=0x559fc1d31da0 finishEv=0x559f981b2890
      t=4653823 START seq=5 cmd=0x559fc1d2f7b0 finishEv=0x559f983902e0
      t=5868823 FINISH seq=5 cmd=0x559fc1d2f7b0 finishEv=0x559f983902e0
      t=7173455 START seq=6 cmd=0x559fc1d338a0 finishEv=0x559f983b3350
      t=7184568 SUSPEND seq=6 cmd=0x559fc1d338a0 finishEv=0x559f983b3350

FlashChip ch=11 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559fc1d2f800 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=11050306
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4554962 START seq=4 cmd=0x559fc1d2f800 finishEv=0x559f98433ee0
      t=4632982 FINISH seq=4 cmd=0x559fc1d2f800 finishEv=0x559f98433ee0
      t=4664424 START seq=5 cmd=0x559fbd972720 finishEv=0x559f97ffcff0
      t=5879424 FINISH seq=5 cmd=0x559fbd972720 finishEv=0x559f97ffcff0
      t=7295554 START seq=6 cmd=0x559fc1d2f800 finishEv=0x559f98119c00
      t=8510554 FINISH seq=6 cmd=0x559fc1d2f800 finishEv=0x559f98119c00
      t=9736445 START seq=7 cmd=0x559fc1d2f800 finishEv=0x559f984b8470
      t=9814465 FINISH seq=7 cmd=0x559fc1d2f800 finishEv=0x559f984b8470
      t=9835306 START seq=8 cmd=0x559fc1d2f800 finishEv=0x559f983c5f90
      t=9870403 SUSPEND seq=8 cmd=0x559fc1d2f800 finishEv=0x559f983c5f90

FlashChip ch=12 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559fbd9763c0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8358969
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=600899 START seq=2 cmd=0x559fbd976820 finishEv=0x559f9821e620
      t=678919 FINISH seq=2 cmd=0x559fbd976820 finishEv=0x559f9821e620
      t=1925361 START seq=3 cmd=0x559fc1d31d50 finishEv=0x559f9839ca00
      t=3140361 FINISH seq=3 cmd=0x559fc1d31d50 finishEv=0x559f9839ca00
      t=4454802 START seq=4 cmd=0x559fae339020 finishEv=0x559f983ba4d0
      t=4532822 FINISH seq=4 cmd=0x559fae339020 finishEv=0x559f983ba4d0
      t=4619217 START seq=5 cmd=0x559fc1d355f0 finishEv=0x559f9829d5c0
      t=5834217 FINISH seq=5 cmd=0x559fc1d355f0 finishEv=0x559f9829d5c0
      t=7143969 START seq=6 cmd=0x559fbd9763c0 finishEv=0x559f981d0830
      t=7189175 SUSPEND seq=6 cmd=0x559fbd9763c0 finishEv=0x559f981d0830

FlashChip ch=12 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559fa3782020 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5408622
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=167308 START seq=1 cmd=0x559fc1d2f800 finishEv=0x559f98113f30
      t=245328 FINISH seq=1 cmd=0x559fc1d2f800 finishEv=0x559f98113f30
      t=344408 START seq=2 cmd=0x559fc1d2f800 finishEv=0x559f983d2980
      t=422428 FINISH seq=2 cmd=0x559fc1d2f800 finishEv=0x559f983d2980
      t=1668870 START seq=3 cmd=0x559fbd971d10 finishEv=0x559f9812bc60
      t=2883870 FINISH seq=3 cmd=0x559fbd971d10 finishEv=0x559f9812bc60
      t=4193622 START seq=4 cmd=0x559fa3782020 finishEv=0x559f985ab090
      t=4497991 SUSPEND seq=4 cmd=0x559fa3782020 finishEv=0x559f985ab090

FlashChip ch=13 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559fc1d31cb0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8395459
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=644378 START seq=2 cmd=0x559fbd97fcb0 finishEv=0x559f9844bbd0
      t=722398 FINISH seq=2 cmd=0x559fbd97fcb0 finishEv=0x559f9844bbd0
      t=1968840 START seq=3 cmd=0x559fbd9768c0 finishEv=0x559f984c5e80
      t=3183840 FINISH seq=3 cmd=0x559fbd9768c0 finishEv=0x559f984c5e80
      t=4498281 START seq=4 cmd=0x559fc1d31df0 finishEv=0x559f98543d40
      t=4576301 FINISH seq=4 cmd=0x559fc1d31df0 finishEv=0x559f98543d40
      t=4640707 START seq=5 cmd=0x559fbd97fcb0 finishEv=0x559f981b0eb0
      t=5855707 FINISH seq=5 cmd=0x559fbd97fcb0 finishEv=0x559f981b0eb0
      t=7180459 START seq=6 cmd=0x559fc1d31cb0 finishEv=0x559f97ff72c0
      t=7191643 SUSPEND seq=6 cmd=0x559fc1d31cb0 finishEv=0x559f97ff72c0

FlashChip ch=13 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559fbd971d10 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5414102
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x559fc1d2f7b0 finishEv=0x559f982f92d0
      t=225568 FINISH seq=1 cmd=0x559fc1d2f7b0 finishEv=0x559f982f92d0
      t=334888 START seq=2 cmd=0x559fc1d338f0 finishEv=0x559f98133550
      t=412908 FINISH seq=2 cmd=0x559fc1d338f0 finishEv=0x559f98133550
      t=1659350 START seq=3 cmd=0x559fbd976870 finishEv=0x559f982bcb80
      t=2874350 FINISH seq=3 cmd=0x559fbd976870 finishEv=0x559f982bcb80
      t=4199102 START seq=4 cmd=0x559fbd971d10 finishEv=0x559f981c3450
      t=4519481 SUSPEND seq=4 cmd=0x559fbd971d10 finishEv=0x559f981c3450

FlashChip ch=14 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559fc1d31df0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8405409
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=619138 START seq=2 cmd=0x559fc1d31bc0 finishEv=0x559f9855c0d0
      t=697158 FINISH seq=2 cmd=0x559fc1d31bc0 finishEv=0x559f9855c0d0
      t=1943600 START seq=3 cmd=0x559fc1d2f800 finishEv=0x559f9832a670
      t=3158600 FINISH seq=3 cmd=0x559fc1d2f800 finishEv=0x559f9832a670
      t=4458041 START seq=4 cmd=0x559fc1d31d50 finishEv=0x559f9839ca00
      t=4536061 FINISH seq=4 cmd=0x559fc1d31d50 finishEv=0x559f9839ca00
      t=4650657 START seq=5 cmd=0x559fbd97cc40 finishEv=0x559f9840eb80
      t=5865657 FINISH seq=5 cmd=0x559fbd97cc40 finishEv=0x559f9840eb80
      t=7190409 START seq=6 cmd=0x559fc1d31df0 finishEv=0x559f9833a600
      t=7193575 SUSPEND seq=6 cmd=0x559fc1d31df0 finishEv=0x559f9833a600

FlashChip ch=14 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559fbd976870 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5418862
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x559fc1d2f6c0 finishEv=0x559f98144610
      t=240568 FINISH seq=1 cmd=0x559fc1d2f6c0 finishEv=0x559f98144610
      t=339648 START seq=2 cmd=0x559fc1d2f6c0 finishEv=0x559f9803b1a0
      t=417668 FINISH seq=2 cmd=0x559fc1d2f6c0 finishEv=0x559f9803b1a0
      t=1664110 START seq=3 cmd=0x559fc1d2f850 finishEv=0x559f9851fca0
      t=2879110 FINISH seq=3 cmd=0x559fc1d2f850 finishEv=0x559f9851fca0
      t=4203862 START seq=4 cmd=0x559fbd976870 finishEv=0x559f98039fa0
      t=4529431 SUSPEND seq=4 cmd=0x559fbd976870 finishEv=0x559f98039fa0

FlashChip ch=15 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559fbdc650c0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=6987263
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=520348 START seq=7 cmd=0x559fc1d2f800 finishEv=0x559f981018f0
      t=583368 FINISH seq=7 cmd=0x559fc1d2f800 finishEv=0x559f981018f0
      t=697879 START seq=8 cmd=0x559fc1d31d50 finishEv=0x559f98439610
      t=1912879 FINISH seq=8 cmd=0x559fc1d31d50 finishEv=0x559f98439610
      t=3138770 START seq=9 cmd=0x559fae339020 finishEv=0x559f981b2890
      t=3216790 FINISH seq=9 cmd=0x559fae339020 finishEv=0x559f981b2890
      t=3237631 START seq=10 cmd=0x559fbd976410 finishEv=0x559f98076160
      t=4452631 FINISH seq=10 cmd=0x559fbd976410 finishEv=0x559f98076160
      t=5772263 START seq=11 cmd=0x559fbdc650c0 finishEv=0x559f9814b600
      t=5822812 SUSPEND seq=11 cmd=0x559fbdc650c0 finishEv=0x559f9814b600

FlashChip ch=15 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559fbd977050 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=4094471
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=78758 START seq=1 cmd=0x559fc1d2fa30 finishEv=0x559f9841aef0
      t=156778 FINISH seq=1 cmd=0x559fc1d2fa30 finishEv=0x559f9841aef0
      t=240858 START seq=2 cmd=0x559fc1d2fa30 finishEv=0x559f981012f0
      t=318878 FINISH seq=2 cmd=0x559fc1d2fa30 finishEv=0x559f981012f0
      t=428269 START seq=3 cmd=0x559fc1d31a80 finishEv=0x559f98348850
      t=1643269 FINISH seq=3 cmd=0x559fc1d31a80 finishEv=0x559f98348850
      t=2879471 START seq=4 cmd=0x559fbd977050 finishEv=0x559f98310ac0
      t=2879471 SUSPEND seq=4 cmd=0x559fbd977050 finishEv=0x559f98310ac0


### H1 PHY outstanding die dump (sim_time=8600000001000)

unmatched_finish_events=0

FlashChip ch=0 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56481ba59900 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3308590
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x56481ba53190 finishEv=0x5647f22525f0
      t=585968 FINISH seq=1 cmd=0x56481ba53190 finishEv=0x5647f22525f0
      t=680288 START seq=2 cmd=0x56481ba59900 finishEv=0x56480aac99e0
      t=758308 FINISH seq=2 cmd=0x56481ba59900 finishEv=0x56480aac99e0
      t=2093590 START seq=3 cmd=0x56481ba59900 finishEv=0x5647f2252590
      t=2883870 SUSPEND seq=3 cmd=0x56481ba59900 finishEv=0x5647f2252590

FlashChip ch=0 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56481ba531e0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8383695
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=695578 START seq=2 cmd=0x56481ba57cc0 finishEv=0x5647f1dc6b30
      t=773598 FINISH seq=2 cmd=0x56481ba57cc0 finishEv=0x5647f1dc6b30
      t=2104191 START seq=3 cmd=0x56481ba57db0 finishEv=0x5647f2221250
      t=3319191 FINISH seq=3 cmd=0x56481ba57db0 finishEv=0x5647f2221250
      t=4545082 START seq=4 cmd=0x56481ba57c20 finishEv=0x5647f1da8ad0
      t=4608102 FINISH seq=4 cmd=0x56481ba57c20 finishEv=0x5647f1da8ad0
      t=4628943 START seq=5 cmd=0x56481ba57b80 finishEv=0x5647f2239600
      t=5843943 FINISH seq=5 cmd=0x56481ba57b80 finishEv=0x5647f2239600
      t=7168695 START seq=6 cmd=0x56481ba531e0 finishEv=0x5647f2116ae0
      t=7208284 SUSPEND seq=6 cmd=0x56481ba531e0 finishEv=0x5647f2116ae0

FlashChip ch=1 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56481ba53190 CommandFinishEvent=0 LiveFinishSequence=3 Expected_finish_time=3329431
    SuspendedCMD code=PROGRAM DieFinishSequence=3
    last 6 phy events (oldest first):
      t=507948 START seq=1 cmd=0x56481ba59900 finishEv=0x5647f2282570
      t=585968 FINISH seq=1 cmd=0x56481ba59900 finishEv=0x5647f2282570
      t=695288 START seq=2 cmd=0x56481ba598b0 finishEv=0x5647f1d78390
      t=773308 FINISH seq=2 cmd=0x56481ba598b0 finishEv=0x5647f1d78390
      t=2114431 START seq=3 cmd=0x56481ba53190 finishEv=0x5647f21d9a80
      t=3138480 SUSPEND seq=3 cmd=0x56481ba53190 finishEv=0x5647f21d9a80

FlashChip ch=1 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5648176a0b80 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8406919
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=680578 START seq=2 cmd=0x56481ba53190 finishEv=0x5647f22820f0
      t=758598 FINISH seq=2 cmd=0x56481ba53190 finishEv=0x5647f22820f0
      t=2005040 START seq=3 cmd=0x56481ba57e00 finishEv=0x5647f2287ee0
      t=3220040 FINISH seq=3 cmd=0x56481ba57e00 finishEv=0x5647f2287ee0
      t=4553306 START seq=4 cmd=0x56481ba57cc0 finishEv=0x5647f1ddeea0
      t=4631326 FINISH seq=4 cmd=0x56481ba57cc0 finishEv=0x5647f1ddeea0
      t=4652167 START seq=5 cmd=0x56481ba57d60 finishEv=0x5647f2287ee0
      t=5867167 FINISH seq=5 cmd=0x56481ba57d60 finishEv=0x5647f2287ee0
      t=7191919 START seq=6 cmd=0x5648176a0b80 finishEv=0x5647f2282570
      t=7208284 SUSPEND seq=6 cmd=0x5648176a0b80 finishEv=0x5647f2282570

FlashChip ch=2 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56481769c790 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x5648176b0bf0 finishEv=0x5647f1e9ad30
      t=319598 FINISH seq=4 cmd=0x5648176b0bf0 finishEv=0x5647f1e9ad30
      t=340368 START seq=5 cmd=0x5648176b0bf0 finishEv=0x5647f1d4d900
      t=403388 FINISH seq=5 cmd=0x5648176b0bf0 finishEv=0x5647f1d4d900
      t=424158 START seq=6 cmd=0x56481ba59900 finishEv=0x5647f1e6a630
      t=487178 FINISH seq=6 cmd=0x56481ba59900 finishEv=0x5647f1e6a630
      t=606738 START seq=7 cmd=0x56481ba57db0 finishEv=0x5647f1da8ad0
      t=684758 FINISH seq=7 cmd=0x56481ba57db0 finishEv=0x5647f1da8ad0
      t=814629 START seq=8 cmd=0x56481769c790 finishEv=0x5647f2189f20
      t=1643269 SUSPEND seq=8 cmd=0x56481769c790 finishEv=0x5647f2189f20

FlashChip ch=3 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5647f2338560 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2034749
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x56481ba59900 finishEv=0x5647f1d4a030
      t=319598 FINISH seq=4 cmd=0x56481ba59900 finishEv=0x5647f1d4a030
      t=340368 START seq=5 cmd=0x56481ba57a90 finishEv=0x5647f2221670
      t=403388 FINISH seq=5 cmd=0x56481ba57a90 finishEv=0x5647f2221670
      t=424158 START seq=6 cmd=0x56481ba59860 finishEv=0x5647f2141510
      t=487178 FINISH seq=6 cmd=0x56481ba59860 finishEv=0x5647f2141510
      t=606738 START seq=7 cmd=0x56481ba559f0 finishEv=0x5647f2177980
      t=684758 FINISH seq=7 cmd=0x56481ba559f0 finishEv=0x5647f2177980
      t=819749 START seq=8 cmd=0x5647f2338560 finishEv=0x5647f1fdc9f0
      t=1648749 SUSPEND seq=8 cmd=0x5647f2338560 finishEv=0x5647f1fdc9f0

FlashChip ch=4 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5648176aaa90 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2029629
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x56481ba556d0 finishEv=0x5647f21465e0
      t=319598 FINISH seq=4 cmd=0x56481ba556d0 finishEv=0x5647f21465e0
      t=340368 START seq=5 cmd=0x56481ba57ae0 finishEv=0x5647f20e6dc0
      t=403388 FINISH seq=5 cmd=0x56481ba57ae0 finishEv=0x5647f20e6dc0
      t=424158 START seq=6 cmd=0x56481ba55860 finishEv=0x5647f221b520
      t=487178 FINISH seq=6 cmd=0x56481ba55860 finishEv=0x5647f221b520
      t=606738 START seq=7 cmd=0x5647f2338560 finishEv=0x5648130e84f0
      t=684758 FINISH seq=7 cmd=0x5647f2338560 finishEv=0x5648130e84f0
      t=814629 START seq=8 cmd=0x5648176aaa90 finishEv=0x5647f2288000
      t=1653509 SUSPEND seq=8 cmd=0x5648176aaa90 finishEv=0x5647f2288000

FlashChip ch=4 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56481ba559f0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10973637
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=3354671 START seq=4 cmd=0x56481ba57d10 finishEv=0x5647f21290e0
      t=3432691 FINISH seq=4 cmd=0x56481ba57d10 finishEv=0x5647f21290e0
      t=4679133 START seq=5 cmd=0x56481ba559a0 finishEv=0x5647f1d9c180
      t=5894133 FINISH seq=5 cmd=0x56481ba559a0 finishEv=0x5647f1d9c180
      t=7218885 START seq=6 cmd=0x56481ba559f0 finishEv=0x5647f1fc9310
      t=8433885 FINISH seq=6 cmd=0x56481ba559f0 finishEv=0x5647f1fc9310
      t=8434175 START seq=7 cmd=0x56481ba559f0 finishEv=0x5647f1eeb510
      t=8512195 FINISH seq=7 cmd=0x56481ba559f0 finishEv=0x5647f1eeb510
      t=9758637 START seq=8 cmd=0x56481ba559f0 finishEv=0x5647f1d83df0
      t=9870403 SUSPEND seq=8 cmd=0x56481ba559f0 finishEv=0x5647f1d83df0

FlashChip ch=5 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56481ba57c70 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2004389
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x56481ba57bd0 finishEv=0x5647f1d7a490
      t=319598 FINISH seq=4 cmd=0x56481ba57bd0 finishEv=0x5647f1d7a490
      t=340368 START seq=5 cmd=0x56481ba57b30 finishEv=0x5647f20ff990
      t=403388 FINISH seq=5 cmd=0x56481ba57b30 finishEv=0x5647f20ff990
      t=424158 START seq=6 cmd=0x5648176aaa90 finishEv=0x5647f222d910
      t=487178 FINISH seq=6 cmd=0x5648176aaa90 finishEv=0x5647f222d910
      t=581498 START seq=7 cmd=0x56481ba57d60 finishEv=0x5647f1d35610
      t=659518 FINISH seq=7 cmd=0x56481ba57d60 finishEv=0x5647f1d35610
      t=789389 START seq=8 cmd=0x56481ba57c70 finishEv=0x5647f20e6280
      t=1658269 SUSPEND seq=8 cmd=0x56481ba57c70 finishEv=0x5647f20e6280

FlashChip ch=5 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56481ba55770 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10933397
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4555032 START seq=4 cmd=0x5648176b0bf0 finishEv=0x5647f1d6ba20
      t=4618052 FINISH seq=4 cmd=0x5648176b0bf0 finishEv=0x5647f1d6ba20
      t=4638893 START seq=5 cmd=0x56481769c470 finishEv=0x5647f2221670
      t=5853893 FINISH seq=5 cmd=0x56481769c470 finishEv=0x5647f2221670
      t=7178645 START seq=6 cmd=0x56481ba55770 finishEv=0x5647f214cf10
      t=8393645 FINISH seq=6 cmd=0x56481ba55770 finishEv=0x5647f214cf10
      t=9619536 START seq=7 cmd=0x56481ba55770 finishEv=0x5647f214cf10
      t=9697556 FINISH seq=7 cmd=0x56481ba55770 finishEv=0x5647f214cf10
      t=9718397 START seq=8 cmd=0x56481ba55770 finishEv=0x5647f1eef200
      t=9870403 SUSPEND seq=8 cmd=0x56481ba55770 finishEv=0x5647f1eef200

FlashChip ch=6 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56481ba55860 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=2025520
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=256578 START seq=4 cmd=0x56481ba57c20 finishEv=0x5647f1d18810
      t=319598 FINISH seq=4 cmd=0x56481ba57c20 finishEv=0x5647f1d18810
      t=340368 START seq=5 cmd=0x56481ba597c0 finishEv=0x5647f1e52280
      t=403388 FINISH seq=5 cmd=0x56481ba597c0 finishEv=0x5647f1e52280
      t=424158 START seq=6 cmd=0x56481ba53140 finishEv=0x5647f21d2a30
      t=487178 FINISH seq=6 cmd=0x56481ba53140 finishEv=0x5647f21d2a30
      t=606738 START seq=7 cmd=0x5648176aaa90 finishEv=0x5647f1e3fc80
      t=684758 FINISH seq=7 cmd=0x5648176aaa90 finishEv=0x5647f1e3fc80
      t=810520 START seq=8 cmd=0x56481ba55860 finishEv=0x5647f2177980
      t=1912879 SUSPEND seq=8 cmd=0x56481ba55860 finishEv=0x5647f2177980

FlashChip ch=6 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56481ba57c20 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7077768
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x5648176b0bf0 finishEv=0x5647f1e27910
      t=685048 FINISH seq=7 cmd=0x5648176b0bf0 finishEv=0x5647f1e27910
      t=789679 START seq=8 cmd=0x56481ba57c20 finishEv=0x5647f1d79590
      t=2004679 FINISH seq=8 cmd=0x56481ba57c20 finishEv=0x5647f1d79590
      t=3239155 START seq=9 cmd=0x56481ba57b80 finishEv=0x5647f2239600
      t=3302175 FINISH seq=9 cmd=0x56481ba57b80 finishEv=0x5647f2239600
      t=3323016 START seq=10 cmd=0x56481769c470 finishEv=0x5647f20ff990
      t=4538016 FINISH seq=10 cmd=0x56481769c470 finishEv=0x5647f20ff990
      t=5862768 START seq=11 cmd=0x56481ba57c20 finishEv=0x5647f1ddeea0
      t=5862768 SUSPEND seq=11 cmd=0x56481ba57c20 finishEv=0x5647f1ddeea0

FlashChip ch=7 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56481769c380 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7044233
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=597438 START seq=7 cmd=0x56481ba57e00 finishEv=0x5647f21a8020
      t=660458 FINISH seq=7 cmd=0x56481ba57e00 finishEv=0x5647f21a8020
      t=769849 START seq=8 cmd=0x56481ba55810 finishEv=0x5647f1eb5160
      t=1984849 FINISH seq=8 cmd=0x56481ba55810 finishEv=0x5647f1eb5160
      t=3205620 START seq=9 cmd=0x56481ba531e0 finishEv=0x5647f1f6f640
      t=3283640 FINISH seq=9 cmd=0x56481ba531e0 finishEv=0x5647f1f6f640
      t=3304481 START seq=10 cmd=0x56481769c8d0 finishEv=0x5647f22b2c50
      t=4519481 FINISH seq=10 cmd=0x56481769c8d0 finishEv=0x5647f22b2c50
      t=5829233 START seq=11 cmd=0x56481769c380 finishEv=0x5647f2067220
      t=5858582 SUSPEND seq=11 cmd=0x56481769c380 finishEv=0x5647f2067220

FlashChip ch=8 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56481ba57db0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7054183
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=607028 START seq=7 cmd=0x56481ba559a0 finishEv=0x5647f21c03b0
      t=670048 FINISH seq=7 cmd=0x56481ba559a0 finishEv=0x5647f21c03b0
      t=774679 START seq=8 cmd=0x56481ba57e00 finishEv=0x5647f1f6f640
      t=1989679 FINISH seq=8 cmd=0x56481ba57e00 finishEv=0x5647f1f6f640
      t=3215570 START seq=9 cmd=0x56481769c470 finishEv=0x5647f1da8ad0
      t=3293590 FINISH seq=9 cmd=0x56481769c470 finishEv=0x5647f1da8ad0
      t=3314431 START seq=10 cmd=0x56481ba531e0 finishEv=0x5647f2239600
      t=4529431 FINISH seq=10 cmd=0x56481ba531e0 finishEv=0x5647f2239600
      t=5839183 START seq=11 cmd=0x56481ba57db0 finishEv=0x5647f1dcc860
      t=5865657 SUSPEND seq=11 cmd=0x56481ba57db0 finishEv=0x5647f1dcc860

FlashChip ch=9 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56481ba57b30 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=7069254
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=596788 START seq=7 cmd=0x56481ba57c70 finishEv=0x5647f22b2c50
      t=674808 FINISH seq=7 cmd=0x56481ba57c70 finishEv=0x5647f22b2c50
      t=784199 START seq=8 cmd=0x56481ba57b80 finishEv=0x5647f1da8ad0
      t=1999199 FINISH seq=8 cmd=0x56481ba57b80 finishEv=0x5647f1da8ad0
      t=3225090 START seq=9 cmd=0x5648176a0b80 finishEv=0x5647f20afd30
      t=3303110 FINISH seq=9 cmd=0x5648176a0b80 finishEv=0x5647f20afd30
      t=3323951 START seq=10 cmd=0x56481ba57b80 finishEv=0x5647f1f3f300
      t=4538951 FINISH seq=10 cmd=0x56481ba57b80 finishEv=0x5647f1f3f300
      t=5854254 START seq=11 cmd=0x56481ba57b30 finishEv=0x5647f1dc6b30
      t=5867167 SUSPEND seq=11 cmd=0x56481ba57b30 finishEv=0x5647f1dc6b30

FlashChip ch=10 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56481ba53140 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8404175
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=705528 START seq=2 cmd=0x56481769c790 finishEv=0x5647f21d9a80
      t=783548 FINISH seq=2 cmd=0x56481769c790 finishEv=0x5647f21d9a80
      t=2109671 START seq=3 cmd=0x56481ba57cc0 finishEv=0x5647f1d79590
      t=3324671 FINISH seq=3 cmd=0x56481ba57cc0 finishEv=0x5647f1d79590
      t=3329721 START seq=4 cmd=0x56481ba55a40 finishEv=0x5647f2287fa0
      t=3392741 FINISH seq=4 cmd=0x56481ba55a40 finishEv=0x5647f2287fa0
      t=4643582 START seq=5 cmd=0x56481ba57e00 finishEv=0x5647f2203190
      t=5858582 FINISH seq=5 cmd=0x56481ba57e00 finishEv=0x5647f2203190
      t=7189175 START seq=6 cmd=0x56481ba53140 finishEv=0x5647f1d9c180
      t=7199776 SUSPEND seq=6 cmd=0x56481ba53140 finishEv=0x5647f1d9c180

FlashChip ch=10 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56481769c470 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=10954528
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4544721 START seq=4 cmd=0x5648176a0b80 finishEv=0x5647f2282570
      t=4622741 FINISH seq=4 cmd=0x5648176a0b80 finishEv=0x5647f2282570
      t=4654183 START seq=5 cmd=0x56481ba57cc0 finishEv=0x5647f1d83df0
      t=5869183 FINISH seq=5 cmd=0x56481ba57cc0 finishEv=0x5647f1d83df0
      t=7199776 START seq=6 cmd=0x56481769c470 finishEv=0x5647f1eeb510
      t=8414776 FINISH seq=6 cmd=0x56481769c470 finishEv=0x5647f1eeb510
      t=9640667 START seq=7 cmd=0x56481769c470 finishEv=0x5647f2123140
      t=9718687 FINISH seq=7 cmd=0x56481769c470 finishEv=0x5647f2123140
      t=9739528 START seq=8 cmd=0x56481769c470 finishEv=0x5647f1e5dce0
      t=9870403 SUSPEND seq=8 cmd=0x56481769c470 finishEv=0x5647f1e5dce0

FlashChip ch=11 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56481ba598b0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8388455
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=685048 START seq=2 cmd=0x56481ba57b80 finishEv=0x5647f218fcb0
      t=763068 FINISH seq=2 cmd=0x56481ba57b80 finishEv=0x5647f218fcb0
      t=2113420 START seq=3 cmd=0x5648176b0bf0 finishEv=0x5647f21290e0
      t=3328420 FINISH seq=3 cmd=0x5648176b0bf0 finishEv=0x5647f21290e0
      t=3329071 START seq=4 cmd=0x56481ba559f0 finishEv=0x5647f20259e0
      t=3407091 FINISH seq=4 cmd=0x56481ba559f0 finishEv=0x5647f20259e0
      t=4653823 START seq=5 cmd=0x56481ba55770 finishEv=0x5647f1eeb510
      t=5868823 FINISH seq=5 cmd=0x56481ba55770 finishEv=0x5647f1eeb510
      t=7173455 START seq=6 cmd=0x56481ba598b0 finishEv=0x5647f20d9370
      t=7184568 SUSPEND seq=6 cmd=0x56481ba598b0 finishEv=0x5647f20d9370

FlashChip ch=11 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56481ba557c0 CommandFinishEvent=0 LiveFinishSequence=8 Expected_finish_time=11050306
    SuspendedCMD code=PROGRAM DieFinishSequence=8
    last 10 phy events (oldest first):
      t=4554962 START seq=4 cmd=0x56481ba557c0 finishEv=0x5647f22e8d80
      t=4632982 FINISH seq=4 cmd=0x56481ba557c0 finishEv=0x5647f22e8d80
      t=4664424 START seq=5 cmd=0x5648176b0bf0 finishEv=0x5647f1de6970
      t=5879424 FINISH seq=5 cmd=0x5648176b0bf0 finishEv=0x5647f1de6970
      t=7295554 START seq=6 cmd=0x56481ba557c0 finishEv=0x5647f1e57f50
      t=8510554 FINISH seq=6 cmd=0x56481ba557c0 finishEv=0x5647f1e57f50
      t=9736445 START seq=7 cmd=0x56481ba557c0 finishEv=0x5647f2072ce0
      t=9814465 FINISH seq=7 cmd=0x56481ba557c0 finishEv=0x5647f2072ce0
      t=9835306 START seq=8 cmd=0x56481ba557c0 finishEv=0x5647f211c7b0
      t=9870403 SUSPEND seq=8 cmd=0x56481ba557c0 finishEv=0x5647f211c7b0

FlashChip ch=12 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56481769c3d0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8358969
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=600899 START seq=2 cmd=0x56481769c830 finishEv=0x5647f1f8d090
      t=678919 FINISH seq=2 cmd=0x56481769c830 finishEv=0x5647f1f8d090
      t=1925361 START seq=3 cmd=0x56481ba57d60 finishEv=0x5647f206e6f0
      t=3140361 FINISH seq=3 cmd=0x56481ba57d60 finishEv=0x5647f206e6f0
      t=4454802 START seq=4 cmd=0x56481ba57b30 finishEv=0x5647f21290e0
      t=4532822 FINISH seq=4 cmd=0x56481ba57b30 finishEv=0x5647f21290e0
      t=4619217 START seq=5 cmd=0x56481ba531e0 finishEv=0x5647f1e0f580
      t=5834217 FINISH seq=5 cmd=0x56481ba531e0 finishEv=0x5647f1e0f580
      t=7143969 START seq=6 cmd=0x56481769c3d0 finishEv=0x5647f20b6c60
      t=7189175 SUSPEND seq=6 cmd=0x56481769c3d0 finishEv=0x5647f20b6c60

FlashChip ch=12 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5648117dcbd0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5408622
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=167308 START seq=1 cmd=0x56481ba557c0 finishEv=0x5647f1e52280
      t=245328 FINISH seq=1 cmd=0x56481ba557c0 finishEv=0x5647f1e52280
      t=344408 START seq=2 cmd=0x56481ba557c0 finishEv=0x5647f20e0550
      t=422428 FINISH seq=2 cmd=0x56481ba557c0 finishEv=0x5647f20e0550
      t=1668870 START seq=3 cmd=0x564817697be0 finishEv=0x5647f1e39950
      t=2883870 FINISH seq=3 cmd=0x564817697be0 finishEv=0x5647f1e39950
      t=4193622 START seq=4 cmd=0x5648117dcbd0 finishEv=0x5647f1de06a0
      t=4497991 SUSPEND seq=4 cmd=0x5648117dcbd0 finishEv=0x5647f1de06a0

FlashChip ch=13 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56481ba57cc0 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8395459
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=644378 START seq=2 cmd=0x5648176a5be0 finishEv=0x5647f21ba620
      t=722398 FINISH seq=2 cmd=0x5648176a5be0 finishEv=0x5647f21ba620
      t=1968840 START seq=3 cmd=0x56481769c8d0 finishEv=0x5647f1f3f300
      t=3183840 FINISH seq=3 cmd=0x56481769c8d0 finishEv=0x5647f1f3f300
      t=4498281 START seq=4 cmd=0x56481ba57e00 finishEv=0x5647f2208ec0
      t=4576301 FINISH seq=4 cmd=0x56481ba57e00 finishEv=0x5647f2208ec0
      t=4640707 START seq=5 cmd=0x5648176a5be0 finishEv=0x5647f1d6ba20
      t=5855707 FINISH seq=5 cmd=0x5648176a5be0 finishEv=0x5647f1d6ba20
      t=7180459 START seq=6 cmd=0x56481ba57cc0 finishEv=0x5647f1d355b0
      t=7191643 SUSPEND seq=6 cmd=0x56481ba57cc0 finishEv=0x5647f1d355b0

FlashChip ch=13 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x564817697be0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5414102
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x56481ba55770 finishEv=0x5647f1f81fa0
      t=225568 FINISH seq=1 cmd=0x56481ba55770 finishEv=0x5647f1f81fa0
      t=334888 START seq=2 cmd=0x56481ba59900 finishEv=0x5647f2282570
      t=412908 FINISH seq=2 cmd=0x56481ba59900 finishEv=0x5647f2282570
      t=1659350 START seq=3 cmd=0x56481769c880 finishEv=0x5647f2123140
      t=2874350 FINISH seq=3 cmd=0x56481769c880 finishEv=0x5647f2123140
      t=4199102 START seq=4 cmd=0x564817697be0 finishEv=0x5647f1f01840
      t=4519481 SUSPEND seq=4 cmd=0x564817697be0 finishEv=0x5647f1f01840

FlashChip ch=14 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56481ba57e00 CommandFinishEvent=0 LiveFinishSequence=6 Expected_finish_time=8405409
    SuspendedCMD code=PROGRAM DieFinishSequence=6
    last 10 phy events (oldest first):
      t=619138 START seq=2 cmd=0x56481ba57bd0 finishEv=0x5647f2239600
      t=697158 FINISH seq=2 cmd=0x56481ba57bd0 finishEv=0x5647f2239600
      t=1943600 START seq=3 cmd=0x56481ba557c0 finishEv=0x5647f2190a30
      t=3158600 FINISH seq=3 cmd=0x56481ba557c0 finishEv=0x5647f2190a30
      t=4458041 START seq=4 cmd=0x56481ba57d60 finishEv=0x5647f206e6f0
      t=4536061 FINISH seq=4 cmd=0x56481ba57d60 finishEv=0x5647f206e6f0
      t=4650657 START seq=5 cmd=0x5648176a0b80 finishEv=0x5647f214cf10
      t=5865657 FINISH seq=5 cmd=0x5648176a0b80 finishEv=0x5647f214cf10
      t=7190409 START seq=6 cmd=0x56481ba57e00 finishEv=0x5647f2060620
      t=7193575 SUSPEND seq=6 cmd=0x56481ba57e00 finishEv=0x5647f2060620

FlashChip ch=14 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56481769c880 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5418862
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x56481ba55680 finishEv=0x5647f1e82960
      t=240568 FINISH seq=1 cmd=0x56481ba55680 finishEv=0x5647f1e82960
      t=339648 START seq=2 cmd=0x56481ba55680 finishEv=0x5647f1d611c0
      t=417668 FINISH seq=2 cmd=0x56481ba55680 finishEv=0x5647f1d611c0
      t=1664110 START seq=3 cmd=0x5648176b0c40 finishEv=0x5647f2221d30
      t=2879110 FINISH seq=3 cmd=0x5648176b0c40 finishEv=0x5647f2221d30
      t=4203862 START seq=4 cmd=0x56481769c880 finishEv=0x5647f1d78390
      t=4529431 SUSPEND seq=4 cmd=0x56481769c880 finishEv=0x5647f1d78390

FlashChip ch=15 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5647fd4b0fd0 CommandFinishEvent=0 LiveFinishSequence=11 Expected_finish_time=6987263
    SuspendedCMD code=PROGRAM DieFinishSequence=11
    last 10 phy events (oldest first):
      t=520348 START seq=7 cmd=0x56481ba557c0 finishEv=0x5647f1e27910
      t=583368 FINISH seq=7 cmd=0x56481ba557c0 finishEv=0x5647f1e27910
      t=697879 START seq=8 cmd=0x56481ba57d60 finishEv=0x5647f2116ae0
      t=1912879 FINISH seq=8 cmd=0x56481ba57d60 finishEv=0x5647f2116ae0
      t=3138770 START seq=9 cmd=0x56481ba57b30 finishEv=0x5647f20259e0
      t=3216790 FINISH seq=9 cmd=0x56481ba57b30 finishEv=0x5647f20259e0
      t=3237631 START seq=10 cmd=0x56481769c420 finishEv=0x5647f1d31920
      t=4452631 FINISH seq=10 cmd=0x56481769c420 finishEv=0x5647f1d31920
      t=5772263 START seq=11 cmd=0x5647fd4b0fd0 finishEv=0x5647f2287fa0
      t=5822812 SUSPEND seq=11 cmd=0x5647fd4b0fd0 finishEv=0x5647f2287fa0

FlashChip ch=15 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x56481ba57a40 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=4094471
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=78758 START seq=1 cmd=0x56481ba55a40 finishEv=0x5647f1d18810
      t=156778 FINISH seq=1 cmd=0x56481ba55a40 finishEv=0x5647f1d18810
      t=240858 START seq=2 cmd=0x56481ba55a40 finishEv=0x5647f20ff990
      t=318878 FINISH seq=2 cmd=0x56481ba55a40 finishEv=0x5647f20ff990
      t=428269 START seq=3 cmd=0x56481ba57a90 finishEv=0x5647f1d7a490
      t=1643269 FINISH seq=3 cmd=0x56481ba57a90 finishEv=0x5647f1d7a490
      t=2879471 START seq=4 cmd=0x56481ba57a40 finishEv=0x5647f1fedf30
      t=2879471 SUSPEND seq=4 cmd=0x56481ba57a40 finishEv=0x5647f1fedf30


### H1 PHY outstanding die dump (sim_time=250000003570)

unmatched_finish_events=0

FlashChip ch=0 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559056778a10 CommandFinishEvent=0 LiveFinishSequence=2 Expected_finish_time=3095800
    SuspendedCMD code=PROGRAM DieFinishSequence=2
    last 4 phy events (oldest first):
      t=540618 START seq=1 cmd=0x55905676b290 finishEv=0x5590310294e0
      t=603638 FINISH seq=1 cmd=0x55905676b290 finishEv=0x5590310294e0
      t=1880800 START seq=2 cmd=0x559056778a10 finishEv=0x5590312cf0c0
      t=2875070 SUSPEND seq=2 cmd=0x559056778a10 finishEv=0x5590312cf0c0

FlashChip ch=1 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559031719fa0 CommandFinishEvent=0 LiveFinishSequence=2 Expected_finish_time=3095800
    SuspendedCMD code=PROGRAM DieFinishSequence=2
    last 4 phy events (oldest first):
      t=540618 START seq=1 cmd=0x559056778a10 finishEv=0x559031254870
      t=603638 FINISH seq=1 cmd=0x559056778a10 finishEv=0x559031254870
      t=1880800 START seq=2 cmd=0x559031719fa0 finishEv=0x5590313cc180
      t=2875070 SUSPEND seq=2 cmd=0x559031719fa0 finishEv=0x5590313cc180

FlashChip ch=2 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559056816050 CommandFinishEvent=0 LiveFinishSequence=7 Expected_finish_time=1859309
    SuspendedCMD code=PROGRAM DieFinishSequence=7
    last 10 phy events (oldest first):
      t=173438 START seq=3 cmd=0x55903171a360 finishEv=0x5590312e7430
      t=236458 FINISH seq=3 cmd=0x55903171a360 finishEv=0x5590312e7430
      t=277708 START seq=4 cmd=0x55903171c5e0 finishEv=0x55903101c010
      t=340728 FINISH seq=4 cmd=0x55903171c5e0 finishEv=0x55903101c010
      t=361498 START seq=5 cmd=0x55903171a130 finishEv=0x559031038e70
      t=424518 FINISH seq=5 cmd=0x55903171a130 finishEv=0x559031038e70
      t=445288 START seq=6 cmd=0x5590567e6380 finishEv=0x559031114420
      t=508308 FINISH seq=6 cmd=0x5590567e6380 finishEv=0x559031114420
      t=644309 START seq=7 cmd=0x559056816050 finishEv=0x5590310b3700
      t=1649469 SUSPEND seq=7 cmd=0x559056816050 finishEv=0x5590310b3700

FlashChip ch=2 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55905676c360 CommandFinishEvent=0 LiveFinishSequence=5 Expected_finish_time=8218565
    SuspendedCMD code=PROGRAM DieFinishSequence=5
    last 10 phy events (oldest first):
      t=530668 START seq=1 cmd=0x559031403d00 finishEv=0x5590311ac960
      t=593688 FINISH seq=1 cmd=0x559031403d00 finishEv=0x5590311ac960
      t=1880511 START seq=2 cmd=0x55905676c400 finishEv=0x5590313adb20
      t=3095511 FINISH seq=2 cmd=0x55905676c400 finishEv=0x5590313adb20
      t=3169351 START seq=3 cmd=0x55905676c400 finishEv=0x559031016ee0
      t=3232371 FINISH seq=3 cmd=0x55905676c400 finishEv=0x559031016ee0
      t=4552363 START seq=4 cmd=0x559056815f10 finishEv=0x5590312c1bf0
      t=5767363 FINISH seq=4 cmd=0x559056815f10 finishEv=0x5590312c1bf0
      t=7003565 START seq=5 cmd=0x55905676c360 finishEv=0x559030f42280
      t=7003565 SUSPEND seq=5 cmd=0x55905676c360 finishEv=0x559030f42280

FlashChip ch=3 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55903171c720 CommandFinishEvent=0 LiveFinishSequence=7 Expected_finish_time=1864429
    SuspendedCMD code=PROGRAM DieFinishSequence=7
    last 10 phy events (oldest first):
      t=173438 START seq=3 cmd=0x55903171a1d0 finishEv=0x5590312d9f20
      t=236458 FINISH seq=3 cmd=0x55903171a1d0 finishEv=0x5590312d9f20
      t=282828 START seq=4 cmd=0x55903171c630 finishEv=0x5590312960a0
      t=345848 FINISH seq=4 cmd=0x55903171c630 finishEv=0x5590312960a0
      t=366618 START seq=5 cmd=0x55903171a0e0 finishEv=0x559030fe5660
      t=429638 FINISH seq=5 cmd=0x55903171a0e0 finishEv=0x559030fe5660
      t=450408 START seq=6 cmd=0x55905676b6c0 finishEv=0x559031304290
      t=513428 FINISH seq=6 cmd=0x55905676b6c0 finishEv=0x559031304290
      t=649429 START seq=7 cmd=0x55903171c720 finishEv=0x559031038e70
      t=1649469 SUSPEND seq=7 cmd=0x55903171c720 finishEv=0x559031038e70

FlashChip ch=3 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559031403d00 CommandFinishEvent=0 LiveFinishSequence=12 Expected_finish_time=9547716
    SuspendedCMD code=PROGRAM DieFinishSequence=12
    last 10 phy events (oldest first):
      t=1875320 START seq=8 cmd=0x5590567e63d0 finishEv=0x5590312ebf60
      t=1938340 FINISH seq=8 cmd=0x5590567e63d0 finishEv=0x5590312ebf60
      t=3253212 START seq=9 cmd=0x55905676c400 finishEv=0x5590313821f0
      t=4468212 FINISH seq=9 cmd=0x55905676c400 finishEv=0x5590313821f0
      t=4468502 START seq=10 cmd=0x55905676c400 finishEv=0x559030f6c5d0
      t=4546522 FINISH seq=10 cmd=0x55905676c400 finishEv=0x559030f6c5d0
      t=5792964 START seq=11 cmd=0x55903171c6d0 finishEv=0x5590312c1bf0
      t=7007964 FINISH seq=11 cmd=0x55903171c6d0 finishEv=0x5590312c1bf0
      t=8332716 START seq=12 cmd=0x559031403d00 finishEv=0x559031058380
      t=8333171 SUSPEND seq=12 cmd=0x559031403d00 finishEv=0x559031058380

FlashChip ch=4 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55905676b290 CommandFinishEvent=0 LiveFinishSequence=7 Expected_finish_time=1859309
    SuspendedCMD code=PROGRAM DieFinishSequence=7
    last 10 phy events (oldest first):
      t=173438 START seq=3 cmd=0x55903171a220 finishEv=0x559030e7a510
      t=236458 FINISH seq=3 cmd=0x55903171a220 finishEv=0x559030e7a510
      t=277708 START seq=4 cmd=0x55903171c680 finishEv=0x5590310e9720
      t=340728 FINISH seq=4 cmd=0x55903171c680 finishEv=0x5590310e9720
      t=361498 START seq=5 cmd=0x55903171a220 finishEv=0x55903114a440
      t=424518 FINISH seq=5 cmd=0x55903171a220 finishEv=0x55903114a440
      t=445288 START seq=6 cmd=0x559056769d20 finishEv=0x5590310c3f00
      t=508308 FINISH seq=6 cmd=0x559056769d20 finishEv=0x5590310c3f00
      t=644309 START seq=7 cmd=0x55905676b290 finishEv=0x5590312ad8f0
      t=1649469 SUSPEND seq=7 cmd=0x55905676b290 finishEv=0x5590312ad8f0

FlashChip ch=4 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559056815f10 CommandFinishEvent=0 LiveFinishSequence=5 Expected_finish_time=8218565
    SuspendedCMD code=PROGRAM DieFinishSequence=5
    last 10 phy events (oldest first):
      t=530668 START seq=1 cmd=0x55903171c5e0 finishEv=0x559031260ed0
      t=593688 FINISH seq=1 cmd=0x55903171c5e0 finishEv=0x559031260ed0
      t=1880511 START seq=2 cmd=0x55903171a1d0 finishEv=0x55903135df60
      t=3095511 FINISH seq=2 cmd=0x55903171a1d0 finishEv=0x55903135df60
      t=4394952 START seq=3 cmd=0x55903171a270 finishEv=0x5590312c1bf0
      t=4457972 FINISH seq=3 cmd=0x55903171a270 finishEv=0x5590312c1bf0
      t=4478813 START seq=4 cmd=0x5590320343c0 finishEv=0x5590313a1e10
      t=5693813 FINISH seq=4 cmd=0x5590320343c0 finishEv=0x5590313a1e10
      t=7003565 START seq=5 cmd=0x559056815f10 finishEv=0x559030ecdd60
      t=7003565 SUSPEND seq=5 cmd=0x559056815f10 finishEv=0x559030ecdd60

FlashChip ch=5 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55903171c5e0 CommandFinishEvent=0 LiveFinishSequence=7 Expected_finish_time=1859309
    SuspendedCMD code=PROGRAM DieFinishSequence=7
    last 10 phy events (oldest first):
      t=173438 START seq=3 cmd=0x55903171a270 finishEv=0x5590312a3570
      t=236458 FINISH seq=3 cmd=0x55903171a270 finishEv=0x5590312a3570
      t=277708 START seq=4 cmd=0x55903171c6d0 finishEv=0x55903136f6f0
      t=340728 FINISH seq=4 cmd=0x55903171c6d0 finishEv=0x55903136f6f0
      t=361498 START seq=5 cmd=0x55903171a1d0 finishEv=0x559031094a60
      t=424518 FINISH seq=5 cmd=0x55903171a1d0 finishEv=0x559031094a60
      t=445288 START seq=6 cmd=0x55903171c720 finishEv=0x5590312e7430
      t=508308 FINISH seq=6 cmd=0x55903171c720 finishEv=0x5590312e7430
      t=644309 START seq=7 cmd=0x55903171c5e0 finishEv=0x559030fc87c0
      t=1649469 SUSPEND seq=7 cmd=0x55903171c5e0 finishEv=0x559030fc87c0

FlashChip ch=5 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5590320343c0 CommandFinishEvent=0 LiveFinishSequence=5 Expected_finish_time=8218565
    SuspendedCMD code=PROGRAM DieFinishSequence=5
    last 10 phy events (oldest first):
      t=530668 START seq=1 cmd=0x55903171c680 finishEv=0x5590312e7430
      t=593688 FINISH seq=1 cmd=0x55903171c680 finishEv=0x5590312e7430
      t=1880511 START seq=2 cmd=0x55903171a360 finishEv=0x5590310c3f00
      t=3095511 FINISH seq=2 cmd=0x55903171a360 finishEv=0x5590310c3f00
      t=4394952 START seq=3 cmd=0x55903171a1d0 finishEv=0x559030f4f770
      t=4457972 FINISH seq=3 cmd=0x55903171a1d0 finishEv=0x559030f4f770
      t=4478813 START seq=4 cmd=0x55903171a270 finishEv=0x55903134cc80
      t=5693813 FINISH seq=4 cmd=0x55903171a270 finishEv=0x55903134cc80
      t=7003565 START seq=5 cmd=0x5590320343c0 finishEv=0x5590310c5700
      t=7003565 SUSPEND seq=5 cmd=0x5590320343c0 finishEv=0x5590310c5700

FlashChip ch=6 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55903171c6d0 CommandFinishEvent=0 LiveFinishSequence=12 Expected_finish_time=9557956
    SuspendedCMD code=PROGRAM DieFinishSequence=12
    last 10 phy events (oldest first):
      t=3095801 START seq=8 cmd=0x55903171c770 finishEv=0x5590313adb20
      t=3158821 FINISH seq=8 cmd=0x55903171c770 finishEv=0x5590313adb20
      t=3179662 START seq=9 cmd=0x55903171a360 finishEv=0x5590310523e0
      t=4394662 FINISH seq=9 cmd=0x55903171a360 finishEv=0x5590310523e0
      t=5694103 START seq=10 cmd=0x55903171a1d0 finishEv=0x559030eecc50
      t=5772123 FINISH seq=10 cmd=0x55903171a1d0 finishEv=0x559030eecc50
      t=5803204 START seq=11 cmd=0x55903203b150 finishEv=0x559031016ee0
      t=7018204 FINISH seq=11 cmd=0x55903203b150 finishEv=0x559031016ee0
      t=8342956 START seq=12 cmd=0x55903171c6d0 finishEv=0x5590310b3700
      t=8355631 SUSPEND seq=12 cmd=0x55903171c6d0 finishEv=0x5590310b3700

FlashChip ch=7 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55905676c400 CommandFinishEvent=0 LiveFinishSequence=12 Expected_finish_time=9568196
    SuspendedCMD code=PROGRAM DieFinishSequence=12
    last 10 phy events (oldest first):
      t=1875320 START seq=8 cmd=0x55903171a310 finishEv=0x559031192e30
      t=1938340 FINISH seq=8 cmd=0x55903171a310 finishEv=0x559031192e30
      t=3189902 START seq=9 cmd=0x55903171c770 finishEv=0x5590310b3700
      t=4404902 FINISH seq=9 cmd=0x55903171c770 finishEv=0x5590310b3700
      t=5704343 START seq=10 cmd=0x55903171a360 finishEv=0x5590313cc180
      t=5782363 FINISH seq=10 cmd=0x55903171a360 finishEv=0x5590313cc180
      t=5813444 START seq=11 cmd=0x55903171c630 finishEv=0x559031020b40
      t=7028444 FINISH seq=11 cmd=0x55903171c630 finishEv=0x559031020b40
      t=8353196 START seq=12 cmd=0x55905676c400 finishEv=0x559030f96940
      t=8355631 SUSPEND seq=12 cmd=0x55905676c400 finishEv=0x559030f96940

FlashChip ch=10 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5590567e6380 CommandFinishEvent=0 LiveFinishSequence=12 Expected_finish_time=9528772
    SuspendedCMD code=PROGRAM DieFinishSequence=12
    last 10 phy events (oldest first):
      t=1859599 START seq=8 cmd=0x5590567e6380 finishEv=0x5590312c1bf0
      t=1922619 FINISH seq=8 cmd=0x5590567e6380 finishEv=0x5590312c1bf0
      t=3242611 START seq=9 cmd=0x55903171c6d0 finishEv=0x55903120d680
      t=4457611 FINISH seq=9 cmd=0x55903171c6d0 finishEv=0x55903120d680
      t=4457901 START seq=10 cmd=0x55903171c6d0 finishEv=0x5590312ebf60
      t=4535921 FINISH seq=10 cmd=0x55903171c6d0 finishEv=0x5590312ebf60
      t=5789020 START seq=11 cmd=0x55903171c680 finishEv=0x559031038e70
      t=7004020 FINISH seq=11 cmd=0x55903171c680 finishEv=0x559031038e70
      t=8313772 START seq=12 cmd=0x5590567e6380 finishEv=0x5590312ebf60
      t=8313772 SUSPEND seq=12 cmd=0x5590567e6380 finishEv=0x5590312ebf60

FlashChip ch=11 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5590321f5350 CommandFinishEvent=0 LiveFinishSequence=12 Expected_finish_time=9511875
    SuspendedCMD code=PROGRAM DieFinishSequence=12
    last 10 phy events (oldest first):
      t=3064720 START seq=8 cmd=0x55903171a0e0 finishEv=0x5590313a0610
      t=3127740 FINISH seq=8 cmd=0x55903171a0e0 finishEv=0x5590313a0610
      t=3237491 START seq=9 cmd=0x559056815f10 finishEv=0x55903133f770
      t=4452491 FINISH seq=9 cmd=0x559056815f10 finishEv=0x55903133f770
      t=4452781 START seq=10 cmd=0x559056815f10 finishEv=0x5590310fa8b0
      t=4515801 FINISH seq=10 cmd=0x559056815f10 finishEv=0x5590310fa8b0
      t=5757123 START seq=11 cmd=0x55902ebe4e60 finishEv=0x5590312f05b0
      t=6972123 FINISH seq=11 cmd=0x55902ebe4e60 finishEv=0x5590312f05b0
      t=8296875 START seq=12 cmd=0x5590321f5350 finishEv=0x559031081860
      t=8317716 SUSPEND seq=12 cmd=0x5590321f5350 finishEv=0x559031081860

FlashChip ch=12 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x559056815ec0 CommandFinishEvent=0 LiveFinishSequence=14 Expected_finish_time=10853028
    SuspendedCMD code=PROGRAM DieFinishSequence=14
    last 10 phy events (oldest first):
      t=5685264 START seq=10 cmd=0x559056815ec0 finishEv=0x5590310523e0
      t=5763284 FINISH seq=10 cmd=0x559056815ec0 finishEv=0x5590310523e0
      t=5784125 START seq=11 cmd=0x559056815ec0 finishEv=0x5590310294e0
      t=6999125 FINISH seq=11 cmd=0x559056815ec0 finishEv=0x5590310294e0
      t=7098276 START seq=12 cmd=0x559056815ec0 finishEv=0x5590310b90a0
      t=8313276 FINISH seq=12 cmd=0x559056815ec0 finishEv=0x5590310b90a0
      t=8313566 START seq=13 cmd=0x559056815ec0 finishEv=0x559031304290
      t=8391586 FINISH seq=13 cmd=0x559056815ec0 finishEv=0x559031304290
      t=9638028 START seq=14 cmd=0x559056815ec0 finishEv=0x559031133910
      t=9870403 SUSPEND seq=14 cmd=0x559056815ec0 finishEv=0x559031133910

FlashChip ch=12 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55905684c410 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5399822
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x55903171a180 finishEv=0x559031089c00
      t=225568 FINISH seq=1 cmd=0x55903171a180 finishEv=0x559031089c00
      t=340368 START seq=2 cmd=0x559056815ec0 finishEv=0x5590313ba180
      t=403388 FINISH seq=2 cmd=0x559056815ec0 finishEv=0x5590313ba180
      t=1660070 START seq=3 cmd=0x55903202a920 finishEv=0x559031308dc0
      t=2875070 FINISH seq=3 cmd=0x55903202a920 finishEv=0x559031308dc0
      t=4184822 START seq=4 cmd=0x55905684c410 finishEv=0x559031185460
      t=4347932 SUSPEND seq=4 cmd=0x55905684c410 finishEv=0x559031185460

FlashChip ch=13 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x5590567e63d0 CommandFinishEvent=0 LiveFinishSequence=14 Expected_finish_time=10895383
    SuspendedCMD code=PROGRAM DieFinishSequence=14
    last 10 phy events (oldest first):
      t=4490962 START seq=10 cmd=0x55903171c770 finishEv=0x559031236b80
      t=4568982 FINISH seq=10 cmd=0x55903171c770 finishEv=0x559031236b80
      t=5826480 START seq=11 cmd=0x5590567e63d0 finishEv=0x559030f4ce90
      t=7041480 FINISH seq=11 cmd=0x5590567e63d0 finishEv=0x559030f4ce90
      t=7140631 START seq=12 cmd=0x5590567e63d0 finishEv=0x559030f89470
      t=8355631 FINISH seq=12 cmd=0x5590567e63d0 finishEv=0x559030f89470
      t=8355921 START seq=13 cmd=0x5590567e63d0 finishEv=0x559030f4f770
      t=8433941 FINISH seq=13 cmd=0x5590567e63d0 finishEv=0x559030f4f770
      t=9680383 START seq=14 cmd=0x5590567e63d0 finishEv=0x559030f4f770
      t=9870403 SUSPEND seq=14 cmd=0x5590567e63d0 finishEv=0x559030f4f770

FlashChip ch=13 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55903202a920 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5399822
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x55903171a090 finishEv=0x559031112c20
      t=225568 FINISH seq=1 cmd=0x55903171a090 finishEv=0x559031112c20
      t=340368 START seq=2 cmd=0x55903171a2c0 finishEv=0x5590313ca980
      t=403388 FINISH seq=2 cmd=0x55903171a2c0 finishEv=0x5590313ca980
      t=1660070 START seq=3 cmd=0x55903202a9f0 finishEv=0x5590312c5c40
      t=2875070 FINISH seq=3 cmd=0x55903202a9f0 finishEv=0x5590312c5c40
      t=4184822 START seq=4 cmd=0x55903202a920 finishEv=0x559031149360
      t=4390287 SUSPEND seq=4 cmd=0x55903202a920 finishEv=0x559031149360

FlashChip ch=14 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55903171c770 CommandFinishEvent=0 LiveFinishSequence=14 Expected_finish_time=10895383
    SuspendedCMD code=PROGRAM DieFinishSequence=14
    last 10 phy events (oldest first):
      t=4490962 START seq=10 cmd=0x55903171a220 finishEv=0x559030f4ce90
      t=4568982 FINISH seq=10 cmd=0x55903171a220 finishEv=0x559030f4ce90
      t=5826480 START seq=11 cmd=0x55903171c770 finishEv=0x55904999ec70
      t=7041480 FINISH seq=11 cmd=0x55903171c770 finishEv=0x55904999ec70
      t=7140631 START seq=12 cmd=0x55903171c770 finishEv=0x55903103a670
      t=8355631 FINISH seq=12 cmd=0x55903171c770 finishEv=0x55903103a670
      t=8355921 START seq=13 cmd=0x55903171c770 finishEv=0x5590311d4c60
      t=8433941 FINISH seq=13 cmd=0x55903171c770 finishEv=0x5590311d4c60
      t=9680383 START seq=14 cmd=0x55903171c770 finishEv=0x559030f89470
      t=9870403 SUSPEND seq=14 cmd=0x55903171c770 finishEv=0x559030f89470

FlashChip ch=14 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55903202a9f0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5399822
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x55903171a040 finishEv=0x55903106b310
      t=225568 FINISH seq=1 cmd=0x55903171a040 finishEv=0x55903106b310
      t=340368 START seq=2 cmd=0x559056816000 finishEv=0x5590311c4cd0
      t=403388 FINISH seq=2 cmd=0x559056816000 finishEv=0x5590311c4cd0
      t=1660070 START seq=3 cmd=0x55903202aac0 finishEv=0x5590313821f0
      t=2875070 FINISH seq=3 cmd=0x55903202aac0 finishEv=0x5590313821f0
      t=4184822 START seq=4 cmd=0x55903202a9f0 finishEv=0x559030e208a0
      t=4390287 SUSPEND seq=4 cmd=0x55903202a9f0 finishEv=0x559030e208a0

FlashChip ch=15 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55903171a360 CommandFinishEvent=0 LiveFinishSequence=14 Expected_finish_time=10904878
    SuspendedCMD code=PROGRAM DieFinishSequence=14
    last 10 phy events (oldest first):
      t=4505577 START seq=10 cmd=0x55905676c3b0 finishEv=0x55904999ec70
      t=4583597 FINISH seq=10 cmd=0x55905676c3b0 finishEv=0x55904999ec70
      t=5924525 START seq=11 cmd=0x55903171a360 finishEv=0x559030f4f770
      t=7139525 FINISH seq=11 cmd=0x55903171a360 finishEv=0x559030f4f770
      t=7150126 START seq=12 cmd=0x55903171a360 finishEv=0x55903133f770
      t=8365126 FINISH seq=12 cmd=0x55903171a360 finishEv=0x55903133f770
      t=8365416 START seq=13 cmd=0x55903171a360 finishEv=0x5590310fa8b0
      t=8443436 FINISH seq=13 cmd=0x55903171a360 finishEv=0x5590310fa8b0
      t=9689878 START seq=14 cmd=0x55903171a360 finishEv=0x55903103a670
      t=9870403 SUSPEND seq=14 cmd=0x55903171a360 finishEv=0x55903103a670

FlashChip ch=15 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x55903202aac0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5399822
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x559031719ff0 finishEv=0x55903137c2e0
      t=225568 FINISH seq=1 cmd=0x559031719ff0 finishEv=0x55903137c2e0
      t=340368 START seq=2 cmd=0x559056815fb0 finishEv=0x5590313adb20
      t=403388 FINISH seq=2 cmd=0x559056815fb0 finishEv=0x5590313adb20
      t=1660070 START seq=3 cmd=0x55903202ab90 finishEv=0x5590313516f0
      t=2875070 FINISH seq=3 cmd=0x55903202ab90 finishEv=0x5590313516f0
      t=4184822 START seq=4 cmd=0x55903202aac0 finishEv=0x559030fcbc10
      t=4394662 SUSPEND seq=4 cmd=0x55903202aac0 finishEv=0x559030fcbc10


### H1 PHY outstanding die dump (sim_time=250000003570)

unmatched_finish_events=0

FlashChip ch=0 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x564b05ee2a10 CommandFinishEvent=0 LiveFinishSequence=2 Expected_finish_time=3095800
    SuspendedCMD code=PROGRAM DieFinishSequence=2
    last 4 phy events (oldest first):
      t=540618 START seq=1 cmd=0x564b05ed5290 finishEv=0x564ae07934e0
      t=603638 FINISH seq=1 cmd=0x564b05ed5290 finishEv=0x564ae07934e0
      t=1880800 START seq=2 cmd=0x564b05ee2a10 finishEv=0x564ae0a390c0
      t=2875070 SUSPEND seq=2 cmd=0x564b05ee2a10 finishEv=0x564ae0a390c0

FlashChip ch=1 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x564ae0e83fa0 CommandFinishEvent=0 LiveFinishSequence=2 Expected_finish_time=3095800
    SuspendedCMD code=PROGRAM DieFinishSequence=2
    last 4 phy events (oldest first):
      t=540618 START seq=1 cmd=0x564b05ee2a10 finishEv=0x564ae09be870
      t=603638 FINISH seq=1 cmd=0x564b05ee2a10 finishEv=0x564ae09be870
      t=1880800 START seq=2 cmd=0x564ae0e83fa0 finishEv=0x564ae0b36180
      t=2875070 SUSPEND seq=2 cmd=0x564ae0e83fa0 finishEv=0x564ae0b36180

FlashChip ch=2 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x564b05f80050 CommandFinishEvent=0 LiveFinishSequence=7 Expected_finish_time=1859309
    SuspendedCMD code=PROGRAM DieFinishSequence=7
    last 10 phy events (oldest first):
      t=173438 START seq=3 cmd=0x564ae0e84360 finishEv=0x564ae0a51430
      t=236458 FINISH seq=3 cmd=0x564ae0e84360 finishEv=0x564ae0a51430
      t=277708 START seq=4 cmd=0x564ae0e865e0 finishEv=0x564ae0786010
      t=340728 FINISH seq=4 cmd=0x564ae0e865e0 finishEv=0x564ae0786010
      t=361498 START seq=5 cmd=0x564ae0e84130 finishEv=0x564ae07a2e70
      t=424518 FINISH seq=5 cmd=0x564ae0e84130 finishEv=0x564ae07a2e70
      t=445288 START seq=6 cmd=0x564b05f50380 finishEv=0x564ae087e420
      t=508308 FINISH seq=6 cmd=0x564b05f50380 finishEv=0x564ae087e420
      t=644309 START seq=7 cmd=0x564b05f80050 finishEv=0x564ae081d700
      t=1649469 SUSPEND seq=7 cmd=0x564b05f80050 finishEv=0x564ae081d700

FlashChip ch=2 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x564b05ed6360 CommandFinishEvent=0 LiveFinishSequence=5 Expected_finish_time=8218565
    SuspendedCMD code=PROGRAM DieFinishSequence=5
    last 10 phy events (oldest first):
      t=530668 START seq=1 cmd=0x564ae0b6dd00 finishEv=0x564ae0916960
      t=593688 FINISH seq=1 cmd=0x564ae0b6dd00 finishEv=0x564ae0916960
      t=1880511 START seq=2 cmd=0x564b05ed6400 finishEv=0x564ae0b17b20
      t=3095511 FINISH seq=2 cmd=0x564b05ed6400 finishEv=0x564ae0b17b20
      t=3169351 START seq=3 cmd=0x564b05ed6400 finishEv=0x564ae0780ee0
      t=3232371 FINISH seq=3 cmd=0x564b05ed6400 finishEv=0x564ae0780ee0
      t=4552363 START seq=4 cmd=0x564b05f7ff10 finishEv=0x564ae0a2bbf0
      t=5767363 FINISH seq=4 cmd=0x564b05f7ff10 finishEv=0x564ae0a2bbf0
      t=7003565 START seq=5 cmd=0x564b05ed6360 finishEv=0x564ae06ac280
      t=7003565 SUSPEND seq=5 cmd=0x564b05ed6360 finishEv=0x564ae06ac280

FlashChip ch=3 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x564ae0e86720 CommandFinishEvent=0 LiveFinishSequence=7 Expected_finish_time=1864429
    SuspendedCMD code=PROGRAM DieFinishSequence=7
    last 10 phy events (oldest first):
      t=173438 START seq=3 cmd=0x564ae0e841d0 finishEv=0x564ae0a43f20
      t=236458 FINISH seq=3 cmd=0x564ae0e841d0 finishEv=0x564ae0a43f20
      t=282828 START seq=4 cmd=0x564ae0e86630 finishEv=0x564ae0a000a0
      t=345848 FINISH seq=4 cmd=0x564ae0e86630 finishEv=0x564ae0a000a0
      t=366618 START seq=5 cmd=0x564ae0e840e0 finishEv=0x564ae074f660
      t=429638 FINISH seq=5 cmd=0x564ae0e840e0 finishEv=0x564ae074f660
      t=450408 START seq=6 cmd=0x564b05ed56c0 finishEv=0x564ae0a6e290
      t=513428 FINISH seq=6 cmd=0x564b05ed56c0 finishEv=0x564ae0a6e290
      t=649429 START seq=7 cmd=0x564ae0e86720 finishEv=0x564ae07a2e70
      t=1649469 SUSPEND seq=7 cmd=0x564ae0e86720 finishEv=0x564ae07a2e70

FlashChip ch=3 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x564ae0b6dd00 CommandFinishEvent=0 LiveFinishSequence=12 Expected_finish_time=9547716
    SuspendedCMD code=PROGRAM DieFinishSequence=12
    last 10 phy events (oldest first):
      t=1875320 START seq=8 cmd=0x564b05f503d0 finishEv=0x564ae0a55f60
      t=1938340 FINISH seq=8 cmd=0x564b05f503d0 finishEv=0x564ae0a55f60
      t=3253212 START seq=9 cmd=0x564b05ed6400 finishEv=0x564ae0aec1f0
      t=4468212 FINISH seq=9 cmd=0x564b05ed6400 finishEv=0x564ae0aec1f0
      t=4468502 START seq=10 cmd=0x564b05ed6400 finishEv=0x564ae06d65d0
      t=4546522 FINISH seq=10 cmd=0x564b05ed6400 finishEv=0x564ae06d65d0
      t=5792964 START seq=11 cmd=0x564ae0e866d0 finishEv=0x564ae0a2bbf0
      t=7007964 FINISH seq=11 cmd=0x564ae0e866d0 finishEv=0x564ae0a2bbf0
      t=8332716 START seq=12 cmd=0x564ae0b6dd00 finishEv=0x564ae07c2380
      t=8333171 SUSPEND seq=12 cmd=0x564ae0b6dd00 finishEv=0x564ae07c2380

FlashChip ch=4 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x564b05ed5290 CommandFinishEvent=0 LiveFinishSequence=7 Expected_finish_time=1859309
    SuspendedCMD code=PROGRAM DieFinishSequence=7
    last 10 phy events (oldest first):
      t=173438 START seq=3 cmd=0x564ae0e84220 finishEv=0x564ae05e4510
      t=236458 FINISH seq=3 cmd=0x564ae0e84220 finishEv=0x564ae05e4510
      t=277708 START seq=4 cmd=0x564ae0e86680 finishEv=0x564ae0853720
      t=340728 FINISH seq=4 cmd=0x564ae0e86680 finishEv=0x564ae0853720
      t=361498 START seq=5 cmd=0x564ae0e84220 finishEv=0x564ae08b4440
      t=424518 FINISH seq=5 cmd=0x564ae0e84220 finishEv=0x564ae08b4440
      t=445288 START seq=6 cmd=0x564b05ed3d20 finishEv=0x564ae082df00
      t=508308 FINISH seq=6 cmd=0x564b05ed3d20 finishEv=0x564ae082df00
      t=644309 START seq=7 cmd=0x564b05ed5290 finishEv=0x564ae0a178f0
      t=1649469 SUSPEND seq=7 cmd=0x564b05ed5290 finishEv=0x564ae0a178f0

FlashChip ch=4 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x564b05f7ff10 CommandFinishEvent=0 LiveFinishSequence=5 Expected_finish_time=8218565
    SuspendedCMD code=PROGRAM DieFinishSequence=5
    last 10 phy events (oldest first):
      t=530668 START seq=1 cmd=0x564ae0e865e0 finishEv=0x564ae09caed0
      t=593688 FINISH seq=1 cmd=0x564ae0e865e0 finishEv=0x564ae09caed0
      t=1880511 START seq=2 cmd=0x564ae0e841d0 finishEv=0x564ae0ac7f60
      t=3095511 FINISH seq=2 cmd=0x564ae0e841d0 finishEv=0x564ae0ac7f60
      t=4394952 START seq=3 cmd=0x564ae0e84270 finishEv=0x564ae0a2bbf0
      t=4457972 FINISH seq=3 cmd=0x564ae0e84270 finishEv=0x564ae0a2bbf0
      t=4478813 START seq=4 cmd=0x564ae179e3c0 finishEv=0x564ae0b0be10
      t=5693813 FINISH seq=4 cmd=0x564ae179e3c0 finishEv=0x564ae0b0be10
      t=7003565 START seq=5 cmd=0x564b05f7ff10 finishEv=0x564ae0637d60
      t=7003565 SUSPEND seq=5 cmd=0x564b05f7ff10 finishEv=0x564ae0637d60

FlashChip ch=5 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x564ae0e865e0 CommandFinishEvent=0 LiveFinishSequence=7 Expected_finish_time=1859309
    SuspendedCMD code=PROGRAM DieFinishSequence=7
    last 10 phy events (oldest first):
      t=173438 START seq=3 cmd=0x564ae0e84270 finishEv=0x564ae0a0d570
      t=236458 FINISH seq=3 cmd=0x564ae0e84270 finishEv=0x564ae0a0d570
      t=277708 START seq=4 cmd=0x564ae0e866d0 finishEv=0x564ae0ad96f0
      t=340728 FINISH seq=4 cmd=0x564ae0e866d0 finishEv=0x564ae0ad96f0
      t=361498 START seq=5 cmd=0x564ae0e841d0 finishEv=0x564ae07fea60
      t=424518 FINISH seq=5 cmd=0x564ae0e841d0 finishEv=0x564ae07fea60
      t=445288 START seq=6 cmd=0x564ae0e86720 finishEv=0x564ae0a51430
      t=508308 FINISH seq=6 cmd=0x564ae0e86720 finishEv=0x564ae0a51430
      t=644309 START seq=7 cmd=0x564ae0e865e0 finishEv=0x564ae07327c0
      t=1649469 SUSPEND seq=7 cmd=0x564ae0e865e0 finishEv=0x564ae07327c0

FlashChip ch=5 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x564ae179e3c0 CommandFinishEvent=0 LiveFinishSequence=5 Expected_finish_time=8218565
    SuspendedCMD code=PROGRAM DieFinishSequence=5
    last 10 phy events (oldest first):
      t=530668 START seq=1 cmd=0x564ae0e86680 finishEv=0x564ae0a51430
      t=593688 FINISH seq=1 cmd=0x564ae0e86680 finishEv=0x564ae0a51430
      t=1880511 START seq=2 cmd=0x564ae0e84360 finishEv=0x564ae082df00
      t=3095511 FINISH seq=2 cmd=0x564ae0e84360 finishEv=0x564ae082df00
      t=4394952 START seq=3 cmd=0x564ae0e841d0 finishEv=0x564ae06b9770
      t=4457972 FINISH seq=3 cmd=0x564ae0e841d0 finishEv=0x564ae06b9770
      t=4478813 START seq=4 cmd=0x564ae0e84270 finishEv=0x564ae0ab6c80
      t=5693813 FINISH seq=4 cmd=0x564ae0e84270 finishEv=0x564ae0ab6c80
      t=7003565 START seq=5 cmd=0x564ae179e3c0 finishEv=0x564ae082f700
      t=7003565 SUSPEND seq=5 cmd=0x564ae179e3c0 finishEv=0x564ae082f700

FlashChip ch=6 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x564ae0e866d0 CommandFinishEvent=0 LiveFinishSequence=12 Expected_finish_time=9557956
    SuspendedCMD code=PROGRAM DieFinishSequence=12
    last 10 phy events (oldest first):
      t=3095801 START seq=8 cmd=0x564ae0e86770 finishEv=0x564ae0b17b20
      t=3158821 FINISH seq=8 cmd=0x564ae0e86770 finishEv=0x564ae0b17b20
      t=3179662 START seq=9 cmd=0x564ae0e84360 finishEv=0x564ae07bc3e0
      t=4394662 FINISH seq=9 cmd=0x564ae0e84360 finishEv=0x564ae07bc3e0
      t=5694103 START seq=10 cmd=0x564ae0e841d0 finishEv=0x564ae0656c50
      t=5772123 FINISH seq=10 cmd=0x564ae0e841d0 finishEv=0x564ae0656c50
      t=5803204 START seq=11 cmd=0x564ae17a5150 finishEv=0x564ae0780ee0
      t=7018204 FINISH seq=11 cmd=0x564ae17a5150 finishEv=0x564ae0780ee0
      t=8342956 START seq=12 cmd=0x564ae0e866d0 finishEv=0x564ae081d700
      t=8355631 SUSPEND seq=12 cmd=0x564ae0e866d0 finishEv=0x564ae081d700

FlashChip ch=7 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x564b05ed6400 CommandFinishEvent=0 LiveFinishSequence=12 Expected_finish_time=9568196
    SuspendedCMD code=PROGRAM DieFinishSequence=12
    last 10 phy events (oldest first):
      t=1875320 START seq=8 cmd=0x564ae0e84310 finishEv=0x564ae08fce30
      t=1938340 FINISH seq=8 cmd=0x564ae0e84310 finishEv=0x564ae08fce30
      t=3189902 START seq=9 cmd=0x564ae0e86770 finishEv=0x564ae081d700
      t=4404902 FINISH seq=9 cmd=0x564ae0e86770 finishEv=0x564ae081d700
      t=5704343 START seq=10 cmd=0x564ae0e84360 finishEv=0x564ae0b36180
      t=5782363 FINISH seq=10 cmd=0x564ae0e84360 finishEv=0x564ae0b36180
      t=5813444 START seq=11 cmd=0x564ae0e86630 finishEv=0x564ae078ab40
      t=7028444 FINISH seq=11 cmd=0x564ae0e86630 finishEv=0x564ae078ab40
      t=8353196 START seq=12 cmd=0x564b05ed6400 finishEv=0x564ae0700940
      t=8355631 SUSPEND seq=12 cmd=0x564b05ed6400 finishEv=0x564ae0700940

FlashChip ch=10 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x564b05f50380 CommandFinishEvent=0 LiveFinishSequence=12 Expected_finish_time=9528772
    SuspendedCMD code=PROGRAM DieFinishSequence=12
    last 10 phy events (oldest first):
      t=1859599 START seq=8 cmd=0x564b05f50380 finishEv=0x564ae0a2bbf0
      t=1922619 FINISH seq=8 cmd=0x564b05f50380 finishEv=0x564ae0a2bbf0
      t=3242611 START seq=9 cmd=0x564ae0e866d0 finishEv=0x564ae0977680
      t=4457611 FINISH seq=9 cmd=0x564ae0e866d0 finishEv=0x564ae0977680
      t=4457901 START seq=10 cmd=0x564ae0e866d0 finishEv=0x564ae0a55f60
      t=4535921 FINISH seq=10 cmd=0x564ae0e866d0 finishEv=0x564ae0a55f60
      t=5789020 START seq=11 cmd=0x564ae0e86680 finishEv=0x564ae07a2e70
      t=7004020 FINISH seq=11 cmd=0x564ae0e86680 finishEv=0x564ae07a2e70
      t=8313772 START seq=12 cmd=0x564b05f50380 finishEv=0x564ae0a55f60
      t=8313772 SUSPEND seq=12 cmd=0x564b05f50380 finishEv=0x564ae0a55f60

FlashChip ch=11 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x564ae195f350 CommandFinishEvent=0 LiveFinishSequence=12 Expected_finish_time=9511875
    SuspendedCMD code=PROGRAM DieFinishSequence=12
    last 10 phy events (oldest first):
      t=3064720 START seq=8 cmd=0x564ae0e840e0 finishEv=0x564ae0b0a610
      t=3127740 FINISH seq=8 cmd=0x564ae0e840e0 finishEv=0x564ae0b0a610
      t=3237491 START seq=9 cmd=0x564b05f7ff10 finishEv=0x564ae0aa9770
      t=4452491 FINISH seq=9 cmd=0x564b05f7ff10 finishEv=0x564ae0aa9770
      t=4452781 START seq=10 cmd=0x564b05f7ff10 finishEv=0x564ae08648b0
      t=4515801 FINISH seq=10 cmd=0x564b05f7ff10 finishEv=0x564ae08648b0
      t=5757123 START seq=11 cmd=0x564ade34ee60 finishEv=0x564ae0a5a5b0
      t=6972123 FINISH seq=11 cmd=0x564ade34ee60 finishEv=0x564ae0a5a5b0
      t=8296875 START seq=12 cmd=0x564ae195f350 finishEv=0x564ae07eb860
      t=8317716 SUSPEND seq=12 cmd=0x564ae195f350 finishEv=0x564ae07eb860

FlashChip ch=12 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x564b05f7fec0 CommandFinishEvent=0 LiveFinishSequence=14 Expected_finish_time=10853028
    SuspendedCMD code=PROGRAM DieFinishSequence=14
    last 10 phy events (oldest first):
      t=5685264 START seq=10 cmd=0x564b05f7fec0 finishEv=0x564ae07bc3e0
      t=5763284 FINISH seq=10 cmd=0x564b05f7fec0 finishEv=0x564ae07bc3e0
      t=5784125 START seq=11 cmd=0x564b05f7fec0 finishEv=0x564ae07934e0
      t=6999125 FINISH seq=11 cmd=0x564b05f7fec0 finishEv=0x564ae07934e0
      t=7098276 START seq=12 cmd=0x564b05f7fec0 finishEv=0x564ae08230a0
      t=8313276 FINISH seq=12 cmd=0x564b05f7fec0 finishEv=0x564ae08230a0
      t=8313566 START seq=13 cmd=0x564b05f7fec0 finishEv=0x564ae0a6e290
      t=8391586 FINISH seq=13 cmd=0x564b05f7fec0 finishEv=0x564ae0a6e290
      t=9638028 START seq=14 cmd=0x564b05f7fec0 finishEv=0x564ae089d910
      t=9870403 SUSPEND seq=14 cmd=0x564b05f7fec0 finishEv=0x564ae089d910

FlashChip ch=12 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x564b05fb6410 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5399822
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x564ae0e84180 finishEv=0x564ae07f3c00
      t=225568 FINISH seq=1 cmd=0x564ae0e84180 finishEv=0x564ae07f3c00
      t=340368 START seq=2 cmd=0x564b05f7fec0 finishEv=0x564ae0b24180
      t=403388 FINISH seq=2 cmd=0x564b05f7fec0 finishEv=0x564ae0b24180
      t=1660070 START seq=3 cmd=0x564ae1794920 finishEv=0x564ae0a72dc0
      t=2875070 FINISH seq=3 cmd=0x564ae1794920 finishEv=0x564ae0a72dc0
      t=4184822 START seq=4 cmd=0x564b05fb6410 finishEv=0x564ae08ef460
      t=4347932 SUSPEND seq=4 cmd=0x564b05fb6410 finishEv=0x564ae08ef460

FlashChip ch=13 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x564b05f503d0 CommandFinishEvent=0 LiveFinishSequence=14 Expected_finish_time=10895383
    SuspendedCMD code=PROGRAM DieFinishSequence=14
    last 10 phy events (oldest first):
      t=4490962 START seq=10 cmd=0x564ae0e86770 finishEv=0x564ae09a0b80
      t=4568982 FINISH seq=10 cmd=0x564ae0e86770 finishEv=0x564ae09a0b80
      t=5826480 START seq=11 cmd=0x564b05f503d0 finishEv=0x564ae06b6e90
      t=7041480 FINISH seq=11 cmd=0x564b05f503d0 finishEv=0x564ae06b6e90
      t=7140631 START seq=12 cmd=0x564b05f503d0 finishEv=0x564ae06f3470
      t=8355631 FINISH seq=12 cmd=0x564b05f503d0 finishEv=0x564ae06f3470
      t=8355921 START seq=13 cmd=0x564b05f503d0 finishEv=0x564ae06b9770
      t=8433941 FINISH seq=13 cmd=0x564b05f503d0 finishEv=0x564ae06b9770
      t=9680383 START seq=14 cmd=0x564b05f503d0 finishEv=0x564ae06b9770
      t=9870403 SUSPEND seq=14 cmd=0x564b05f503d0 finishEv=0x564ae06b9770

FlashChip ch=13 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x564ae1794920 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5399822
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x564ae0e84090 finishEv=0x564ae087cc20
      t=225568 FINISH seq=1 cmd=0x564ae0e84090 finishEv=0x564ae087cc20
      t=340368 START seq=2 cmd=0x564ae0e842c0 finishEv=0x564ae0b34980
      t=403388 FINISH seq=2 cmd=0x564ae0e842c0 finishEv=0x564ae0b34980
      t=1660070 START seq=3 cmd=0x564ae17949f0 finishEv=0x564ae0a2fc40
      t=2875070 FINISH seq=3 cmd=0x564ae17949f0 finishEv=0x564ae0a2fc40
      t=4184822 START seq=4 cmd=0x564ae1794920 finishEv=0x564ae08b3360
      t=4390287 SUSPEND seq=4 cmd=0x564ae1794920 finishEv=0x564ae08b3360

FlashChip ch=14 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x564ae0e86770 CommandFinishEvent=0 LiveFinishSequence=14 Expected_finish_time=10895383
    SuspendedCMD code=PROGRAM DieFinishSequence=14
    last 10 phy events (oldest first):
      t=4490962 START seq=10 cmd=0x564ae0e84220 finishEv=0x564ae06b6e90
      t=4568982 FINISH seq=10 cmd=0x564ae0e84220 finishEv=0x564ae06b6e90
      t=5826480 START seq=11 cmd=0x564ae0e86770 finishEv=0x564af9108c70
      t=7041480 FINISH seq=11 cmd=0x564ae0e86770 finishEv=0x564af9108c70
      t=7140631 START seq=12 cmd=0x564ae0e86770 finishEv=0x564ae07a4670
      t=8355631 FINISH seq=12 cmd=0x564ae0e86770 finishEv=0x564ae07a4670
      t=8355921 START seq=13 cmd=0x564ae0e86770 finishEv=0x564ae093ec60
      t=8433941 FINISH seq=13 cmd=0x564ae0e86770 finishEv=0x564ae093ec60
      t=9680383 START seq=14 cmd=0x564ae0e86770 finishEv=0x564ae06f3470
      t=9870403 SUSPEND seq=14 cmd=0x564ae0e86770 finishEv=0x564ae06f3470

FlashChip ch=14 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x564ae17949f0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5399822
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x564ae0e84040 finishEv=0x564ae07d5310
      t=225568 FINISH seq=1 cmd=0x564ae0e84040 finishEv=0x564ae07d5310
      t=340368 START seq=2 cmd=0x564b05f80000 finishEv=0x564ae092ecd0
      t=403388 FINISH seq=2 cmd=0x564b05f80000 finishEv=0x564ae092ecd0
      t=1660070 START seq=3 cmd=0x564ae1794ac0 finishEv=0x564ae0aec1f0
      t=2875070 FINISH seq=3 cmd=0x564ae1794ac0 finishEv=0x564ae0aec1f0
      t=4184822 START seq=4 cmd=0x564ae17949f0 finishEv=0x564ae058a8a0
      t=4390287 SUSPEND seq=4 cmd=0x564ae17949f0 finishEv=0x564ae058a8a0

FlashChip ch=15 chip=0 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[0]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x564ae0e84360 CommandFinishEvent=0 LiveFinishSequence=14 Expected_finish_time=10904878
    SuspendedCMD code=PROGRAM DieFinishSequence=14
    last 10 phy events (oldest first):
      t=4505577 START seq=10 cmd=0x564b05ed63b0 finishEv=0x564af9108c70
      t=4583597 FINISH seq=10 cmd=0x564b05ed63b0 finishEv=0x564af9108c70
      t=5924525 START seq=11 cmd=0x564ae0e84360 finishEv=0x564ae06b9770
      t=7139525 FINISH seq=11 cmd=0x564ae0e84360 finishEv=0x564ae06b9770
      t=7150126 START seq=12 cmd=0x564ae0e84360 finishEv=0x564ae0aa9770
      t=8365126 FINISH seq=12 cmd=0x564ae0e84360 finishEv=0x564ae0aa9770
      t=8365416 START seq=13 cmd=0x564ae0e84360 finishEv=0x564ae08648b0
      t=8443436 FINISH seq=13 cmd=0x564ae0e84360 finishEv=0x564ae08648b0
      t=9689878 START seq=14 cmd=0x564ae0e84360 finishEv=0x564ae07a4670
      t=9870403 SUSPEND seq=14 cmd=0x564ae0e84360 finishEv=0x564ae07a4670

FlashChip ch=15 chip=1 idleDieNo=2 internalStatus=IDLE unmatchedFinishEvents=0
  die[1]: Status=IDLE Suspended=true CurrentCMD=0 SuspendedCMD=0x564ae1794ac0 CommandFinishEvent=0 LiveFinishSequence=4 Expected_finish_time=5399822
    SuspendedCMD code=PROGRAM DieFinishSequence=4
    last 8 phy events (oldest first):
      t=162548 START seq=1 cmd=0x564ae0e83ff0 finishEv=0x564ae0ae62e0
      t=225568 FINISH seq=1 cmd=0x564ae0e83ff0 finishEv=0x564ae0ae62e0
      t=340368 START seq=2 cmd=0x564b05f7ffb0 finishEv=0x564ae0b17b20
      t=403388 FINISH seq=2 cmd=0x564b05f7ffb0 finishEv=0x564ae0b17b20
      t=1660070 START seq=3 cmd=0x564ae1794b90 finishEv=0x564ae0abb6f0
      t=2875070 FINISH seq=3 cmd=0x564ae1794b90 finishEv=0x564ae0abb6f0
      t=4184822 START seq=4 cmd=0x564ae1794ac0 finishEv=0x564ae0735c10
      t=4394662 SUSPEND seq=4 cmd=0x564ae1794ac0 finishEv=0x564ae0735c10

