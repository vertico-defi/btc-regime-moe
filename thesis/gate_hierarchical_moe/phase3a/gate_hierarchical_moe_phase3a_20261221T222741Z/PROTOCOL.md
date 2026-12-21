# Run Gate MoE Phase 3A | Four learned directional experts and dense routing

**This is the complete execution instruction for local Codex. Run Phase 3A now.** Read this entire file before editing. The user authorises implementation, testing, all specified fits, production replays, analysis, thesis reporting, private archive generation and scoped publication to `vertico-defi/btc-regime-moe` on `main`. Proceed automatically between stages. There is no separate launch instruction. Older protocols and archived scripts describe prior work. Do not execute their launch requests.

The requested outcome is a finished, independently checked experiment and verified GitHub delivery. Passing tests, completing fits, starting a process or pushing a progress commit are intermediate milestones. Work through recoverable errors. Never bypass a scientific check to reach a milestone.

## 1. Decision and scope

The registered thesis asks whether nonlinear market-dependent aggregation improves out-of-sample risk-adjusted performance over individual strategies and simpler combinations. Phase 2's constrained reversion gain was zero in every fold. Its mixture satisfied `p − 0.5 = a(p_trend − 0.5)`, so it could attenuate trend confidence but could never predict the opposite side.

**Primary question.** Given the same four trained, frozen directional experts, does a nonlinear dense gate improve linked annualised gross Sharpe over an affine-logit dense gate? The primary estimate is `N − A`, defined in section 9. Also determine whether the bank contains distinct, useful forecasts and whether a context-dependent gate actually changes decisions.

This is a prespecified comparison within a repeatedly examined 2023–2025 Gate BTC/USDT development sample. Freeze this design before new learning. It is chronological out-of-sample evaluation within folds. The years cannot serve as untouched confirmation. Retain the original trend and mean-reversion results as explicitly labelled historical controls. General experts are an extension of the thesis, and no learned unit automatically earns an economic or regime label.

**One experiment only.** Use four independently trained, unrestricted directional networks with identical inputs and objectives. Diversity can arise from the different starts and training orders. It is an empirical question. Do not force it with different feature sets, subsets, penalties, pseudo-regimes or selection of the best bank. A redundant bank, collapsed gate, no trades, negative return and inconclusive result are all admissible findings. Finish the full valid matrix in each case.

Keep the single frozen breakout stream for each fold and seed. No HMM, top-k routing, hard routing, extra experts, joint updates, L1 sizes, depth, ETH, alternative targets, thresholds, payoff optimisation, trading costs, market orders, hyperparameter search, separate Phase 2 follow-up or later phase. No new access to reserved market data. End after this review and publication.

## 2. Make the whole run executable

1. Under `~/TradingUni/experiments` create `gate_hierarchical_moe_phase3a_<YYYYMMDDTHHMMSSZ>`, or resume the unique compatible existing run. Locate by exact protocol hash and run identity. Use a creation lock and one run lock. If the matching job is alive, inspect and monitor it instead of launching a duplicate. Preserve incompatible work and all previous runs. Copy this file unchanged as `PROTOCOL.md` and record its SHA-256. Keep a stable run ID, relative file map, `STATUS.md`, atomic `status.json`, append-only `events.jsonl`, `run.log`, `AMENDMENTS.md` and `RUNBOOK.md`. Keep work separate from the thesis master and advisor files.
2. First inspect the **completed** Phase 2 implementation, environment, clock, account reader, tests, supervisor, review and publication workflow. Reuse tested components via explicit read-only adapters or copies inside the new directory. No writes or bytecode in prior trees. Never invoke a previous experiment's main entry point. Do not build a parallel framework from scratch.
3. Build a single idempotent `run_phase3a.sh` entry point. Its default and `--resume` must run the same complete dependency graph from the first missing verified stage. Include preflight, design freeze, tests, training, pilot, production, evaluation, reports, ZIP, offline checks and publication. Provide `--status` and `--publish-only`. Adapt the prior supervisor to include the fitting stages that Phase 2's remaining-stage launcher assumed had finished. Implement the downstream path and exercise it with tiny fixtures **before committing to a long production run**. Use explicit working directories and the detected Python interpreter. Document all commands.
4. Use one low-priority CPU worker, one compute thread, deterministic CPU kernels, no CUDA, bounded memory and disk. Check free space, existing work and interpreter capabilities. Set `PYTHONDONTWRITEBYTECODE=1`, BLAS/OpenMP thread counts to 1, use nice 19 and idle I/O priority where supported. Reuse a working interpreter read-only or create an isolated environment if necessary. No modifications to shared environments. Never stop, signal, attach to, renice, reserve resources from or reconfigure MacroHFT, data collection or unrelated jobs. Back off and recheck temporary pressure.
5. Freeze `DESIGN_FROZEN.json` **before the first real model fit**, including decisions, dependency identities, exact partitions, feature order, seed map, loss, budgets, arms, comparisons, statistics, execution rules, tolerances, versions, code digests and expected output keys. Hash it. Freeze a separate `CONFIG_FROZEN.json` binding that design to actual selected model, transform, stream and code hashes before the production replay. Pilot artifacts have their own namespace and receipts. No new E performance inspection before design freeze. No tuning from pilot or production. Record repairs with reason, time and old/new digests. Invalidate only dependent outputs and rerun their checks. Never alter the scientific design in response to results.
6. Publish reviewed progress at the milestones in section 11 without delaying scientific work over Git problems. Once the real pilot passes, start production automatically. Stay responsible through verification and delivery.

