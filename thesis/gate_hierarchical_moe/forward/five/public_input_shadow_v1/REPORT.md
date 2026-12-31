# Public-input recorder shadow · 31 December 2026

**The authorized two-hour shadow passed its capture, deadline, accounting and reconciliation checks.** All 72,000 scheduled 100 ms slots reached durable storage. The already-warm production service completed all 120 scheduled five-policy batches. The cold shadow completed 89 of 120, or 89 of 90 after its nominal warm-up. This window shows that an independent recorder can preserve capture during slow commits. Production already had full inference availability in this comparison. The measured result supports another separately approved shadow after storage preparation. It does not establish a production advantage or seven-day reliability.

## Denominators and cause of the one post-warm-up miss

The interval ran from 12:03:00 inclusive to 14:03:00 exclusive UTC. The final committed slot was 14:02:59.900. One public Gate BTC_USDT subscription operated for one attempt with all approved guards. No restarts or retries occurred. [Approved protocol and bound sources](../independent_recorder_continuity_v1/SHADOW.md)

| UTC decision origins, inclusive | Scheduled | Shadow timely five-policy batches | Production timely five-policy batches |
|---|---:|---:|---:|
| 12:03–12:32, cold start | 30 | 0 | 30 |
| 12:33, first nominally eligible origin | 1 | 0 | 1 |
| 12:34–14:02 | 89 | 89 | 89 |
| **Full trial** | **120** | **89 (74.17%)** | **120 (100%)** |
| **After initial warm-up** | **90** | **89 (98.89%)** | **90 (100%)** |

The subscription recorded 71,415 accepted public snapshots and zero reconnects. Eleven consecutive startup slots spanning 12:03:00.000 through 12:03:01.000 had no eligible book by the slot boundary. The recorder committed all eleven with missing quotes. The resulting incomplete 18,001-slot lookback suppressed the 12:33 forecast. The remaining 71,989 slots had causal, fresh L1 books. Zero books expired against the 2,000 ms rule. Production had valid L1 at all 72,000 slots. The evidence attributes the eleven unavailable observations to subscription startup; it does not establish a venue outage. The private minute ledger gives a separate row for each of the 120 origins.

## Capture, consumer and persistence

All 72,000 nonblocking offers were accepted. Reconstructing the normalized input visible at each capture reproduced every committed offer, quote and capture digest. The eight-frame FIFO had zero overflows and zero consumer-induced capture omissions. Capture-to-enqueue and dequeue-to-consumer timestamps bound its high-water mark to exactly one frame (12.5% of capacity). Time-weighted mean occupancy was between 0.00013% and 0.03037% of capacity. These are bounds from timestamps, not instantaneous kernel depth samples. The separate 128-message ingress buffer reported no exhaustion; its peak depth was uninstrumented.

| Measurement, ms | Samples | p50 | p99 | Maximum |
|---|---:|---:|---:|---:|
| Exchange timestamp to local receipt | 71,415 | 123 | 142 | 512 |
| Exchange age at a valid grid slot | 71,989 | 176 | 225 | 568 |
| Grid slot to actual capture | 72,000 | 0.907 | 2.337 | 5.092 |
| Capture to consumer start | 72,000 | 0.231 | 0.467 | 55.333 |
| Frozen five-model inference | 89 | 1.633 | 3.246 | 3.246 |
| Decision origin to finished five-policy batch | 89 | 3 | 7 | 7 |
| Durable flush call | 14,400 | 1.102 | 2.732 | 153.689 |
| Flushing slot to completed durable commit | 14,400 | 2.541 | 5.047 | 155.199 |
| Each slot to its batch’s completed durable commit | 71,996 | 202.541 | 403.647 | 555.199 |

Two flushes took longer than a capture period, at 120.559 and 153.689 ms. The immediately following frames reached the consumer 22.297 and 55.333 ms after capture. Both were captured in their own slots. Every one of the five accounts' 72,000 execution checks met its original 100 ms deadline. The final four slots were persisted on clean close. They lack individual flush timestamps, and their close acknowledgement bounds their slot-to-durability latencies above by 608.971 ms. All 71,999 observed nonnegative durable acknowledgements and the final close acknowledgement reconciled. Percentiles use nearest ranks.

## Model and accounting comparison

The two streams had valid L1 on 71,989 common slots. On 71,256 the exchange timestamp, book ID, price and size matched exactly. Independent socket arrival timing can produce different snapshots at a slot. The frozen feature vectors nevertheless matched exactly at every one of the 89 shared decision origins.

