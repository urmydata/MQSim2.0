# Phase 1 results (KV SSD / toolagent slice)

Superseded baseline. This file reports the 40% matrix on commit `b0564176e7eb8eb646a4dd62c013148e2c700cb0` with `Preemptible_GC_Enabled=false` and `GC_Exec_Threshold=0.12000`. The current baseline is preemptible GC with stock thresholds. Those four-run numbers, and the idle-chip read check, are in `experiments/kv_ssd/INTERIM_CORRECTNESS.md`.

This file reports the 40% chip-busy matrix on commit `b0564176e7eb8eb646a4dd62c013148e2c700cb0`, trace stamp `24e0462f5773`, run tag `release`, max_requests=3000, Relay_Count=2. time_scale is NE 2.5 and EC 8.0. Every ablation uses `Write_Staging_SRAM_Capacity=1073741824` (1 GiB) and `Queue_Fetch_Size=4096`.

1 GiB is the ~1 GB DRAM per TB controller budget, which implies a ~1 TB class device. The P1 NE geometry is 64 GiB and the P1 EC geometry is 30 GiB.

The earlier matrix on `2dfc34b` is not the current latency result. That matrix was rejected because the tail was host admission.

Outputs: `/tmp/matrix_40pct/runs/b0564176e7eb/release/24e0462f5773/`.

## Batch latency definition

A KV batch is the set of sidecar-tagged shard operations that share one Mooncake request id (`batchId != 0`). For a completed batch:

- start = minimum host arrival of any request in that batch
- end = host completion of the last request of that batch
- batch latency = end − start

host_admit is NVMe initiation minus host arrival. Chip busy is `mean_chip_busy_pct`. Die busy is `mean_die_busy_pct`. The harness guard `batch p99 < 5 s` is unchanged.

Stage columns: host_admit is outside the stage CSV. In the stage CSV, `arrival_ns` is NVMe initiation. pre_nand = `nand_issue_ns − ftl_arrive_ns`. NAND = `nand_complete_ns − nand_issue_ns`. `nand_issue_ns` is the first user-read page issue of that request. `nand_complete_ns` is the last user-read page completion. Writes leave both NAND timestamps at 0.

## 40% matrix

| Tag | gen/svc | chip busy % | die busy % | host_admit p50 | host_admit p99 | batch p99 | batch p99.9 | EC k-of-(k+1) p99 | WAF | cache_reject | staging peak | max_backlog |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ne_B0 | 157690/157690 | 40.099 | 20.070 | 0.0037 ms | 0.0144 ms | 13202.682 ms | 15421.172 ms | — | 1.686 | 0 | 939357184 | 0 |
| ne_I1 | 157690/157690 | 54.748 | 27.403 | 0.0043 ms | 9600.0043 ms | 12732.243 ms | 17074.850 ms | — | 2.086 | 399213 | 1073741824 | 3834 |
| ne_I2 | 157690/157690 | 40.165 | 20.103 | 0.0037 ms | 0.0144 ms | 8239.741 ms | 11104.266 ms | — | 1.686 | 0 | 1020892160 | 0 |
| ne_I3 | 157690/157690 | 39.319 | 19.695 | 0.0037 ms | 0.0144 ms | 7487.609 ms | 9944.884 ms | — | 1.624 | 0 | 783209472 | 0 |
| ne_I1_I2 | 157690/157690 | 55.035 | 27.547 | 0.0044 ms | 9485.1900 ms | 11734.175 ms | 14041.664 ms | — | 2.089 | 466178 | 1073741824 | 3455 |
| ne_I1_I3 | 157690/157690 | 42.843 | 21.473 | 0.0037 ms | 0.0144 ms | 2357.344 ms | 3149.148 ms | — | 1.636 | 0 | 880038912 | 0 |
| ne_I2_I3 | 157690/157690 | 38.947 | 19.509 | 0.0037 ms | 0.0144 ms | 4597.477 ms | 9144.804 ms | — | 1.623 | 0 | 836288512 | 0 |
| ne_full | 157690/157690 | 42.592 | 21.346 | 0.0037 ms | 0.0144 ms | 988.386 ms | 3160.666 ms | — | 1.618 | 0 | 753705472 | 0 |
| ec_B0 | 241650/241650 | 40.276 | 20.184 | 0.0052 ms | 0.0197 ms | 5736.359 ms | 6282.561 ms | 6118.544 ms | 2.507 | 0 | 427911168 | 0 |
| ec_I1 | 241650/241650 | 42.304 | 21.209 | 0.0052 ms | 0.0197 ms | 7656.766 ms | 8687.303 ms | 8222.461 ms | 2.658 | 0 | 530642944 | 0 |
| ec_I2 | 241650/241650 | 40.041 | 20.068 | 0.0052 ms | 0.0197 ms | 5484.558 ms | 5671.862 ms | 5635.064 ms | 2.504 | 0 | 426344448 | 0 |
| ec_I3 | 241650/241650 | 44.005 | 22.064 | 0.0052 ms | 0.0197 ms | 5890.318 ms | 6264.860 ms | 6258.267 ms | 2.721 | 0 | 427911168 | 0 |
| ec_I1_I2 | 241650/241650 | 42.028 | 21.073 | 0.0052 ms | 0.0197 ms | 7016.524 ms | 8179.404 ms | 8140.056 ms | 2.630 | 0 | 548640768 | 0 |
| ec_I1_I3 | 241650/241650 | 44.282 | 22.217 | 0.0052 ms | 0.0197 ms | 6789.369 ms | 7527.630 ms | 7107.062 ms | 2.696 | 0 | 530642944 | 0 |
| ec_I2_I3 | 241650/241650 | 43.985 | 22.055 | 0.0052 ms | 0.0197 ms | 5288.469 ms | 5596.962 ms | 5596.356 ms | 2.721 | 0 | 426344448 | 0 |
| ec_full | 241650/241650 | 44.187 | 22.169 | 0.0052 ms | 0.0197 ms | 6386.927 ms | 7067.042 ms | 6741.665 ms | 2.695 | 0 | 548640768 | 0 |

