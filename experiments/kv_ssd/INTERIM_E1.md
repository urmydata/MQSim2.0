# E1 motivation study on B0

Commit `4bc7c5a2e59dfadf08cd9f370bf295678efab3b3`. B0 only. NE geometry. Preemptible GC on, `GC_Exec_Threshold=0.05`, `GC_Hard_Threshold=0.005`, write staging 1 GiB, `Queue_Fetch_Size=4096`. Stock parity on `examples/05-fdp` passed against `3b84152` before these runs.

Closed-loop random reads, `QUEUE_DEPTH`, `RANDOM_UNIFORM`, request size fixed and aligned. Working set 30% of the device address range, which stays inside the mapped CSA LPAs of the stamped NE layout (`/tmp/gc40_ne_B0/p1_non_ec/preconditioning_layout.txt`). Read-only runs issued zero user programs and zero GC programs. An earlier sweep with working set 100% let unmapped reads allocate pages; the 2 MiB and 4 MiB runs of that sweep started GC. Those runs are not the P1 numbers below.

Read bandwidth is `Bandwidth_Workload_Window_Read` in MB/s. The ceiling is 25600 MB/s: 16 channels, width 1, 1600 MT/s. Page transfer is 10.24 us. With MSB tR 78 us, the multiplane media formula is above the channel ceiling, so the read ceiling is the channel ceiling. p99 is the device-response p99 of the host reads.

No idea is dropped. P1's bandwidth loss is present. P2's GC interference appears only once writes run at 95% fill on 4 MiB requests, and the tail increase there is milliseconds. P3's straggler pattern is present on the EC B0 trace.

## P1. Bandwidth versus read size

QD 128, occupancy 90%, 4000 requests, read-only.

| Size | read MB/s | % of 25600 | read p99 us | multiplane read-cmd fraction | requests with a repeated die | mean pages | mean distinct dies | die busy % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 128 KiB | 6348.4 | 24.80 | 4024.5 | 0.073 | 0.000 | 8 | 8 | 41.82 |
| 256 KiB | 6704.7 | 26.19 | 6468.8 | 0.141 | 0.000 | 16 | 16 | 41.32 |
| 512 KiB | 7289.9 | 28.48 | 10029.8 | 0.260 | 0.000 | 32 | 32 | 40.05 |
| 640 KiB | 7505.2 | 29.32 | 12220.8 | 0.305 | 0.000 | 40 | 40 | 39.48 |
| 2 MiB | 9441.4 | 36.88 | 32220.6 | 0.643 | 1.000 | 128 | 64 | 34.85 |
| 4 MiB | 10622.1 | 41.49 | 56773.0 | 0.801 | 1.000 | 256 | 64 | 31.41 |

A repeated die means two issued pages of the same host read landed on the same die. At 128-640 KiB every page of a request landed on a different die. CWDP walks channels, then chips, then dies, then planes, and these requests are shorter than the 64-die span. Die collision inside one request is not the 128-640 KiB loss. At 2 MiB and 4 MiB every request uses all 64 dies and repeats dies. Multiplane command fraction rises with size, from 0.073 at 128 KiB to 0.801 at 4 MiB.

The two dies of a chip were never busy at the same time. On the 128 KiB QD 128 die log, overlap of the two dies was 0 ns on every chip. The 4 MiB die log is the same. Chip busy is about twice die busy because chip busy is the union of the two dies and that union equals the sum when the dies do not overlap. Stock `3b84152` `serviceReadTransaction` issues a read only when the chip is idle, or when a write or erase can be suspended. A chip that is already reading does not take a second read for the sibling die.

128 KiB bandwidth versus queue depth, occupancy 90%, read-only:

| QD | requests | read MB/s | % of 25600 | read p99 us | die busy % |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 32 | 4000 | 5895.3 | 23.03 | 1753.8 | 41.17 |
| 64 | 4000 | 6127.9 | 23.94 | 2492.1 | 42.05 |
| 128 | 4000 | 6348.4 | 24.80 | 4024.5 | 41.82 |
| 256 | 4000 | 6693.0 | 26.14 | 6397.0 | 41.07 |
| 512 | 4000 | 7236.4 | 28.27 | 10819.4 | 39.30 |
| 1024 | 8000 | 8221.5 | 32.12 | 19414.6 | 37.02 |

Bandwidth was still rising at QD 1024. The size table is a fixed-QD comparison, and QD 128 is the depth E2 will reuse. It is not a flat saturation plateau. Even at QD 1024, 128 KiB reads reach 32.12% of the channel ceiling.

