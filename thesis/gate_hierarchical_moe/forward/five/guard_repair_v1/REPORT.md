# Guard repair qualification

**Pass for separate instrumentation-only deployment review.** The source-bound repair preserves the exact writer-lease failure on the imported accounting path and preserves contradictory diagnostic evidence across receiver restart. Production kept its original strict guard throughout.

| Check | Result | Evidence |
|---|---|---|
| Package and predecessor | Pass | ZIP digest matched. Five regular, bounded, allowlisted members were extracted privately. All internal hashes, 17 pinned export blobs, the saved-pass verifier, and the three before/after source digests matched. |
| Supplied suite | 16/16 pass | Isolated Python 3.11. The source transformation rejected missing and duplicate lease anchors. |
| Import and ownership | 6/6 paired cases pass | Generated supervisor, cold start, worker loop and telemetry imported with the actual dependency bootstrap. The candidate checked ownership exactly once per slot, both on a false return and on a raised exception. |
| Named receiver | Pass | Two contradictory arrival orders, canonical duplicates, conflicting subject fields, foreign worker PID, missing freshness, truncated packet, additional actor and invocation, real process reopen, partial tail and capacity audit. |
| Parent/child economic parity | Pass | Baseline plus healthy, stalled, full, absent and regular-file destinations. The same five entries and five normal exits, ordered event records, decision, clean checkpoint and account digest in every run. |
| Saturated failure history | 4/4 pass | With 32 occupied transition slots and an overflow, both lease failures remained in the dedicated slot. The accepting socket delivered 34 packets; the full socket delivered zero. Both completed the original abort. |
| Review release and rollback selector | Pass in disposable copies | Six exact file identities, unchanged recovery helper, six negative source-binding cases, forward and reverse directory exchange. |
| Historical evidence | Reused | Both accepted availability windows and the prior eleven bounded-guard scenarios remained sealed. The supplemental endpoint check used only indexed lookups for the previously classified minute subset. |

## Ownership and accounting

The comparison used an enrolled, five-account disposable SQLite journal, production account steps, a synthetic model and a virtual quote clock. It ran the functions imported from the complete original and generated modules. Only the lease response, fixture feed/clock and host dependencies were supplied by the harness. A false result retained the original Hold exception. A raised exception propagated as the same exception object. No tick or fill was performed at or after the failing slot. The exit evidence reported an unclean worker and carried no new checkpoint. The unchanged recovery classifier found no eligible incident.

| At the failing check | Policy state | Calls through failure | Ticks processed before failure | Last durable fixture slot (ms) |
|---|---|---:|---:|---:|
| Flat | Five flat, no pending | 1 | 0 | 59,900 |
| Pending entry | Five pending | 2 | 1 | 60,000 |
| Exposed | Five open positions | 3 | 2 | 60,100 |

In each case the original and candidate agreed on the engine snapshot, durable checkpoint, event ordering, decision payloads and unclosed session state. The received ownership predicates were writer_lease_lost and writer_lease_check_raised, respectively. A stalled or unavailable observer cannot authorize recovery.

## Receiver and timing

The named socket tests used Linux sender credentials, fresh private fixture paths and a separate receiver process on each reopen. Worker PID must match the sender. A parent packet names the worker as its subject, so its payload PID can differ from the sender PID. The receiver checks the local UID, boot, age and declared field formats. Establishing sender start time, actual unit invocation, session and parent–worker relationship requires independent service and journal evidence. Under the same boot, invocation, actor and sequence, three differing variants remained visible after reopen and the entire disputed key was excluded. Repeating an earlier variant did not resolve the conflict. Closed-log audit exited 2 on conflict or capacity; partial tails yielded a non-success status without modifying the bytes. A silent socket cannot establish that an incident did not happen.

The healthy-tick comparison alternated execution order across four paired runs, with 625 matched tick bodies per arm per pair. Timing starts at scheduler resumption and ends at the next scheduler yield, including the lease check, processor step, SQLite activity and scheduled panel output. Virtual waiting and network transit are excluded. Timer instrumentation and synthetic inputs were identical. The receiver stayed unread until after abort.

| Microseconds | Original | Candidate |
|---|---:|---:|
| Healthy-tick median | 47.63 | 46.18 |
| Healthy-tick p95 | 822.79 | 857.08 |
| Healthy-tick p99 | 1,035.30 | 1,063.12 |
| Healthy-tick maximum | 1,686.53 | 3,382.80 |
| Lease detection to abort, median of four | 18.94 | 23.98 |

The median paired change was −0.68 µs, with individual paired changes from −12.94 to +7.98 µs. The higher candidate p99 and maximum matter when interpreting these short measurements. In the connected supervisor test, the child began its drain in 152 µs for the original with a stalled consumer, 184 µs for the candidate with a stalled consumer, and 161 µs for the candidate with a verified full queue. The original socket close and worker abort precede external diagnostic reporting. Single-host synthetic timings establish neither production tail latency nor an improvement in decision availability.

## Production and supplementary endpoint check

At 09:44:05 UTC on 31 December 2026 the supervisor and writer were running, the recovery timer was waiting, and committed slots advanced 2,000 ms between reads. Exchange quote ages were 396 and 377 ms. Five accounts remained enrolled; the sampled entry-risk state was clear. The session following the 09:17:03.300 stop had 15,855 of 18,001 valid observations, zero committed joint decisions and no timely trio as of that check. The displayed 09:17 decision came from the preceding session.

Of the 224 later broken-lookback minutes in the sealed window ending at 06:15 UTC, 223 had a valid book at the decision endpoint and one had a recorded invalid book. Of the 529 initial warm-up endpoints, 473 were valid and 56 were recorded invalid. Both subsets had zero absent endpoint rows. This resolves the endpoint subcategory without changing a single minute classification.

## Changes and reproducibility

The three supplied candidate files match their expected patched hashes byte for byte. The host harness adds isolated imports, real named sockets with sender credentials, ownership faults, full-buffer tests, economic comparisons, end-to-end timing and read-only release verification. The inactive source-binding adapter reuses the established enrolled-recovery mechanism with a distinct diagnostics purpose and only the six named files. The staged full host tree and individual component hashes are recorded in proposal.json. The protocol export redacts the private absolute workspace reference. Sources, aggregate results and the proposal are public. The archive, raw logs, per-account snapshots, unit identifiers, unpublished host paths, and host release trees remain local.

From the project root, set BASE to the existing five-account integration directory and WORK to its new guard repair workspace. The following commands verify the retained results without rerunning the tests.

```sh
py=experiments/macrohft_benchmark/.venv311/bin/python
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
nice -n19 ionice -c3 "$py" -I -B "$WORK/plan_review.py" "$BASE"
nice -n19 ionice -c3 "$py" -I -B "$WORK/run.py" "$BASE" verify
"$BASE/dashboard/vqr-five" --check
```

Qualification tools use the existing resource watcher, full operating allowance and protected reserve. A guard veto stops the disposable process group. Only the independent diagnostics proposal in PROPOSAL.md is offered for approval.
