# Independent recorder qualification

**Recommend a longer isolated shadow trial.** On 30 December 2026 the independent recorder delivered **14 timely five-policy batches** against **5** for the coupled control. The gain was nine batches in 45 minutes, or 20 percentage points over the full interval and 60 points over the 15 minutes after initial warm-up. Both arms ran their full interval once and reached both prescribed pauses. The unit of comparison is a simultaneous forecast for VOL, NET, FIX, GATE and REG, including valid abstentions.

Both arms started cold, used seed 42, consumed genuinely timed synthetic Gate-format messages and ran the same frozen inference, HMM, strict 18,001-slot clock and one durable accounting writer. The candidate separated capture into a process with an eight-slot FIFO. The two arms ran sequentially at low priority. The synthetic source, execution-time controls, panel substitution and limits of the fixture are described in the [methods](README.md). The [aggregate measurements](results.json) and [test receipt](test-results.json) accompany this report.

## Availability and accounting

| Measure | A · coupled | D · independent |
| --- | --- | --- |
| Scored UTC interval | 18:28:00–19:13:00 | 19:14:00–19:59:00 |
| Finished within 100 ms, full interval · post-warm-up | 5 / 45 (11.1%) · 5 / 15 (33.3%) | 14 / 45 (31.1%) · 14 / 15 (93.3%) |
| Eligible, full interval · post-warm-up | 5 / 45 (11.1%) · 5 / 15 (33.3%) | 15 / 45 (33.3%) · 15 / 15 (100.0%) |
| Source emitted / received | 27000 / 27000 | 27000 / 27000 |
| Valid committed slots / 27,000 | 26998 | 27000 |
| Longest consecutive valid streak | 20456 | 27000 |
| Warm-up resets / missing minute endpoints | 2 / 1 | 0 / 0 |
| Late batches / risk vetoes / timely and risk-permitted | 0 / 0 / 5 | 1 / 0 / 14 |
| Abstentions / individual forecasts | 12 / 25 | 44 / 75 |
| Nonzero prepared intents / accepted signals / simulated entries / exits | 3 / 3 / 3 / 3 | 9 / 9 / 9 / 6 |
| Open positions / pending entries at close | 0 / 0 | 3 / 0 |

## Timing and resource measurements

Durations are in milliseconds. Each cell gives sample count, median, nearest-rank p99 and maximum. The original engine records forecast finish in integer milliseconds. Commit timing covers the synchronous checkpoint flush. Panel timing includes the file write and sync.

| Latency | A · n and median / p99 / max | D · n and median / p99 / max |
| --- | --- | --- |
| Scheduled boundary to completed capture | 26,998 · 0.588 / 0.704 / 53.252 | 27,000 · 0.583 / 0.695 / 1.995 |
| Capture to consumer start | 26,998 · 0.012 / 0.028 / 0.274 | 27,000 · 0.191 / 0.417 / 147.644 |
| Five-model inference | 5 · 1.178 / 2.803 / 2.803 | 15 · 1.512 / 2.992 / 2.992 |
| Checkpoint commit | 5,401 · 0.934 / 2.007 / 151.417 | 5,406 · 0.931 / 1.957 / 133.027 |
| Panel update | 5,399 · 0.968 / 1.619 / 61.770 | 5,400 · 0.983 / 1.591 / 61.173 |
| Decision boundary to forecast finish | 5 · 2.000 / 4.000 / 4.000 | 15 · 3.000 / 147.000 / 147.000 |

| Resource | A | D |
| --- | --- | --- |
| Source CPU time / peak RSS | 3.135 s / 226.4 MiB | 3.065 s / 226.3 MiB |
| Recorder CPU time / peak RSS | — | 8.765 s / 226.9 MiB |
| Consumer CPU time / peak RSS | 17.944 s / 400.5 MiB | 15.139 s / 400.2 MiB |
| Final journal / total arm files, MiB | 4.21 / 10.51 | 4.23 / 11.67 |
| Minimum free disk / available RAM, GiB | 32.06 / 5.43 | 31.99 / 5.37 |
| Guard samples / alerts / production missed-slot increase | 1365 / 0 / 0 | 1375 / 0 / 0 |