## 3. Reuse the audited data and protect the boundary

The reference run is `~/TradingUni/experiments/gate_hierarchical_moe_phase2_20261221T095433Z`, abbreviated P2 below. The historical base is `~/TradingUni/experiments/gate_hierarchical_moe`, abbreviated P1. Use the actual local data. The public exports omit training inputs. Resolve relocated files by identity. Verify these SHA-256 values before consuming the corresponding artifacts.

| File | Expected SHA-256 |
|---|---|
| P2/phase2_strategy_gate_review_small.zip | `1307e14d7c547de47a3f93cfe73d5c083db078fb6951003e39e89e4eb89f4b48` |
| P2/CONFIG_FROZEN.json | `dea6ce5e062356c1ef34612053acec8c61746cffccec9a5d54fbe52d1cf55bb5` |
| P2/data/development_features.npz | `a9c8b75542b286496b1a8a7e027aecd22f572cae8a09cbc596c9145c301befff` |
| P2/data/training_labels.npz | `4da678aa0bc328e841332ca6979ed0a106ef953bb51441e137d66c6e0f65fcd9` |
| P1/RUN_MANIFEST.json | `f332fe6bb95e30f32314eaf6e15e6790a3883d88ef8574e8710ac0c361b062bf` |
| P1/split_manifest.json | `cbdfd3feb9ebab31790df98474126f04c9c62527ad562691964a3cb876fef28f` |

Verify the P2 ZIP CRC, exact manifest membership, sizes and hashes (249 manifest entries plus the manifest), P2 evaluation receipt and 17 recorded outputs. Check the actual code and dependencies used against the P2 freeze, `HEAD_FIT_CONFIG.json`, `E_STREAM_CONFIG.json` and corresponding review receipts. A verified archived source can replace a changed working copy in the new workspace. Recover missing derived caches only from authenticated local sources using audited deterministic preparation and verified equality of every array and timestamp. Record byte differences separately. Do not retrain any previous model, require unused previous checkpoints or rerun prior research grids. An unresolved mismatch in a required input blocks dependent work.

**Market data stop strictly before 2026-01-01 00:00:00 UTC, or 1767225600000 ms.** This applies to every code path including fallback, diagnostics, hashes, sampling, final marks and plots. No reserved partitions, quotes, labels or outcomes. Run timestamps in 2026 are ordinary metadata. Never checksum an entire appended market file, map a later partition or request the next year's first quote.

- Use the verified P2 bounded readers. Check the P1 `data/features.csv` and `data/phase0_corrected.csv` prefixes only, 2,368,800 one-minute rows plus header, from 2021-07-01 through 2025-12-31. Their respective prefix hashes are `9e0c21e07731e04d7cce35d684557920f71a6e4dc5c4609434004449d639580d` and `8e98702db26f364985e5d0ac5999c1dd8ee40a229e95f95a7df61834184670d4`. Use bounded unbuffered reads before parsing. Verify the 49 bounded 100 ms grid months December 2021 through December 2025 against the original monthly manifest, with streaming reads and no reserved bytes. Reuse P2's exact-price resolver, quote validity, duplicate and two-second source-age rules. Check source identities again before replay and on resume.
- The P2 feature cache has 2,040,251 origins. The training-label cache has 1,517,476 rows across overlapping folds. **These clocks differ.** Use unique monotone int64 UTC timestamps and explicit keyed joins, never positional alignment. Reapply the fold and within-part masks every time. The union cache cannot define a universal training set. Keep execution data and labels separate. Preserve every eligible trading origin without consulting whether a label will eventually exist.
- Verify all nine P2 `data/fold{fold}_seed{seed}_streams.npz` files against the frozen receipts, including `timestamp`, calibrated `B` and `p_U`. Cross-check the original Phase 1E breakout files and P1 transforms named by P2. Use exact stored cutoffs `training_hit_prevalence`, approximately 0.1504323632, 0.1025155634 and 0.0764887109. Use the same calibrated breakout vector and clock for every arm of a given fold and seed. Never recalibrate or refit this head. Do not feed it to experts or gates.

## 4. Calendar, labels and causal features

Use P2's exact integer `splits` and `code/clock.py`, reconciled with the frozen P1 split file despite its historical “proposed” label. Half-open UTC windows for evaluation year y are as follows.

| Window | Start inclusive | End exclusive | Purpose |
|---|---|---|---|
| P | 1 Jul 2021 | 1 Jan 2022 | Existing context transforms |
| A | 1 Jan 2022 | 1 Aug of y−1 | Expert and single-network fitting and selection |
| B | 1 Aug of y−1 | 1 Nov of y−1 | Allocation fitting and selection on frozen forecasts |
| C | 1 Nov of y−1 | 1 Jan of y | Direction calibration diagnostics only |
| E | 1 Jan of y | 1 Jan of y+1 | Frozen annual evaluation |

Split A and B at 85% of **elapsed time** using `lo + (hi−lo)*85//100`. Earlier part fits, later part validates. Never refit on validation. For every supervised part, including C and E scoring, apply `lo <= t` and `t + 600200 < hi` before selecting label values, including early hits. Preserve preceding continuous context at chronological boundaries. No disconnected windows, random time splits, shuffling between blocks or cross-fold warm starts. Overlapping expanding training years are expected. Later-fold outcomes must never train an earlier fold.

