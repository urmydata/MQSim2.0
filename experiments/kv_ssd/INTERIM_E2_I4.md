# E2: B0 versus I4a plane-aligned KV placement

Commit `5f045e8dc03d124d4aa64c1256476135634640b9`. Each size uses its own logical layout of request-sized blocks covering LPA `[0, 3025385)`, which is 84% of the 3601649 logical pages. B0 places those LPAs with CWDP. I4a places each block as 4-plane superpages and round-robins channels, then chips, then dies. The two ablations do not share a physical layout. Working set 30%. Read-only runs are 100% reads. Mix runs use `Read_Percentage` 86 and `MQSIM_KV_EVICT_TRIM=1`. Request counts are 4000 through 640 KiB and 2000 at 2 MiB and 4 MiB. Preemptible GC is on, staging is 1 GiB, `Queue_Fetch_Size` is 4096, lazy FDP frontiers are off, and die-skip is off.

Read bandwidth is `Bandwidth_Workload_Window_Read`. The ceiling is 25600 MB/s. p99 is the host-read device-response p99. Mean planes per read command is counted from the user-read die log. On read-only runs the result-XML multiplane fraction matches that log. On mix runs the XML counters also include GC reads, so the mix multiplane fraction below is the user-read die-log fraction.

B0 still matches stock `3b84152` on the occupancy-50 two-die parity run: 6874.037 MB/s, 4693 multiplane read commands, byte-identical result XML. `examples/05-fdp` is byte-exact.

## Fill level

The requested 95% fill does not place on this stock-parity B0.

Hypothesis: lazy FDP frontiers were the only reason the earlier 95% layout runs fit, and those frontiers are off so B0 matches stock.

Test: precondition B0 at 95% with lazy frontiers off, both with the old Mooncake layout and with a dense layout. Then raise a dense layout from 80% until placement fails.

Evidence: 95% fails. The no-layout path fails at 76% and above because a plane has only 84 blocks left after the GC reserve and the write frontier. A dense layout places 84% (3025385 pages) and fails at 85%. With lazy frontiers turned back on, the old layout still places 95%, and that configuration is not the stock-parity B0.

Conclusion: this E2 matrix uses 84% fill, the highest dense-layout fill that places. It is not a 95% measurement.

## P1. Read bandwidth

Read-only, QD 128.

| Size | B0 MB/s | B0 % | B0 IOPS | B0 p99 us | B0 multi | B0 planes/cmd | B0 die busy % | I4a MB/s | I4a % | I4a IOPS | I4a p99 us | I4a multi | I4a planes/cmd | I4a die busy % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 128 KiB | 6450.0 | 25.20 | 49210 | 3703.3 | 0.084 | 1.09 | 42.0 | 12844.8 | 50.17 | 97998 | 4024.2 | 1.000 | 4.00 | 22.7 |
| 256 KiB | 6866.8 | 26.82 | 26195 | 6188.7 | 0.171 | 1.18 | 41.1 | 12914.3 | 50.45 | 49264 | 5831.0 | 1.000 | 4.00 | 22.9 |
| 512 KiB | 7039.8 | 27.50 | 13427 | 11766.3 | 0.316 | 1.36 | 36.5 | 13116.4 | 51.24 | 25018 | 7907.1 | 1.000 | 4.00 | 23.2 |
| 640 KiB | 7704.3 | 30.10 | 11756 | 12353.9 | 0.337 | 1.39 | 39.2 | 13016.5 | 50.85 | 19862 | 8833.1 | 1.000 | 4.00 | 23.1 |
| 2 MiB | 10773.0 | 42.08 | 5137 | 29981.0 | 1.000 | 2.69 | 28.4 | 13120.0 | 51.25 | 6256 | 20456.8 | 1.000 | 4.00 | 23.2 |
| 4 MiB | 13120.3 | 51.25 | 3128 | 40914.6 | 1.000 | 4.00 | 23.2 | 13120.3 | 51.25 | 3128 | 40914.6 | 1.000 | 4.00 | 23.2 |

The 128 KiB QD 128 read-only die log is the placement check. B0 user-read multiplane fraction is 0.084 and mean planes per command is 1.09. I4a is 1.000 and 4.00. I4a read-only bandwidth at 128-640 KiB is about twice B0 and stops near 13120 MB/s, 51% of the 25600 MB/s channel ceiling.

4 MiB read-only B0 and I4a match to the printed digits: 13120.3 MB/s, p99 40914.6 us, 4.00 planes per command. A 4 MiB CWDP read is 256 pages. That span already covers all four planes of each die, so B0 already issues 4-plane commands and I4a has nothing further to align.

Read-only bandwidth at the other queue depths, MB/s:

| Size | QD | B0 | I4a |
| --- | ---: | ---: | ---: |
| 128 KiB | 32 | 5996.7 | 11091.6 |
| 128 KiB | 64 | 6212.1 | 12227.6 |
| 256 KiB | 32 | 6209.2 | 12295.7 |
| 256 KiB | 64 | 6431.2 | 12725.3 |
| 512 KiB | 32 | 5889.1 | 13013.3 |
| 512 KiB | 64 | 6382.4 | 13079.4 |
| 640 KiB | 32 | 6441.4 | 12750.8 |
| 640 KiB | 64 | 6941.0 | 13033.4 |
| 2 MiB | 32 | 9643.1 | 13120.0 |
| 2 MiB | 64 | 10152.6 | 13120.0 |
| 4 MiB | 32 | 13120.3 | 13120.3 |
| 4 MiB | 64 | 13120.3 | 13120.3 |

### Mix, QD 128

| Size | B0 read MB/s | B0 write MB/s | B0 p99 us | B0 user planes/cmd | I4a read MB/s | I4a write MB/s | I4a p99 us | I4a user planes/cmd | GC executions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 128 KiB | 4732.1 | 350.9 | 5899.0 | 1.09 | 12189.8 | 904.0 | 3575.3 | 4.00 | 2088 |
| 256 KiB | 5558.0 | 412.2 | 9099.3 | 1.17 | 12773.4 | 947.3 | 5191.9 | 4.00 | 3024 |
| 512 KiB | 6299.0 | 467.1 | 16250.2 | 1.37 | 13091.0 | 970.8 | 8905.8 | 4.00 | 3968 |
| 640 KiB | 6912.7 | 512.6 | 18158.8 | 1.38 | 12888.6 | 955.8 | 10533.1 | 4.00 | 4328 |
| 2 MiB | 10043.1 | 686.1 | 32829.5 | 2.72 | 13119.6 | 896.2 | 20446.9 | 4.00 | 4608 |
| 4 MiB | 13120.1 | 896.3 | 40894.1 | 4.00 | 13120.1 | 896.3 | 40894.1 | 4.00 | 4608 |

Mix QD 128 logged 3452 reads, 256 writes, and 292 TRIMs through 640 KiB, and 1742 reads, 119 writes, and 139 TRIMs at 2 MiB and 4 MiB. I4a mix user-read multiplane fraction stays at or above 0.995. 4 MiB mix B0 and I4a again match.

Mix read bandwidth at QD 32 and 64, MB/s:

| Size | QD | B0 | I4a |
| --- | ---: | ---: | ---: |
| 128 KiB | 32 | 4436.6 | 9337.2 |
| 128 KiB | 64 | 4572.1 | 11252.5 |
| 256 KiB | 32 | 5125.1 | 11522.6 |
| 256 KiB | 64 | 5276.0 | 12569.7 |
| 512 KiB | 32 | 5352.4 | 12732.4 |
| 512 KiB | 64 | 5698.5 | 13068.0 |
| 640 KiB | 32 | 5893.0 | 12410.6 |
| 640 KiB | 64 | 6276.6 | 12845.6 |
| 2 MiB | 32 | 8891.8 | 13119.6 |
| 2 MiB | 64 | 9373.7 | 13119.6 |
| 4 MiB | 32 | 13120.1 | 13120.1 |
| 4 MiB | 64 | 13120.1 | 13120.1 |

### Padding

Every measured size is a multiple of 64 KiB, so a full request needs no pad. Each I4a run still records 3 padding pages. 3025385 mod 8 = 1, so the last 128 KiB layout block contains one page and the preconditioner pads the other three planes of that superpage. The same 3-page tail appears for the larger block sizes because the 84% page count is not a multiple of those block sizes either. Three pages out of 3025385 is a capacity overhead of 0.0001%. B0 records 0 padding pages.

### Anomaly: 128 KiB read-only p99 rises

Hypothesis: I4a shortens the common read and lengthens the tail.

Test: compare p50, p99, and p99.9 on the 128 KiB QD 128 read-only pair.

Evidence: B0 p50/p99/p99.9 are 2627.6 / 3703.3 / 3873.0 us. I4a is 997.8 / 4024.2 / 4365.6 us. Bandwidth doubles, from 6450.0 to 12844.8 MB/s. At QD 32 and 64 the I4a p99 is lower than B0.

Conclusion: at QD 128 the median read is much faster and the tail is slower. The other read-only sizes, and every mix size except the matched 4 MiB row, have a lower I4a p99.

## P2. GC

Read-only runs execute 0 GC. Mix runs do execute GC, from 2088 executions at 128 KiB to 4608 at 2 MiB and 4 MiB. I4a does not change the GC execution count relative to B0 on these short mixes. The mix bandwidth gap remains after GC starts: 128 KiB QD 128 mix is 4732.1 MB/s on B0 and 12189.8 MB/s on I4a.

## P3. Tail latency

I4a lowers read p99 on the mix rows and on the read-only rows other than 128 KiB QD 128. It does not remove the queue-depth growth of p99. 4 MiB QD 128 read-only p99 is 40914.6 us on both ablations. This microbenchmark is not the Mooncake batch-p99 measurement. E3 is still ahead.
