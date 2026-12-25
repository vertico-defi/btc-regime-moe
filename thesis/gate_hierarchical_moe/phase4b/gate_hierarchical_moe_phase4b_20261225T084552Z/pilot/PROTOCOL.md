# Gate BTC/USDT • Phase 4B • Crossed expert-bank and gate seeds

**Execution protocol for local Codex on Kali • Development data only • Version 1**

Read this document in full, including the statistical reference at the end. When accompanied by the user's launch authorization, implement, verify and run Phase 4B through reporting, independent archive verification and sanitized GitHub publication. This file is self-contained as an instruction set. It uses existing verified local research artifacts. There is no separate Phase 4B implementation ZIP to find. The independent Phase 4A PDF is background only.

## 1. Decision and scope

Phase 4A found that, under the p20 breakout screen, adding eight L1 inputs to the gate changed the neural-minus-affine linked Sharpe difference by +0.2318475190. The three paired estimates were approximately +0.695339, −0.005768 and +0.005971. All three are real observations of that fitted experiment. Do not remove seed 42. The seven-day interval resampled dates while holding the fits fixed.

**Primary question.** Does this L1 interaction remain positive on the six previously untested pairings of the original upstream and gate-training seeds? Distinguish sensitivity to the upstream model, gate training and their particular pairing. Explain whether neural performance improved outright or the affine comparator weakened. This is a retrospective robustness diagnostic chosen after seeing Phase 4A. These dates, upstream models and seed values have already been studied. No claim of independent confirmation, held-out evidence or deployment readiness.

**Change one thing.** Decouple the upstream seed `e` from the gate-training seed `g`. Keep the four frozen B1 directional experts, original gate architectures, inputs, selection, execution rules, calendar, calibrated breakout forecasts, risk constraints and statistical conventions. Keep the cost-free gross evaluation. No new expert or breakout training, architecture search, threshold tuning, top-k routing, regime fitting, joint optimization, transaction-cost study, native-screen replay or feature re-extraction. Do not launch Phase 4C or Phase 5, change the prospective experiment, select a live policy, or modify any prior run.

### Experimental unit and inventory

Use the full product `fold f ∈ {1,2,3} × e ∈ {42,43,44} × g ∈ {42,43,44} × condition X ∈ {X1,X2} × arm a ∈ {A,N}`. The only trading screen is `p20`. Keep seed and forecast labels separate from the names of training calendar blocks A and B.

| Upstream seed e → gate seed g | 42 | 43 | 44 |
|---|---|---|---|
| 42 | reuse 4A | new | new |
| 43 | new | reuse 4A | new |
| 44 | new | new | reuse 4A |

| Verified item | Inherited diagonal | New off-diagonal | Total |
|---|---:|---:|---:|
| Year × seed-pair cells | 9 | 18 | 27 |
| Selected gate records | 36 | 72 | 108 |
| Scoring-only C slope records | 36 | 72 | 108 |
| Annual p20 accounts | 36 | 72 | 108 |
| Linked accounts across three years | 12 | 24 | 36 |
| UTC daily returns | 13,152 | 26,304 | 39,456 |

There are nine unique upstream fold/seed packages, each with a four-expert B1 bank. X1 and X2 use exactly the same B1 logits and probabilities. For each new cell, fit four gates and replay four accounts. No new fixed-weight simulations. Use the existing X1-F p20 result as contextual comparison only, matched to `f,e`. X2-F is its exact alias. Never count that reference once per gate seed or include it in the counts above. Do not count diagnostic re-computations, synthetic fixtures, interrupted attempts or pilot replays as production.

**Important identification limit.** The inherited breakout forecast `b[f,e,t]` may differ across e. The 4A trade summaries already show differing p20 pass counts across seeds. Retain the matching breakout stream with its bank for every g. Never substitute the stream for g, average streams, choose a favorable one, or change all rows to a common stream. Thus a row effect in trading describes the **upstream bank plus breakout stream**. A within-row comparison holds that bundle fixed. For directional metrics that do not use b, bank differences can be studied separately. Changing g changes minibatch order and, for N, hidden initialization. It does not uniquely identify initialization effects.

## 2. Run safely in one private workspace