P1 conclusion: B0 random-read bandwidth is well below the 25600 MB/s ceiling at every requested size. The loss is present, so I1 and I4 stay in the later ablations. The die-collision mechanism is absent at 128-640 KiB and present at 2 MiB and 4 MiB. The measured parallelism loss on these runs is the idle sibling die, together with low multiplane use at the KV sizes.

## P2. Fill and write mix

Read-only, QD 128. Fill alone does not start GC and does not move bandwidth.

| Size | fill % | requests | read MB/s | read p99 us | GC programs |
| --- | ---: | ---: | ---: | ---: | ---: |
| 128 KiB | 80 | 4000 | 6363.2 | 4133.9 | 0 |
| 128 KiB | 90 | 4000 | 6348.4 | 4024.5 | 0 |
| 128 KiB | 95 | 4000 | 6356.9 | 4088.6 | 0 |
| 4 MiB | 80 | 2000 | 10555.9 | 61236.6 | 0 |
| 4 MiB | 90 | 4000 | 10622.1 | 56773.0 | 0 |
| 4 MiB | 95 | 2000 | 10546.6 | 61068.7 | 0 |

Write mix is 92% reads, about one write per twelve reads. QD 128.

| Size | fill % | requests | read MB/s | read p99 us | read p99.9 us | user programs | GC programs | GC executions | cache_reject | staging peak |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 128 KiB | 80 | 8000 | 5867.0 | 4389.2 | 4732.7 | 5048 | 0 | 0 | 0 | 82182144 |
| 128 KiB | 90 | 4000 | 5868.9 | 4130.4 | 4344.3 | 2528 | 0 | 0 | 0 | 41418752 |
| 128 KiB | 95 | 8000 | 5842.8 | 4421.9 | 4814.8 | 5048 | 0 | 0 | 0 | 81985536 |
| 4 MiB | 95 | 2000 | 9375.4 | 67735.3 | 68355.1 | 38400 | 2000330 | 17638 | 0 | 629145600 |

The 128 KiB write mix lowers read bandwidth from about 6350 MB/s to about 5860 MB/s and does not start GC. p99 stays near 4.1-4.4 ms. The 4 MiB read-only run at 95% fill is 10546.6 MB/s with p99 61068.7 us and no GC. The 4 MiB write mix at 95% fill starts GC, read bandwidth falls to 9375.4 MB/s, and p99 rises to 67735.3 us. Staging peak is 629145600 bytes, under the 1 GiB cap, and cache_reject is 0.

P2 conclusion: on these closed-loop runs, fill alone does not reduce read bandwidth. GC interference shows up when 4 MiB requests run with the write mix at 95% fill: GC executes, read bandwidth drops by about 11%, and p99 rises by about 6.7 ms. Multi-second tails are not present on these runs. I3 stays in the later ablations because the mixed 4 MiB run shows GC competing with reads. The multi-second part of P2 is not shown here.

The earlier NE trace point at time_scale 2.5 is a separate result: stock GC threshold 0.05 fills the 1 GiB staging buffer. That admission stall is recorded in `INTERIM_CORRECTNESS.md`. It is not this closed-loop read measurement.

## P3. Straggler pages

EC B0 trace, commit `957edc2`, stamp `24e0462f5773`, time_scale 8.0. 2754 complete batches. Batch p99 is 11.088 ms. host_admit p99 is 0.0197 ms, so the tail is not admission.

For the 28 batches at or above batch p99, the slowest read's device response is a median 0.9999 of the batch latency. The gap between the first and last read completion in those batches is a median 0.873 of the batch latency. Across all complete batches, that completion gap is a median 0.658 of the batch latency. The batch finishes when its slowest read finishes.

The EC B0 die log has 10120 host reads with at least two pages. Most are 3-page reads. The flash window is first page issue to last page completion. After the median page of that read has completed, the remaining share of the window is a median 0.177 and a p99 of 0.987. The slow reads are the ones whose last page finishes long after the median page.

P3 conclusion: batch latency follows the slowest read, and the slow reads are held by a late page. I2 stays in the later ablations.

## What this decides

| Loss | Shown on B0 | Idea |
| --- | --- | --- |
| P1 bandwidth below the ceiling | Yes. 24.8% of ceiling at 128 KiB and QD 128; 41.5% at 4 MiB. Sibling dies do not overlap. | Keep I1 and I4 |
| P1 die collision at 128-640 KiB | No. Repeated-die fraction is 0. | Do not treat within-request die collision as the KV-size mechanism |
| P2 fill alone | No bandwidth change, no GC | — |
| P2 write mix and GC | Yes on 4 MiB at 95% fill. Tail increase is milliseconds. | Keep I3 |
| P3 straggler | Yes on the EC B0 trace | Keep I2 |

E2 is next: B0 versus full, closed-loop, QD 32/64/128, the same sizes, with and without background writes.
