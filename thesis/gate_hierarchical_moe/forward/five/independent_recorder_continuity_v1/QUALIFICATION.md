# Independent recorder qualification

**The connected candidate passed deterministic qualification and the short real-delay fixtures. Recommend one separately approved, isolated public-input shadow.** The previous 120-minute paced allocations remain interrupted. This qualification supplies the missing fault cases under controlled timing. Continuous wall-clock operation on exchange input remains a prospective measurement.

## Connected comparison

Each logical arm processed the same schedule of 72,000 synthetic Gate-format messages. The actual parser, frozen five-policy inference, HMM, SQLite writer, FULL/WAL durability, accounting and independent replay ran locally. Seed 42, 55 ms source lead, the eight-slot FIFO, the strict 18,001-slot lookback and the exclusive 100 ms entry deadline came from the verified implementation. The deterministic scheduler charged 3 ms of service per processed slot. Pauses of 135, 245 and 450 ms occurred at the three previously specified indices. Deterministic finish times describe this schedule. The shorter physical tests below measured actual execution time.

| Measure | Independent capture | Coupled capture |
|---|---:|---:|
| Committed valid slots | 72,000 | 71,996 |
| Eligible five-policy origins | 90 | 29 |
| Timely joint origins / 120 scheduled | 89 / 120 | 29 / 120 |
| Timely joint origins / 90 post-warm-up | 89 / 90 | 29 / 90 |
| Warm-up resets after startup | 0 | 2 |
| Late batches / stale execution slots | 1 / 4 | 0 / 0 |
| Simulated entries / exits / conservative gap exits | 29 / 26 / 5 | 12 / 9 / 6 |

The 60 additional timely origins are a controlled availability difference. The comparison does not estimate trading returns. D reached a queue depth of four, with zero overflow in the prescribed scenarios. A omitted one slot after the 245 ms pause and three after the 450 ms pause. At the challenged boundary D finished at +356 ms, retained the causal observation and admitted zero late signals. Both arms independently reproduced every durable economic event, full checkpoint, feature and frozen forecast from their own observed input.

At the 29 common origins all five raw calls agreed. Twenty-two had identical feature inputs. On those 22, all 88 stateless records matched, and all 22 full five-policy outputs and posteriors matched when replayed with the same prior. Eighteen REG records matched on the natural paths. Three commonly recorded books differed because the coupled arm had a different receive history, affecting seven common-origin feature vectors. Comparing only the common minute label would conflate those input differences with filter state. The original qualification harness asserted that all 29 common origins had identical inputs. The independent reanalysis retained both journals and applied parity to matched inputs and priors.

The first common minutes after the two control resets were 76 and 111. Four consecutive common decisions followed the first recovery and nine followed the second. At the first origin of the final recovery, the maximum prior and posterior differences were approximately 0.65249 and 0.000002655. The REG direction difference was approximately 0.0000000007475. No call disagreed during joint recovery.

## Actual delays, bounded loss and crash recovery

Each short wall-clock arm started from 17,990 explicitly virtual synthetic slots and received 66 genuinely paced synthetic messages in separate OS processes. This tests the real transport and execution boundary while avoiding another four-hour experiment. The coupled consumer and independent recorder used the same fixture schedule.

- The independent arm measured 245.066 and 450.068 ms pauses. It recorded all of the first 46 slots. Its boundary batch finished at +356 ms and produced zero entries. The coupled arm missed one slot at the 245 ms challenge and the minute boundary at the 450 ms challenge. No boundary forecast was eligible in that arm.
- A separate deliberate 1,200 ms pause filled the eight-slot FIFO. D recorded four rejected offers and committed the other 62 frames exactly once. A committed 51 of 66 scheduled rows. Both received all 66 messages. Missing captures stayed missing. Stale execution never produced a fill.
- A real child exited after a durable commit before acknowledgement. Another exited inside an uncommitted transaction. Recovery found the committed sequence exactly once, discarded uncommitted state, detected the missing sequences and closed one exposed position through its normal gap path. Producer loss was also detected.
- A separate warmed restart restored the exact saved six-state posterior and timestamp. A duplicate durable frame was ignored. Two retained, uncommitted frames were redelivered after their execution deadlines with a monotonically advancing consumer clock. Relative to the identically delayed uninterrupted twin, all 20,401 capture and tick rows, five decisions, the economic events and both metadata rows matched byte for byte. The next three full frozen batches matched exactly.
- The retained flat-account positive control had three genuine prepared entries. At +99 ms the next valid slot filled all three. At +100 and +147 ms there were zero signals, pending entries and fills. Late execution, per-account deadline crossing, risk veto, rollback on failed commit, stale open-position management and idempotent restart are covered by the pinned recovery fixtures. [Original test evidence](../recorder_recovery_trial_v1/test-results.json)

The proposed input adapter uses the existing public subscriber and book parser. An injected websocket interface exercised subscription, malformed input, invalidation, reconnect, bounded input buffering, actual interprocess delivery and persistent accounting. All 30 scheduled frames matched an independent chronological reconstruction from the private normalized input log. Invalid rows remained explicit. The bounded audit rejects writes beyond its byte limit. All transport stimuli were local synthetic inputs.

The isolated runs used the pinned Python 3.11 executable, nice +19, idle I/O, single numerical threads and a separate resource watcher. The full operating requirement plus 256 MiB was checked before disposable work. Authentication matched 15 recorder files, 53 original source bindings and 32 frozen parameters. Three original host files reside in the retained predecessor tree. Their current counterparts matched the approved instrumentation release. All experiments, journals, per-account records and source messages remain local.

## Shadow entry point

The isolated shadow supervisor and writer were exercised together through the fixture branch of the proposed entry point, including the separately running, vendor-validated reader, bounded source log, durable acknowledgements and independent replay. The 40-slot cold smoke test cannot qualify a decision. Separately, the same shadow auditor reconciled the retained 72,000-slot independent synthetic arm, all 90 decisions, all 110 economic events, four stale execution slots, source chronology, durable acknowledgements and the final five-account checkpoint. The terminal-overflow fixture refused further capture on its first failed offer and preserved the unread frame.

During integration, one smoke run exposed a local variable that hid the FIFO offer function. The recorder exited and the trial rejected the partial run. The corrected entry point passed the connected smoke test. Older disposable outputs remain preserved. The live venue branch has never been exercised by this qualification.