- Read applicable local project instructions. Set `umask 077`. Use one directory `<PROJECT_ROOT>/experiments/gate_hierarchical_moe_phase4b_<UTC>/` with `phase4b_runner/`, private logs, tmp, staging, caches and receipts. Check matching runs by protocol digest, dependency hashes, design, singleton lock and process start identity. Resume an authenticated stopped run from its last valid commit. If active, follow it. If complete, independently reverify it. Never take over an unrelated or ambiguous directory or launch competing writers. Keep the original protocol bytes and SHA-256 inside the run.
- Protect `<PROJECT_ROOT>/experiments/gate_moe_forward`, all 18 paper portfolios, MacroHFT, other jobs, all earlier experiments, advisor materials and the main thesis. No restart, signal, data query, API or dashboard command, credentials, orders or config changes for those systems. The only forward-service checks permitted are the existing process/service identity, start time, resource counters and metadata-only stat of the existing atomic heartbeat. No reading live records, heartbeat contents, logs, locks, databases or WAL. Report only what permitted checks establish.
- **Hard market-data limit:** `2026-01-01 00:00:00 UTC` exclusive, `1767225600000` ms. No 2026 market observation or outcome, even for validation, file hashing, prediction, recovery, diagnostics or final closing. Protocols, code and receipts dated 2026 are allowed. Use authenticated, physically bounded source prefixes/partitions before buffering. No mixed-period full-file reads or hashes, load-then-filter, spillover row groups or speculative reads. Keep 2026 and all live data untouched.
- Adapt the actual Phase 4A guard in the new namespace before resource-intensive work. Use its low-priority, CPU-only, serialized numerical worker, single Torch/BLAS/OpenMP/NumExpr/Arrow thread, `nice -n 15`, idle I/O if available, verified Python environment, no bytecode writes, no shared installs and no GPU. Apply to validation, training, replays, analysis, report, packaging and publication. Keep the original safeguards or stricter. Poll about every 2 seconds. Require process identity and heartbeat freshness within 3 seconds, at least 2 GiB available memory, no active swapping, safe I/O and memory PSI, and 6 GiB free in addition to remaining output needs and headroom for other jobs. Pause only the verified owned worker group on pressure, missing service identity or stale heartbeat. Resume after at least three consecutive healthy samples. Log pressure, identity changes, pauses and telemetry gaps. Never fabricate a healthy state, spoof guard variables or repair another job.
- Use one durable guarded supervisor with a singleton lock and real process identities, surviving terminal closure. Port the detached guard or an equivalent verified service. No redundant tmux/nohup wrapper if already detached. Use a single state machine from preparation through completion, durable stage receipts and explicit error states. Status must distinguish active, paused, interrupted, failed, science complete/publication pending and verified completion. Closing the monitor must never stop work.

## 3. Authenticate the predecessor

Expected local run `<PROJECT_ROOT>/experiments/gate_hierarchical_moe_phase4a_20261224T143203Z`. Use the sealed **amended** generation, never the pre-amendment preservation set. Resolve by identity if relocated. Read its `PROTOCOL.md`, configuration, source inventory, amendment seal, actual scientific and archive receipts and relevant per-artifact commits. Phase 4A GitHub publication is a separate concern. A pilot-only public milestone does not block use of independently verified local science. Do not backfill Phase 4A as part of this job.

| Local reference | Expected SHA-256 |
|---|---|
| `phase4a_feature_expansion_review_small.zip` | `287fe175140c54f8f088d4e9c8008ab8472b723b9c547ff644f1d8aa2ccff3cf` |
| `DESIGN_FROZEN.json` | `4b134c8a52710a0b991cc14dd549bf81a08fa2307d56073d513460f69fd96d37` |
| `CODE_MANIFEST.json` | `ae927d873d9480b73234b341ecb923d7de882c0339a5ec21367b12e2516d08d5` |
| `CONFIG_FROZEN.json` | `c54144ed90be3af691d48415a28f912e6c9514abb6af485dfa514b0d1ca25142` |
| `pilot/INTEGRATED_VERIFIED.json` | `60846cad57921a80c20d2ac78a27115160a0593a463453f6c84fb29f51fd8b97` |
| `x0_amendment_seal.json` | `32079adbbefa22fbc4d2fbbc763d358f0d7a2593d69cbf9e28efa29da3b8dad7` |
| `numeric/canonical.npz` inside the compact ZIP | `396c74f0bdc269552a8d9df80ddb2e7b7c240de88a4bc4de0fafd21f74edfc0f` |
| `review/tables/intervals.json` | `fb78385887d86ceb27cabe184523da4579fb888cb0a11e7c2988ccddfbf3377f` |
| P1 `gate_hierarchical_moe/split_manifest.json` | `cbdfd3feb9ebab31790df98474126f04c9c62527ad562691964a3cb876fef28f` |
| 3A `gate_hierarchical_moe_phase3a_20261221T222741Z/CONFIG_FROZEN.json` | `c4f786cd70544b7c80d42709da993eed15470c1c5cf6e3f4757e01c98e4db3f8` |

Verify actual bytes and every used dependency. A receipt hash is distinct from the artifact hash. The compact ZIP is 1,703,888 bytes with 172 listed members plus `MANIFEST.json`. Reject traversal, duplicate paths, unsafe links, excessive sizes and CRC, inventory or digest errors. The local `phase4a_runner/launch.sh` is pinned in the code manifest but absent from the compact review. Verify it from the real run. Do not substitute public or synthetic data for missing local inputs. If a location differs, resolve using these identities. Investigate discrepancies without changing a pin to match a discovered file.

Read the authenticated 4A implementation as source. Reuse the minimum needed functions with explicit read-only source roots and private 4B destinations. Record source and adapted hashes. Verify the isolated Python interpreter with assertions enabled and use -I -B. Establish explicit, validated import paths for the namespaced local modules. In particular inspect `training4a.py`, `model_inputs4a.py`, `mixture4a.py`, `mixture3a_reference.py`, `fit_core4a.py`, `forecast_stage4a.py`, `forecasts4a.py`, `training_labels4a.py`, `replay4a.py`, `replay3d.py`, `grid4a.py`, `decimal4a.py`, `replay_stage4a.py`, `store4a.py`, `evaluation4a.py` and the guard, report and publication modules. Never call the parent production scheduler or its `fit_cell`. The original code imports ROOT by value, restricts checkpoints to that root, uses single-seed keys and assumes 22 policies. Adapt these deliberately in the 4B namespace. Keep numerical operations intact. No global root monkey-patching, editing parent files, importing modules that write to 4A or impersonating its supervisor.

### Inputs to verify in every (f,e)

