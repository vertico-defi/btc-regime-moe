# Independent recorder recovery trial

**Withhold promotion to a live-input shadow.** Both arms stopped on the host swap guard. The independent recorder passed the flat-entry deadline test and preserved its first challenged boundary. The control stopped before warm-up. There were zero shared eligible decision minutes and zero post-interruption REG comparisons. The full paired availability difference cannot be estimated from these attempts.

## Measured coverage

All times below are UTC on 30 December 2026. Each arm had one 120-minute allocation and 90 planned post-warm-up origins. A joint batch contains forecasts from all five frozen policies and includes valid abstentions.

| Measure | D · independent | A · coupled |
|---|---:|---:|
| Start to guarded stop | 21:31:00–22:12:21.619 | 22:13:00–22:17:07.853 |
| Elapsed before stop | 41 min 21.619 s | 4 min 7.853 s |
| Synthetic messages emitted and received | 24,816 | 2,479 |
| Captures processed / committed | 24,816 / 24,816 | 2,479 / 2,476 |
| Recorded minute boundaries / 120 planned | 42 / 120 | 5 / 120 |
| Observed post-warm-up boundaries / 90 planned | 12 / 90 | 0 / 90 |
| Timely joint forecasts / 120 planned | 12 / 120 | 0 / 120 |
| Timely joint forecasts / 90 planned after warm-up | 12 / 90 | 0 / 90 |
| Eligible / late / risk-vetoed joint batches | 12 / 0 / 0 | 0 / 0 / 0 |
| Individual abstentions / forecasts | 32 / 60 | 0 / 0 |
| Accepted signals / entries / exits | 6 / 6 / 3 | 0 / 0 / 0 |
| Open synthetic positions / pending entries at the durable cutoff | 3 / 0 | 0 / 0 |

Only five minute boundaries were observed by both arms. All five were during initial warm-up, and neither arm had a forecast at those boundaries. D alone observed 37 additional boundaries, of which 12 were eligible and timely. The other 78 boundaries were unobserved by both arms. After initial warm-up, D alone observed 12 origins and neither arm observed the remaining 78. All 2,476 commonly committed L1 snapshots agreed by sequence, prices and sizes. The uninterrupted pre-injection segment offers no common eligible origin. The control never reached eligibility, reset or rejoined. The required three consecutive common decisions, natural posterior differences, REG direction differences and call disagreements after recovery are unobserved.

## What triggered the stops

- At 22:12:21.454, D's independent supervisor observed the host swap-in counter increase by two 4 KiB pages (8 KiB). It requested a guarded stop. The arm's own last sample preceded the alert. Available memory at the triggering sample was 6,069,424 KiB, free disk was 34,216,476,672 bytes and memory and I/O pressure avg10 were zero.
- At 22:17:07.756, A's watcher observed three swapped-in pages (12 KiB). Available memory was 6,170,620 KiB and free disk was 34,212,462,592 bytes. Memory pressure avg10 some/full was 0.04/0.04 and I/O pressure was zero. Neither stop included a swap-out increment. These are host counters and do not identify the process responsible.
- Of the six prescribed injections across the pair, D reached one. Its 135.074 ms consumer pause after 38:59.900 crossed the minute boundary. The recorder captured at +0.638 ms, the consumer began at +36.679 ms and the joint forecast finished at +38.219 ms. D stopped before the 245 ms and 450 ms challenges, and A stopped before all three. No trial was retried.

## Deadline, accounting and recovery evidence

All deadline twins cloned the same flat, warmed, five-account checkpoint and used genuine frozen-model output. Three policies returned nonzero calls, and all three prepared intents were nonzero. The consumer reopened the checkpoint before processing the next execution slot.

| Fixture | Decision finish | Accepted signals | Next-slot fills | Pending at close |
|---|---:|---:|---:|---:|
| On-time positive control | +99 ms | 3 | 3 | 0 |
| Exact exclusive deadline | +100 ms | 0 | 0 | 0 |
| Backlog | +147 ms | 0 | 0 | 0 |
| Per-account execution crossed the cutoff | +99 ms | 1 | 1 | 0 |

