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

**Pending (audit):** uniform `seed_mapped_overwrite_garbage` for every ablation — enabling on B0 caused early quiescence (~20 serviced) before trace completion; left I1-gated until `OverwriteUserPagePreconditioning` ordering is fixed.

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