The CPU figures are process user plus system time. The consumer includes interpreter and model startup. Peak RSS includes inherited shared pages. Adding these RSS figures would overstate incremental physical memory. File totals measure growth from a fresh arm directory to its clean close, including telemetry. The experiment reserved 32,914,573,422 bytes plus 128 MiB of disposable headroom. There were zero swap-counter increments in either arm. Peak I/O pressure, reported as some/full avg10, was 1.67/1.43 in A and 0.72/0.54 in D. Both memory pressure readings stayed at zero.

## What happened during the pauses

| Consumer pause after elapsed slot | Coupled control | Independent recorder |
| --- | --- | --- |
| 34:05.500 | Paused 245.066 ms. Lost 34:05.600 and reset warm-up. The three exposed accounts exited on the next captured slot. | Paused 245.068 ms. Captured 34:05.600. By dequeue its execution window had closed. Three exposed accounts entered gap handling and exited on the next valid execution slot. |
| 39:59.900 | Paused 245.065 ms. Lost the 40:00.000 endpoint and reset warm-up again. | Paused 245.065 ms. Captured the endpoint at +0.601 ms. The risk gate was open and the five-policy batch finished at +147 ms. The execution deadline vetoed new exposure. Three exposed accounts entered gap handling and exited on the next valid execution slot. |

A received every message. Its only two missing captures fell wholly inside the prescribed pauses. D recorded every slot, had zero overflow and reached an observed and independently bounded FIFO high-water mark of 2/8. Its oldest record was 147.644 ms from capture to consumer start, or 148.238 ms from its original scheduled boundary. Two slots aged out of their economic execution window. Neither initiated a fill. A had no queue. Its maximum age at processing was 53.259 ms from the scheduled boundary. Neither arm had an invalid quote or a missed injection.

The late D forecast contained three nonzero model calls. All three corresponding accounts were already exposed. The engine recorded zero prepared intents and zero entries from that forecast. Late-pending cancellation and veto behavior were separately exercised with a forced pending account in the fault fixture. Three synthetic positions remained open at D's scheduled cutoff and matched its final checkpoint.

## Parity, recovery and durability

- The independent verifier joined each committed capture to its actual receipt sequence, checked both time inequalities and its generation/sequence digest, and rebuilt features and all five predictions. It compared each account event and final checkpoint against replay using the recorded per-account execution times. Both SQLite integrity checks passed, both sessions closed cleanly, and there were zero uncommitted timing rows, unauthorized fills or duplicated fills.
- All five common minute origins had identical model inputs and effective HMM priors. All 25 natural policy records, all calls and all five posterior vectors matched exactly. The maximum absolute differences in REG direction probability and HMM state were zero. There was no common origin with different preceding eligible histories. The ten candidate-only forecasts therefore have no paired control posterior or probability. Each arm initialized its filter once.
- Five prior dependency tests passed, with 48 audited sources and 32 parameter digests verified. The published 110-minute **virtual** experiment reproduced its 20 versus 80 eligible batches, including one late candidate batch at the assumed 5 ms cost. In the separate deterministic no-stall test, 19,201 slots produced three exactly matched batches, six matching accounting events and identical checkpoints.
- Fault tests covered a full queue, missing and invalid observations, regression, producer failure, pending and exposed positions, a rejected SQLite commit, replay and restart. Dedicated child processes exited immediately after durable commit and before acknowledgement, and separately before commit. Recovery found the previous committed cursor, exposed two missing sequences, and acknowledged once. Only sequences 0, 1 and 4 were committed in that fixture.

## Production check and scope

The existing production journal and quote both advanced at the final read-only check. At 19:59:14.777 UTC the committed slot was 19:59:14.500, quote age was 434 ms, the last decision was at 19:59:00, all five accounts were present and the saved fault flag was clear. The journal clock advanced 2,000 ms between reads. The production missed-slot counter had zero increase during each arm. The qualification used only disposable writers and synthetic source connections.

One sequential pair on one host, one deterministic book schedule and two short stalls establishes a mechanism. It provides no estimate of exchange-feed loss, long-tail overload, production uptime or trading returns. Across the measured processes, D used 26.97 CPU seconds versus 21.08 for A. The longest observed checkpoint commits in both arms exceeded the 100 ms slot interval. Independent capture preserved the history through these trial conditions while economic execution continued to depend on the original deadline. The next step is a longer isolated shadow trial with the same strict eligibility, fault accounting, resource stops and original-deadline metric. Production deployment requires separate qualification and authorization.
