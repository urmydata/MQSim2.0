# Interim 40% 16-run matrix

Superseded baseline. This matrix used `Preemptible_GC_Enabled=false` and `GC_Exec_Threshold=0.12000`. The current baseline is in `experiments/kv_ssd/INTERIM_CORRECTNESS.md`.

Commit `b0564176e7eb8eb646a4dd62c013148e2c700cb0`. Trace stamp `24e0462f5773`. Run tag `release`. max_requests=3000. Relay_Count=2.
time_scale NE 2.5 / EC 8.0. Write staging is 1 GiB (`Write_Staging_SRAM_Capacity=1073741824`) and `Queue_Fetch_Size=4096` on every ablation.

Chip busy is `mean_chip_busy_pct`. Die busy is `mean_die_busy_pct`. host_admit is NVMe initiation minus host arrival. Batch latency is last host completion minus the earliest host arrival of a complete batch.

Outputs (gitignored run tree): `/tmp/matrix_40pct/runs/b0564176e7eb/release/24e0462f5773/`.

Rerun:

```
python3 experiments/kv_ssd/run_phase1.py --generated /tmp/matrix_40pct --max-requests 3000 --run-tag release --time-scale-ne 2.5 --time-scale-ec 8.0 --timeout 14400 --jobs 4
```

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

Every run serviced every generated request. The 5 s batch-p99 guard was not changed.

Anomalies already visible in this matrix, with root-cause writeups still to land in `PHASE1_RESULTS.md`:

- EC full is worse than ec_B0: batch p99 6386.927 vs 5736.359 ms, k-of-(k+1) p99 6741.665 vs 6118.544 ms, WAF 2.695 vs 2.507. Among single ideas, ec_I1 is the large regression (batch p99 7656.766 ms, WAF 2.658). ec_I3 raises WAF to 2.721 and batch p99 to 5890.318 ms. ec_I2 is slightly better than ec_B0 (5484.558 ms). ec_I2_I3 is the best EC row (5288.469 ms).
- ne_B0 batch p99 is 13202.682 ms at 20.070% mean die busy. The worst batch spends 16610.890 ms in the NAND stage.
- ne_I1 and ne_I1_I2 hit the 1 GiB staging cap, with cache_reject 399213 and 466178 and host_admit p99 about 9.6 s. ne_I1_I3 and ne_full stay under the cap. ne_I1_I3 batch p99 is 2357.344 ms, better than I1 or I3 alone.

The second load point, ASAN smoke, B0 stock parity, and the anomaly root-cause section are not in this note.
