# Availability and qualification results

## Measured production coverage

In the incident window there were 923 scheduled minutes, 535 committed five-policy batches and **388 missed minutes (42.04%)**. Seventeen missed minutes had no grid row, 30 occurred during initial warm-up, 264 during the first half hour of a restarted session and 77 after a session was already half an hour old. Every eligible minute produced a batch. Across those 535 batches the median latency was 3 ms, the 99th percentile was 5 ms and the maximum was 7 ms.

Ten of the thirteen recording-session drains followed the parent swap guard. Two followed I/O pressure and one followed a heartbeat failure. Two further bootstraps failed before recording. Five of the swap drains had matching worker counter evidence for one to four pages in, zero pages out and sufficient available RAM. No recorded decision occurred within 43 seconds of those matched events. The immediate shutdowns prevent a direct measurement of how subsequent production decisions would have performed.

Seven absent 100 ms slots in four in-session gaps invalidated otherwise mature windows. Each gap followed a slot at which the loop performs both a FULL WAL commit and a synchronous panel write. The adjacent worker samples around all four had unchanged swap counters and no guard alerts. The loop floors the wall clock on wake-up and advances directly to that slot. It discards intermediate slots. The journal establishes this mechanism and the omissions. It lacks per-call duration and independent receipt evidence for the missing slots.

After the subsequent automatic recovery, a further 201 scheduled minutes through 11:58 UTC contained five joint batches. The 196 misses (97.51%) comprised three missing minute grid rows, 30 initial and 89 restart warm-up minutes, and 74 later incomplete windows. The writer was still committing quotes during the final observation.

## Measured disposable results

| Condition | Original supervisor | Bounded candidate |
|---|---|---|
| Isolated 32 KiB in under healthy synthetic telemetry | Clean drain | Continuous grid, entries blocked, then released |
| First event is one page out | Clean drain | Clean drain |
| Further page out after an accepted page-in | Original session already ended | Clean drain |
| Recovery | Same enrolled journal reopened | Original release resumed the same enrolled journal |

The candidate committed three consecutive five-policy batches in 4, 3 and 5 ms after an accelerated synthetic warm prefix. The third batch occurred during the veto. Its predictions and measured completion time were recorded. The accounting engine set both `risk_allowed` and `on_time` false, as its existing admission convention requires. Four healthy observations spanned **6.490 seconds** from the first healthy challenge to the release challenge. The receipt sequence was block, hold, hold, hold, release. The entire candidate session had zero internal grid omissions. Recovery preserved historical rows, five account states and the original enrollment. A separate transient unit ran the candidate, drained, exchanged release directories and restarted under the same unit name using the original code. Repeating rollback selection after a simulated interruption yielded the expected release and checkpoint.

The transaction tests covered a pending fill, a swap during inference, a swap during provisional fill, an ambiguous durable commit, a busy cross-process commit fence, a failed journal commit and ordinary barrier, time-horizon and gap-recovery exits during the veto. Socket tests exercised missing, late, duplicate and stale acknowledgements, incorrect worker, session, event, nonce and sequence, expired or missing release confirmation and stale quote evidence.

On the same journal filesystem, the instrumented original disposable worker completed 673 ticks, 135 flushes and 136 panel writes. Flush p50, p99 and maximum were 1.14, 103.49 and 128.11 ms. Panel-write values were 0.98, 12.91 and 44.68 ms. Tick lateness reached 44.35 ms. This run omitted zero slots. A flush can consume more than one 100 ms period, yet the next iteration can still land inside the next slot. These timings identify a credible delay source. They cannot attribute a historical omission to an individual syscall.

A separate synthetic capture process recorded all 48 scheduled observations during two injected 245 ms consumer delays. The latest-slot-only consumer retained 44. The four additional captured slots each had a recorded capture time and a quote received by the slot boundary. No missing production quote was reconstructed.

## Conditional availability ceilings

For each missed minute, the analysis enumerated every defect in its trailing 1,800,000 ms window using the closed production snapshot. A minute receives credit only when the assumed change removes **all** defects. Its reconstructed eligibility matched the actual decision timestamps for the full window.

| Counterfactual condition | Additional eligible minutes at most | Coverage ceiling |
|---|---:|---:|
| All five matched swap interruptions avoided, valid collection throughout | 77 | 612 / 923 (66.31%) |
| All seven omitted slots captured legitimately, other interruptions retained | 77 | 612 / 923 (66.31%) |
| Both conditions hold | 176 | 711 / 923 (77.03%) |

Twenty-two minutes require both changes. The five unconfirmed swap drains receive no credit. The estimates assume timely valid observations, successful veto acknowledgement, healthy resource measurements and no subsequent interruption in the recovered intervals. They measure possible decision coverage. No additional fills or returns are inferred.

A bounded independent recorder could retain observations only when it actually captured the slot and the exchange and local receipt times satisfy the existing causal rules. Overflow, late capture, disconnect or a stale book must leave explicit gaps. A delayed consumer cannot execute a missed trade retroactively. Moving panel writes off the critical loop would require a separately qualified heartbeat and durability contract. Increased process priority has no measured production availability benefit here and could compete with other workloads. More precise wake-up timestamps can identify delays but cannot recover absent observations. These scheduling and capture changes are outside the guard proposal.