| Evaluation year | A fit hits | A validation hits | B fit hits | B validation hits | C hits | E eligible before guard |
|---|---:|---:|---:|---:|---:|---:|
| 2023 | 35,907 | 6,731 | 8,467 | 567 | 4,893 | 516,535 |
| 2024 | 68,611 | 3,837 | 2,213 | 1,286 | 2,321 | 506,530 |
| 2025 | 83,509 | 14,312 | 8,729 | 504 | 7,237 | 522,725 |

Reconcile these counts, plus class, censoring, eligibility and purge counts against P2. Verify the supervised label convention independently on a deterministic stratified sample of at least 256 training origins per fold and synthetic edge cases. A decision at minute t anchors at the exact valid midpoint at t+100 ms. Scan the next 6,000 100 ms ticks including the horizon for the first inclusive ±0.5% hit. Preserve P2 censoring and decimal comparison rules. Observed outcomes 1, 2 and 0 mean upper first, lower first and neither. Missing outcomes are censored. **Only observed hits train directional models**, with target 1 for upper and 0 for lower. Observed neither is not a negative directional label. Use all observed outcomes for breakout and joint scoring. Open the bounded E scoring reader only after replays are committed. The same historical minute can enter a later training window under its own legal mask.

Use the unchanged P2 eligibility clock based on `eligible_at_t` and the required historical feature validity. A separate calendar guard limits entries. Reconstruct the reference features in float64 on sampled windows and verify cached rows and boundary decisions. The following definitions bind the stored column order. Each row uses 31 consecutive log-midpoint endpoints x and 30 one-minute returns r with the original history checks. All standard deviations below are population values.

```text
v     = max(std(r[t-29 ... t]), 1e-8)
mu    = mean(x[t-30 ... t-1])
s     = max(std(x[t-30 ... t-1]), 1e-8)
T     = (x[t] - x[t-5]) / (sqrt(5) * v)
Z     = (x[t] - mu) / s
Zprev = (x[t-1] - mu) / s
J     = r[t] / v
I     = 1 if abs(Zprev) >= 1 and Zprev*Z > 0 and abs(Z) < abs(Zprev), else 0
R     = -Z * I
D     = 1 if T*Z > 0, else 0
c     = frozen_P_transform([log(v), abs(T), abs(Z)])
h     = [c[0], c[1], c[2], I, D]       # [n,5] gate context
X     = [T, Z, J, R, h...]             # [n,9] directional inputs
```

Use the same preceding mean and scale for Z and Zprev. Standardise X columnwise on that fold's **A-fit observed hits only** with population scales. Map constant columns to zero. Verify against the archived P2 U preprocessing. Freeze and reuse for every new expert and the single network. The gates take h exactly as defined, in parallel with X. Only the E replay and E scoring need the archived breakout forecasts. For C scoring transforms use the same frozen U coefficients and preprocessing as in P2 to produce U on C hits, checking against P2's calibration record. They receive no predictions, labels, position, breakout score or future information as input. Use predictions only in the mixture and its loss.

## 5. Frozen experts and exact arm matrix

Run all ten arms for folds 1, 2, 3 and paired seeds 42, 43, 44. Symbols A and B in the calendar denote time blocks. Arm A is the affine allocator. Use unambiguous code names such as `A_fit`, `B_fit` and `arm_A`.

| Arm | Raw conditional upper-first probability | Trainable parameters |
|---|---|---:|
| E1, E2, E3, E4 | Four individual MLPs, each Linear(9,8), tanh, Linear(8,1), sigmoid | 89 each |
| F | Uniform average of the four forecasts | 356 bank, 0 router |
| K | Learned constant four-vector on the simplex | 356 bank, 3 free weights |
| A | Dense softmax of Linear(5,4) | 356 bank + 24 |
| N | Dense softmax of Linear(5,8), tanh, Linear(8,4) | 356 bank + 84 = 440 |
| S | Single MLP, Linear(9,40), tanh, Linear(40,1), sigmoid | 441 |
| U | Exact frozen Phase 2 unrestricted logistic forecast | 10, reused |

Count biases and exclude the shared frozen breakout model from directional parameter counts. A is affine in relative logits and already nonlinear in probabilities. The primary contrast tests the extra hidden layer. S is a near parameter-matched single model trained like the experts on A. It has no B updates. A comparison with S includes differences in training chronology and labelled information. Only the allocator contrasts hold the entire forecast bank fixed.

### Fitting procedure