- Verify the bounded original label reader, split identities, support receipts, feature month digests, `models/fold{f}_scalers.json`, `models/fold{f}_seed{e}/X1/E1...E4` selections and histories, B1 bank commits, `models/fold{f}_seed{e}/streams/B1/BC.npz` and commit. Respect selected-model adoptions from the 4A amendment. Verify NPZ arrays without pickle. Authenticate the selected weights and deterministic inputs, including keys, order, dtypes and mask hashes. Use trusted own checkpoint files only for recovery.
- Verify `forecasts/fold{f}_seed{e}/E.npz`, calibration and commit, including model references, expert stream references and 3A breakout binding. Check `timestamp`, `B`, `z_B1` and `P_B1`. Confirm `sigmoid(z_B1)` and forecast probabilities using original evaluation order. Hash b and the exact p20 pass masks, and report paired differences between upstream seeds. Keep b constant across g, X and arm for fixed f,e.
- Authenticate each of the 36 selected 4A diagonal gate records from `models/fold{f}_seed{e}/{X}/{arm}/`, its training and validation fingerprint, selected epoch, checkpoint weights and history. Reconstruct gate weights and directional forecasts for full E, then compare exactly with `w_{X}_{arm}` and `p_{X}_{arm}` in the saved forecast. Verify the raw C prediction and C slope records. Do not fit the diagonal gates again.
- Authenticate all 36 diagonal `cells/fold{f}_seed{e}/accounts/{X}_{arm}_p20/{COMMIT.json,account.npz}` through the original 4A cell commit and `economics.npz`. Check non-pilot markers, migration lineage, hashes, original fingerprints, inputs, calls, state transitions, ledger, daily returns, extrema, terminal equity and turnover. Reconcile with the compact numeric reference by named key, seed and UTC date. Preserve the 4A schema for read-only validation. These files are not old-style `replay3d._control` inputs. Write private references bound to source hashes, never relabel old commits as new runs. No new annual diagonal replay.
- Fail closed on missing source identity, a genuine mismatch or unsupported reuse. Do not rebuild experts or start counting replacement paths to work around an integrity issue. If upstream publication alone is unavailable, document it and continue science.

## 4. Reproduce the scientific computation

### Fold clocks, sample selection and inputs

All timestamps are UTC. In fold f, the evaluation year y is 2022 + f. Use the exact authenticated calendar and feature-support joins of 4A. The following intervals are half-open.

| Block | From | Until | Role |
|---|---|---|---|
| A | 2022-01-01 | August 1 of y−1 | Existing expert training and frozen scalers only |
| B | August 1 of y−1 | November 1 of y−1 | Gate fit and validation |
| C | November 1 of y−1 | January 1 of y | Scoring calibration only |
| E | January 1 of y | January 1 of y+1 | Frozen forecasts and trading |

A and B each split at `lo + (hi-lo)*85//100` in integer elapsed milliseconds. For each supervised slice separately, including validation, C and E scoring, enforce `lo <= t` and `t + 600200 < hi` before masking labels. Enforce the full E year guard independently for trading. Keep the 4A common minute clock of 2,040,251 origins with the original causal price and L1 continuity rules. No lookahead for eligibility, filling missing data, selecting complete outcomes in advance or concatenating discontinuous histories. A later fold may use earlier dates according to its own authenticated training boundaries. Never pass its training information back to an earlier fold.

| f | y | B fit hits | B validation hits | C hits | E clock before end guard |
|---|---|---:|---:|---:|---:|
| 1 | 2023 | 8,467 | 567 | 4,893 | 516,535 |
| 2 | 2024 | 2,213 | 1,286 | 2,321 | 506,530 |
| 3 | 2025 | 8,729 | 504 | 7,237 | 522,725 |

Use the same 4A first-hit reader. The potential fill anchor is the midpoint at t+100 ms. Look at the following 6,000 grid slots for the first inclusive ±0.5% barrier hit. Respect gap censorship and exact boundaries. Directional supervision uses observed hits only, with upper (code 1) mapped to 1 and lower (code 2) to 0. Neither (code 0) and unknown are distinct and excluded from directional targets. Verify both classes, counts, timestamp hashes and labels. Lock the E scoring reader until all annual paths are committed. This restriction is fold-specific to the E scoring role and allows the published 4A control comparisons. The private validation of already-known 4A controls, pilot replay and trading engine may use bounded prices as required. No E outcome informs fitting, selection, trade eligibility or protocol changes.

Reuse the exact A-fit-hit transforms, including clipping and column order. B1 sees the original 9 standardized price inputs and 8 additional standardized price inputs U. X1 gate context is the inherited five-dimensional h and U. X2 appends eight standardized best-quote features L. Require B1 width 17 for both, X1 gate width 13 and X2 gate width 21. Verify the shared columns bit-for-bit. Record the feature dictionary, transformations and supports in the review. No fresh scalers.

Validate `t_*, z_*, p_*` for `B_fit`, `B_validation` and `C` in the B1 sealed streams. Reconstruct as 4A did on each selected B1 slice. For E use its complete original sorted eligible matrix. Preserve original expert inference batches of 32,768 and last short batch. The X0 full-clock amendment applies to X0 alone. For gate inference on C and E respectively preserve the actual 4A call shape on each full contiguous matrix, then slice for inspection or the pilot. Changing inference batch boundaries can alter decisions near thresholds. Require exact diagonal forecast parity. Diagnose divergence at the earliest mismatched timestamp and tensor. Never weaken the test or round inputs to make it pass.

### Gate fitting contract

