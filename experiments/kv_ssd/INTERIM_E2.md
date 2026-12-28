# E2 microbenchmark: B0 versus full

Read-only B0 and full runs: commit `d6c6500c0239ef019c39b8d3014162a5acd242f7`. A B0 128 KiB read-only rerun on `914b7a4765576380aff09f9f96930732d97a97b1` reproduced 6356.9 MB/s and p99 4088.6 us. Full mix runs below are on `914b7a4`, after the size-class fix described under P1. B0 mix runs are on `d6c6500`; B0 does not read the size class.

Closed-loop `QUEUE_DEPTH` random reads. Occupancy 95%. Working set 30%, inside the mapped CSA range of `/tmp/gc40_ne_B0/p1_non_ec/preconditioning_layout.txt`. Preemptible GC on, stock thresholds, write staging 1 GiB, `Queue_Fetch_Size` 4096. Read-only runs are 100% reads. Mix runs use `Read_Percentage` 86 and `MQSIM_KV_EVICT_TRIM=1`: the other 14% is split between writes and TRIMs. On the QD 128 mix that produced 3452 reads, 256 writes, and 292 TRIMs at 128-640 KiB, and 1742 reads, 119 writes, and 139 TRIMs at 2 MiB and 4 MiB. Reads stay in the lower half of the working set. Request counts are 4000 through 640 KiB and 2000 at 2 MiB and 4 MiB.

Read bandwidth is `Bandwidth_Workload_Window_Read`. The ceiling is 25600 MB/s. p99 is the host-read device-response p99. QD 128 is the comparison depth. It is not a flat plateau: B0 read-only 128 KiB is 5883.3, 6142.5, and 6356.9 MB/s at QD 32, 64, and 128.

## Parity

`examples/05-fdp` is still byte-exact against stock `3b84152`. That example has one die per chip.

The NE geometry has two dies per chip. With no layout file, stock cannot precondition occupancy 80% or 95%. At occupancy 50% both binaries precondition to the same digest `0xd8f50163aaa83377` and map 1800825 pages. The 128 KiB QD 128 read-only run is then stock 6874.0 MB/s, p99 3615.1 us, 4693 multiplane read commands, and B0 7010.3 MB/s, p99 3322.2 us, 5438 multiplane read commands.

Hypothesis: B0 is not the stock scheduler on a two-die chip. `issueCommandToChip` skips a die that is not free; stock starts from the queue-front die. Test: the occupancy-50 pair above, same config, same precondition digest. Evidence: bandwidth and multiplane counts differ after an identical precondition. Conclusion: the E2 NE numbers are B0 of this tree, and they are not a stock-identical row. The one-die example gate does not cover this geometry.

## P1. Read bandwidth

Read-only, QD 128.

| Size | B0 MB/s | % of 25600 | B0 IOPS | B0 p99 us | full MB/s | full IOPS | full p99 us | full − B0 MB/s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 128 KiB | 6356.9 | 24.83 | 48499 | 4088.6 | 6360.7 | 48528 | 4087.3 | +3.8 |
| 256 KiB | 6686.0 | 26.12 | 25505 | 6429.1 | 6685.9 | 25504 | 6382.6 | −0.1 |
| 512 KiB | 7323.5 | 28.61 | 13968 | 9915.1 | 7305.8 | 13935 | 9950.4 | −17.7 |
| 640 KiB | 7512.7 | 29.35 | 11464 | 12088.5 | 7524.8 | 11482 | 12182.1 | +12.1 |
| 2 MiB | 9383.6 | 36.65 | 4474 | 34074.7 | 9386.1 | 4476 | 33856.8 | +2.5 |
| 4 MiB | 10546.6 | 41.20 | 2514 | 61068.7 | 10558.4 | 2517 | 61140.3 | +11.8 |

Full does not move read-only bandwidth or p99. The largest bandwidth delta is 17.7 MB/s. GC executions are 0. I1, I2, and I3 have nothing to place or schedule on a read-only CSA run: no writes, no TRIMs, no batches.

A synthetic NVMe command leaves the metadata pointer at zero, and `KvSizeClass::CSA` is also zero. Before `914b7a4`, every synthetic request decoded as CSA, so a 4 MiB write took the small-tier path. The fix treats a missing class as `OTHER`, and the 512 KiB threshold then classifies the write. After the fix, the full 4 MiB mix records 30464 plane-aligned SWA writes and 0 small-tier placements. The large-write staging quota now applies only when bimodal placement is on, so B0 stays off that quota.

Mix, QD 128, full after the size-class fix:

| Size | B0 MB/s | B0 write MB/s | B0 p99 us | full MB/s | full p99 us | full − B0 MB/s | full − B0 p99 us |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 128 KiB | 5948.5 | 441.1 | 4046.3 | 5941.3 | 4056.3 | −7.2 | +10.0 |
| 256 KiB | 6321.9 | 468.8 | 6257.8 | 6290.3 | 6474.2 | −31.6 | +216.3 |
| 512 KiB | 6922.8 | 513.4 | 10651.8 | 6893.8 | 11238.2 | −29.0 | +586.4 |
| 640 KiB | 7136.2 | 529.2 | 13073.3 | 7132.9 | 13061.9 | −3.2 | −11.4 |
| 2 MiB | 8911.8 | 608.8 | 35430.5 | 8900.8 | 35377.1 | −11.0 | −53.4 |
| 4 MiB | 10042.5 | 686.0 | 63925.7 | 9951.2 | 64017.7 | −91.3 | +92.0 |

At QD 128 the mix deltas are small. Full does not raise read bandwidth. At 4 MiB, full is 91.3 MB/s lower.

The mix drop is large at 128 KiB and QD 32. B0 is 4279.0 MB/s. Full is 3623.2 MB/s. I1 alone reproduces 3623.2 MB/s. I2 alone and I3 alone each reproduce the B0 4279.0 MB/s. I1's small-tier placement is the cause. p99 stays near 1.76-1.78 ms. At 512 KiB and QD 64, full p99 is 6767.4 us against B0 5903.9 us. I1 does not recover the P1 bandwidth loss on these runs.

I4 is not in this interim. E1 left read bandwidth well below the ceiling, so I4 stays queued behind this B0-versus-full result.

## P2. Writes, TRIM, and GC

The 2000-request 4 MiB mix does not start GC. B0 and full both record 0 GC executions, staging peak 499122176 bytes, and cache_reject 0. Read bandwidth falls from the read-only 10546.6 MB/s to 10042.5 MB/s on B0 because the writes share the device. Full is 9951.2 MB/s. Deferred TRIM stays at 0 because no TRIM hits a GC lock.

The E1-style 4 MiB mix still starts GC on this binary: 92% reads, writes on the same addresses, no TRIM, 2000 requests, occupancy 95%. B0 matches the E1 row: 9375.4 MB/s, p99 67735.3 us, 17638 GC executions, 2000330 GC programs. Full on that same workload is 9341.3 MB/s, p99 67838.7 us, 16415 GC executions, 1863385 GC programs. Deferred TRIM is 0 because this workload issues no TRIM. Proactive zero-copy erase is 0. Full does not move the GC tail.

An 8000-request 4 MiB mix does start GC, and it also fills the 1 GiB staging buffer.

| Ablation | read MB/s | read p99 us | GC executions | cache_reject | staging peak | deferred TRIM enqueued / applied | proactive erase |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B0 | 1515.7 | 11999225.8 | 14333 | 28690 | 1073741824 | — | — |
| full | 1624.6 | 10734856.0 | 12309 | 28566 | 1073741824 | 10649 / 9636 | 29 |

Both runs serviced all 8000 requests. Both hit the staging cap. Read p99 is about 12.0 s on B0 and 10.7 s on full. Urgent-GC fraction is 0. These two bandwidth numbers are not saturation bandwidth: admission is rejecting into a full staging buffer. Full turns deferred TRIM and a few proactive erases on, and the staging overflow remains. I3 does not remove the multi-second tail on this run.

P2 on the short mix is write interference without GC. P2 with GC and a multi-second tail appears once the 4 MiB mix is long enough to fill staging. I3 does not clear that tail here.

## P3. Stragglers

The synthetic flow carries no batch id. Full records `KV_Straggler_Page_Promotions=0` on the mix runs. I2 alone matches B0 on the 128 KiB QD 32 mix. E2 does not exercise batch completion, so it does not measure I2. The P3 result from E1 still stands on the EC trace. E3 is the I2 measurement.

## What this decides

| Question | Result |
| --- | --- |
| Does full raise read-only bandwidth? | No. Deltas are within 18 MB/s. |
| Does full raise mix bandwidth at QD 128? | No. Full is equal or slightly lower. |
| Does I1 help the 128 KiB mix at QD 32? | No. I1 alone drops bandwidth from 4279.0 to 3623.2 MB/s. |
| Does I3 move the GC tail? | Not on the E1-style 4 MiB mix, and not enough on the long mix to avoid the staging cap. |
| Does I2 move an E2 metric? | No. There is no batch. |
| Is B0 stock-identical on this geometry? | No. The one-die example matches. The two-die NE run at occupancy 50% does not. |

Single-idea and combination rows for the rest of the E2 matrix are next, then E3.
