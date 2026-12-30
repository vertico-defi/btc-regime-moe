# Gate MoE | Independent recorder qualification

**Scope** — Implement and run a disposable engineering comparison through a verified report. Leave the existing VOL, NET, FIX, GATE and REG paper portfolios running unchanged. This instruction authorizes no production deployment.

## Question and baseline

Can an independently scheduled recorder keep the strict 100 ms history continuous during consumer stalls and increase the number of five-policy forecasts completed before their original deadlines? Preserve the 18,001-slot eligibility rule in both arms. Leave the endpoint-only forecast experiment for a later step.

Read the [report](https://github.com/vertico-defi/btc-regime-moe/blob/17aedd55fe9e2c4d17a5306882779884fd995575/thesis/gate_hierarchical_moe/forward/five/feature_eligibility_review_v1/REPORT.md), dependency tables, aggregate JSON and scripts from commit `17aedd55fe9e2c4d17a5306882779884fd995575`. Reuse the audited local implementations under `the local project`. Verify their identities and record the actual versions tested.

The earlier 110-minute simulation produced 20 eligible batches on the coupled clock and 80 with eight buffer slots. One of those 80 was late under a simulated 5 ms cost. The next comparison needs actual wall-clock timing, real frozen inference and disposable journal commits.

## Protect the current experiment

- Use a separate private, timestamped experiment directory. Resume a matching verified run if present. Use the approved Python interpreter with `-I -B`, one numerical thread and low CPU/I/O priority. Keep fixtures, logs and buffers bounded.
- Check operational metadata, live service health and the existing disk allowance, including protected reserve, before and during tests. Stop only the disposable workload on pressure or possible interference. Record an interrupted test as such. Never combine intervals across a pause as a continuous trial.
- Keep production sources, services, timers, locks, databases, parameters, guards, credentials and configurations untouched. No connection to Gate, no exchange accounts, no real orders, no second live reader and no production writes. No reserved data, retraining, website work, Phase 6B, cleanup or unrelated workload changes. Do not activate the rolled-back swap guard.
- Use only synthetic market input and new disposable accounting journals. Load verified frozen parameters read-only. Reuse the recovered guard semantics and real feature, model, risk, account, SQLite durability and panel-write paths where applicable. Use isolated stand-ins for host ownership and external services. List every substitution.

## One change under test

**A — Coupled control.** Reproduce the restored implementation's actual wake-time sampling and synchronous work, including journal and panel writes.

**D — Independent capture.** One separate producer timestamps and sequences actual synthetic arrivals, applies the same causal quote checks, captures each 100 ms slot and sends records to one ordered consumer through a bounded eight-slot FIFO. Use eight slots as the prespecified test size, with no claim of optimality. Keep a single authoritative writer per arm. The consumer owns inference, risk, simulated positions, fills and durable checkpoints.

- A slot scheduled for t requires exchange time ≤ local receipt ≤ t, a valid fresh book and genuine capture within [t, t + 100 ms). Retain actual capture and processing times, sequence and generation. Detect jumps, duplicates, invalidations, overflow and lost producer records explicitly. Never invent quotes, conceal gaps or backdate receipt times.
- Preserve the original feature clock, model parameters and HMM reset rules. Buffered data may restore causal history. Never use delayed history to authorize retroactive entries or fills. Preserve conservative pending-order, barrier, expiry and gap handling. Do not let a backlog conceal current risk or permit an entry without a valid execution slot. If an execution case is ambiguous, block new exposure, log it and fail qualification until resolved.
- Record forecasts, actual deadline compliance, risk permission, entry intent and simulated fill separately. The existing on_time field also incorporates risk permission. Calculate pure latency from the original UTC boundary and actual finish timestamp. A valid abstention counts as a forecast.

## Run automatically

1. **Preflight and baseline.** Reproduce the published dependency tests and virtual queue counts. Establish no-stall parity with identical synthetic input, deterministic clocks and matched initial state. Compare all five predictions, HMM state, calls and economic accounting. Use synthetic clocks only for deterministic tests.
2. **Targeted fault tests.** Exercise overflow, genuine missing slots, feed invalidation, clock regression, producer failure, consumer restart, a failed durable commit and interruption between commit and acknowledgement. Include a pending entry and an exposed position. Verify each event is applied at most once, recovery starts from the committed cursor, lost records create explicit gaps, and stale records cannot initiate trades. Keep any fixtures forcing signals separate from the model evidence.
3. **Paired paced trial.** After preflight passes, run both arms for 45 wall-clock minutes each from cold start. Use matched deterministic Gate-format source schedules, the same deliberate consumer stalls, independent journals, and measured timestamps. Prefer sequential runs to limit host load. Align each start to a UTC minute and score a half-open 45-minute interval, including the first 30 warm-up minutes. Record the input seed, source schedule, stall timing and configuration before starting. Keep the synthetic source independent from consumer stalls and prevent future data access.
4. **Prespecified stress.** In each arm pause only the disposable consumer for 245 ms immediately after the scheduled slots at elapsed 34:05.500 and 39:59.900 (minutes and seconds). Use an isolated test hook, never host-wide load or sleep in the market producer. Measure actual stall times. The second challenge intentionally crosses a decision boundary. A late batch must be visible and ineligible for new entry. Record missed injections, deviations or early guard stops honestly. Do not rerun selectively to improve an outcome.
5. **Verify and report.** Reconcile each journal independently against its source sequence, recorded capture times and durable checkpoints. With identical observable inputs and preceding HMM state, require exact forecast parity. With different eligible histories, measure natural REG posterior, probability and call differences separately. Never force the control's state into the candidate's main run.

## Decision criteria and deliverables

The primary result is the paired difference in the number of full, causally eligible five-policy batches completed within 100 ms of the original boundary. Report the numerator against all 45 scheduled minutes and the 15 after initial warm-up. Keep risk vetoes, model abstentions and late decisions separate. Do not convert additional eligible minutes into profit estimates.

For each arm report source arrivals, valid slots, omissions by cause, longest streak, warm-up resets, missing minute endpoints, eligible and timely batches, risk-admitted batches, queue high-water mark, oldest record age, overflow, CPU, peak memory and disk growth. Report median, p99 and maximum slot lateness, consumer lag, inference, commit and panel durations with sample counts. Include a short timeline for each stall.

Recommend a longer shadow trial only if D improves timely coverage in the paired stress test, passes parity and recovery, preserves causality and durability, and has no unauthorized or duplicated fills. Otherwise identify the first failed condition. Neither result authorizes a live change or proves a production uptime target.

Save the exact configuration, source hashes, tests, local evidence, aggregate table and concise report. Publish sanitized source, tests, protocol and aggregate results to `vertico-defi/btc-regime-moe` on `main` through the established publication workflow. Verify scoped remote blobs. Keep private records, paths revealing private data, model files, credentials and journals local. A publication failure must not cause another trial.

Provide monitoring commands and measured progress while running. Continue through the paced comparison and final report without another launch instruction. Finish with results, limitations, report path, verified commit if available, and a production health check. Do not switch production or ask to change its operational rules as part of this test.
