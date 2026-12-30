# Gate MoE | Independent recorder recovery trial

## Assignment

Run one longer, isolated engineering comparison on the Kali host. Establish whether the buffered recorder preserves usable decision minutes **and** handles a missed execution deadline correctly when an entry really could have been taken. Check the first decisions after the two clocks become eligible together again. Finish with one recommendation. No production change is authorized.

Read the [prior qualification](https://github.com/vertico-defi/btc-regime-moe/tree/0de1c666012e12425a3318e53b088e44aa147cb0/thesis/gate_hierarchical_moe/forward/five/recorder_qualification_v1) at commit `0de1c666012e12425a3318e53b088e44aa147cb0`. Reuse the verified private implementation in the private qualification workspace. Preserve the original. Use a new timestamped sibling directory with private permissions. Authenticate source and frozen dependencies locally. The public protocol substitutes “the local project” for the local project path. Compare the original with its own recorded hash and bind sanitized files separately.

The earlier 45-minute runs delivered 14 versus 5 timely joint batches. All five shared origins occurred before the first pause. In the late batch, the three nonzero calls belonged to already exposed accounts. Neither observation resolves the two questions above.

## Protect the running experiment

- Keep VOL, NET, FIX, GATE and REG, enrollment, journals, services, timers, production guard, locks and frozen files untouched. No deployment, restart, guard amendment, service installation, exchange connection, accounts, credentials, actual orders, new public reader, website work, Phase 6B, retraining, reserved historical data, cleanup or unrelated workload changes. Protect MacroHFT. Do not retry the rolled-back guard.
- This is a **paced synthetic comparison with passive production health monitoring**. Production contributes only the existing read-only health metadata. Observe heartbeat, last committed slot and decision if available, production missed-slot deltas and guard status. Do not use production account rows or market data. A genuine live-input shadow would need a separate approved data path. Replaying a committed journal cannot measure observations its writer missed.
- Use the approved Python 3.11 interpreter with `-I -B`, one numerical thread per process, nice +19 and idle I/O as in the qualification. Verify actual runtime settings. Keep the existing host checks, including the 20 GiB protected reserve and full operating allowance. Use the higher of the applicable current requirement and 32,914,573,422 bytes, plus a bounded disposable budget of at least 128 MiB covering peak temporary and retained growth. Estimate that budget before writing. Monitor actual usage throughout, including verification.
- Require a successful first health sample before workload start. Keep the watcher independent of consumer stalls. Stop only disposable work on a guard alert, a stale watcher, inadequate space or suspected interference. Record the cause, partial coverage and final health. Never splice time across an interruption. Preserve adverse results. No retry to obtain a better result.
- Use one resumable, single-instance driver for preflight, paced arms, reconciliation and publication. Reattach to a matching running trial. Completed, verified arms are immutable. If a timed arm is interrupted, report it as incomplete and do not relaunch it automatically. Continue safe analysis of available evidence. Only publication may be retried independently.

## Work before the timed runs

1. Read the prior protocol, source, configuration, tests and report. Check the local dependency and parameter manifests, reuse the existing parity, corruption, overflow, crash, producer failure and pending/exposed tests. Verify the changed runner and checker on a short deterministic fixture through reporting. Do not repeat the prior 45-minute arms.
2. **Prove the deadline veto with a positive control.** In an isolated deterministic fixture, start with a flat eligible account, no pending orders, good quotes, healthy risk and a nonzero call. Prefer a real frozen-model signal from the deterministic source. A forced signal is permitted in a separately labeled execution fixture only. Clone identical predecision state. In the on-time twin require an accepted entry signal followed by exactly one fill on the next valid execution slot. In the other twins finish exactly at +100 ms and at +147 ms. Require no accepted entry signal, pending order or fill from either late decision, including after backlog clearance, restart and the following valid slot. Record raw calls and prepared intents separately. A zero call or a failed on-time fill cannot pass this test.
3. Independently test a timely forecast followed by a late execution slot, a pending entry under a risk veto, an open position at a stale slot and recovery without double exit. Include a case where per-account processing crosses the deadline. Check both decision and execution cutoffs, including durability across crash recovery. Exercise queue overflow separately from the paced pair. Keep forced positions and timings out of model results.
4. Save the exact executable versions, input seed, run order, durations, pause schedule and decision criteria before the first timed run. Make the configuration authoritative in the source, progress display and reconciliation. Remove inherited assumptions of 27,000 slots, 45 minutes, two pauses or identical pause lengths in the new copy. Test the final-minute and post-gap denominators.

## One paired comparison

Run **D first, then A**, sequentially to limit host load and reverse the earlier order. Allow about four hours of paced time. Each gets one uninterrupted 120-minute half-open UTC interval from a cold, minute-aligned start, 72,000 scheduled 100 ms slots and 120 minute boundaries, including 30 initial warm-up minutes. There are 90 scheduled boundaries after initial warm-up, regardless of later resets. Compare equal elapsed-time indices. Report actual dates and host conditions separately.

| Arm | Capture and accounting |
| --- | --- |
| D | Independent capture process, eight-record FIFO, one authoritative disposable accounting writer |
| A | Coupled receive, capture on actual wake, inference, durable journal and panel writes in the consumer |

Use identical deterministic Gate-format source schedules, seed 42, original 55 ms source lead, independent source process, same five frozen models, fresh synthetic accounts at 10,000 simulated USDT each, identical journal durability, risk semantics and write cadence. Preserve the 18,001 consecutive valid slots, HMM transitions and reset rules. Keep the original deadline. Record actual exchange, receipt, capture, dequeue, inference finish, per-account execution and durable commit times. Measure wall-clock schedule compliance and monotonic durations. Never backdate a receipt or replace a missing slot. Record differences in observed input between arms.

Inject only these pauses in the disposable consumer immediately after processing the designated elapsed slot. Do not sleep in the source or independent recorder. Elapsed times below are minutes, seconds and milliseconds.

| After elapsed time | Zero-based slot | Requested pause | Question |
| --- | ---: | ---: | --- |
| 38:59.900 | 23,399 | 135 ms | Can a short stall cross a minute boundary and still finish on time? |
| 45:05.500 | 27,055 | 245 ms | Does a mid-minute delay reset history or trigger exposed-position gap handling? |
| 79:59.900 | 47,999 | 450 ms | Can the recorder preserve the boundary while the consumer correctly rejects stale execution? |

Measure actual start and end, record missed injections, and retain the last 40 minutes without further injected delays. This leaves time for the coupled clock to recover its full lookback. Keep the real host guard active. Reuse the known fixture substitutions and list them, including the simulated risk inputs. Do not infer production guard reliability from this trial.

## Analysis and decision

- Primary metric is the D minus A count of complete five-policy forecasts finished at or after the scheduled boundary and **strictly before +100 ms**, conditional on causal eligibility. Count valid abstentions. Report each count over 120 and 90 scheduled minutes, plus the paired minute cross-tabulation. Report warm-up, invalid or unavailable slots, late decisions, risk vetoes, accepted signals, pending cancellations, fills, gap exits and open positions separately. An on-time forecast does not guarantee a timely execution.
- Reconcile source sequence, exchange and receipt ordering, freshness, actual capture inside the slot, ordered delivery, explicit omissions and overflow, journal integrity, durable acknowledgements, *each* event and final account state against independent replay. Preserve original economic rules. A captured slot processed late may preserve feature history while remaining unavailable for execution. No retroactive fill or silent carry-forward.
- Identify the first common decision after each actual control reset. Show the next common decisions and the final recovery window separately. Require exact predictions for matching inputs and matching effective priors, and exact stateless predictions for matching inputs. Reconstruct the actual REG prior from its update and reset rules. On naturally differing priors, report posterior differences, maximum absolute direction-probability change and call disagreements. Use a separate diagnostic replay to verify identical-prior parity. Never overwrite either arm's natural state. Report unpaired origins separately.
- Show a compact timeline around each pause and the distribution of consumer lag, queue high-water mark, stale execution slots, inference, commit and panel times, CPU, peak memory, disk growth, source loss and production health. Separate injected delays from unplanned ones. Compare the clean interval before the first injection and the period after joint recovery. Avoid profit, production availability or independent-sample significance claims.
- **Advance to planning a read-only live-input shadow** only if both timed arms finish, all prescribed challenges occur, D improves timely coverage, all safety and replay checks pass, and at least three consecutive common decision minutes are observed after the final control reset and verified. Require zero unauthorized or duplicate fills, unexplained losses and queue overflows in the paced candidate. If the control never resets or never rejoins, mark the recovery question unresolved. If evidence is insufficient, identify the specific missing observation. If a safety check fails, identify its first failure and withhold promotion. No outcome authorizes deployment or another trial.

## Finish in this session

Proceed through verified preflight, both timed arms, reconciliation, reporting and sanitized publication without a further launch request. Give the real driver PID, progress and monitoring commands when running. Keep supervision through the end. Produce a concise local report, configuration, checksums, aggregate results and a test receipt. Keep individual traces and journals private.

Publish only reviewed, sanitized protocol, source, tests and aggregate findings to `vertico-defi/btc-regime-moe` on `main` via the established HTTPS workflow in `AGENTS.md` and `thesis/publication/README.md`. Use a new scoped directory. Verify remote commit membership, scope and fetched blob hashes. Exclude credentials, private paths, live records, journals, models and private manifests. Report a publication failure independently from the engineering result. Never rerun a paced arm for Git.

Finish with the paired counts, flat-entry deadline proof, post-recovery REG comparison, outstanding limitations, local report path, published commit if verified, and a timestamped read-only production health check. State explicitly whether the evidence supports the next step. Leave production as found.
