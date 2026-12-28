# Correctness interim: preemptible GC baseline and idle-chip reads

This note records the baseline required before E1. It does not claim or drop any idea. P1, P2, and P3 still have to be shown on B0 in E1.

Design: `experiments/kv_ssd/RESEARCH_DESIGN.md`.

## Baseline

Commit of the four 40% runs: `957edc2484367bebf390c74f608136ab6c411873`. Trace stamp `24e0462f5773`. Slice `toolagent[:3000]`, max_requests=3000, Relay_Count=2. time_scale NE 2.5 and EC 8.0. The later commit `ddf6024` only adds the design text.

Every ablation in these runs uses:

- `Preemptible_GC_Enabled=true`
- `GC_Exec_Threshold=0.05000`
- `GC_Hard_Threshold=0.005000`
- `Write_Staging_SRAM_Capacity=1073741824`
- `Queue_Fetch_Size=4096`

`Preemptible_GC_Enabled=false` makes GC urgent for the whole run. That mode is not the baseline. Urgent-GC time is recorded in `admission_stats.txt` as `mean_urgent_gc_pct`. It is 0 on every row below.

EC preconditioning at the stock soft threshold failed with the previous filler-first layout (`Requesting a free block from an empty pool!`). The same crash happens with preemptible GC off, so the cause is the threshold, not preemptible mode. Layout pages are now placed before the filler, and partial data frontiers are sealed before the filler runs. EC B0, EC full, and NE B0 then finish preconditioning at 90% mapped. The B0 parity gate uses `examples/05-fdp`, which has preconditioning disabled, so this layout order is outside that gate. On this tree, `experiments/kv_ssd/verify_b0_stock_geometry.sh` passed: the B0 result XML is byte-exact with stock `3b84152` on that example.

The earlier files `PHASE1_RESULTS.md` and `INTERIM_40pct_16run.md` describe commit `b0564176` with `Preemptible_GC_Enabled=false` and `GC_Exec_Threshold=0.12000`. Those tails are not the current baseline.

## Definitions

- host_admit: NVMe initiation (`kv_stages.csv` `arrival_ns`) minus host `arrival_ns`.
- Batch latency: last host completion minus the earliest host arrival of a batch with `complete==1`.
- Achieved read MB/s: serviced READ bytes divided by (max READ completion minus min READ arrival).
- Offered read MB/s: batch-sidecar READ bytes divided by the host arrival span.
- Achieved/offered can exceed 1 because those two windows differ. It is not evidence that the device beat the offered load.
- Write MB/s and host IOPS use the same completion-minus-arrival span as the host request log.
- Chip busy is `mean_chip_busy_pct`. Die busy is `mean_die_busy_pct`.
- Max user-read wait is the maximum `User_Read_TR_Queue` `Max_Transaction_Waiting_Time` in the result XML, in microseconds.
- cache_reject counts host fetches deferred because write staging had no room for one page. Rejected requests are retried. Every run below serviced every generated request.

## Four runs at the old 40% time scale

All four serviced every request: NE 157690/157690, EC 241650/241650.

| Tag | chip busy % | die busy % | urgent GC % | host_admit p50 ms | host_admit p99 ms | batch p99 ms | batch p99.9 ms | EC k-of-(k+1) p99 ms | achieved read MB/s | offered read MB/s | achieved/offered | write MB/s | host IOPS | WAF | cache_reject | staging peak | max user-read wait us |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ne_B0 | 46.227 | 23.128 | 0 | 0.0039 | 6016.658 | 5941.766 | 6902.186 | — | 4.400 | 4.056 | 1.085 | 169.258 | 381.993 | 1.714 | 25844 | 1073741824 | 33571 |
| ne_full | 58.793 | 29.479 | 0 | 0.0052 | 14263.596 | 14371.022 | 15035.137 | — | 4.400 | 4.056 | 1.085 | 169.259 | 381.995 | 1.996 | 196143 | 1073741824 | 115675 |
| ec_B0 | 40.991 | 20.504 | 0 | 0.0052 | 0.0197 | 11.088 | 13.812 | 11.786 | 3.653 | 3.535 | 1.034 | 81.465 | 1873.245 | 2.254 | 0 | 250116096 | 25506 |
| ec_full | 31.903 | 15.969 | 0 | 0.0052 | 0.0197 | 25.360 | 87.541 | 46.638 | 3.653 | 3.535 | 1.034 | 81.465 | 1873.245 | 1.820 | 0 | 306393088 | 88402 |