Every run serviced every generated request. The 5 s batch-p99 guard fails for every row except ne_I1_I3, ne_I2_I3, and ne_full. ne_I2_I3 batch p99 is 4597.477 ms.

Chris comparison of full against B0 at this load point only: NE batch p99 is 92.5% better and NE batch p99.9 is 79.5% better. EC k-of-(k+1) p99 is 10.2% worse. EC WAF rises 7.5%. Achieved/offered read bandwidth stays above 0.95 on both B0 and full, and full does not drop bandwidth versus B0. That is CONDITIONAL_PIVOT on these 40% numbers. The second load point, ASAN smoke on this binary, and B0 stock parity on this binary are still pending, so this is not the final Go/No-Go.

## Anomalies and root causes

### (a) EC full is worse than ec_B0

**Hypothesis.** The EC full regression is caused by one of I1/I2/I3, and the 5–7 s pre-NAND wait on the worst EC batches is host admission, media read time, suspend, an EC parity join inside the SSD, or queueing in front of NAND.

**Test.** Compare all eight EC ablations at the same load. Break the worst batch of each EC run into host_admit, pre_nand, NAND, suspend, and `gc_wait_ns`. Rerun ec_B0, ec_I1, and ec_full with an env-gated die log (`MQSIM_KV_DIE_LOG`) covering the worst-batch window. Those reruns reproduced the official worst-batch latency exactly: ec_B0 batch 37 at 6287.143 ms, ec_I1 batch 155 at 8971.947 ms, ec_full batch 109 at 7116.445 ms.

**Evidence.**

| Tag | batch p99 ms | EC k-of-(k+1) p99 ms | WAF | GC flash programs | worst-batch dominant stage |
|---|---:|---:|---:|---:|---|
| ec_B0 | 5736.359 | 6118.544 | 2.507 | 1038397 | pre_nand 4.5–6.0 s |
| ec_I1 | 7656.766 | 8222.461 | 2.658 | 1142291 | NAND 6.28 s on the slowest read |
| ec_I2 | 5484.558 | 5635.064 | 2.504 | 1035832 | pre_nand ~5.3 s |
| ec_I3 | 5890.318 | 6258.267 | 2.721 | 1185573 | pre_nand ~5.1 s |
| ec_I1_I2 | 7016.524 | 8140.056 | 2.630 | 1123157 | pre_nand up to 8.2 s |
| ec_I1_I3 | 6789.369 | 7107.062 | 2.696 | 1168193 | pre_nand ~5.3 s |
| ec_I2_I3 | 5288.469 | 5596.356 | 2.721 | 1185455 | pre_nand ~4.9 s |
| ec_full | 6386.927 | 6741.665 | 2.695 | 1167435 | pre_nand 7.050 s |

User flash programs are 688852 on every EC ablation. The WAF movement is GC programs.