For every new `(f,e,g,X,arm)` call the faithful equivalent of `gate(f,g,arm,X)`, passing **g** to all gate randomness. Use **e** only to select the upstream package. Training from scratch is limited to these 72 gate keys plus their 72 scoring slopes. No warm starts across keys.

- A uses one linear map d→4. N uses linear d→8, tanh, linear 8→4. Begin with the original five-column CPU network under the original default float32 initialization. Zero the complete output layer and convert to float64 as in 3A. Widen the first layer via the 4A helper, retaining its original weights and bias with new columns exactly zero. Initial weights over experts are uniform. A starts entirely at zero.
- Use the exact `seed_for(f,g,model,purpose,epoch)` helper. It uses the first eight SHA-256 digest bytes of UTF-8 `p3a|{f}|{g}|{model}|{purpose}|{epoch}` as a big-endian unsigned integer modulo 2^63. Use model A or N with `init`, epoch 0. Use model `AN` with `order` and one-based epoch for CPU Torch `randperm`. Verify identical permutation digests across matched X, arms and upstream seeds for shared epochs. Verify identical shared initialization for fixed f,g,arm. Do not expect A to have different initial coefficients across g.
- Gate input H has shape [n,d]. Gate logits a, detached expert logits z, probabilities P and gate weights w have shape [n,4]. Target Y has shape [n,1]. Minimize the mean of `-logsumexp(log_softmax(a,dim=1) + logsigmoid((2Y-1)*z),dim=1)`. Use the inherited stable operations and fixed expert order. No gradients into upstream models. Revalidate bank and stream hashes after each fit.
- Preserve deterministic single-thread CPU float64 training and validation. Adam learning rate 0.001, betas (0.9,0.999), epsilon 1e-8, no weight decay or gradient clipping. Batch 512 with last short batch. Select the first finite epoch and then improvements only if `validation_loss < best - 1e-7`. Stop at 20 non-improving epochs or 300 total. Fail on nonfinite states. Save full histories, training/validation sizes, gradient norms, best and stop epochs, selection reasons, state digests and checkpoints. Preserve the 4A loss reduction order. Never weight gate training by b or the p20 trade mask.
- For C and E use Torch softmax across experts, then the original NumPy reduction `p = sum(w*P, axis=1)`. The raw conditional upward probability p and inherited breakout probability b are vectors of length n. Joint mass is `[b*p, b*(1-p), 1-b]` per row. Verify finiteness, ranges, convex hull, row sums, zero breakout mass and the four-expert arithmetic within 1e-12 absolute. Bind all arrays to exact time keys. Keep raw p even when b is zero.
- Fit one C-only slope per new gate on resolved C hits using the pinned `calibrate(p,y,intercept=False,penalty=1e-4)`. Require a finite positive slope and zero intercept. Save both raw and adjusted scores for diagnostics. Trading always uses **raw p** and the **unchanged inherited b**. C may never choose a model, change a trade or set a threshold.

## 5. Replay and account verification

Port the authenticated 4A state machine and its 3D dependencies, including the decimal fallback. Use a separate independent state for each key. Sharing an exogenous quote scan is permissible only with exact standalone parity.

1. Start each E year flat with wealth 1. Apply marks, scheduled fills, risk triggers and minute decisions in the frozen order. Require `t+600200 < E_end`. Record assumed-flat signals even if blocked. With `b >= 0.20`, call long for `p >= 0.55` or short for `p <= 0.45`. Otherwise abstain. The 0.20 screen is a probability. Only flat, clear accounts can submit. No immediate re-entry on the same tick, reversal, resizing, pyramiding or overlapping trades.
2. Enter at the actual midpoint t+100 ms or cancel if unavailable. Signed quantity equals side times entry wealth divided by fill price. Lock inclusive ±0.5% fill-relative barriers for the following 6,000 slots. A last-slot hit beats timeout. Execute exits one slot after the trigger at the actual midpoint. Preserve original overshoot, delayed fill, gap hold, unmarked exposure and first-valid-recovery rules. Keep label class, trigger, fill and realized return distinct.
3. Use gross symmetric midpoint accounting, zero transaction costs, no funding, spread deductions or extra slippage. Retain idle days. Recover missing midnight equity only from proven flat cash. Never invent quotes, turn held gaps into zero returns, force-close a boundary or read future data to finish a year. Resolve missing held marks, nonpositive wealth, open final inventory or reconciliation failures before claiming valid science.
4. Independently validate ledger cash flows, marks, actions, barriers, entry/exit counts, no exposure overlaps, equity, daily chain, extrema and turnover. Require exact discrete results and 2e-10 absolute economic agreement. A smaller difference that changes an action still fails. Use atomic hash-bound receipts, one per annual key.
5. For each year and linked account report compounded gross return `product(1+r_d)-1`, annualized Sharpe `sqrt(365)*mean(r_d)/sd_sample(r_d)` at zero risk-free rate, positive maximum peak-to-trough drawdown from fine-grid wealth and turnover `sum(abs(position_new-position_old))` in unit positions (two per round trip). Link 2023, 2024 and 2025 by scaling each new year's intraday path by prior terminal wealth and carrying its peak. Equivalently combine scaled annual minima, maxima and within-year drawdowns with earlier peaks. Never average annual Sharpes, replace intraday drawdown with midnight drawdown or pool seeds as extra dates.
6. Reconcile 365 + 366 + 365 UTC days per linked key with adjacent midnight returns including leap day. Require unique keys, exact calendars, no missing observations, finite values and dataset equality to the verified account receipts. Save private date and axis labels with daily float64 returns and the annual summaries required to rebuild all four linked metrics.


