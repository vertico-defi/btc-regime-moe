# Bounded swap-in rehearsal for the five enrolled paper portfolios

The candidate changes entry admission for one observable host-counter increment. A positive swap-in delta up to 32 KiB can keep the worker collecting and evaluating the frozen models. The parent requires at least 4 GiB available memory, verified retirement and ownership, a fresh worker heartbeat, a causal fresh quote and a matching worker acknowledgement. The memory PSI limits are 5% some and 1% full. The I/O limits are 20% some and 5% full. A limit reached, any swap-out, a second pulse within ten seconds, a sampling gap over four seconds or another guard alert triggers a graceful drain. The existing worker risk and storage checks continue to apply.

## Admission and accounting

The parent sends a single-use challenge on its inherited Linux sequenced-packet socket. Both endpoints check kernel-supplied sender credentials. The challenge carries the worker PID and birth tick, the open journal session, the before/after swap counters, sequence, nonce, action and monotonic deadline. The parent verifies the open session against the journal. Both endpoints enforce a 450 ms acknowledgement budget.

The worker samples swap counters at the tick boundary. A process-scoped record lock orders challenge publication against an entry-sensitive tick. A busy commit fence makes the event ineligible for tolerance. A previously pending entry is cancelled with an accounting event and checkpoint in the same journal transaction. If a counter change occurs during inference, the worker preserves the prediction and recomputes provisional account steps with entries blocked. An already committed fill retains its real accounting. A counter change whose ordering overlaps durable entry commit forces a drain and prevents a successful veto acknowledgement. Open positions continue through the existing mark, barrier, expiry and exit logic.

During probation the parent obtains a new committed acknowledgement at every observation. Release requires three or more healthy observations spanning at least six seconds from the first healthy observation. The parent records the release receipt durably before sending final confirmation. The worker keeps entries blocked until that confirmation and the ordinary admission checks succeed. A newly recovered worker also qualifies its own healthy observations. Each new worker starts a fresh socket, sequence and worker-session identity.

## Reproducing the disposable rehearsal

The source is an overlay for the authorized local integration checkout. Place the amendment files in its private `amendment` directory and the two shadow policy files in the sibling `recovery` directory. The checked predecessor host, package, frozen model dependencies and an enrolled **synthetic** prior rehearsal are required. Set `FIVE_DISPOSABLE_SEED` to the basename of that retained synthetic rehearsal. Use the existing isolated Python interpreter with bytecode writes disabled and one numerical-library thread.

`stage.py` checks the four preimage hashes and applies the patch to private copies. It produces six release files in `staged`. The rehearsal uses uniquely named transient user units and the production control adapters. Both guard versions use the same synthetic book format and pressure counters. The fixture supplies historical disabled metadata for its absent retired unit. Actual worker birth identity, file locks, local grant decryption, journal transactions, accounting, heartbeat and model inference run in the test. The tests need Linux sender credentials and a working user service manager.

```sh
"$PY" -I -B stage.py
"$PY" -I -B ../recovery/test_shadow_swap.py
"$PY" -I -B test_veto.py
"$PY" -I -B test_release_pair.py
"$PY" -I -B test_addendum.py
"$PY" -I -B rehearsal.py run bounded --prefix
"$PY" -I -B rehearsal.py run original --timings
"$PY" -I -B rehearsal.py run bounded --hard
"$PY" -I -B rehearsal.py run original --hard
"$PY" -I -B rehearsal.py switch
```

The prefix option generates the disposable warm history on a synthetic clock. It consumes every specified slot through the actual feature and model code. The subsequent three decision minutes run at wall-clock speed. The optional `--warm` mode collects its entire prefix in real time. Qualification checks the historical rows, enrolled cohort, account state, release receipts, inference timing, clean sessions and rollback chain across five fixture directories. The independent capture timing experiment accepts the directory containing the existing public-book parser as its argument.

## Proposal and rollback

The proposal records the authorized predecessor, six candidate file hashes, full release-tree hashes, rehearsal evidence digest, production preflight and action windows. A distinct systemd credential name separates proposal review from active recovery authority. The deployed grant must authorize the enrolled recovery operation and all original frozen parameters. An active addendum would replace only three expected host source hashes and bind the three companion modules. First-arm and legacy-transition actions are unavailable through the amendment.

A future approved switch requires a fresh flat boundary, graceful stop, confirmed vacant locks and a clean committed checkpoint. The prepared release and preserved predecessor can exchange directory names atomically on the same filesystem. The recovery adapter then requests a normal start of the existing five-portfolio unit. After an interruption the release digests identify which directory is active. Rollback restores the original code and resumes the most recent legitimate journal checkpoint. The service definitions, timer, retry budget and scientific files retain their existing bindings. The sealed proposal, active credentials, journals and release copies stay in the local workspace.
