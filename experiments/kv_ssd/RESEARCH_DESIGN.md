# KV-cache SSD: research design (team lead, 2026-12-28)

Primary metrics: (1) sustained random-read bandwidth (MB/s, saturation), (2) tail latency: batch p99/p99.9, EC k-of-(k+1) p99.
Secondary: IOPS, WAF, capacity/DRAM overhead.

## 1. Motivation (from the source paper + Mooncake traces)
- KV blocks are ~112-630 KiB; SWA blocks are several MiB. The paper explicitly asks for high RANDOM bandwidth at these sizes.
- Per SSD: avg ~1.15 GB/s, peak ~1.98 GB/s read; writes ~1:12; long-context/agent workloads will grow this.
- A request needs all of its blocks: it completes when its slowest block read completes (batch semantics).
- The cache keeps the drive near full (~95%) and evicts continuously (writes + TRIM in the background).

## 2. Problem (hypotheses, each must be SHOWN on B0 before any idea is claimed)
- P1 Parallelism loss at mid-size: a 112-630 KiB read = 7-40 x 16 KiB pages. Page-level striping (CWDP) scatters them without plane alignment -> die collisions, little multi-plane read -> B0 saturation BW well below the device ceiling.
- P2 GC interference at high fill: mixed-lifetime KV data + eviction -> GC competes with reads -> lower BW and multi-second tails as fill/write mix rises.
- P3 Straggler amplification: batch latency = max over N pages/requests; a few queued pages dominate batch p99 even at moderate utilization.

## 3. Methodology (one mechanism per measured loss)
- P1 -> I1 (size-aware placement; plane-aligned SWA layout; least-loaded small tier) and I4 (plane-aligned multi-plane layout for 112-630 KiB CSA blocks, die-collision-aware striping), if E1 shows headroom.
- P2 -> I3 (FDP lifetime isolation, deferred TRIM, idle 0-copy erase).
- P3 -> I2 (batch/straggler-aware TSU scheduling, capped P/E suspend).
- If E1 shows a loss does not exist or is small, the matching idea is dropped, not tuned.

## 4. Experiments
- E1 Motivation study on B0 (stock-parity checked, preemptible GC ON): BW vs size (128/256/512/640 KiB, 2/4 MiB) as % of theoretical ceiling; multi-plane usage and die-collision rate; BW and p99 vs fill (80/90/95%) and write mix; batch-latency breakdown showing straggler pages. Each figure quantifies P1/P2/P3.
- E2 Microbenchmark: closed-loop random reads, QD 32/64/128, each size, with/without background writes+TRIM; saturation BW, IOPS, p99 for B0, each single idea, combinations, full.
- E3 Trace (Mooncake toolagent, NE and EC 10+2): load sweep to max sustained read BW (achieved/offered >= 0.95) per ablation; batch p99/p99.9 and EC k-of-(k+1) p99 at fixed loads (e.g. 40% and 70% of B0's max sustainable load).
- E4 Sensitivity: fill level, write ratio, page size/planes per die, preemptible GC on/off, staging size.
- E5 Cost: WAF, padding capacity loss, metadata/DRAM.
- Ablation: per idea, report the delta on BW and on tail separately; state plainly when an idea does not move a metric.

## 5. Fairness rules
- Same config everywhere except the idea flags (staging 1 GiB, Queue_Fetch_Size 4096, preemptible GC ON with stock thresholds).
- B0 must match stock MQSim 3b84152 behavior (parity row).
- Every number tied to a commit + trace stamp; anomalies get hypothesis/test/evidence/conclusion.

## 6. Paper storyline
Motivation (E1 figures) -> three losses P1-P3 -> three mechanisms -> E2/E3 headline (BW + tail) -> E4/E5 robustness and cost.