User flash programs are unchanged from the previous matrix: NE 4322556, EC 688852. GC programs on this baseline: ne_B0 3087276, ne_full 4305872, ec_B0 863908, ec_full 564782.

This open-loop trace point is not a saturation-bandwidth measurement. E1 and E2 measure sustained random-read bandwidth.

## P2 on this baseline: GC interference

Hypothesis: the previous multi-second EC and NE tails were GC running in always-urgent mode, which blocks user reads whenever a GC write or erase is queued.

Test: rerun the same four configs with preemptible GC on and stock thresholds, and record urgent-GC fraction, batch tail, host_admit, and max user-read wait.

Evidence:

- Urgent-GC fraction is 0 on all four runs.
- ec_B0 batch p99 is 11.088 ms and EC k-of-(k+1) p99 is 11.786 ms. host_admit p99 is 0.0197 ms. cache_reject is 0. The previous always-urgent ec_B0 batch p99 was 5736.359 ms.
- ec_full batch p99 is 25.360 ms and EC k-of-(k+1) p99 is 46.638 ms. host_admit p99 is 0.0197 ms. cache_reject is 0. The remaining gap versus ec_B0 is tens of milliseconds. Max user-read wait is 88402 us.
- A separate NE bisect, same trace and commit, changes only the GC flags:

| Preemptible GC | GC_Exec_Threshold | staging peak | cache_reject | host_admit p99 ms | batch p99 ms | GC programs | urgent GC % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| true | 0.05 | 1073741824 | 25844 | 6016.658 | 5941.766 | 3087276 | 0 |
| true | 0.12 | 1012295680 | 0 | 0.014 | 11.931 | 3130981 | 0 |
| false | 0.05 | 1073741824 | 27350 | 4800.004 | 13553.133 | 2915981 | 100 |
| false | 0.12 | 751879168 | 0 | 0.014 | 12060.254 | 3089490 | 100 |

Conclusion: on EC, the multi-second tail was the always-urgent GC baseline. With preemptible GC and stock thresholds, ec_B0 batch p99 is 11.088 ms. P2 is not yet quantified as a fill and write-mix curve. That curve is E1. The NE rows are a staging result, covered next. time_scale NE 2.5 is not a sustainable B0 load on the stock threshold.

ec_full remains slower than ec_B0 at this trace point (batch p99 25.360 ms versus 11.088 ms, k-of-(k+1) p99 46.638 ms versus 11.786 ms). host_admit does not explain it. The die log of that run shows max user-read wait 88.403 ms, and no user read waited while its channel had zero outstanding commands. The remaining gap is not the old multi-second queue stall. It is left for the E3 ablation, where each idea's tail delta is reported separately.

## NE staging overflow at time_scale 2.5

Hypothesis: ne_B0 fills the 1 GiB write-staging buffer because preemptible GC drains writes more slowly than always-urgent GC.

Test: hold the trace, commit, layout, and 1 GiB staging fixed. Toggle preemptible GC and the soft threshold. Staging was not raised.

Evidence:

- Overflow happens at `GC_Exec_Threshold=0.05` with preemptible GC either on or off. cache_reject is 25844 and 27350. Both runs first exceed 1 s of host_admit at host arrival 12.0 s, on a WRITE.
- No overflow happens at `GC_Exec_Threshold=0.12`. cache_reject is 0. Preemptible GC on, threshold 0.12, staging peak 1012295680 and batch p99 11.931 ms. Preemptible GC off, threshold 0.12, staging peak 751879168 and host_admit p99 0.014 ms, but batch p99 is 12060.254 ms because urgent GC is 100%.
- GC program count does not separate the cases. The preemptible 0.12 run issued 3130981 GC programs and did not overflow. The preemptible 0.05 run issued 3087276 GC programs and did overflow.
- On NE, 128 blocks per plane. The soft threshold is `floor(fraction * 128)`, then raised to at least `max_ongoing_gc_reqs_per_plane`. 0.05 and 0.12 therefore start GC at different free-block counts. The run logs do not record the free-block minimum, so the drain mechanism is not closed.
- ne_B0 batch p99 5941.766 ms matches host_admit p99 6016.658 ms. ne_full is the same shape and larger: cache_reject 196143, host_admit p99 14263.596 ms, batch p99 14371.022 ms, first admit above 1 s at host arrival 10.8 s on a READ.
- User programs stay 4322556 on every NE bisect row.