1. **Experts and S.** For every fold and paired seed train four full, independent networks and one S. No shared layer, sign restriction, forced role, exclusion by regime, auxiliary loss, bagging, class balancing, diversity regularisation, dropout or weight decay. Use natural-prevalence mean binary cross-entropy with logits on all A-fit hits. Select each checkpoint separately on A-validation hits. Each model sees the same rows. Use independent deterministic initialisations and independent within-fit epoch permutations. Do not select or reorder networks on performance.
2. **Freeze.** Persist the scaler, weights, selected epoch, hashes and histories. Reload and verify prediction reproducibility. Put the four networks in evaluation mode with no gradients. Generate a single immutable timestamp-indexed matrix `P = [p1,p2,p3,p4]` of shape `[n,4]` per fold and seed on B, C and E with h and separate target keys. Preserve the full eligible E clock. Hash and reuse these exact columns for E1–E4, F, K, A and N. S and U are standalone benchmarks. Verify U directly against its P2 coefficients and stored clock. Use its saved values for the control replay. No fitting on in-sample expert forecasts.
3. **K.** Once per bank on B-fit hits, minimise the mean conditional binary log loss of `P @ w` over `w_j >= 0` and `sum(w)=1`. Use a deterministic float64 constrained convex solve from uniform with analytic gradient, including boundary optima. Check feasibility to 1e−10, objective no worse than uniform or any vertex to 1e−9 and first-order simplex gap `w·grad − min(grad) <= 1e−7`. Retry numerically with an equivalent solver if necessary. If exactly identical columns, give tied duplicates equal shares of their total. If the objective is constant, use uniform and record non-identification. Log rank deficiencies and non-uniqueness. No dependence on E or tuning on B-validation.
4. **A and N.** Starting independently with the same uniform output weights, learn a dense four-way allocation on B-fit hits. Set both final linear weights and biases to zero at initialisation. Retain the random initial hidden layer of N. Use identical deterministic B-fit permutations in the paired A/N fits. Select by B-validation mixture loss only. Verify gradients into the gate and absence of updates to any expert, allowing true zero gradients under redundancy. With zero final weights, N has zero hidden-layer gradient on its first update. Check that layer after the output layer has moved on a nondegenerate fixture. Check frozen bank hashes again. All four experts participate on every row. Do not pass logits, predictions or expert losses into the context vector.
5. **Optimisation.** For all gradient fits use PyTorch CPU float64, deterministic algorithms, default Linear initialisation except as specified, Adam with lr 0.001, betas (0.9,0.999), eps 1e−8, batch size 512 including the final short batch, 300 epochs maximum, patience 20 and minimum improvement 1e−7. Use mean validation BCE over all relevant hits at each epoch end. Save the first finite epoch and replace only if `loss < best − 1e-7`. Stop after 20 consecutive non-improvements or at 300, whichever comes first. Reload the selected checkpoint. Log epoch losses, update counts, gradient norms, probability spread, saturation, best and final epochs and cap hits. Reject nonfinite states. A cap hit is reported even if validation still improves. No extensions after seeing results.
6. **Randomness.** Freeze an explicit deterministic seed map. Use the first eight SHA-256 bytes of the UTF-8 string `p3a|fold|seed|model|purpose|epoch` with fields replaced by their values, big-endian unsigned modulo 2^63. Use integer fold 1–3, seed 42–44, model ID, purpose `init` with epoch 0 or `order` with one-based epoch. For paired gate permutations substitute `AN` for model in the order key. Use separate seeded torch generators for CPU randperm and isolated seeded initialisation. No Python process-randomised hash. Seeds pair to the same original breakout seeds. Expert ID denotes a slot, so E1 across different banks need not learn the same pattern.
7. **Calibration.** Use raw conditional p and the shared calibrated breakout b for the sole trading policy. Fit a separate scoring-only slope for each arm/fold/seed on C hits using the frozen P2 `calibrate_c.py` method, zero intercept, positive slope, penalty 1e−4, identity fallbacks and exact neutral ties. Report the 90 calibration records including fallbacks and effective cutoffs. No validation, model selection, order, support screen or replay may depend on these adjusted directions.

### Probability arithmetic

Let `w` have shape [n,4] with normalisation over experts only. Broadcast constant weights by row. Set `p_i = sum_j w_ij P_ij`. For target u use the mean of `−u log(p) − (1−u) log(1−p)` for each allocator. Use stable log arithmetic for training, e.g. log-sum-exp of log weights and log-sigmoid probabilities, with numerical protection only inside logs or loss calculations. Keep raw probabilities for decisions. For K evaluate the objective and gradient from the likelihood of the observed side of each expert, using sigmoid of the signed logit to avoid cancellation near probability one. No averaged per-expert losses, argmax routing, breakout weighting or trading objective.

Compute the joint distribution `[b*p, b*(1−p), 1−b]` of shape [n,3] in upper, lower, neither order. For b=0 abstain, return [0,0,1] and never divide by zero. No product of separately averaged regime marginals. Preserve the earlier six-state joint arithmetic regression for future work without adding a regime gate here.

Test a row `P=[0.8,0.6,0.4,0.2]` with `w=[0.50,0.25,0.15,0.10]`, yielding p=0.63 and at b=0.4 a joint vector [0.252,0.148,0.600]. Test uniform, vertex, duplicate experts, neutral and opposing heads, row independence, batch size one, expert permutation with paired weights, shape errors, nonfinite values, gradients and row sums. Require p inside the experts' convex hull. Check normalisation and independent forecast arithmetic to 1e−12 absolute. Require exact timestamp, mask, decision, side, count and event identities. Investigate every threshold discrepancy even when numerically tiny.

## 6. Trading policy and adapters

Use the validated P2 `simulator.py`, `engine.py` accounting, exact decimal resolver and `verify.py` independent checks. Read `replay_adapter.py`, `phase2_reader.py`, `phase2_paths.py`, `phase2_run_paths.py`, `match_phase2.py` and `phase2_evaluate.py`. Adapt only in Phase 3A. Reuse the annual replay semantics exactly.