In the separate late-next-slot and risk-veto fixtures, all three pending entries were canceled, with zero fills. An exposed-position fixture produced three conservative gap exits, one per affected account, across restart. The reused tests covered overflow, producer failure, failed commit and interruption before acknowledgement. A deliberately corrupted copy of a smoke-test journal failed replay. The deterministic no-stall pair matched 15 policy records, six economic events and both final checkpoints. All 53 source identities, 32 frozen parameter identities and 14 prior publication blobs were checked.

Independent replay validated committed source identities, timing, features, all natural predictions in the recorded prefix, each accounting event and the final durable state of all five accounts in each arm. D had 12 natural batches, one HMM initialization, zero FIFO overflow, zero stale execution slots and zero gap exits. A had zero eligible batches. Its final three processed rows belonged to an uncommitted transaction at interruption. They produced no durable fills. No missing observations were reconstructed. No unauthorized or duplicate fills were found in either committed prefix.

The cutoff audit independently rehashed both evidence directories. Every D producer acknowledgement was monotonic and referred to a checkpoint already durable when sampled. The last acknowledgement observed by the producer was sequence 24,810. The last durable sequence was 24,815. All offered D records were committed exactly once. A's last durable sequence was 2,475. Its three later rows had no durable checkpoint. Both interrupted prefixes passed SQLite integrity checks.

## Timing and resource measurements

Values are measured on the committed prefixes. Each cell gives sample count followed by median / nearest-rank p99 / maximum milliseconds.

| Duration | D | A |
|---|---:|---:|
| Scheduled boundary to capture | 24,816 · 0.606 / 0.695 / 2.356 | 2,476 · 0.614 / 0.721 / 1.027 |
| Capture to consumer start | 24,816 · 0.215 / 0.398 / 36.040 | 2,476 · 0.013 / 0.026 / 0.158 |
| Five-model inference | 12 · 1.737 / 2.958 / 2.958 | 0 |
| Durable checkpoint flush | 4,968 · 0.963 / 2.243 / 62.318 | 496 · 1.021 / 2.490 / 94.491 |
| Panel write | 4,964 · 1.033 / 1.680 / 77.818 | 496 · 1.001 / 1.800 / 4.438 |

D's recorder observed a queue peak of one record in its eight-slot FIFO. D used 3.03, 8.73 and 19.82 CPU seconds in the source, recorder and consumer respectively. Their peak RSS values were 231,904, 232,440 and 410,476 KiB. A used 0.30 and 3.50 CPU seconds in its source and consumer, with peaks of 231,800 and 408,020 KiB. RSS includes shared pages. D retained 12,170,357 bytes of arm files, including its 4,067,328-byte journal. A retained 1,102,948 bytes including its 458,752-byte journal. Numerical libraries used one thread, processes ran at nice +19 with idle I/O, and the full operating allowance plus 256 MiB of disposable headroom stayed in force.

Both arms used an isolated synthetic feed pipe, fresh synthetic accounts at 10,000 simulated USDT, a reduced panel and simulated healthy risk samples subject to the actual independent host guard. The frozen feature clock, HMM, models, accounting and WAL/FULL durability were reused. The host events provide no estimate of production guard reliability or exchange-feed behavior. A live-input shadow would require its own approved data path.

## Production health

The production missed-slot counter increased by zero during each timed arm. At the end of reconciliation, 22:17:28.347 UTC, the production panel was 347 ms old, with 723 cumulative decisions and no alerts. Later, at 22:22:00 UTC, the production supervisor requested its own guarded drain for swap activity. The service exited at 22:22:01 UTC and systemd reported its start-rate limit at 22:22:31 UTC. At 22:30 UTC the existing recovery timer was active and reported a cooldown until approximately 23:22:31 UTC. The trial driver had already finished. All production observations were passive.

The existing timer began its 120-second quiet check at 23:25:02 UTC and requested a normal start of the enrolled cohort at 23:27:03 UTC. At 23:27:25.523 UTC, the committed production slot was 23:27:25.500 UTC, 23 ms old. Two read-only samples showed a 2,000 ms journal advance and no guard alerts. The latest committed decision remained at 22:22:00.000 UTC, before the restart. The service was running and the timer was waiting. No manual service action was taken.

[Aggregate measurements](results.json) · [Test receipt](test-results.json)
