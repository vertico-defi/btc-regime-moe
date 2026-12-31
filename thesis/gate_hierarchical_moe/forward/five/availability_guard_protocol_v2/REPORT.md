# Five-policy availability and guard qualification

**Decision — retain the restored strict guard.** The instrumented supervisor and worker passed the connected economic-parity and logging-backpressure fixtures. Source review found a remaining failure-classification hole on the worker ownership path. The production heartbeat/resource veto subsequently stopped additional disposable work. There is no qualified deployment proposal from this pass.

## Production operation on 31 December 2026

At 09:09 UTC the five enrolled policies were making simultaneous decisions. The writer advanced 2.5 seconds between reads, quote ages were 785 and 239 ms, and the feature clock was full. The 09:07, 09:08 and 09:09 UTC batches finished in 5, 3 and 5 ms, all with entry permission. Independently, the session starting at 06:22:07.500 reached three consecutive timely risk-permitted batches at 06:53–06:55, in 5, 3 and 3 ms.

During reporting the strict parent drained on swap activity. The old writer's last committed slot was 09:17:03.300. The host service manager requested its normal restart. The 09:17:32.155 disposable preflight found the previous heartbeat and production-risk checks invalid and stopped before the supplemental query started. At 09:19:10 UTC the replacement had five accounts, an advancing journal and 900 valid observations. Quote ages were 576 and 579 ms across the two reads. The latest 09:17 decision was from the preceding session. The source of the host-wide swap activity is unknown.

## Two separate daily windows

| Window ending on 31 December UTC | Scheduled | Timely permitted | Timely vetoed | Between writers | Initial warm-up | Later broken lookback | Joint inference |
|---|---:|---:|---:|---:|---:|---:|---:|
| 06:15 (protocol) | 1,440 | 271 | 24 | 392 | 529 | 224 | 20.49% |
| 07:28 (earlier publication) | 1,440 | 297 | 24 | 398 | 527 | 194 | 22.29% |

Every recorded batch in the fixed interval contained five validated forecasts and finished in the half-open interval from 0 to 100 ms. There were zero late batches, zero recorded incomplete batches and zero otherwise eligible boundaries without a batch. Abstentions count. Risk permission is checked separately. For boundaries without forecasts, absence of an enrolled writer takes priority, followed by its first 30 minutes and then a broken 18,001-slot lookback. The latter included 221 omitted-slot windows and three with both omitted and invalid inputs. The later supplemental check of how often the missing slot was the decision endpoint itself was vetoed. No value is imputed for that subcategory.

### Losses by preceding session stop

| Closest evidenced trigger or subsequent independent cause | Raw terminal messages | Linked writer stops in window | Writer unavailable | Restart warm-up | Broken lookback | Total missed |
|---|---:|---:|---:|---:|---:|---:|
| Swap alone | 15 | 15 | 202 | 247 | 0 | 449 |
| Memory pressure alone | 9 | 9 | 125 | 133 | 0 | 258 |
| Later within-session discontinuity | 0 | 0 | 0 | 0 | 224 | 224 |
| Bounded worker, underlying fault ambiguous | 2 | 2 | 63 | 57 | 0 | 120 |
| Mixed or lifecycle | 4 | 2 | 1 | 60 | 0 | 61 |
| I/O pressure alone | 2 | 2 | 1 | 32 | 0 | 33 |
| Unassigned | 0 | 0 | 0 | 0 | 0 | 0 |
| **Total** | **32** | **30** | **392** | **529** | **224** | **1,145** |

The 32 messages in this table include 30 parent guard exceptions and two bounded-worker errors. The service manager separately recorded 32 starts. Two mixed guard exceptions had no distinct linked writer stop in the interval. Cause attribution uses a consistent boot, unit and invocation, a session start/exit with matching PID and process start ticks, and either a matching committed clean checkpoint or a bounded-worker terminal error corroborated by the exit. The latter identifies the actor but leaves its failing predicate unknown. All 69 cursors in the earlier filtered log census also occurred in the expanded capture, which brackets both interval boundaries. This checks retained evidence; it cannot detect an event that never reached either journal.

Within the 392 between-writer minutes, 300 were in cooldown, 18 after cooldown before a start, 57 after an explicit unmatched-evidence assessment and 17 outside a matched start-limit interval. Eight boundaries fell within observed two-minute quiet checks and are included in these counts. On 30 December the 22:22:00.200 cutoff led to a first restored slot at 23:27:08.200 and a joint risk-permitted batch at 23:58. The gap cost 65 boundaries before the writer returned plus 30 during warm-up. The recovered session recorded 11 timely batches with three risk vetoes.

### Losses by initiating interruption

Each uninterrupted run of missed UTC boundaries is counted once, including later drains, failed starts and feature gaps until the next timely forecast or window end.

| First cause in chain | Chains | Between writers | Initial warm-up | Later broken lookback | Total missed |
|---|---:|---:|---:|---:|---:|
| Memory pressure | 3 | 200 | 299 | 118 | 617 |
| Swap | 4 | 135 | 198 | 46 | 379 |
| I/O pressure | 2 | 57 | 32 | 0 | 89 |
| Within-session discontinuity | 2 | 0 | 0 | 60 | 60 |

The longest chain lasted 467 scheduled minutes and began at 09:59 UTC on 30 December. Across 11 chains the median was 59 minutes. Both tables allocate the same 1,145 missed minutes. An initiating event does not establish that it caused every subsequent interruption. Neither table estimates minutes saved by a policy change.