- Each annual account starts flat at equity 1. One eligible decision per UTC minute. Use the actual year-end guard `t + 600200 < E_end`. If flat, available and `b >= b_min`, buy for `p >= 0.55` or sell short for `p <= 0.45`. Otherwise abstain. While occupied, ignore new entries. No direct reversal, resizing, pyramiding or same-tick re-entry.
- Fill at the valid t+100 ms midpoint or cancel. Lock signed quantity equal to ±entry equity divided by fill price. Set barriers at ±0.5% of the actual fill. First inclusive crossing takes precedence over expiry even on the final tick. After hit or ten-minute expiry, execute at the actual midpoint one grid tick later including overshoot. Preserve original gap liquidation on first valid recovery, full exposure and gap P&L. No stale fills or fabricated prices. Gross midpoint simulation with synthetic shorts, zero fees, no spread or slippage deductions.
- Mark open inventory using valid prices. Retain idle days, expired trades, gaps, censored opportunities and exceptional dates. Missing midnight equity may be recovered from demonstrably flat cash only. Never read a later mark outside the boundary. Flag bankruptcy, unresolvable exposure or irreconcilable accounting and withhold affected complete estimates. Verify ledger, timestamps, state transitions, cash, exposure, turnover, peak, fine-grid drawdown, daily returns and final equity separately. Accounting reconciliation tolerance is 2e−10 absolute with exact discrete fields.
- P2 used exactly five accounting groups shared across arms. Preserve compatibility by defining group `g = count_j(P_ij > 0.5)` in 0…4 for every row, identical for all arms including S and U. Record ties separately. The group is diagnostic only. It never gates a trade. With unchanged `engine.enrich` use compatibility cell `10` for calibrated breakout and raw direction, then set the correct Phase 3A metadata and group definitions before saving. Use a Phase 3A reader bound to the correct streams. Remove obsolete two-head, zero-gain, neutral-pair, no-opposite and old key-count assertions from copied orchestration code. Preserve generic invariants. Test for residual hard-coded run paths and arm lists.
- U is a positive control on the complete policy pipeline. Replay it on all nine keys and reconcile to P2 daily records, annual metrics, linked metrics, fills and economic events where local ledgers exist. Ignore changed diagnostic group tags. Expected P2 mean linked U gross return is about 0.19984101, Sharpe 0.35219041, fine drawdown 0.28738187 and turnover 52,660. Use full-precision references, not rounded values. A discrepancy requires investigation and correction before claiming a controlled result.

## 7. Verification and real pilot

Use fast synthetic integration tests to exercise the actual launcher through reporting and offline verification, with a temporary local publication fixture and no real fixture push. Then run one isolated real pilot for fold 1, seed 42, after the design freeze. Test the same production entry points and persistence scheme. Do not select thresholds, models or architecture from pilot outcomes.

- Cover leakage by perturbing future prices and scoring labels. With frozen parameters, earlier eligibility, features, weights, forecasts and actions must stay identical. Demonstrate that changing all label-availability flags in a scoring fixture cannot change execution. Check join uniqueness, correct masks across the union cache, support counts, transform provenance, scaling, validation separation, seed reproducibility and exact model parameter counts.
- Test synthetic boundary prices, neutral and constant models, abstention, unavailable fills, shorts, no reversal, no same-tick re-entry, barrier-at-expiry precedence, recovery gaps, year-end guard, flat missing-midnight cash, held missing-midnight invalidity, chained peaks, turnover and undefined Sharpe. Test a known paired-bootstrap fixture. Deliberately test missing, corrupted and duplicated output keys so completion refuses partial results.
- Real pilot uses the genuine A/B/C windows, all four expert fits, S, K, A, N, U, C scoring transforms and all ten arms for the first seven complete UTC days of 2023. Preserve the actual year-end guard, with no artificial early liquidation. If needed extend by whole days until the first common flat boundary without pending instructions. Compare the U pilot prefix against saved P2 economic results. At an artificial flat pilot end compare cash and events, allowing the last quote-validity flag to differ from a full-year run. Verify a nonzero-fill path with a slow independent reference and manually trace the first decision divergence between A and N if one exists. Don't fail merely because they agree.
- Exercise interrupted versus uninterrupted fitting for one expert and one neural gate using a controlled checkpoint stop. Compare model tensors, optimiser state, histories excluding timing, selected epochs, forecasts and resumed order sequence. Ignore non-scientific serialisation and wall-clock metadata in equivalence tests. Exercise one interrupted pilot account before commit, recover it, and compare events, trades, daily wealth and metrics. Only interrupt processes created for this test. Simulate a failed publication and verify that a publication-only retry never schedules a fit or replay.
- Write a pilot receipt with all checks, measured duration and resource use. Pilot replays stay outside production counts. Verified full-window pilot model fits may be imported into production by exact task fingerprint, independent reload and equality checks. Keep separate receipts. Otherwise fit the same specifications afresh. Never import pilot returns as annual results. If a valid pilot uncovers an implementation defect, repair, document and repeat the affected tests promptly.

## 8. Production, persistence and monitoring

**Start automatically immediately after a verified pilot.** Do not return for a second instruction. Use a durable, single-instance supervisor in a local persistent session, e.g. tmux or a suitable user service. Verify actual process identity and advancing heartbeats. Keep the report, offline archive verifier and publication attempts inside that same supervised workflow. A detached training job alone is insufficient.