## 6. Locked analysis and interpretation

### Estimand

For each e,g compute S for each of the four linked accounts as its own 1,096-day Sharpe. Write N1, A1, N2, A2 for those Sharpes at X1 and X2. Define

```text
D1 = N1 − A1                   D2 = N2 − A2
ΔN = N2 − N1                   ΔA = A2 − A1
T[e,g] = D2 − D1 = ΔN − ΔA
```

**One primary estimate, `T_off`**, is the equal-weight mean of T over the six e ≠ g pairs. Primary uncertainty uses seven-day blocks. This asks whether the previously observed interaction travels to new pairings. Report the full-grid mean alongside it for the balanced crossing and the known diagonal for reference. Never replace the primary after inspection. A positive T alone establishes neither ΔN > 0 nor N2 > A2. The 4A diagonal illustrates why. The reported mean neural Sharpe rose from 0.3974 to 0.4673 while the affine mean fell from 0.5969 to 0.4350. Use the original unrounded data for calculations.

Exactly **20 contrast identifiers**, in the appendix order, each with three interval records, give **60 records**.

| Identifiers | Definition |
|---|---|
| `T_off`, `T_diag`, `T_all`, `T_diag_minus_off` | Means over six new pairs, three old pairs, all nine and diagonal minus off-diagonal |
| `row42_excess` | Mean of row e=42 minus the mean of the other two row means, using all three columns |
| `column42_excess` | Analogous with g=42 versus g=43,44 |
| `pair42_interaction` | T[42,42] minus the other two entries' mean in row 42 minus the other two entries' mean in column 42 plus the mean over the lower-right 2×2 |
| `N_change_off`, `A_change_off`, `D1_off`, `D2_off` | Six-pair means of ΔN, ΔA, D1 and D2 |
| `T_42_42` through `T_44_44` | Nine individual T values, row-major |

Show all entries of T, ΔN, ΔA, D1 and D2. Describe the disjoint off-diagonal groups e=42 only, g=42 only, neither seed 42 (two pairs each), positive/zero/negative counts, range and median. Show annual matrices, omit-one-calendar-year recomputations with remaining daily series linked, and leave-one-upstream/leave-one-gate seed summaries. Keep these descriptive, recomputing means with explicit denominators. A consistent row suggests upstream sensitivity, a column suggests gate-training sensitivity, an isolated corner suggests pairing sensitivity. Compare the pattern with raw predictive diagnostics before attributing causes. Do not rank-select, discard seed 42, extrapolate variance to a seed population or treat nine fitted combinations as independent market histories.

### Paired uncertainty and positive control

Resample matching calendar dates jointly for all accounts, keeping fits fixed. Use 5,000 draws for each of 7, 3 and 14 days. Draw non-wrapping contiguous blocks separately within each year, concatenate and truncate to that year's length, preserving the chronological year order. Use the exact generator, batch sequence and linear percentile convention in the appendix. Recompute each path's Sharpe and contrasts for every draw. No annual-mean shortcut, independent date resampling per arm, seed resampling or retraining. A zero-variance Sharpe and any dependent contrast are undefined. Never replace with zero, discard components from a mean or redraw. Report finite and undefined counts and conditional intervals. Flag undefined estimates explicitly. These are pointwise 95% date intervals given the fits. Secondary results are exploratory, with shared histories, overlapping forward labels and multiple comparisons.

Before launching new fits, independently reconstruct the 4A p20 `D_X2_minus_X1` reference from the three diagonal pairs only. Use their actual daily arrays and the same resampled date indices. Compare to the full-precision archive, then repeat against `T_diag` in the final cube. Require estimates and endpoints within absolute 1e-10 and matching counts. Never fill unused production cells with placeholders.

| Days | Estimate | Lower | Upper | Valid |
|---:|---:|---:|---:|---:|
| 7 | 0.23184751903258757 | 0.05000148515053507 | 0.4297207195524666 | 5,000 |
| 3 | 0.23184751903258757 | 0.030255923256195687 | 0.43221980934921456 | 5,000 |
| 14 | 0.23184751903258757 | 0.0711238086649926 | 0.4173399510374167 | 5,000 |

### Diagnostics that explain the result

- **Fitting stability.** Tabulate best/stopping epochs, training and validation loss trajectories, gradients and saturation. Show mean gate weights, maximum weight, entropy and effective expert count `exp(entropy)` averaged over rows, with support counts for all eligible and screened minutes. Reproduce the 2023 diagonal 42 neural selections at epochs 220 (X1) and 15 (X2) and the approximate mean largest weights 0.940 and 0.522 on the original denominator. Use the exact source records for verification. Check how these change down the column and across the row.
- **Prediction versus trading.** Measure individual expert correlation, sign disagreement/ties and gate forecast changes. For raw and C-adjusted p report log loss, Brier score, calibration tables and directional classification metrics on observed E hits. Use pinned 4A score conventions, reporting clipping, ties and denominators. Show all hits before any breakout screen, own p20 hits, and hits passing p20 for all three e on the same timestamps. This last mask is a scoring diagnostic only. Report b pass counts and mask disagreement across e. Separate abstentions, unresolved labels and observed neither cases from direction. A change in the conditional mix can affect trades even when average accuracy barely moves.
- **Path dependence.** For X1 versus X2 within each arm and N versus A within each X, match on f,e,g, UTC fill timestamp and side. Report common, opposite and unique entries, union and overlap, assumed-flat signal changes, blocked while occupied, pending or cancelled orders, time exposed, timeouts, barrier exits, gaps and replacement entries. Give mutually exclusive categories with reconciliation of both sides. Classify state-driven differences using the other account's actual state at the original decision. Keep simultaneous opposite entries separate from same-side matches. Report descriptive gross contributions without calling them an additive Sharpe decomposition.
- Include the known X1-F benchmark with its actual denominator. Discuss whether X2 neural improves absolutely, whether any gain comes from affine deterioration and whether it is concentrated by year, e or g. Report null, adverse and mixed results as readily as favorable ones. An interval crossing zero is inconclusive. An interval above zero describes fixed-model date sensitivity only. Do not infer the best future architecture or recommend trading real money from this diagnostic.