ec_full worst batch 109, slowest read, LBA 0, 88 sectors: host_admit 0.013 ms class, pre_nand 7050.074 ms, NAND 66.359 ms, suspend 0, `gc_wait_ns` 0. The other two reads of that batch also wait seconds before the first page issue (pre_nand 4280.180 ms and 5915.075 ms).

Die log for that slowest read, request 4723: three pages. The first page to issue waited 7050.074 ms, matching pre_nand. The last page, LPA 0 on channel 0 chip 0 die 0, waited 7116.359 ms from TSU enqueue to issue. After issue, that page completed in under 0.1 ms. The user-read queue max wait on ec_full is 7.116 s, equal to the batch latency.

During the 7116.359 ms wait of that page:

- the target die was busy 41.1% of the wait and idle 58.9%
- the chip, either die, was busy 92.3%
- chip issues in the window: GC read 8608, GC write 8713, GC erase 373, user read 1366, user write 1144
- 554 of the same-die user reads issued while the chip status was IDLE
- die user-read depth at enqueue was small; later host reads did not pass this page; 609 partial-page update reads enqueued after this page issued before it

ec_B0 batch 37 shows the same shape. The last page of the slowest read waited 6287.036 ms in the user-read queue on channel 1 chip 0 die 0. Chip busy during that wait was 94.9%. Die busy was 45.8%. Suspend on the batch reads was 0–0.1 ms. `Preemptible_GC_Enabled=false`, and `GCIsInUrgentMode` returns true whenever preemptible GC is off. In that mode `serviceReadTransaction` returns false while the GC write queue or GC erase queue is nonempty, so user reads on that chip wait.

`gc_wait_ns` stays 0 because it only accumulates time parked behind an LPA GC barrier. It does not count TSU queue time behind GC.

The SSD does not join EC fragments. k-of-(k+1) is computed after the run from independent shard reads. The batch ends when the slowest fragment read completes.

**Conclusion.** Real effect. I1 is the large EC latency regression (batch p99 7656.766 ms versus 5736.359 ms). I3 is the large EC WAF regression (2.721) and a small latency regression. I2 is slightly better than ec_B0. Full keeps I1's GC increase and I3's WAF increase, and I2 only partly offsets I1, so full stays worse than ec_B0. The 5–7 s pre-NAND wait is time in the per-chip user-read queue before the first page is issued. It is not host admission, not media time, not suspend, and not a parity dependency. Urgent non-preemptible GC and GC occupancy of the chip are part of the wait. The die log also shows later update reads passing a queued host read while the chip was idle; the scheduler reason for that reordering is unresolved.

### (b) ne_B0 batch p99 is 13.2 s at about 20% mean die busy

**Hypothesis.** A single read should not spend ~15 s in NAND. The NAND stage may include suspend time, queue time inside the chip, or a measurement bug. The wait may also be one hot die.

**Test.** Join the worst batch to the stage CSV. Compare the NAND interval with the result-XML user-read queue max wait. Rerun ne_B0 with the die log over the worst-batch window. The diagnostic batch log already matches the official worst batch: batch 234, 16611.433 ms. The die log recorded all 28 pages of that read.

**Evidence.**

ne_B0 worst batch 234 is one CSA read, request 7013, LBA 0, 880 sectors, 28 pages. host_admit is 0.005 ms. pre_nand is 0.499 ms. NAND is 16610.890 ms. suspend is 6.301 ms. `gc_wait_ns` is 0. serviced time equals NAND completion.

The 28 pages were enqueued together at 16799607456 ns. The first page issued 0.499 ms later. The last page, LPA 25 on channel 9 chip 1 die 0, issued 16611.298 ms after enqueue and completed 0.090 ms after issue. The XML user-read queue max wait is 16611298 us on channel 9 chip 1, the same 16.611 s.

Page queue waits for that read: minimum 0.499 ms, median 7278.776 ms, maximum 16611.298 ms. 22 of 28 pages waited more than 5 s. Those 28 pages landed on 28 different chips, and every one of them landed on die 0 of its chip. This is not one hot die holding the whole read. Mean die busy of 20.070% is the average over the whole run; it does not describe the queue at this tail.

During the last page's 16611.298 ms wait on channel 9 chip 1 die 0:

- die busy 43.0%, die idle 9.474 s
- chip busy 95.0%
- die busy time is mostly GC writes and GC erases, mixed with user writes
- 2703 user reads issued on that die, 2596 of them while the chip status was IDLE
- die user-read depth was 6 at enqueue and reached 741
- later host reads did not pass this page; 2669 later update reads did