Conclusion: the NE overflow at this time scale is caused by the stock soft threshold 0.05. Preemptible GC is not the cause. The earlier comparison used threshold 0.12, where ne_B0 staging peak was 939357184 and cache_reject was 0. Staging stays 1 GiB. This NE point is above B0's sustainable load on the required baseline, and it is not the load E3 should treat as 40% of B0's maximum. The free-block margin is the remaining hypothesis. The next test is a free-block minimum on the same four bisect configs. Until that test, the overflow is reported and not tuned away.

## Idle-chip read reordering

Hypothesis: a user read waits for milliseconds or seconds while its chip is idle, because a later read is issued first. The previous multi-second waits were treated as a scheduler bug until shown otherwise.

Test: rerun ec_B0 and ec_full on this baseline with `MQSIM_KV_DIE_LOG`. Match each USERIO read enqueue to its issue. Count same-plane issue-order inversions. Measure, for every user read, the enqueue-to-issue time during which no command was outstanding on that channel. Compare the dispatch rule with stock `3b84152` `issueCommandToChip`.

Evidence:

- Die logs: `/tmp/die_gc_ec_B0/die.csv` and `/tmp/die_gc_ec_full/die.csv`. Both reruns serviced 241650/241650.
- ec_B0: 31312 host reads, max enqueue-to-issue wait 14.941 ms. ec_full: 31312 host reads, max wait 88.221 ms. All user reads, including update reads: max wait 25.507 ms on ec_B0 and 88.403 ms on ec_full.
- Channel-idle wait is 0 ns for every user read on both runs. During every wait, some command was outstanding on that channel.
- Same-plane host-read inversions: 4 on ec_B0, 30 on ec_full. One ec_B0 case: request 197932, LPA 5, plane 0, enqueued at 110250008510 ns, still waiting when request 198031, LPA 82437, same plane, enqueued later at 110250009104 ns, issued at 110250188990 ns. That issue is one multiplane command with request 197904 on plane 1. Request 197932 issued on the next command, at 110250296471 ns, after the multiplane read completed.
- Stock `3b84152` builds the same per-die page order from queue order and issues one page group, one transaction per plane. A later read on a plane can join an earlier read on another plane when both have the same page offset. The earlier read on the first plane waits for the next command. That is stock multiplane dispatch.
- The longest ec_full host-read wait examined earlier, request 15507, issued only after earlier enqueued reads on that chip. It is queueing behind earlier work, including an erase.
- B0 already shows the same-plane inversions, so I2 promotion is not required for them. I2 is off on B0.

Conclusion: the multi-second idle-chip wait is not present on this baseline. No user read waited while its channel had no outstanding command. The same-plane inversions that remain are stock multiplane page grouping, and the waiting read's die is busy with that command. No scheduler fix is applied. Max user-read wait on these EC runs is 25.5 ms on B0 and 88.4 ms on full, and that wait is channel occupancy, not an idle chip.

## What E1 still has to show

E1 has not been run. The following are still hypotheses:

- P1: B0 saturation bandwidth for 128/256/512/640 KiB and 2/4 MiB reads, as a percent of the theoretical ceiling, with multiplane usage and die-collision rate.
- P2: B0 bandwidth and p99 versus fill 80/90/95% and write mix, with preemptible GC on.
- P3: batch-latency breakdown showing straggler pages.

Theoretical ceiling, for the later E1 comparison, from the P1 configs: 16 channels, width 1, 1600 MT/s, so the channel ceiling is 25600 MB/s. 64 dies, 4 planes, 16 KiB pages. Page transfer is 10.24 us. With MSB tR 78 us, the multiplane media ceiling is above the channel ceiling, so the read ceiling is 25600 MB/s. The single-plane media ceiling at MSB tR is 11883 MB/s, 46.4% of that channel ceiling. E1 reports measured B0 saturation bandwidth against 25600 MB/s.

No idea is kept or dropped until E1 shows whether the matching loss is present.