## 7. Execute continuously with recovery

Build one end-to-end scheduler using the verified parent components. Prioritize a working path through report and archive over unrelated refactoring. Run an automatic transition after every passing stage. Do not stop at planning, preflight, tests, pilot, worker detachment or the last replay. A successful process exit does not establish completion.

1. **Preflight and rehearsal.** Verify resource protection, predecessors, clock and support, the 36 inherited accounts and the diagonal statistics. Test seed separation, expected shared permutations, frozen banks, temporal boundaries, label masking, exact inference order, gate loss and probability shapes, threshold equality, ties, gaps, cancellation, timeout priority, exposure, leap day, linked DD, contrast signs, undefined draws, wrong keys, corrupt commits and crash recovery. Perform one isolated scheduler-driven synthetic rehearsal through the actual stages, including persistence, evaluation, reports, clean archive, offline verification and publication dry run against a disposable local remote. Tiny inputs or bounded iteration counts are acceptable in the fixture only. No fake production callbacks, real GitHub pushes, synthetic receipts in production or material copied from synthetic results.
2. **Design freeze.** Seal the complete source and launcher inventory, tests, protocol digest, dependencies and versions, upstream fingerprints, key list, RNG scheme, analyses, reporting, guard and exclusions in immutable manifests and `DESIGN_FROZEN.json` before any new real fit. Validate hashes on every resume. Never change sealed bytes. A necessary implementation correction requires a dated successor manifest, documented impact analysis, rerun of affected checks and explicit verification of any adopted unaffected work. Do not silently change a scientific choice.
3. **Integrated real pilot.** Use f=1, e=42, g=43. Fit all four new gates on the real B slices, select and calibrate using only the allowed blocks, seal full E predictions, then replay the first seven complete UTC days of 2023 alongside f=1, e=g=42 reference prefixes for all four policies. Apply the full-year end guard. Extend to a common flat, no-pending boundary if necessary. Only compare complete daily rows. Compare the diagonal against exact original prefixes and check new streams with a separate arithmetic implementation and independent reference replay. Test isolated forced interruption and recovery of at least one N gate at an epoch checkpoint and one pilot account before its commit against uninterrupted results, including histories, forecasts, state, ledger and daily values. Verify that an earlier committed pilot account is skipped. Use separate disposable test copies. Never signal unrelated processes. Reject a deliberately corrupted test receipt. No evaluation-based tuning.
4. **Automatic production.** Seal `pilot/INTEGRATED_VERIFIED.json` and `CONFIG_FROZEN.json` linked to the design and pilot. Adopt the pilot's four selected gates, slopes and full forecasts once after hash, key and numerical verification. Count these within 72. Its partial accounts do not count. Process the pilot cell's four full annual accounts from year start. For the other 17 new cells, fit each cell's four gates, freeze its forecasts and replay its four accounts. Proceed serially in deterministic cell order until 72 new annual accounts are committed. Verify each cell before advancing. Score, diagnose and build final artifacts only after completeness checks.
5. **Transactional recovery.** Every 4B key and checkpoint fingerprint must include both seeds, fold, X, arm, stage, design, relevant stream/scaler/clock/label digests and execution version. Checkpoint each training epoch with optimizer, RNG, history, best state and early stopping. Use the existing atomic annual account as the replay recovery boundary. After a crash, restart only the interrupted, uncommitted account from its year start. Never replay a verified account. Do not rewrite the economic engine for sub-account checkpointing. Write via temp, flush/fsync, atomic rename, then receipt. Preserve uncommitted remnants separately. On recovery verify transitive hashes, resume first missing work and reject mismatched committed artifacts. No redoing valid completed work to solve a later reporting or Git issue.
6. **Monitoring.** Implement and verify the commands below from the actual run directory. `resume` must dispatch all remaining stages. `status` and `inspect` must be read-only. Report the absolute path, actual supervisor and worker PIDs, statuses, first measured fits/hour and replays/hour, pause time and remaining estimate with assumptions as soon as available. Continue observing through final verification, with measured updates on meaningful transitions. If the calling session ends unexpectedly, leave the protected supervisor running and persist exact continuation state. A genuine failure must identify the check, key, error, last good receipt, remaining work and safe recovery command. Diagnose and resolve recoverable defects autonomously.

```bash
bash phase4b_runner/launch.sh status
tail -n 40 logs/progress.log
tail -n 12 logs/health.jsonl
bash phase4b_runner/launch.sh inspect --fold 1 --bank-seed 42 --gate-seed 43 --condition X2 --arm N --event entry --last 10
bash phase4b_runner/launch.sh verify
```

The local inspector should also accept a UTC timestamp or an abstention/blocked filter and show causal inputs, b, all four expert probabilities, weights, raw p, joint mass, state, reason, execution, exit and gross return where applicable. Keep this output local. A guarded `resume` may run only if the singleton check permits it. Provide `publish-only` and `verify` paths that cannot train or replay.


