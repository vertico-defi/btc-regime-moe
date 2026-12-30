# Independent 100 ms recorder qualification

The control and candidate use fresh, private synthetic journals. Both use the same 18,001-slot feature clock and the fold-3 VOL, NET, FIX, GATE and REG models. See the [experiment protocol](PROTOCOL.md). The decision criterion is the number of complete five-policy forecasts finished within 100 ms of the original UTC boundary. Resource stops and a late eligibility result remain visible.

The [final report](REPORT.md) gives the measured paired result, stall timelines and production health check.

## Workload

One independent local source emits a deterministic Gate-format full snapshot per scheduled grid slot, targeting 55 ms before its boundary. Instrument, update ID, best prices, sizes and seed-42 index formula match across arms. The exchange timestamp is sampled when the source emits. The local receipt timestamp is sampled after the pipe read. For the frozen millisecond parser, ceiling-rounding the local receipt prevents sub-millisecond lookahead. Both finer times remain in the private evidence. The source sends no subsequent book until its delivery time. An operating-system pipe replaces the WebSocket. The public parser and its order, freshness and invalidation behavior are reused.

The control receives, samples its actual wake slot, scores, posts accounting, synchronously commits and writes its panel in one consumer. The candidate runs the same receive/capture iterator in a dedicated process and passes each genuine capture to an eight-record FIFO. A full FIFO rejects the incoming record immediately and logs its sequence. The consumer is the sole SQLite writer. Acknowledgements advance only through durable checkpoints. Process death can lose volatile records. Inserts carry generation, sequence and a digest over the complete captured record. A matching durable replay is idempotent. Conflicting replays fail closed.

The five synthetic accounts start flat at 10,000 simulated units each. This substitutes a matched initial cohort for production enrollment. The worker uses the actual frozen Clock, five-model adapter, cohort engine, Account logic, risk state machine, WAL/FULL journal/checkpoint implementation and synchronous panel fsync/replace. A process-local fixture root selects the synthetic-only journal. Panel content and external ownership checks are reduced to fixture scope. Systemd, retirement evidence and exchange access are outside the trial. A real production heartbeat and host memory, swap, pressure, clock and disk checks run independently; uncertainty stops only the disposable workload. The disposable risk state machine receives healthy samples only while the host monitor permits the trial to proceed.

Each account checks the actual slot execution window. A late capture can contribute to the feature history. At execution, a stale slot is presented to the account as an unavailable mark. This cancels a pending entry or starts an exposed-position gap. A veto also cancels a pending entry. The first subsequent valid execution-slot mark handles recovery under the existing account rules. Receipt time, capture time, processing time, model finish, per-account execution times, events and durable cursor are independently checked offline. Test-only forced pending positions are confined to fault fixtures.

## Monitoring

From the experiment directory:

```sh
watch -n 5 'python3 -I -B progress.py'
tail -f private/A/health.jsonl
tail -f private/D/health.jsonl
```

The progress summary updates roughly every ten seconds and at the two deliberate pauses. Each guard row contains the production heartbeat, headroom and active alerts. The two arms have separate directories, time origins and outcomes. Historical monitoring files and individual records stay local.

## Reproduction

Use an isolated copy of the audited source layout and its existing matched Python 3.11 numerical environment. Set OPENBLAS_NUM_THREADS, OMP_NUM_THREADS, MKL_NUM_THREADS and NUMEXPR_NUM_THREADS to 1. Run each interpreter at nice +19, idle I/O, with -I -B. The prior review provides source identities and the immutable dependency baseline. Preflight checks all 48 prior sources, the 32 frozen parameter identities, the prior virtual experiment, no-stall parity and targeted faults. The separate process crash tests verify real child exits around SQLite commit and acknowledgement.

The operator commands take PROJECT (the experiment checkout root) and RUN (this isolated experiment directory). The preflight expects the established private integration layout and authorized frozen-parameter manifest supplied locally through the FROZEN_PLAN environment variable. An existing paced arm directory prevents another run in the same experiment. The public repo intentionally excludes journals, models, credential files, private manifests, health streams and raw timings.

```sh
"$PYTHON" -I -B "$RUN/preflight.py" "$PROJECT"
mkdir -p "$RUN/private/crash-fixture"
"$PYTHON" -I -B "$RUN/process_faults.py" "$PROJECT" "$RUN/private/crash-fixture"
"$PYTHON" -I -B "$RUN/arm.py" "$PROJECT" "$RUN" A
"$PYTHON" -I -B "$RUN/arm.py" "$PROJECT" "$RUN" D
"$PYTHON" -I -B "$RUN/reconcile.py" "$PROJECT" "$RUN" A D
```

No virtual clock is used in the two paced arms. The earlier 20-versus-80 result is a reproducibility check only. The real-time injection schedule, input formula, buffer capacity and operating allowance were fixed before the first paced sample. An interrupted or unfavorable arm is retained.
