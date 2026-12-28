# I4b: die-interleaved read dispatch

Commit `249db4c366e9963a1694689f5589dadab4693bfe`. `Enable_Die_Interleaved_Read` defaults off. I4a+I4b turns on plane-aligned placement and this flag. B0 and I4a leave the flag off. Each ablation preconditioned its own 84% layout of 3025385 pages. Working set 30%. Read-only runs are 100% reads. Mix runs use `Read_Percentage` 86 and `MQSIM_KV_EVICT_TRIM=1`. Preemptible GC is on, staging is 1 GiB, `Queue_Fetch_Size` is 4096, lazy FDP frontiers are off, and die-skip is off.

Read bandwidth is `Bandwidth_Workload_Window_Read`. The ceiling is 25600 MB/s. p99 is the host-read device-response p99. Mean planes per read command and the sibling-overlap fraction come from the user-read die log. Sibling overlap is the fraction of user read commands issued while the other die of the same chip still had an unfinished read.

## PHY inspection

Stock MQSim `3b84152` and this tree already track per-die state. `FlashChip` keeps a separate command, finish event, and busy status on each die, and `startCommandExecution` can start die 1 while die 0 is still busy. The NVDDR2 PHY keeps per-die `Free`, `ActiveCommand`, and `Expected_finish_time`, counts `No_of_active_dies`, queues a second die command in `OngoingDieCMDTransfers`, and serializes command and data transfers on the channel. Read data-out already waits in `WaitingReadTX` when the channel is busy.

The chip is not one timing state machine. The single `ChipStatus` value is a scheduler gate. `serviceReadTransaction` returns false for `READING` and `WAIT_FOR_DATA_OUT`, so the TSU never issues the sibling die after the first command transfer releases the channel. E1's 0 ns overlap is that gate.

I4b is therefore a scheduler change, not a PHY rewrite. With the flag on, the TSU may issue a read to a free die while the chip is `READING` or `WAIT_FOR_DATA_OUT`. Channel transfers stay serial, and the command still pays `ReadCommandTime` before that die's `tR` starts. Stock `issueCommandToChip` starts at the queue-front die and does not skip a busy die, so I4b skips a busy die only while the chip is not idle. After data-out, stock leaves `ChipStatus` at `DATA_OUT` when a sibling die is still active. With the flag on, that status is restored to `READING` or `WAIT_FOR_DATA_OUT` so the die that just finished can take the next read. With the flag off, the stock status update is unchanged.

B0 still matches stock `3b84152` on the occupancy-50 two-die parity run: digest `0xd8f50163aaa83377`, 6874.037 MB/s, 4693 multiplane read commands, 21894 single-plane read commands, p99 3615.061 us. Result XML and the request CSV are byte-identical. `examples/05-fdp` is byte-exact.

## P1. Read bandwidth

Read-only, QD 128.

| Size | Ablation | Read MB/s | % of 25600 | IOPS | p99 us | Multiplane fraction | Planes/cmd | Die busy % | Sibling overlap |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 128 KiB | B0 | 6450.0 | 25.20 | 49210 | 3703.3 | 0.084 | 1.09 | 42.0 | 0.000 |
| 128 KiB | I4a | 12844.8 | 50.17 | 97998 | 4024.2 | 1.000 | 4.00 | 22.7 | 0.000 |
| 128 KiB | I4a+I4b | 13085.9 | 51.12 | 99838 | 1996.6 | 1.000 | 4.00 | 23.2 | 0.287 |
| 640 KiB | B0 | 7704.3 | 30.10 | 11756 | 12353.9 | 0.337 | 1.39 | 39.2 | 0.000 |
| 640 KiB | I4a | 13016.5 | 50.85 | 19862 | 8833.1 | 1.000 | 4.00 | 23.1 | 0.000 |
| 640 KiB | I4a+I4b | 13107.0 | 51.20 | 20000 | 7886.9 | 1.000 | 4.00 | 23.2 | 0.269 |
| 4 MiB | B0 | 13120.3 | 51.25 | 3128 | 40914.6 | 1.000 | 4.00 | 23.2 | 0.000 |
| 4 MiB | I4a | 13120.3 | 51.25 | 3128 | 40914.6 | 1.000 | 4.00 | 23.2 | 0.000 |
| 4 MiB | I4a+I4b | 13122.9 | 51.26 | 3129 | 40894.0 | 1.000 | 4.00 | 23.3 | 0.500 |

B0 and I4a match the previous E2 rows on this commit's flag-off path. I4a already places 128 KiB and 640 KiB reads on 4.00 planes per command. I4b does not change that grouping. It overlaps the two dies of a chip: sibling overlap is 0.000 on B0 and I4a, and 0.287 / 0.269 / 0.500 on I4a+I4b.

At QD 128 the channel is already near the I4a plateau, so I4b adds 241 MB/s at 128 KiB and 90 MB/s at 640 KiB. 4 MiB moves from 13120.3 to 13122.9 MB/s. The larger I4b effect at this queue depth is the 128 KiB read p99, 4024.2 us to 1996.6 us.

Read-only bandwidth at the other queue depths, MB/s:

| Size | QD | B0 | I4a | I4a+I4b |
| --- | ---: | ---: | ---: | ---: |
| 128 KiB | 32 | 5996.7 | 11091.6 | 12740.7 |
| 128 KiB | 64 | 6212.1 | 12227.6 | 13069.5 |
| 640 KiB | 32 | 6441.4 | 12750.8 | 13107.0 |
| 640 KiB | 64 | 6941.0 | 13033.4 | 13107.0 |
| 4 MiB | 32 | 13120.3 | 13120.3 | 13122.9 |
| 4 MiB | 64 | 13120.3 | 13120.3 | 13122.9 |

Where I4a still has queue-depth headroom, I4b closes most of the remaining gap to the 13120 MB/s plateau. 128 KiB QD 32 rises from 11091.6 to 12740.7 MB/s.

### Mix, QD 128

| Size | Ablation | Read MB/s | Write MB/s | Read IOPS | p99 us | Planes/cmd | Die busy % | Sibling overlap | GC executions |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 128 KiB | B0 | 4732.1 | 350.9 | 36103 | 5899.0 | 1.09 | 43.7 | 0.000 | 2088 |
| 128 KiB | I4a | 12189.8 | 904.0 | 93001 | 3575.3 | 4.00 | 29.4 | 0.000 | 2088 |
| 128 KiB | I4a+I4b | 13039.4 | 967.0 | 99483 | 2451.1 | 4.00 | 29.5 | 0.368 | 2088 |
| 640 KiB | B0 | 6912.7 | 512.6 | 10548 | 18158.8 | 1.38 | 45.2 | 0.000 | 4328 |
| 640 KiB | I4a | 12888.6 | 955.8 | 19666 | 10533.1 | 4.00 | 44.2 | 0.000 | 4328 |
| 640 KiB | I4a+I4b | 13104.6 | 971.8 | 19996 | 7537.6 | 4.00 | 44.5 | 0.368 | 4328 |
| 4 MiB | B0 | 13120.1 | 896.3 | 3128 | 40894.1 | 4.00 | 43.6 | 0.000 | 4608 |
| 4 MiB | I4a | 13120.1 | 896.3 | 3128 | 40894.1 | 4.00 | 43.4 | 0.000 | 4608 |
| 4 MiB | I4a+I4b | 13122.4 | 896.4 | 3129 | 39616.0 | 4.00 | 44.1 | 0.471 | 4613 |

Mix QD 128 logged 3452 reads, 256 writes, and 292 TRIMs at 128 KiB and 640 KiB, and 1742 reads, 119 writes, and 139 TRIMs at 4 MiB.

Mix read bandwidth at QD 32 and 64, MB/s:

| Size | QD | B0 | I4a | I4a+I4b |
| --- | ---: | ---: | ---: | ---: |
| 128 KiB | 32 | 4436.6 | 9337.2 | 9238.3 |
| 128 KiB | 64 | 4572.1 | 11252.5 | 12443.6 |
| 640 KiB | 32 | 5893.0 | 12410.6 | 12953.4 |
| 640 KiB | 64 | 6276.6 | 12845.6 | 13104.6 |
| 4 MiB | 32 | 13120.1 | 13120.1 | 13122.4 |
| 4 MiB | 64 | 13120.1 | 13120.1 | 13122.4 |

### Padding

I4a and I4a+I4b each record 3 padding pages. The measured sizes are multiples of 64 KiB. The 3 pages are the preconditioned tail of the 3025385-page layout, a capacity overhead of 0.0001%. B0 records no padding pages.

### Anomaly: 128 KiB mix QD 32 is slightly slower with I4b

Hypothesis: at mix QD 32, overlapping the sibling die keeps the chip busy across a write, so closed-loop mean read latency rises even though the read tail falls.

Test: rerun the 128 KiB mix QD 32 pair, and compare read, write, and TRIM latency plus the GC count. Also compare the read-only QD 32 pair, which has no writes.

Evidence: the rerun reproduced 9337.2 MB/s on I4a and 9238.3 MB/s on I4a+I4b. Read mean latency is 438.7 us then 442.3 us. Read p50 is 368.1 us then 390.5 us. Read p99 is 1334.7 us then 1110.8 us. Write p99 is 105.0 us then 147.8 us. TRIM mean is 21.9 us then 25.2 us. Both runs execute 2088 GC operations and log the same 3452 reads, 256 writes, and 292 TRIMs. Sibling overlap on the I4b run is 0.257. Read-only QD 32 moves the other way, from 11091.6 to 12740.7 MB/s.

Conclusion: the 1.1% mix QD 32 drop is a closed-loop effect at low queue depth with writes present. Placement, request counts, and GC counts are unchanged. Mix QD 64 and QD 128 gain bandwidth, and the read p99 falls.

## P2. GC

Read-only runs execute 0 GC. Mix GC counts match between B0 and I4a. I4a+I4b matches those counts at 128 KiB and 640 KiB. The 4 MiB mix records 4613 GC executions on I4a+I4b and 4608 on B0 and I4a. That difference does not move 4 MiB mix read bandwidth off the 13120 MB/s plateau.

## P3. Tail latency

I4b lowers read p99 on every measured row where I4a still had a tail above the 4 MiB plateau. The 128 KiB QD 128 read-only p99 falls from 4024.2 us on I4a to 1996.6 us on I4a+I4b, below B0's 3703.3 us. 4 MiB QD 128 read-only p99 moves from 40914.6 us to 40894.0 us. This microbenchmark is not the Mooncake batch-p99 measurement. E3 is still ahead.