| Required production output | Unique count |
|---|---:|
| Fold/seed banks | 9 |
| Individual expert fits | 36 |
| Matched single-network fits | 9 |
| Affine and neural gate fits | 18 |
| Constant allocation solves | 9 |
| Scoring-only direction calibration records | 90 |
| Verified reused U forecast inputs | 9 |
| Annual replays, 10 arms × 3 folds × 3 seeds | 90 |
| Linked accounts, 10 arms × 3 seeds | 30 |
| UTC account-day rows, 30 × (365 + 366 + 365) | 32,880 |

This is 63 selected Adam fits plus 9 K solutions. Count unique verified production identities even if a recovery or pilot equality test repeats work. Never count duplicates as independent evidence. Freeze the complete Cartesian key sets and verify both directions of set equality. No missing, repeated or silently dropped rows.

- Save atomic training checkpoints at least each epoch with fingerprint, model, optimiser, best state, early-stop counters, epoch, sampler and all relevant RNG state. Use versioned, atomic output commits with checksums and verified reloads. Resume only a matching task. Quarantine incomplete outputs inside the new run. An interrupted annual replay can restart at its own beginning. Completed unrelated keys must survive. Keep all 90 decision traces and ledgers locally until audited.
- Maintain UTC start, current phase, PID/session, run ID, fold, seed, arm, epoch, progress counts, RSS, disk, throughput, last successful commit and measured stage-specific ETAs. Report observed rates and uncertainty after the pilot and first annual replays. Phase 2 logged roughly 9,567 seconds for 81 annual replays, a rough planning reference only. Do not present an extrapolation as measured Phase 3A runtime.
- While connected, monitor through to completion and diagnose failures. Use bounded retries and backoff for transient issues. If a session ends, the local supervisor must have a verified route through remaining stages. If a hard limit forces a response mid-run, state exactly what is alive, what remains, evidence of progress and how to resume. Never label this complete. If an unresolved dependency genuinely prevents progress, document the failing check, expected and actual values, affected keys, preserved work and one exact recovery command. Finish independent deliverables. Missing Git access does not block the scientific stages.
- Provide the actual resolved run path and copyable commands as soon as the supervisor is live and at handoff. Support these interfaces from that path. Never make the user guess which PID or wildcard directory is current.

```bash
./run_phase3a.sh --status
tail -n 40 -F run.log
./run_phase3a.sh --resume
./run_phase3a.sh --publish-only
```

## 9. Statistical analysis and mechanisms

### Primary trading outcomes

Report all four metrics by year, seed and arm. Chain the three annual accounts within each seed in chronological order, rebasing each year's equity to the preceding terminal equity. Include all 1,096 UTC days and idle days. Compute metrics per linked seed first, then take the arithmetic mean across seeds. Retain the three seed rows. Omit the seed identifier from means tables.

- Gross compounded return = product of daily wealth factors minus 1, cumulative over the period.
- Annualised Sharpe = sqrt(365) times the arithmetic mean of daily simple returns divided by sample standard deviation (ddof 1), with zero risk-free rate. A constant series has undefined Sharpe.
- Maximum drawdown = maximum positive loss fraction relative to the running peak on the fine marked equity path, including initial capital and carrying peaks across years. Also report daily drawdown separately.
- Total one-way turnover = sum of absolute changes in position states −1, 0, +1. It is two units per completed round trip.

Only Sharpe is annualised. Reconcile independently from primary ledgers and daily records. Compare U to the saved P2 control, then carry forward the verified P2 T and M linked metrics in a separately labelled historical table. No new T/M fits or extra replays. No claims of a controlled Phase 2 versus Phase 3A change.

### Paired uncertainty

**Primary** is the arithmetic mean over seeds of linked `Sharpe(N) − Sharpe(A)`. Predeclare exactly these eleven contrasts, in order.

```text
N-A, N-F, N-K, N-S, N-U, N-E1, N-E2, N-E3, N-E4, A-K, K-F
```

No best-expert selection on E. Secondary intervals are exploratory, pointwise and unadjusted. Report estimates by year and seed, linked values and leave-one-year-out values. For N−A additionally compute each leave-one-UTC-day-out estimate across matched paths. Retain every day in primary results. Repeat the P2 paired, non-wrapping moving-block bootstrap on daily simple returns with seven-day blocks primary and three- and fourteen-day sensitivities. For each width reset `numpy.random.default_rng(20261219)`. Use 5,000 draws in batches of 100. In each batch process years in chronological order.

For year length n and width L sample starts uniformly in `[0,n−L]` inclusive using shape `(100,ceil(n/L))`, concatenate blocks within year and truncate to n. Use the same sampled dates across every arm and seed. Chain years, recompute linked Sharpe per seed per draw, subtract the paired values then average over the three seeds. Report 2.5th and 97.5th percentiles and valid/undefined draw counts on all 33 rows. A missing constituent makes the draw undefined for that contrast. Do not silently drop a seed, impute a zero Sharpe or subtract interval endpoints. Clearly label conditional-on-defined intervals and undefined estimates. An interval spanning zero is inconclusive. The seeds share one market history, and the intervals condition on frozen fits and repeated development use.

### Did routing do anything useful?

Answer the following with counts and denominators per fold and seed as well as sensible pooled summaries. Keep arm ID, seed and fold keys on all source tables. Use only E for breakout-conditioned, position and trading analyses. B-validation diagnostics use direction and context alone. C is scoring calibration only.