## 8. Deliverables, publication and acceptance

### Thesis and independent review

Generate tables from verified machine-readable outputs. Include full precision locally and clearly rounded results for the thesis. Save a reproducible runbook, `review/REPORT.md`, `review/thesis/phase4b.tex` as an includable section, a standalone wrapper and `review/thesis/phase4b.pdf` compiled successfully without shell escape. Inspect the PDF for clipped tables, unresolved references, broken graphics and consistent units. Include methods, seed roles, chronology, equations, support counts, training stability, all four economic metrics, bootstrap details, caveats, and the decision about whether it is scientifically reasonable to investigate the hierarchy next. The result cannot authorize a new phase.

Produce at minimum the following from the same signed-off tables.

- All 108 annual and 36 linked rows locally, plus aggregate summaries for each of the four configurations over diagonal, off-diagonal and full grid. Provide separately labeled fixed benchmark context. Include the complete 20-contrast registry, 60 intervals, sample counts, annual and exclusion checks, fit diagnostics and trade matching.
- Readable annotated 3×3 matrices of T, ΔN and ΔA with common signed scale, seed axes and diagonal highlighted. Include D1 and D2, an interval plot for main and component effects, year stability, gate concentration and selected epochs, prediction calibration and a local gross wealth/drawdown comparison. Use TeX/PGFPlots or equivalent reproducible figure sources. Keep private time series out of public figure sources. Ensure the public text/TeX export is self-contained with aggregate-only figures.
- Private `phase4b_crossed_seed_review_small.zip` in the run root, target below 10 MiB. Include the exact protocol, source and test files needed for review, design/config manifests, data dictionary, summarized provenance and operational checks, compact histories, full tables and diagnostics, report, TeX, figures, PDF, labeled compact daily cube, annual sufficient statistics and an independent offline verifier. Exclude raw prices, per-minute predictions, individual orders or trades, checkpoint weights, live records, machine secrets and bulk cache files. The daily cube is private review material. The ZIP is for the user's manual transfer only. Keep full models, logs and records in the run.
- Add a sorted manifest of every other member's path, size and SHA-256. Avoid circular receipts. Verify CRC, exact inventory, safe paths and bounds, hashes, clean extraction and an offline clean LaTeX rebuild. Run a separate offline program on a newly extracted copy with no access to the project, market data or network. Independently reconstruct all four linked metrics from daily returns and sufficient intraday statistics, all 20 estimates and 60 intervals, key counts, matching totals and published tables. Use an implementation separate from the production reducers. Verify agreement within 1e-10 for statistical values, 2e-10 for economics and exact counts. List which checks require private sources, particularly checkpoints, first hits, intraday paths and executions. Never imply that archive recomputation independently recreates those inputs. Optimize packaging if oversized without dropping required evidence.

### GitHub

The launch message authorizes only the following reviewed, sanitized publication to `https://github.com/vertico-defi/btc-regime-moe.git` via HTTPS on `main`. Follow the repository's current `AGENTS.md` and `thesis/publication/README.md`. Work in a separate clean checkout. Preserve existing worktrees, unrelated changes, all prior experiments and workflows. No force pushes, broad staging, ignore bypass, Git initialization inside TradingUni, changes to visibility or credentials, or posting private material.

1. Prepare immutable sanitized snapshots under `thesis/gate_hierarchical_moe/phase4b/<run_id>/` at `implementation`, `pilot` and `final_results`. The first two must say incomplete. Queue safely if necessary. Export only approved text files such as reviewed source, tests, sanitized protocol, runbook, registry, verification counts, aggregate tables, aggregate figure sources, methods, results and thesis LaTeX. Include `EXPORT_MANIFEST.json` mapping logical source IDs, original/export SHA-256 hashes, sanitization and exclusions. Verify the manifest separately.
2. Exclude all datasets, checkpoints, raw, live or timestamped market data, private records, individual account tables, daily arrays, trade examples, secret values, local paths identifying the user, logs, binaries, PDFs and ZIPs. Review generated content, embedded arrays, plots, diffs and tests. Aggregate statistical matrices and intervals may be published. Keep private copies of approval lists and hashes.
3. Use an explicit JSON array of checkout-relative files and the documented publisher. Verify its current CLI. With absolute paths in `CHECKOUT` and `ALLOWLIST`, the expected pattern from the clean checkout is

```bash
python3 thesis/publication/publish.py --checkout "$CHECKOUT" --allowlist "$ALLOWLIST" --dry-run
python3 thesis/publication/publish.py --checkout "$CHECKOUT" --allowlist "$ALLOWLIST" --message "Publish Gate MoE Phase 4B crossed-seed milestone"
```

4. Independently fetch main. Verify each milestone's commit, parent, exact scoped changes, tree inventory, manifest and every exported file. Compare the locally reviewed bytes with fetched bytes by SHA-256 and Git blob ID via `git hash-object --stdin` per file. Never reuse another file's byte length. Verify ancestry if main advances. Report commit links, verified counts and exclusions.
5. Keep publication separate from scientific execution. If publication fails, preserve the snapshot, allowlist, receipt and error, retry safely with bounded backoff and proceed with scientific and archive work. Recover only the run's approved paths against a fresh main. Do not rerun training or accounts for a publishing problem. Do not publish another phase.

### Acceptance and handoff

Write independently validated, hash-bound receipts, checking artifacts from disk on final verification.