## Connected qualification

The published helper matched the active recovery source byte for byte. The original host tree matched its rollback fingerprint. Twelve diagnostic files matched their local and published seals, including the documented sanitized export of provenance.py. The independent 07:28 publication and prior rehearsal evidence remain intact.

The candidate leaves the installed recovery classifier out of its release. The parent records a bounded in-memory sample at detection and raises the original exception. Its ordinary cleanup closes the control channel and waits for the worker. Only then does it send best-effort diagnostic datagrams. The worker buffers distinct drain observations and sends after its ordinary loop-exit accounting. The destination uses an atomic nonblocking Unix datagram with no retry. Storage and receipt formatting stay outside the normal 100 ms tick. A slow sink can lose records. The receiver is diagnostic-only.

A real disposable subprocess ran the original or staged worker loop with a synthetic clock, feed and model and the real five-account processor, journal and account steps. The parent used its production handshake, close and wait path with fixture ownership and health probes. All runs reproduced five entries, five normal exits, the same committed decision, event records, account state and clean checkpoint. The actual unchanged classifier returned the same incident-step result on synthetic journal evidence derived from the committed checkpoint. Manager envelopes were fixtures. No service dispatch was available.

| Diagnostic destination | Receipts available | Economic and checkpoint parity |
|---|---:|---|
| Healthy | 3 | Exact |
| Consumer stalled until after supervisor exit | 3 buffered | Exact |
| Kernel receiver queue verified full across independent senders | 0 | Exact |
| Socket absent | 0 | Exact |
| Destination was a regular file | 0 | Exact |

The full-queue fixture explicitly distinguished a sender exhausting its own send buffer from saturation of the destination. The healthy case linked the worker stop, clean checkpoint and parent swap predicate through the actual worker PID/start ticks. Arrival order does not establish trigger order. The parent timing sample measured 270 ns median and 3,490 ns maximum for the two-clock stamp over 500 calls. This measures only the stamp, not a production end-to-end deadline distribution. No inference deadline improvement is claimed.

The separate rolled-back bounded implementation passed all eleven original connected scenarios with the additional checkpoint digest and transaction-state comparison. Outputs, normalized economic events, accounts, pending actions and drain flags matched. Distinct first failures included an additional worker swap while awaiting confirmation, a stale/missing quote, a malformed challenge, peer EOF, a repeated parent pulse, a swap-out and a stale acknowledgement. Five pending entries canceled, all five exposed accounts retained normal exits, and an ambiguous commit overlap retained the committed transaction and drained. The aggregate fixture results contain each outcome.

## Recovery classifier

Swap alone, exact duplicate swap evidence and an otherwise valid second manager denial remained eligible in the separate offline comparison. Ownership loss alone or in a combined swap/ownership alert was unmatched in both implementations. The existing parser accepted swap followed by ownership loss and the reverse order as separate terminal records. The offline comparison rejected both. It also rejected out-of-order input, a subsequent transport error and conflicting clean checkpoints. A foreign invocation did not change the local verdict. Missing clean evidence or a missing denial remained unmatched.

In the original parent, the guard exception exits the supervision loop and propagates through the unit entry point. Its own normal execution emits one terminal guard exception per invocation. The retained evidence shows no same-invocation pair of competing guard exceptions. Seven manager denials belonged to six invocations. Two notices were 557.264 ms apart for a bounded-worker invocation lacking a recognized resource exception. Five incidents were baseline-eligible at hypothetical cooldown expiry and one was unmatched. The offline variant agreed on all six. The earlier candidate's exact-one-denial rule would block a legitimate duplicate-notice fixture; the observed duplicate belonged to an independently unmatched case. These verdicts precede all downstream checks.

## Deployment decision and next change

The working candidate removes the demonstrated synchronous logging dependency. It still cannot reliably explain an ownership failure inside the worker. The original lease predicate raises before the candidate's per-tick observation; the finalizer maps an unclean exit to a generic worker exception. The original error remains observable in stderr, but the structured record does not preserve the first failing predicate. Receiver validation also does not reconcile two different valid payloads claiming the same actor and sequence. A later endpoint drill-down was vetoed. The staged code is experimental. Issuing an instrumentation-only deployment plan would overstate qualification.

**Next change to evaluate:** capture the exact strict worker predicate at its existing failure site and join it with the parent's triggering resource sample and clean checkpoint. Prioritize swap-triggered drains, which accounted for 449 immediately attributable missed minutes, including 247 minutes of re-warm. Test same-sequence conflicts and full destinations before deployment review. This would establish evidence for evaluating a guard policy; diagnostic recording itself restores no missed decisions.

Private process identities, receipts, timestamps for each interruption, individual forecasts, account records and journals remain on the host. The original guard and timer remained in control throughout.

## Local verification

From the TradingUni project root, these commands verify the saved pass and inspect current service health. The evidence verifier reads files only. The fixture runner is separate.

```sh
base=integration/five_handover_5a6108d1
work=$base/guard_20261231T090904Z
py=experiments/macrohft_benchmark/.venv311/bin/python
OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 \
  nice -n19 ionice -c3 "$py" -I -B "$work/verify_saved.py"
"$base/dashboard/vqr-five" --check
"$base/dashboard/vqr-five" --once --plain --page health
systemctl --user status gate-five-local.service gate-five-recovery.timer --no-pager
```