1. **Forecast diversity.** On B-validation and E, give all six pairwise probability correlations, mean absolute differences, non-tie side disagreement, opposing 0.45/0.55 calls, per-row range and between-expert standard deviation. Report ties, constant outputs and exact duplicate columns explicitly. Separate all eligible E times, calendar-permitted times and the common breakout-passing population. Quantify how often the bank contains plausible forecasts on both sides. A highly correlated bank may still differ at a threshold.
2. **Actual routing.** For K, A and N report mean weights and quantiles per expert, effective expert count `exp(−sum_j w_j log w_j)` per row, maximum-weight concentration, frequency of weights above 0.90, utilisation and variation over time. Give tied maxima fractional credit. Compare average per-row entropy with entropy of mean weights. Uniform weights at every minute and a gate switching between specialists can have similar mean weights. Neither average weights nor concentration prove useful specialisation.
3. **Influence.** Compare p_N to p_A, p_K and p_F at identical origins. Tabulate mean absolute shifts, sign changes, the full long/abstain/short cross-tabulation on common breakout passes, threshold changes, opposing calls and actual filled-side differences. Quantify the effect of replacing N's time-varying weights with their fixed B-fit mean on the same frozen predictions as a forecast-only diagnostic. No extra portfolio replay or model selection. Verify that identical forecasts make all convex mixtures identical irrespective of weights.
4. **Market context.** Use h, I, D and volatility bands defined by A-fit tertiles with stored edges. Report counts and hit support, weights, disagreements, conditional log loss per expert on the same rows, and whether the highest-weight expert beats the uniform forecast on those rows. Handle ties explicitly. Never rename experts after seeing E, pool identities as if experts were aligned across independent banks, or infer a regime from a weight chart.
5. **Prediction versus trading.** Report breakout, conditional direction and three-outcome joint log losses, Brier scores, reliability counts in ten equal probability-width bins, precision, recall, F1, accuracy and coverage where defined. Use the P2 conventions. Breakout classification uses b_min. Direction uses p>0.5 for upper, p<0.5 for lower and reports exact ties separately. Report selective coverage and accuracy using entry thresholds. Include observed, censored, hit, neither and abstention counts. Separate all eligible purged scoring rows, breakout passes and breakout failures, for raw and C-adjusted direction. Use identical row sets for model comparisons. Do not confuse scoring on resolved hits with the available trading clock or actual fills.
6. **Matched trades.** At minimum perform N versus A, F, S and U for all nine fold/seed pairs. Compare decisions first at common times and then when both accounts are available. Match fills by fold, seed, entry timestamp and side. Verify common entries share price, exit time, price, reason and unit return. Pair simultaneous opposite entries explicitly without double counting. For other unique fills, classify the counterpart signal (same, opposite, abstain) and availability (flat, occupied, pending, closing tick, cancellation as applicable). Retain one local first-divergence example per comparison. Reconcile signed log growth by matched category to both ledgers. Keep examples and individual records private.
7. **Exit effects.** Give the full funnel from eligible minutes through breakout passes, assumed-flat directional qualifications, account availability, orders, cancellations and fills. Report occupancy, holding time and barrier, expiry and recovery counts, shares, mean log basis points per trade and total log growth by year and arm. Include log growth by the five shared vote groups. Reconcile to log terminal wealth. As an accounting sensitivity set whole gap-closed trade payoffs to zero on the fixed path. Do not delete dates, trade on future gap information or substitute hypothetical trades. Log growth decomposes additively. Sharpe does not.

Explain poor, null and positive results alike. An N advantage over F alone does not establish a nonlinear advantage over A. A gain in predictive accuracy need not survive the breakout filter, expiry payoffs and position constraints.

## 10. Thesis report and private review

Produce a navigable `review/` directory with an English `REPORT.md`, `results_section.tex`, `standalone.tex` and rendered PDF. Use a unique LaTeX label prefix, native LaTeX tables and reproducible TikZ/PGFPlots or vector figures with included sources. Check compilation twice and inspect for clipped plots, overflows and missing references. Use available isolated tooling. If TeX truly cannot run, deliver complete sources and exact missing dependency separately from scientific status.

The report must explain the question, mathematical probability flow, train/validation chronology, loss and checkpoint selection, parameter counts, execution, four primary metrics, all intervals, year/seed stability and limitations. Plot linked gross equity, yearly results, paired intervals, expert disagreement, router utilisation and exit contributions. Distinguish the effect of nonlinear allocation, model capacity, uniform averaging and actual forecast diversity. State whether top-two routing merits a later test and why. Do not start it. A redundant bank calls for understanding expert diversity before changing routing sparsity.

Keep a complete **local** reproducibility package with all configuration, source, environment, manifests, tests, reusable and best checkpoints, histories, forecast banks, gate weights, traces, ledgers, performance, diagnostics, receipts, reports and logs. A relative-path index with hashes may reference large local artifacts in place.

Produce one private uploadable `phase3a_four_expert_review_small.zip` targeting under 10 MiB. Include the protocol, amendments, design, final configuration, portable source and tests, launcher, runbook, dependency digests, fit inventory, compressed numeric histories, selected weights in compact portable form, support and validation summaries, calibration records, pilot and recovery checks, all annual and linked summaries, daily returns with quote/cash flags, bootstrap results, mean daily equity, predictive and reliability results, pairwise diversity, weight and decision diagnostics, matched-trade aggregates, signed exit contributions, report, LaTeX, PDF if available and offline verifier. Exclude market data, full prediction and decision arrays, individual trading records, bulky checkpoints, machine-specific secrets and unrelated files. Compress verbose diagnostics before omitting anything essential. Keep a file index and SHA-256 manifest covering all members except the manifest itself.