| Receipt | Required evidence |
|---|---|
| `SCIENCE_COMPLETE.json` | Design, pilot and config hashes, upstream checks, tests, recovery, nine authenticated upstream packages, 27 crossed cells, 108 selected gates, 108 scoring slopes, 108 annual accounts, 36 linked accounts, 39,456 dated returns, exact inherited/new split, 20 contrasts, 60 interval records, diagnostics, report and compiled thesis |
| `ARCHIVE_VERIFIED.json` | Absolute path, exact bytes, SHA-256, inventory, CRC, safe extraction, successful independent offline recomputation and LaTeX rebuild, limitations |
| `GITHUB_VERIFIED.json` | All three verified milestones, paths, remote commit IDs and fetched byte checks |
| `PHASE4B_COMPLETE.json` | SHA-256 of all three validated receipts above, verified guard evidence and no unresolved integrity failures |

Only issue `PHASE4B_COMPLETE` when all requirements pass. If only publication remains, use `SCIENCE_COMPLETE_PUBLICATION_PENDING` and give a publication-only command. Otherwise name the actual state and blocker. No manufactured receipts, fake milestone, assumption from exit code or claim that a background launch equals completion.

In the final response give the numerical answer to the primary question, 7/3/14-day intervals, the full T matrix, the ΔN and ΔA explanation, all four metrics by configuration, year and seed sensitivity, training and trade evidence, every verified count, real runtime, protective pauses and limits of operational checks, actual file paths, review ZIP size/hash, GitHub links and exact local commands for review, inspection and recovery. No further experiment is authorized.

## 9. Executable reference for the registered analysis

This is a numerical specification, included so a different runner can verify it directly. It accepts a complete, key-validated float64 cube of simple daily returns in decimal units. Use axes `[date, upstream seed, gate seed, condition, arm]` with increasing dates and seeds, X1 then X2, A then N. Construct it by explicit keys. Check every key exactly once before calling `list(infer(x))`. The reference checks dimensions and finiteness only. If used in the production analysis, implement a separate verifier for the archive. Do not run any other experiment to test this reference.

```python
"""NumPy reference for the registered Phase 4B contrasts. Use only after key validation."""
import numpy as np
SEEDS=(42,43,44)
YEARS=(365,366,365)
NAMES=("T_off","T_diag","T_all","T_diag_minus_off","row42_excess",
       "column42_excess","pair42_interaction",
       "N_change_off","A_change_off","D1_off","D2_off")+tuple(
       f"T_{e}_{g}" for e in SEEDS for g in SEEDS)
OFF=~np.eye(3,dtype=bool)

def off_mean(m):
    return m[...,OFF].mean(axis=-1)

def contrast(s):
    # Last axes of s are [e, g, X1/X2, A/N]. Optional leading axes.
    A1,N1,A2,N2=(s[...,i,j] for i,j in ((0,0),(0,1),(1,0),(1,1)))
    d1=N1-A1
    d2=N2-A2
    t=d2-d1
    off=off_mean(t)
    diag=np.diagonal(t,axis1=-2,axis2=-1).mean(-1)
    row=t.mean(-1)
    col=t.mean(-2)
    pair=(t[...,0,0]-t[...,0,1:].mean(-1)-t[...,1:,0].mean(-1)
          +t[...,1:,1:].mean((-2,-1)))
    items=[off,diag,t.mean((-2,-1)),diag-off,
           row[...,0]-row[...,1:].mean(-1),col[...,0]-col[...,1:].mean(-1),
           pair,off_mean(N2-N1),off_mean(A2-A1),off_mean(d1),off_mean(d2)]
    items.extend(t[...,i,j] for i in range(3) for j in range(3))
    return np.stack(items,axis=-1)

def sharpe(x,axis):
    sd=x.std(axis=axis,ddof=1)
    good=(sd>0)&(np.ptp(x,axis=axis)>0)&np.isfinite(sd)
    with np.errstate(divide='ignore',invalid='ignore'):
        v=np.sqrt(365.)*x.mean(axis=axis)/sd
    return np.where(good&np.isfinite(v),v,np.nan)

def infer(x):
    # x axes [dates in UTC 2023-01-01..2025-12-31, e, g, X1/X2, A/N].
    x=np.asarray(x)
    if x.shape!=(1096,3,3,2,2) or x.dtype!=np.float64 or not np.isfinite(x).all():
        raise ValueError("invalid daily cube")
    point=contrast(sharpe(x,0))
    def number(v):
        return float(v) if np.isfinite(v) else None
    for L in (7,3,14):
        rng=np.random.default_rng(20261219)
        groups=[]
        for _ in range(50):
            parts=[]
            off=0
            for n in YEARS:
                a=rng.integers(0,n-L+1,size=(100,(n+L-1)//L))
                idx=(a[...,None]+np.arange(L)).reshape(100,-1)[:,:n]
                parts.append(off+idx)
                off+=n
            sh=sharpe(x[np.concatenate(parts,axis=1)],1)
            groups.append(contrast(sh))
        draws=np.concatenate(groups)
        for j,name in enumerate(NAMES):
            v=draws[:,j]
            finite=v[np.isfinite(v)]
            ci=(np.quantile(finite,[.025,.975],method="linear")
                if len(finite) else [np.nan,np.nan])
            yield dict(contrast=name,block_days=L,estimate=number(point[j]),
                       lower=number(ci[0]),upper=number(ci[1]),
                       valid=len(finite),undefined=5000-len(finite),
                       conditional_on_finite=bool(len(finite)!=5000))
```