| Paired check | Result |
|---|---:|
| All four stateless policy predictions exactly equal | 89 / 89 |
| All five raw calls equal | 89 / 89 |
| Effective REG priors equal | 78 / 89 |
| Full outputs equal on identical features and effective prior | 78 / 78 |
| Full outputs, including REG posterior, equal with each stream’s own history | 79 / 89 |
| Largest absolute difference in REG direction probability | 0.00002350815 |

The shadow initialized its own HMM. Production carried earlier observations. Ten common origins had differing full outputs, all among the eleven with differing effective priors. An independent cold replay of all shadow features, heads, predictions, HMM states and reset flags matched every saved decision. Production had 31 additional timely batches, including its 30-minute head start. The shadow had no production-unmatched batches.

SQLite integrity passed. Every capture carried the same authorized generation. Sequence numbers and grid slots were unique and strictly increasing, and every digest matched its frame. Replay re-applied all five execution timestamps at every slot, checked prepared intents and compared the full terminal account checkpoint. A separate fill-ledger calculation reconciled realized cash, open quantity, turnover and trade count for all five accounts. All 89 forecasts had risk permission. Zero trade signals, fills, exits or other economic events occurred in the shadow. The live trial therefore provides no new exercise of exposed-position exits or nonzero-fill economics. Earlier deterministic failure and recovery results remain separate evidence.

## Production custody and resources

The before/after authenticated checks found the same production supervisor, exclusive writer, writer start identity, generation, receiver and original five-account enrollment. The production journal progressed past the shadow’s end, with a timely five-policy decision at 14:03. The recovery timer was active and waiting and the receiver was running. The production missed-slot counter did not increase. The shadow held its own writer and closed cleanly. The private operator record includes PIDs, sampling times and monitoring commands.

The 3,607 host observations recorded zero guard alerts, zero swap-in or swap-out pages, a minimum 4,428,668 KiB of available RAM, peak memory PSI avg10 some/full of 0.36/0.36 and peak I/O PSI of 0.90/0.72. Minimum observed filesystem availability was 33,371,443,200 bytes. The disposable minimum was 33,183,008,878 bytes, including the complete operating requirement and separate 256 MiB budget.

## Storage, runway and next decision

The preflight counted all 109,395,968 previously allocated workspace bytes, leaving 159,039,488 of 268,435,456 bytes. At 14:03:28 UTC the trial directory occupied 47,489,024 bytes (45.289 MiB). The full workspace occupied 158,380,032 bytes (151.043 MiB), leaving 110,055,424 bytes (104.957 MiB). Workspace growth includes review materials, health samples and receipts. Both the previous qualification artifacts and the full private input remain preserved.

Filesystem availability at that sample was 33,694,769,152 bytes. Headroom over the **32,914,573,422-byte operating requirement** was 780,195,730 bytes (0.727 GiB). The trailing 24-hour filesystem draw was 610.0 MB/day, implying **30.7 hours** to the operating threshold if the rate persists. Production journal main-file growth plus health appends alone implied 81.6 MB/day and 9.57 days. The whole-filesystem rate includes other activity and is the appropriate planning basis. Neither extrapolation guarantees a time of shutdown. The observed 20 GiB reserve and all disposable safeguards remained in place.

1. Prioritize the separately reviewable storage plan. The first three tiers recover an estimated 10.085 GiB after exact restore checks and confirmed off-volume image copies. The extended plan reaches 16.439 GiB. Cleanup and archival require separate approval. [Ranked storage plan](STORAGE.md)
2. Keep the existing production recorder and strict execution rules. A prospective forecast-only comparison would test the model-specific clock while preserving independent HMM states, fresh quotes, the 100 ms deadline and the complete first-hit accounting path. Prior same-session replay found 240 additional eligible origins out of 1,923 (+12.48 percentage points), with 329 (+17.11 points) in the cross-session sensitivity analysis. These count possible forecasts. They do not measure additional timely executions or returns. [Forecast eligibility proposal](ELIGIBILITY_PROPOSAL.md)
3. Before proposing the 24-hour run for approval, establish a storage design that fits the authorized workspace limit and retains the complete audit trail. At the observed trial-directory rate, 24 hours projects to **543.47 MiB**, before extra branch records, versus 104.96 MiB of remaining workspace capacity at the reported sample. Freeing space elsewhere improves host runway but does not expand the workspace budget. Qualify compact lossless evidence or a separately approved isolated storage allocation first. No additional shadow or production change was launched.