Build atomically. Extract into a clean directory, verify safe unique members, sizes, CRC and hashes. Recompute from the archived daily records **without market data or model fitting**, using independent arithmetic for all annual and linked returns, daily drawdowns, Sharpes, 33 paired rows and the primary N−A result. Reconstruct fine linked drawdown from annual extrema and within-year drawdowns. Check turnover against counts, category totals against ledgers' aggregate growth and all key report figures against machine-readable tables. Test the actual portable verifier. Resolve discrepancies before claiming success.

Write an external `ARCHIVE_VERIFIED.json` with absolute path, exact bytes, final SHA-256, member count, extraction, recomputation and LaTeX statuses. Label any archived status as a pre-packaging snapshot. Keep the final receipt external to avoid a self-hash. Verified scientific output, verified private ZIP and verified GitHub delivery have separate completion flags.

## 11. Authorised GitHub publication

Publish the approved Phase 3A work to [vertico-defi/btc-regime-moe](https://github.com/vertico-defi/btc-regime-moe) using HTTPS, branch `main`, under `thesis/gate_hierarchical_moe/phase3a/<run_id>/`. Do this at **implementation**, **verified pilot or other verified progress**, and **final results**. Mark intermediate exports incomplete. The last milestone must include actual verified results and report sources. No additional confirmation is needed for these scoped pushes.

- Read the current repository `AGENTS.md`, `thesis/publication/README.md` and `thesis/publication/publish.py`. Use an isolated clean checkout of current remote main. Verify both fetch and push URLs are `https://github.com/vertico-defi/btc-regime-moe.git` and that P2 results commit `2159f6a1b9850ef43749a6204f8546eece087fee` is an ancestor. Resolve ordinary Git or environment issues without disturbing other checkouts. Never initialise Git in `~/TradingUni`, modify the user's nearby checkout, overwrite unrelated files, force push, rewrite history or change visibility.
- Copy only reviewed sanitised text under this run's exact prefix. Include source, tests, protocol, portable configuration, methodology, LaTeX, aggregate tables and chart sources, final result summary and a scoped export manifest with source and export hashes, exclusions and transformation notes. Publish compact aggregate JSON where CSV is ignored. Avoid ignored `runs/` and `milestones/` directories. Enforce the publisher's UTF-8 and 5 MiB per-file limits. Never bypass ignore rules. No credentials, private absolute paths or user identifiers, virtual environments, raw quotes, individual observations, per-day accounts, trade examples, model parameters, checkpoints, private archives, binaries or unrelated changes. Verify derived JSON contains aggregates only. Keep the original local files unchanged.
- Create an external JSON array `ALLOWLIST` of exact approved checkout-relative files. Review the intended diff including new files, secret scan and remote state. From the isolated checkout run the documented publisher. Set `CHECKOUT` to its absolute path and set `MILESTONE` for the specific stage. Run the second command only after successful dry run.

```bash
python3 thesis/publication/publish.py --checkout "$CHECKOUT" --allowlist "$ALLOWLIST" --dry-run
python3 thesis/publication/publish.py --checkout "$CHECKOUT" --allowlist "$ALLOWLIST" --message "Publish Gate MoE Phase 3A $MILESTONE"
```

- Fetch remote main after each push. Verify the commit is reachable, all intended exported files match the fetched Git blobs, and the commit changes only allowed paths. Record redacted receipts with SHA, URL, verified count, milestone, timestamp and exclusions. A local commit, dry run or previous partial push is not final publication. On an unchanged response verify the existing remote contents. Keep the publication receipts outside the artifacts whose hashes they describe.
- On a failed push with a pending direct-child commit, retry with the same allowlist as documented. For concurrent remote advancement, inspect the remote, use a fresh current-main checkout and reapply only reviewed exports if conflict-free. Retry transient failures with bounded backoff. Preserve pending paths, hashes and a redacted exact reason in `github_status.json` if blocked. Never ask for a token in chat or log credentials. Continue the science, archive and local report even if authentication is unavailable. Retry at the next milestone and at finalisation. `--publish-only` must perform no scientific work.

## 12. Completion contract

The driver owns the entire chain. Do not hand back a list of unimplemented components when there is an authorised next step. Do not return solely because a stage succeeded. Preserve evidence and distinguish real blockers from recoverable engineering tasks.

Only emit `PHASE3A_COMPLETE` when all production keys, checks, analysis, report, private archive and final GitHub blobs have been verified. If only publication remains blocked, emit `PHASE3A_SCIENCE_COMPLETE_GITHUB_PENDING` with precise retry instructions. Use an explicit partial status for any other incomplete deliverable and show which checks are missing.

The final response must contain the run path, actual elapsed times, stage and key counts, test and pilot evidence, any deviations, the ten-arm mean table, primary paired difference and 95% interval, bank disagreement and routing effects, U reproduction, 2025 behaviour, expiry and recovery findings, the thesis paths, the one compact ZIP path, bytes and SHA-256, and verified GitHub milestone links or the exact pending state. Confirm the protected market boundary, unchanged prior experiments and MacroHFT non-interference from the checks actually performed. State the defensible conclusion and recommend one next step. **Stop after Phase 3A.**