Read NAND latency over the whole ne_B0 run: p50 52.286 ms, p99 13202.106 ms, max 16610.890 ms. Suspend max is 9.801 ms. Suspend does not explain a 15 s NAND stage.

**Conclusion.** Real effect, with a measurement-definition issue. The 16.6 s end-to-end latency is real. The stage named NAND is first-page issue to last-page completion, so it includes the other pages' wait in the per-chip user-read queue. It is not media time: the last page's media service was 0.090 ms. Suspend is included and is only 6.301 ms. The first page issued in 0.499 ms, which is why pre_nand stays small while NAND absorbs the rest. The wait is spread across most chips of this read, all on die 0, with multi-second user-read queues. The same unresolved update-read reordering seen on EC is present on this die.

### (c) Other surprises in the 16 runs

**ne_I1 and ne_I1_I2 fill the 1 GiB staging buffer.**

Hypothesis: I1 increases host write volume until staging overflows. Test: compare staging peak, cache_reject, host_admit, user programs, and GC programs. Evidence: user flash programs are 4322556 on every NE ablation. ne_I1 GC programs are 4694077 versus ne_B0 2963864. ne_I1 staging peak is exactly 1073741824, cache_reject 399213, max_backlog 3834, host_admit p99 9600.0043 ms. ne_I1_I2 is the same shape: GC programs 4707059, cache_reject 466178, host_admit p99 9485.1900 ms. ne_I1 worst batch 627 is 18621.093 ms, of which host_admit is 11632.705 ms and NAND is 6988.151 ms. ne_I3, ne_I1_I3, and ne_full have lower GC program counts (2697444, 2747137, 2670520) and stay under the staging cap with cache_reject 0. Conclusion: real effect. I1 raises GC work without raising user programs. The device drains writes more slowly, the 1 GiB staging buffer fills, and admission stalls for seconds. I3's lower GC count is why I1+I3 and full do not overflow. Staging was not raised.

**NE combinations are not monotonic.**

Hypothesis: adding ideas should move latency in one direction. Test: compare single ideas with pairs. Evidence: ne_I1 batch p99 12732.243 ms and ne_I3 7487.609 ms, but ne_I1_I3 is 2357.344 ms. ne_full is 988.386 ms. ne_I2_I3 is 4597.477 ms, better than either I2 or I3 alone. Conclusion: real effect. I1 alone is dominated by staging admission and extra GC. I3 removes enough GC work that I1+I3 stays inside the 1 GiB buffer and the batch tail falls below both parents.

**EC I3 raises WAF more than it raises latency.**

Hypothesis: a WAF jump should move the read tail by a similar amount. Test: compare ec_I3 and ec_I2_I3 with ec_B0. Evidence: ec_I3 WAF 2.721 versus ec_B0 2.507, batch p99 5890.318 versus 5736.359 ms. ec_I2_I3 WAF is also 2.721, and batch p99 is 5288.469 ms, the best EC row. Conclusion: real effect. The EC WAF increase from I3 is GC programs. It does not by itself set the read tail. I1's latency regression is larger than its WAF regression.

**`gc_wait_ns` is zero on every inspected read, including reads that waited seconds.**

Hypothesis: the counter should be nonzero if GC blocks reads. Test: read the increment site and compare with die timelines. Evidence: `kvGcWaitNs` is added only when a read parked on an LPA barrier is released. The worst EC and NE reads have `gc_wait_ns` 0 and multi-second TSU queue waits, while GC reads, writes, and erases run on the same chip during those waits. Conclusion: measurement gap, not proof that GC is idle. The counter does not measure urgent-GC read blocking. No counter fix is in this result.

**I2 suspend-cap counter is much larger than suspend-issued.**

Hypothesis: a cap counter should stay near zero if the cap is rare. Test: read the I2 counters. Evidence: ne_I2 `KV_Straggler_Suspend_Issued=702`, `KV_Straggler_Suspend_Capped=68323`, `KV_Straggler_Starvation_Cap_Hits=100`. ec_I2 issued 614 and capped 13464. Conclusion: real effect of the configured cap. The capped path is the common path on this load, and I2 still leaves a multi-second NE tail (batch p99 8239.741 ms).

## Still pending

- Maximum sustainable load on 1 GiB staging, with die busy beside chip busy
- Second-load 16-run matrix
- ASAN smoke and B0 stock parity on the `b056417` binary
- Final Chris Go/No-Go after that second point
