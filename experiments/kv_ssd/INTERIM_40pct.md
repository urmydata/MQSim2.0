# Interim 40% chip-busy check

Admission-cap fix commit `32ea2645b22c673de6e4388158b8af03a8824798`.
Trace stamp `24e0462f5773`. Run tag `release`. max_requests=3000. Relay_Count=2.
time_scale NE 2.5 / EC 8.0, chosen so B0 mean chip busy is about 40%.

Chip busy is `mean_chip_busy_pct` from `admission_stats.txt`: the fraction of simulation time during which at least one die on the chip is executing. host_admit is NVMe initiation minus host arrival.

P1 configs for every ablation: `Write_Staging_SRAM_Capacity=1073741824`, `Queue_Fetch_Size=4096`, `IO_Queue_Depth=65535`.

Outputs (gitignored run tree): `/tmp/interim_40pct_final/runs/32ea2645b22c/release/24e0462f5773/`.

Rerun:

```
python3 experiments/kv_ssd/run_phase1.py --generated /tmp/interim_40pct_final --only ne_B0 --max-requests 3000 --run-tag release --time-scale-ne 2.5 --time-scale-ec 8.0
```

Repeat `--only` for `ne_full`, `ec_B0`, and `ec_full`.

| Tag | commit | stamp | gen/svc | chip busy % | die busy % | host_admit p50 | host_admit p99 | batch p99 | batch p99.9 | EC k-of-(k+1) p99 | WAF |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| ne_B0 | 32ea2645b22c | 24e0462f5773 | 157690/157690 | 40.099 | 20.070 | 0.0037 ms | 0.0144 ms | 13202.682 ms | 15421.172 ms | — | 1.686 |
| ne_full | 32ea2645b22c | 24e0462f5773 | 157690/157690 | 42.592 | 21.346 | 0.0037 ms | 0.0144 ms | 988.386 ms | 3160.666 ms | — | 1.618 |
| ec_B0 | 32ea2645b22c | 24e0462f5773 | 241650/241650 | 40.276 | 20.184 | 0.0052 ms | 0.0197 ms | 5736.359 ms | 6282.561 ms | 6118.544 ms | 2.507 |
| ec_full | 32ea2645b22c | 24e0462f5773 | 241650/241650 | 44.187 | 22.169 | 0.0052 ms | 0.0197 ms | 6386.927 ms | 7067.042 ms | 6741.665 ms | 2.695 |

All four runs serviced every generated request. cache_reject=0 and max_backlog=0 on every row, so the submission queue drained without a fetch stall. host_admit p99 is under 0.02 ms.

The 5 s batch-p99 guard was not changed. At this load it still fails for ne_B0 (13202.682 ms), ec_B0 (5736.359 ms), and ec_full (6386.927 ms). ne_full batch p99 is 988.386 ms.

This note is the early harness check only. The 10/70% sweep, the 16-run matrix, ASAN smoke, and the Go/No-Go recompute are not in this note.
