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

