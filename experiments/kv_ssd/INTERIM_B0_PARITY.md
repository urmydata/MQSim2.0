# B0 stock parity on the two-die NE geometry

Commit `1161040dfcf41005e23bb4e1b9ae56af5061aea3`. Stock binary is MQSim `3b84152`. No layout file. Occupancy 50%. Working set 30%. 128 KiB reads, QD 128, 4000 requests, 100% reads. Both binaries precondition to digest `0xd8f50163aaa83377` and map 1800825 pages. That digest is the trace stamp for this check.

## Parity

`Enable_Die_Skip_Issue` defaults to false. With the flag off, `issueCommandToChip` starts at the queue-front die and does not skip a die that is not free, matching stock `3b84152`.

`Enable_Lazy_FDP_Write_Frontiers` is false in the Phase-1 NE and EC configs. Stock ignores that tag. With the tag true, this tree leaves FDP write frontiers unallocated until the first write, so preconditioning places the same logical pages on different physical blocks.

| Run | Read MB/s | Multiplane read cmds | Single read cmds | Read p99 us |
| --- | ---: | ---: | ---: | ---: |
| Stock `3b84152` | 6874.037 | 4693 | 21894 | 3615.061 |
| B0, die-skip off, lazy frontiers off | 6874.037 | 4693 | 21894 | 3615.061 |

The result XML and the per-request CSV are byte-identical. `examples/05-fdp` remains byte-exact against stock `3b84152` (`B0_PARITY: PASS`).

## Anomaly: die-skip was not the gap

Hypothesis: the earlier B0 row, 7010.3 MB/s and 5438 multiplane read commands, came from die-skip in `issueCommandToChip`.

Test: gate die-skip off and rerun the occupancy-50 pair, leaving lazy frontiers on.

Evidence: B0 stayed at 7010.314 MB/s, p99 3322.223 us, 5438 multiplane read commands, and 20249 single-plane read commands. Those are the same figures as the ungated tree.

Conclusion: die-skip does not change this read-only point. A second run with die-skip on and lazy frontiers off reproduced the stock XML byte for byte.

## Anomaly: lazy frontiers changed the preconditioned layout

Hypothesis: lazy FDP frontiers change which blocks preconditioning consumes, so the later reads see a different plane grouping.

Test: keep die-skip off and set lazy frontiers off.

Evidence: bandwidth, command counts, result XML, and request CSV all match stock. The logical digest was already the same with lazy frontiers on, so the digest does not record the physical placement.

Conclusion: B0 matches stock on this two-die geometry only with lazy frontiers off. Earlier E1 and E2 B0 numbers were measured with lazy frontiers on, and they are not the stock-identical baseline. The next E2 matrix reruns B0 on this config.

## P1 / P2 / P3

This step only restores the B0 baseline. It does not remeasure P1 bandwidth, P2 GC interference, or P3 straggler tails. Those measurements move to the I4a E2 matrix, on the stock-identical B0 config above.
