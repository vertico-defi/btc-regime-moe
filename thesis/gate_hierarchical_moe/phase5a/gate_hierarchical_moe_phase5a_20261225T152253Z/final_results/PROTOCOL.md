# Gate BTC/USDT • Phase 5A • Causal regime information and expert complementarity

**Local Codex execution protocol · Version 1 · Development data only**

Read this file in full. With the accompanying user authorization, implement and execute **Phase 5A only** on the user's Kali host. Use the existing final Phase 4B runner as the starting point. The numerical appendix is embedded. The accompanying launch request suffices. No starter ZIP is required. The goals are a verified experiment, an interpretable negative or positive finding, an independently checkable compact review and verified sanitized publication. Do not select or deploy a trading model.

## 1. Decisions fixed in advance

Keep the four existing directional experts frozen for this first regime experiment. We have two questions.

1. Does a nonlinear gate beat an affine gate when both see the same causal regime probabilities? The single primary result is `DH_all`, the mean paired difference in linked gross annualized Sharpe between the two HMM-informed gates over **all nine** crossed seed pairs. Use seven-day paired blocks.
2. Does adding the HMM help either gate? Measure the neural change `GN_all`, the affine change `GA_all` and their interaction `I_all` against the exact inherited price-only controls. These are prespecified secondary results. A positive interaction alone does not establish that the nonlinear gate improved.

Phase 4B found highly correlated expert forecasts and a few large differences in performance across upstream seeds. Its six new pairings had a neural change of −0.0175, affine change of −0.1134 and interaction of +0.0959 when L1 was added. This illustrates why absolute changes matter. These are earlier observations, never a target for optimization.

This is retrospective walk-forward development on 2023–2025. All dates and seeds have been inspected before. Intervals describe sensitivity to dates conditional on fitted models. Never characterize this as an independent final holdout, a causal identification of market regimes or an executable net return.

### The controlled comparison

| Condition | Gate | Same four B1 experts | Gate inputs | Source |
|---|---|---:|---|---|
| X1 | A | 17 inputs each | 13 price/context values | Reuse |
| X1 | N | 17 inputs each | 13 price/context values | Reuse |
| X1H | A | 17 inputs each | Same 13 plus six filtered probabilities | New |
| X1H | N | 17 inputs each | Same 13 plus six filtered probabilities | New |

Hold the breakout stream, expert bank, underlying minute support, split, selection rule, optimizer, p20 screen, risk, execution, portfolio code and seeds constant within every comparison. The HMM summarizes two existing price variables over time. Its representation, memory and extra gate coefficients change together. This experiment cannot separately attribute a gain to latent states, temporal memory or greater capacity.

Keep the six probabilities as gate inputs. They are **not** weights on the four experts. The gate still emits four weights. Do not add a regime router, hard routing, top-k, specialist training, noise, balancing or diversity penalties, new price/L1 signals, new calibrations of old forecasts, alternate thresholds, joint training or a new decision policy. Do not retrain an expert or a breakout model. Phase 5B and later phases need separate authorization.

### Inventory and key rules

Use `f ∈ {1,2,3}`, evaluation year `y = 2022+f`, upstream seed `e ∈ {42,43,44}`, gate seed `g ∈ {42,43,44}`, condition `X1 or X1H`, arm `A or N`. Use the complete Cartesian product with p20 only. e identifies both the four-expert price bank and the paired breakout stream. g controls gate training. Fit **one common six-state HMM per fold** shared across all nine seed pairs and both arms. Never generate an HMM per seed or expert.

| Item | X1 inherited | X1H new | Total |
|---|---:|---:|---:|
| Selected gate records | 54 | 54 | 108 |
| C scoring-only slope records | 54 | 54 | 108 |
| Annual p20 accounts | 54 | 54 | 108 |
| Linked accounts | 18 | 18 | 36 |
| Dated daily returns | 19,728 | 19,728 | 39,456 |

Also require nine authenticated upstream packages, 27 fold/e/g cells, three selected HMM fits from nine initialization attempts, three continuous fold-specific filtering outputs segmented only at actual gaps, 10 contrast identifiers and 30 interval records. Record every fit attempt and pilot copy separately. The pilot contributes two new selected gates and two new slope records exactly once, with zero partial accounts counted. The annual counts exclude reference rechecks and fixtures. Retain the verified X1 equal-weight price benchmark from 4A/4B as contextual evidence once per upstream seed, not once per g. No additional annual accounts for it.

**Critical migration.** Define `inherited = (condition == "X1")`. The 4B rule `e == g` is wrong for 5A. Fit X1H for every e,g including equal seeds. X1 with unequal seeds is still inherited. Enforce this in lookup, immutability, pilot, receipt and replay code. Use explicit keyed joins, never array position guesses or substitutions.

## 2. Workspace, safety and provenance

Work under `<PROJECT_ROOT>/experiments/`. Find a matching authenticated Phase 5A run by protocol hash before creating a single private `gate_hierarchical_moe_phase5a_<UTC>/` with `phase5a_runner/`, `logs/`, `receipts/`, `review/` and private staging. Use umask 077. Preserve the protocol byte-for-byte, hash it and record its local absolute path. Resume an authenticated stopped run, follow an active run or reverify a complete one. No duplicate workers. Never alter earlier experiments, the main thesis or advisor materials.

### Operational boundaries

- Preserve `gate_moe_forward`, all 18 paper portfolios, MacroHFT, other jobs and system services. No API connection, account access, orders, keys, live observations, forward DB/WAL, dashboard, live logs or heartbeat contents. Permitted checks are OS service/process identity, start time, resource counters and metadata-only stat of the existing atomic heartbeat. Record the limits of these checks. Do not signal, stop, restart, repair or reconfigure other processes.
- **Hard historical stop** at 2026-01-01 00:00:00 UTC exclusive, 1767225600000 ms. Never access a 2026 quote, label, outcome or live observation, including for verification, final marks, model selection or hashing. Protocols, code and receipts dated 2026 are allowed. Use the original bounded readers for mixed sources before buffering. No full mixed-file hashes, load-then-filter, whole-file memory maps, decompression spilling past the boundary or post-boundary liquidation. Verify known bounded derived arrays and their source manifests.
- Port the working 4B resource guard and supervisor first. Protect all heavy work, verification, reports and publication. Use one numerical worker, deterministic CPU float64, one Torch/BLAS/OpenMP/NumExpr/Arrow thread, no GPU, nice +15 and idle I/O if available. For all Phase 5A runner processes use a verified existing interpreter with `-I -B`, no Python bytecode writes even during preflight, assertions enabled, private paths, no shared installs. Verify imports explicitly. No use of the prior run's writer or environment to impersonate its supervisor.
- Preserve the 4B guard limits or stricter. Poll about every two seconds. Require confirmed paper identity and heartbeat age at most three seconds, at least 2 GiB available memory, no swap activity, acceptable I/O and memory PSI, and at least 6 GiB free beyond projected needs and other job headroom. Pause only the owned low-priority process group with verified birth identity. Resume after three consecutive healthy samples. Record telemetry gaps, pauses and final state. Do not infer the health of live trades from service metadata.
- Use one durable singleton supervisor and detached worker that survive terminal closure. Check lock and process start identity. A monitor exit must not terminate the experiment. Keep a durable state journal and atomic hashes for every stage. Report a precise safety blocker if protection cannot be established. Continue safe independent work.

### Authenticate the actual final 4B run

Primary source `gate_hierarchical_moe_phase4b_20261225T084552Z`. Its public final milestone is `927410afb3addc713dba843c2ee5ee280dc77943`. Private 4B science, annual lock, forecast, model, account and archive records remain necessary. Use the amended `gate_hierarchical_moe_phase4a_20261224T143203Z` sources referenced by 4B. Resolve relocated files by verified identity.

| Reference | SHA-256 |
|---|---|
| 4B `phase4b_crossed_seed_review_small.zip` (3,946,153 bytes) | `5ae627046d491b72e875949891e6e62c5cc0d125e8a64bb9e1f6d56d9d1e4aa7` |
| 4B `PROTOCOL.md` | `cd1f4fa0808d5d5cd03ec47d8f9def6758f9be8e323335086522558494e23e0c` |
| 4B `CODE_MANIFEST.json` | `db493291dd23caa784bcf070025fd2c9999c3c34a350719d78efd521abcec5b5` |
| 4B `DESIGN_FROZEN.json` | `d92f9589fd07c25f75a79e674e5bc9cd6951b46c9736bee8865d7bfdc347baa7` |
| 4B `CONFIG_FROZEN.json` | `5565b79fb7394b02e66cfafef620bc427854619a811f4dd97eddeea0b070848a` |
| 4B `receipts/annual/ALL_VERIFIED.json` | `76f363745aa921424cbcd4f9e754452cfad24ab5cf7c73de6b0a0a776538a9cb` |
| 4B compact `numeric/canonical.npz` | `4a8781a074ce3d3c2fe471809648f2aeaf8f7395cfe7bde8df50b924339fb782` |
| 4B `review/tables/intervals.json` | `abd8e69cef1101ceb48cf076f6576c096973e7b0fd47e7438785bf86803096a3` |
| 4A amended `DESIGN_FROZEN.json` | `4b134c8a52710a0b991cc14dd549bf81a08fa2307d56073d513460f69fd96d37` |
| 4A `SCIENCE_COMPLETE.json` | `22d7f120d46affa5bc3974d34709fa374d1f5cf8e4cfc15ab6364fa6c23fbda0` |
| 4A compact review ZIP | `287fe175140c54f8f088d4e9c8008ab8472b723b9c547ff644f1d8aa2ccff3cf` |
| Phase 2 `gate_hierarchical_moe_phase2_20261221T095433Z/data/development_features.npz` | `a9c8b75542b286496b1a8a7e027aecd22f572cae8a09cbc596c9145c301befff` |

Verify actual bytes, safe paths, CRC, exact inventory, all 155 listed members and 112 runner files of the predecessor. Check all parent hash chains and the frozen split. Verify 4A amended adoption provenance and final corrected 4B support counts, RNG preservation and histories. Never rely on the preliminary continuation ZIP. The documented pre-freeze 4B bytecode incident does not change the pinned scientific inputs. Do not write into a verified tree. A missing publication alone does not justify redoing scientific work.

### Two distinct sources of X1 controls

Build an explicit source table for all 54 controls. Resolve from the verified 4B annual lock, original science maps and source commits.

- **18 matching-seed records** use the 4A tree. Use `models/fold{f}_seed{e}/X1/{arm}/selected.npz`, `forecasts/fold{f}_seed{e}/E.npz` with `p_X1_{arm}` and `w_X1_{arm}`, and `cells/fold{f}_seed{e}/accounts/X1_{arm}_p20/account.npz`.
- **36 unequal-seed records** use the final 4B tree. Original key `fold{f}_e{e}_g{g}_X1_{arm}_p20`. Verify `models/{key}/selected.npz`, `forecasts/{key}/forecast.npz`, `calibration.json` in the forecast directory and `accounts/{key}/account.npz` with corresponding commits. Do not treat `E.p_ref` or `E.w_ref` in 4B's input adapter as these predictions. Those fields always describe the diagonal.
- All conditions share each 4A B1 bank. Check `models/fold{f}_seed{e}/streams/B1/BC.npz`, timestamps, logits, probabilities, A-fit scalers, selected E1–E4 states and `E.npz` B, P_B1 and z_B1. Verify training and validation fingerprints, frozen C selection and E predictions. Reconstruct the 54 parent gates' full E forecasts and compare exactly with the corresponding source. Check all inherited ledgers, state, gap handling, daily series and extrema independently without a new full control replay. Verify exact X1 daily and extrema equality against the 4B cube. Resolve the cause of mismatches. Do not accept similar actions as exact prediction parity.

## 3. Calendar and two separate data clocks

Use the inherited Gate BTC/USDT one-minute decision clock, 100 ms historical midpoint grid and exact 4A price/L1 support mask. There is no new L1 input. Reusing the common clock retains its historical availability restrictions. Neither condition may gain extra rows. Report that limitation.

| Block | From, inclusive | To, exclusive | Use |
|---|---|---|---|
| A | 2022-01-01 | August 1 of y−1 | Existing experts and scalers. Fit HMM on A-fit only |
| B | August 1 of y−1 | November 1 of y−1 | Gate fit and validation |
| C | November 1 of y−1 | January 1 of y | Scoring calibration only |
| E | January 1 of y | January 1 of y+1 | Frozen trading and final diagnostics |

Use UTC integer ms. Split A and B separately at `cut = lo + (hi-lo)*85//100`. Earlier is fit and later is validation. Do not use any evaluation labels to construct model inputs. Enforce each fold's own boundaries. Earlier evaluation years can enter subsequent folds only under the frozen calendar.

**Clock 1, HMM and causal inputs.** Read all selected minutes in order from January 2022 to the end of the relevant E year via authenticated 4A `features/YYYY-MM.npz` and `DESIGN_FROZEN.json["feature_months"]`. Validate unique increasing exact minute keys, source freshness and prior-window validity. The 4B training adapter's August–December subset omits most A observations. It cannot supply this clock. Fit HMM parameters on every eligible minute `A_start <= t < A_cut`. No target, hit, p20, outcome-availability filter or supervised purge belongs to this unsupervised fit. Reconstruct the filter chronologically at **every eligible minute**. Never feed an HMM a concatenation of resolved hits.

**Clock 2, supervised targets.** Use the exact 4B purged split and first-hit labels. Within each fit, validation, C and E scoring interval separately, require `lo <= t` and `t + 600200 < hi` before choosing labels. A potential entry is anchored at the t+100 ms midpoint. Scan the next 6,000 100 ms slots for the first inclusive ±0.5% barrier hit. Respect gap censorship and the inherited decimal fallback. Conditional direction uses observed hits only. Upper code 1 maps to 1, lower code 2 maps to 0. Code 0 means neither barrier was hit. Keep unknown separate. Both are excluded from directional training. Join filtered probabilities by exact timestamp **after** filtering. Never gate trading on label availability. Keep E scoring locked until the entire 108-account inventory passes the annual lock. Earlier fold boundaries may not consume later outcomes.

| f | Evaluation year | B fit upper/lower | B validation upper/lower | C upper/lower | E before final year guard |
|---|---:|---:|---:|---:|---:|
| 1 | 2023 | 4,115 / 4,352 | 270 / 297 | 2,268 / 2,625 | 516,535 |
| 2 | 2024 | 1,015 / 1,198 | 647 / 639 | 1,120 / 1,201 | 506,530 |
| 3 | 2025 | 4,174 / 4,555 | 249 / 255 | 3,464 / 3,773 | 522,725 |

Verify the 2,040,251 total common eligible minutes for 2022–2025. Verify per-fold supervised labels and both class supports against the actual receipt. Independently audit at least 256 deterministic training origins per fold with the bounded reference, including difficult cases when available. Keep a train-time I/O audit. No future scoring targets in training or selection.

## 4. Six-state Gaussian HMM

### 4.1 Observations and transformations

One HMM per fold, two price emissions per minute. Choose them in advance to characterize volatility and signed displacement. Both are already represented in X1. No extra data feed, absolute price level or fitted trade signal.

1. Natural log of 30-minute volatility `log_v`. With `x_t = ln(mid_t)`, `r_t = x_t − x_(t−1)` and `v_t = max(population_sd(r_(t−29):r_t), 1e-8)`, use `ln(v_t)`. Join the verified Phase 2 raw `timestamp, log_v` arrays one-to-one to `selected_timestamp`. Cross-check the archived affine P transform against the first h column.
2. Signed ten-minute displacement `(x_t − x_(t−10))/(sqrt(10)*v_t)`. This is raw `U[:,1]` using zero-based indexing in the 4A feature dictionary.

Check samples independently against the bounded price grid. Preserve the full price history at each selected minute. No new clipping or imputation. Fit a two-column population mean and SD on the unsupervised A-fit clock. Require both finite, nonconstant and strictly positive SD. Apply these fixed transforms to all later observations, without using P, B, C or E statistics to fit them. This HMM normalization is separate from unchanged expert and gate normalization. Preserve raw and standardized emission summaries.

### 4.2 Fit rule

Let `Z` be [T,2] after scaling. A latent state k emits a diagonal Gaussian with mean row `mu[k,:]` and variance row `var[k,:]`, both arrays [6,2]. Initial probabilities `pi` have shape [6]. The transition matrix `P` has shape [6,6] with rows indexed by previous state. No supervised state assignment. Treat any time difference other than +60,000 ms as a sequence boundary after rejecting duplicates, reversed times and off-minute keys. Never estimate a transition across a gap.

Use deterministic float64 Baum–Welch EM on A-fit only. Three fixed starts per fold, r=0,1,2. The exact starting mean grids, unit variances, uniform pi and persistence probabilities are in Appendix A. No random HMM seed search. At each iteration use scaled or log-domain forward/backward recursions separately for each contiguous run. Accumulate smoothed state and adjacent-state expectations only within A-fit. Add 0.001 to every initial-state and transition expected count before row normalization. Use weighted emission means and weighted population variances floored at 0.0025 in standardized units. Do not add a different prior or sticky penalty. This fit cannot use E behavior or trading outcomes.

Score at initialization and after each update using

```text
J = [sum_t log p(z_t | earlier observations in the same contiguous run)
     + 0.001 * (sum_k log(pi_k) + sum_ij log(P_ij))] / T
```

Stop a start after three consecutive updates with absolute change in J at most 1e−6, or 100 updates. Any decrease larger than 1e−9 per row, invalid numerics, zero state mass or invalid probability is a numerical failure to diagnose. Log every attempt, final scores, masses, monotonicity checks, floor activity and stopping reasons. A finite, monotone capped iterate is eligible under the fixed budget. Explicitly label it capped. All three planned starts must have a valid result or a documented numerical resolution before proceeding. Choose highest final J, ties within 1e−10 of the maximum to the smallest start index. No discretionary replacement of an unattractive state fit.

Within each fold relabel by increasing emission mean of log volatility, then increasing signed displacement mean, then original index. Permute pi, both transition axes and emission rows together. Demonstrate unchanged likelihood and appropriately permuted posteriors. Save parameters, scalers, training membership, all starts, the chosen permutation and hashes. These are fold-specific **statistical states**. Never automatically label them bull, bear or sideways or assume matching numeric IDs across folds mean the same market conditions. Six is a prespecified design choice, not an estimated true number.

### 4.3 Forward filtering and time safety

After selection, freeze all HMM parameters. Refilter chronologically from the first A-fit row through A validation, B, C and E. Use pi at sequence starts. At other minutes propagate the preceding filtered row through P. Combine the current emission with this predictive prior and normalize.

```text
prior_t = pi on first row or after a gap, otherwise q_(t−1) @ P
u_t[k]  = log(prior_t[k]) + log NormalDiag(z_t ; mu_k, var_k)
q_t     = exp(u_t − logsumexp(u_t))
```

Each `q_t` is a row of six probabilities, shape [T,6]. At t it uses only the available observation and past inputs with parameters fixed before B. In-sample A-fit filtering is initialization and fit description only. It cannot be advertised as a deployable forecast during A-fit. Carry q and last timestamp across chunks, midnight, months and splits if continuity holds. Do not restart at B, C or E solely because the calendar changes. On a real gap restart at the next eligible observation. Flag resets and report segment lengths. No smoothing, retrospective decode, Viterbi path, future labels or full-sample posterior in any gate input. Do not assume a library posterior method is causal.

Use a compiled or efficient equivalent recurrence for long series. A pure per-row Python loop across millions of rows and many EM iterations is unnecessary. Use only locally available verified tooling or a small reviewed compiled kernel in the new workspace. No fast-math, GPU or parallel reduction. Include the kernel source and build flags in the freeze. Bound memory by accumulating sufficient statistics for each sequence or chunk with correct forward/backward bridges. Checkpoint each EM iteration and filter chunk. Save pi, P, mu, variance, selected parameters, timestamps, posterior rows, reset flags and score summaries privately. Filter once per fold, not per model. Keep q in float64 throughout. The appendix is an independent small-sample check, never a shortcut for the live-sized pipeline.

Tests must cover exact enumeration of all latent paths on a tiny sequence, stable likelihoods, gap resets, bad clocks, EM monotonicity, state permutation, identical suffix-independent prefixes under frozen parameters, chunk/resume equivalence and one-shot filtering. Compare against Appendix A on short fixtures and deterministic contiguous real prefixes. Require maximum absolute q error ≤1e−10 and row sums within 1e−12 when comparing the same parameters. Confirm all six values finite and in [0,1]. Perturbing any post-A-fit input cannot alter HMM parameters. Changing observations strictly after t cannot alter inputs, q, predictions or actions through t. Test on private copies or synthetic data, never mutate parent data.

### 4.4 State diagnostics

For each fold, split and state, report posterior mass, occupancy share, hard argmax share, signed displacement, log-volatility profile, transition matrix, fitted and observed persistence, resets, entropy, effective state count, run lengths, emission overlap and drift. Report B and C class support by posterior weight, and E support after the annual lock. Flag low masses below 1% in A-fit and a state absorbing over 95% of eligible minutes in any block. Keep all six columns and all observations even if states are redundant. Investigate genuine numerical collapse. Statistical weakness is a result, never permission to reselect K. The emissions use overlapping returns, so persistence alone cannot establish economically meaningful regimes.

## 5. Frozen experts, paired gates and trading

### 5.1 Exact parent arithmetic

The B1 input has shape [n,17], with the frozen nine base inputs followed by eight price features. The four selected expert logits Z_E and probabilities F=sigmoid(Z_E) each have shape [n,4]. Keep the order E1–E4. The breakout b is [n]. X1 has context H of shape [n,13] consisting of unchanged h0 and standardized U. No direct L1. X1H uses `column_stack((H,q))` of shape [n,19]. Keep raw q columns in [0,1] and explicitly note that the sum constraint leaves five independent coordinates. Do not separately normalize these columns, learn embeddings, multiply them into expert probabilities again or interpret coefficients as unique state effects.

Validate the unchanged B1 supervised B-fit, validation and C slice shapes, exact time keys and stored logits. Respect the amended X0 lineage. B1 uses the existing 4A feature and batch conventions. Reproduce the original 32,768-row expert batches and full matrix contiguous gate calls separately on C and full E. Slice **saved** E predictions for pilots. Do not shrink inference batches to the selected decision minutes or change floating order to obtain a pass.

New A uses Linear(19,4). New N uses Linear(19,8), tanh, Linear(8,4). Keep the 4B initial five-column, default float32 seeded original constructor, zero output layer, then convert to float64 and widen the first layer with copied first five columns and all added columns zero. Exactly reproduce the X1 start on shared columns. Do not pad a trained X1 gate or warm-start from X1. All initial gate weights are 0.25. Verify initial output, loss, shared gradients and epoch permutation digests against the corresponding 4B implementation. Architecture shapes differ, so use tolerance 1e−12 for shared arithmetic on fixtures. Keep exact parent replay parity.

The gate seed g drives initialization and epoch order using the 4B `seed_for` mapping. First eight SHA-256 digest bytes of UTF-8 `p3a|{f}|{g}|{model}|{purpose}|{epoch}` as a big-endian unsigned integer modulo 2^63. Use A or N, init, epoch 0. Use AN, order, one-based epoch for Torch randperm. No HMM-specific seed in gate RNG. No upstream e in gate RNG. Both gates match the comparator's order for each epoch, even if early stopping differs.

Train on observed B-fit hits, select on B-validation hits, with no b, regime or trade weighting. Gate logits a and weights w are [n,4]. Labels Y are [n,1]. Preserve 4B stable operations.

```text
loss   = mean(−logsumexp(log_softmax(a,dim=1) + logsigmoid((2Y−1)*Z_E), dim=1))
w      = softmax(a, dim=1)
p      = sum_j w_j F_j                 # conditional upward probability
joint  = [b*p, b*(1−p), 1−b]           # upper first, lower first, neither
```

Frozen expert outputs are detached. Preserve CPU float64 Torch, Adam lr 0.001, betas 0.9 and 0.999, epsilon 1e−8, zero weight decay, no gradient clipping, batch 512 with last short batch, 300 epochs maximum and patience 20. Select first finite epoch and then improvements only at validation loss < best − 1e−7. Reject nonfinite states. Save full histories and all RNG state, sampler state, optimization state, early-stop counters and best state. Verify unchanged experts after fits.

For X1H only fit the inherited C scoring-only slope on observed C hits with `calibrate(p,y,intercept=False,penalty=1e-4)`. Require a finite positive slope and zero intercept and disclose any inherited fallback. C never chooses a gate or changes a trade. Trade with raw p and unchanged inherited b. Check row sums, bounds, convex hull and b=0 mass [0,0,1] within 1e−12. Never generate two independently trained breakout and direction marginals to replace this computation.

### 5.2 The original p20 state machine

Port the authenticated 4B replay plus independent simulator and exact decimal fallback without changing execution semantics. Start each E year flat at wealth one. Only on the verified eligible clock and with `t+600200 < E_end` may b ≥ 0.20 pass. Call long for p ≥ 0.55 and short for p ≤ 0.45, otherwise abstain. Record the assumed-flat signal even while occupied. Only a clear flat account may submit. No same-tick re-entry, overlapping exposure, direct reversal, pyramiding or resizing. Long and short are symmetric simulated positions.

Enter at t+100 ms at the actual midpoint or cancel if unavailable. Signed quantity is side × entry wealth / entry price. Lock inclusive ±0.5% fill-relative barriers for the next 6,000 slots. Last-slot hits take priority over expiry. Exit one slot after the trigger at the actual midpoint. Preserve original gap, delayed exit, overshoot, first valid recovery, pending-order, occupancy and calendar logic. Separate observed labels, realized outcomes and exit reasons. No invented quote, favorable deletion, artificial liquidation or 2026 quote. A missing midnight price is recoverable only from proven flat cash. Never silently zero a held gap. No costs, funding or added slippage.

Independently verify exact decisions and discrete state paths, fill timing, stays, quantities, returns, gross ledger, daily chain, terminal wealth, intraday extrema and turnover with the original 2e−10 absolute economic tolerance. Investigate any floating error that changes a decision. A genuine unresolved balance, exposure, calendar or parity issue blocks scientific acceptance.

## 6. Expert complementarity audit

This is required even if the primary result is inconclusive. The aim is to identify **where routing has room to change a trade and whether the identity of the more useful expert is predictable**. Do not add a new trading arm to answer this.

### 6.1 What a gate could change

On matched time-eligible E origins use F, b and both weight vectors for the same f,e,g,arm. Let `lo=min_j F_j`, `hi=max_j F_j`, `spread=hi−lo` and `TV=0.5*sum_j |wH_j−w0_j|`. For any two mixtures of this same bank,

```text
|pH − p0| ≤ spread × TV ≤ spread.
```

Assert the first bound within 1e−12. Report distributions of spread, TV, their product and the observed absolute change in p. A gate can move weights dramatically while the mixture barely moves. Also compute exact action reachability. Among b ≥ 0.20 origins the convex hull permits two or more different assumed-flat actions exactly when

```text
(lo <= 0.45 and hi > 0.45) or (lo < 0.55 and hi >= 0.55).
```

Count all time-eligible minutes, p20 passes, passes allowing an action change and passes allowing both long and short. Report all four denominators by fold and upstream package, then summarize over unique packages. This is a closed-simplex upper bound for any convex weights. A finite dense softmax generally cannot reach a boundary that requires all mass on one expert. Report threshold-only cases separately. Then report actual changed calls between each pair of matched gates, changes divided by reachable origins and resulting actual state-dependent fill differences. Allow zero denominator as undefined. Audit equality cases caused by floating order at the exact threshold separately, without changing replay. Never infer a cap on P&L or later trade differences from this one-minute bound.

### 6.2 Useful differences by state

- Use each unique bank exactly once per fold and e, irrespective of how often the same arrays appear across g, X and arm. Nine banks × six expert pairs = 54 pooled bank/pair records before stratification. Show raw forecast distributions, pairwise correlation, disagreement about 0.5, action disagreement at 0.45/0.55, tie counts, absolute differences and double errors. Distinguish shared-label residual correlation from forecast correlation. A common binary target can make two residual series very similar.
- As a source check, reproduce 4B's X1 unweighted means across the 54 distinct fold, bank and expert-pair rows on observed E hits. They round to 0.9754 for forecast correlation and 6.20% for disagreement using the original strict p > 0.5 convention. These are descriptive controls. They do not measure entry changes.
- On observed directional hits, report raw log loss and Brier score per expert, the equal mixture and gates. Log loss uses the frozen 4B 1e−12 clipping convention for scoring only. Separate all hits, each upstream p20 screen and the common p20 intersection across all three upstream seeds. Keep support and censoring counts. Compare individual forecasts with the **probability** mean of all four and leave-one-expert-out probability means. Positive `loss(without j) − loss(all)` means j helped the equal mixture. These diagnostics require no training or annual replay.
- For each state, on the same eligible rows weight the metric by q_tk and divide by Σq_tk. Report mass, weighted upper/lower counts, Kish size `(Σq)^2/Σ(q²)`, unique days, active days with daily mass ≥1 and support by fold. Kish size is a weight concentration statistic, not an independence correction. Define a supported ranking cell as mass ≥100, Kish size ≥100, both classes' mass ≥20 and at least 10 active UTC days. Apply consistently and disclose all sparse cells. These thresholds label diagnostics only. Do not suppress a model or change sample eligibility because a cell is sparse.
- **Pre-E test of complementarity.** Before the first new replay in each fold, rank the four experts separately for each f,e,state by B-validation weighted conditional log loss on all observed hits. Save the full ranking, support and exact hash. Resolve exact ties by E1 to E4. Freeze the same equal-mixture benchmark everywhere. For unsupported B-validation states predeclare equal weights. On E measure the preselected expert's weighted loss minus equal-mixture loss on the same state and report rank stability, reversals, coverage, disagreement-only performance and leave-one-expert-out benefits. Report unsupported and non-evaluable cells separately. Show descriptive E rankings only after scoring unlock. No hindsight choice gets a trading path. This is exploratory since B-validation also serves checkpoint selection.
- Optionally show the per-hit hindsight lower bound on log loss using hi on observed upper hits and lo on observed lower hits. Label it unachievable and keep it out of the strategy comparison. A large hindsight advantage can exist even if no causal gate can identify the winner.
- Show a state-by-expert heatmap by fold with support flags. Do not pool state number 3 across folds as though it had a fixed economic meaning. Inspect gate weights, entropy, effective experts, selection epochs and gradient histories. Does the trained gate put more weight on experts with a previously observed advantage, and does that advantage survive into E?

### 6.3 Prediction and trading diagnostics

Reproduce the 4B calibration and score tables for raw and adjusted direction, joint and breakout forecasts as applicable. Include log loss, Brier score, precision, recall, F1, accuracy, coverage, ties, reliability, gap counts and observations per screen. For direction use observed hits, for joint outcomes include observed neither. Calibration is supplementary.

Within identical f,e,g compare X1H versus X1 separately for A and N, then N versus A inside each condition. Match on exact UTC entry time and side with mutually exclusive accounting for shared, opposite and unique fills. Reconcile calls, vetoes, gap recovery, cancellations, occupied/pending cases, exposure, replacements, exit reasons and timeouts. Report gross log-wealth components by exit reason separately from Sharpe. Show every year separately and examine whether the 2024 and 2025 patterns from the predecessor persist. Do not select models or thresholds from these patterns.

## 7. Economic metrics and statistical registry

For each annual account and each linked 2023–2025 path, compute the four primary trading metrics.

1. Gross compounded return = product of (1 + daily return) minus one.
2. Annualized Sharpe = √365 times the mean of daily simple marked returns divided by sample SD with ddof 1. Zero risk-free rate. A constant series has undefined Sharpe.
3. Maximum drawdown as a positive loss fraction on fine-grid marked equity, assigning the correct opening capital and carrying peaks across years. Use the genuine annual extrema and within-year drawdowns as in 4B. Never substitute midnight drawdown.
4. Turnover = sum of absolute changes in unit positions, two per completed round trip.

Include idle days and leap day. Link daily series before Sharpe. Do not average annual Sharpes. Validate all 1,096 UTC dates, 365 + 366 + 365, and explicit labels. Preserve private daily cube with axes `[UTC date, e, g, X1/X1H, A/N]`, float64 shape [1096,3,3,2,2], increasing seeds. Keep annual extrema [3,3,3,2,2,5] with final axis low, high, terminal, worst intraday drawdown, turnover. Link first, then average the resulting path metrics across seed pairs.

### Exactly 10 registered contrasts and 30 intervals

Compute per pair with each letter denoting that configuration's own linked Sharpe.

| Prefix | Formula | Question |
|---|---|---|
| DH | N(X1H) − A(X1H) | Does nonlinear gating outperform affine in the presence of regimes? |
| D0 | N(X1) − A(X1) | What was the original price-only gap? |
| GN | N(X1H) − N(X1) | Did the neural gate improve? |
| GA | A(X1H) − A(X1) | Did the affine gate improve? |
| I | DH − D0 = GN − GA | Did HMM context change the relative gap? |

Apply each prefix to `_all` (equal mean over nine e,g pairs) and `_off` (six pairs with e ≠ g). All nine X1H pairings are new. Off-diagonal is a predefined sensitivity to matched seed values and prior Phase 4B reporting. The single primary is `DH_all` using seven-day blocks. All other comparisons and alternative widths are secondary. No model selection by the best subset. Report all 3×3 matrices, year-specific, leave-one-year-out and leave-one-e/g-out point estimates with counts, without changing the registered interval family.

Use 5,000 paired moving-block bootstrap draws each for L=7,3,14 days. Reset NumPy `default_rng(20261219)` per L. In each of 50 batches of 100 draws visit 2023, 2024, 2025 in order. For each year of length n draw `rng.integers(0,n-L+1,size=(100,(n+L-1)//L))`. Expand to contiguous blocks without wrapping across years, truncate back to n and concatenate year samples. Use identical dates for every account. Recompute linked Sharpe for each path and each draw, then the paired contrasts. Use linear 2.5% and 97.5% quantiles. If a necessary Sharpe is undefined, that draw's contrast is undefined. Retain the count, show conditional intervals on the finite values, no redraw, no replacing missing with zero, no dropping an arm or pair. Undefined point or empty interval must be explicit. State these are pointwise intervals on shared history with fixed fits. They do not sample future model initializations.

**Positive control before any new real fit.** From the 54 authenticated X1 controls alone reproduce the 4B `D1_off` measure, here `D0_off`, using actual dates without invented X1H data. Check it again in the complete cube. Match point, limits to absolute 1e−10 and counts exactly.

| Block days | Estimate | Lower | Upper | Valid draws |
|---:|---:|---:|---:|---:|
| 7 | −0.09976192177498784 | −0.26998131422408644 | 0.06060255098440218 | 5,000 |
| 3 | −0.09976192177498784 | −0.26095558866443935 | 0.061958200131458835 | 5,000 |
| 14 | −0.09976192177498784 | −0.27890115383495473 | 0.04977474018745381 | 5,000 |

### How to interpret the conclusions

Report DH, GN, GA and I separately with magnitudes, uncertainty, drawdown and turnover. A neural win after adding the HMM is different from a neural improvement over its own baseline. A positive interaction can result from a falling affine comparator. Neither improved classification nor a high gross return establishes the registered thesis claim. Do not generalize a gap against affine alone into superiority over every individual strategy. Treat equality of paths or negative results as valid outcomes. Highlight concentration in one upstream seed, gate seed, fitted state or year.

## 8. Implementation, connected verification and launch

Start from the **completed** 4B `phase4b_runner` implementation. Inspect the authenticated `launch.sh`, `supervisor4b.py`, `worker4b.py`, `guard4b.py`, `scheduler4b.py`, `handlers4b.py`, `stageplan.py`, `context4b.py`, `receipt4b.py`, `model_stage4b.py`, `account_stage4b.py`, `annual_lock4b.py`, `score_stage4b.py` and downstream handlers. Reuse tested numerical functions. Port in a new namespace with separately audited roots. Port the 4B guard's safety checks to 5A and keep the original paper service identifier. Do not run parent launchers. Never supply fake guard variables.

Update all inherited counts and eligibility rules, condition parsers including `X[12]` regexes, feature widths, seed routing, source folders, epoch state, score lock, calibration, statistical names, fixture markers, root-name checks, launch targets, report titles and offline verification. Search for stale 4B dependencies. Keep deliberately pinned source IDs read-only. Distinguish the role of the parent X1 key used to load H and B1 from the new X1H key. Do not allow the old X2 condition to alias X1H.

Use one connected scheduler. The same resume command must run every remaining step. A test-only launcher and a detached process with no downstream handlers are insufficient. Stage receipts must prove work from actual artifact bytes. No recursive rehearsal. No fabricated progress.

1. **Preflight and inherited evidence.** Verify inputs and protected operations. Revalidate exact inherited X1 model and account state for all 54 keys, the 4B X1 control, timestamp joins, feature support, old RNG and original A/B/C/E masks. Confirm 18 diagonal plus 36 unequal-seed controls, separately verifying both physical sources. Record the input map. Report any mismatch at the first key and time.
2. **Connected synthetic rehearsal.** Unit tests plus one isolated `execute_fixture` through all real numerical, scheduler, persistence, analysis, LaTeX, package and offline verification paths. Use a disposable local remote for Git. Omit only the rehearsal's recursive self-call. Fixture dimensions or iteration counts may be small. Use nonconstant synthetic outcomes and independently known expected fixture results. The production-only 4B control values must remain mandatory in production. Keep fixture and production markers disjoint. Test clock gaps, no future influence, state permutation, B1 and gate signatures, changed role for equal seeds, immutable selection, shape errors, p=0.45/0.55 and b=0.20 boundaries, label vs trigger, delayed exits, year guards, leap day, zero-variance handling, cross-year DD, bootstrap signs, changed digest, crash, resume and publication failure.
3. **Design freeze.** Seal all protocol, code, tests, launcher, optional compiled kernel sources/build, interpreter, library versions, input commitments, HMM grids, tolerances, schedule, diagnostics, publication rules and statistics into hashes and `DESIGN_FROZEN.json` before any actual HMM or gate fit. No imports generating bytecode, including tests and the staged inspection step. Verify on every resume. Preserve old versions on any necessary correction, seal a reasoned successor before using it, reverify affected dependencies and never change choices in response to returns.
4. **Real pilot.** Use fold 1. Fit and freeze its HMM, verify filtering on real chronological prefixes and produce complete B/C/E context hashes. Seal the fold-1 B-validation rankings for the three banks using only B-validation labels and causal features before pilot trading. Use e=42,g=43 to test actual unequal-seed retrieval. Fit the two new X1H gates and scoring slopes on actual permitted B/C slices. Compute complete E forecasts before slicing. Replay all four policies over the first seven complete UTC days of 2023 with the true full-year guard. If needed, extend all together to a common flat, no-pending observed boundary. Preserve the final midnight convention. Check the two X1 paths against their true 4B prefixes, and new accounts against the independent simulator. Include a separate diagonal-source prefix check or the verified equivalent from preflight. Use sealed disposable copies to interrupt and resume one EM fit, a filter chunk, a neural fit and a replay, comparing final predictions, states, histories, ledgers and daily series against uninterrupted references. Reject corrupt and stale receipts. Never use pilot E results for selection.
5. **Production without another instruction.** Seal pilot and `CONFIG_FROZEN.json` receipts and adopt the verified fold-1 HMM and two pilot fits/forecasts once. Rebuild the pilot accounts from actual year start. Finish the other two fold HMM fits and all 27 cells in deterministic order. Seal each remaining fold's B-validation rankings before its first new replay. The code used to rank experts must have no access to E labels or replay outcomes. Commit all 54 new gates, slopes and full annual accounts, including e=g. No rerun of already verified production work. Reconcile all 108 keys before opening E scoring. Verify the earlier B-validation ranking seals before scoring, then complete every diagnostic, report, independent archive check and publication.
6. **Recovery.** Temp, fsync, atomic rename, artifact hash and receipt last. Bind run, source, fold, e,g, condition, arm, stage, clock, scaler, HMM parameter and posterior hashes, forecast, gate, execution and configuration as applicable. Maintain owned checkpoints for EM, filters and every gate epoch. Allow restart of just an interrupted uncommitted account at its year start. Preserve incomplete remnants separately. Never silently overwrite a committed mismatch. A publication or report failure cannot require rerunning verified fits.
7. **Monitoring.** Send the actual absolute workspace path, supervisor and worker PID with start identities, current stage, completed and remaining work, guard status and verified monitoring commands once available. Update measured HMM iterations/time, fit and replay rates, pauses and ETA with assumptions. Track the work until completion. If a session ends, persist exact recovery state and leave any legitimate protected supervisor running. For a genuine blocker identify the command, failing file, key, assertion, last verified receipt, safe next action and remaining work. Resolve implementation defects within scope without another signoff.

Support and test these commands from the real run root. Status and inspection must be read-only. Keep logs readable and reserve process control for the guarded supervisor.

```bash
bash phase5a_runner/launch.sh status
tail -n 40 logs/progress.log
tail -n 12 logs/health.jsonl
bash phase5a_runner/launch.sh inspect --fold 1 --bank-seed 42 --gate-seed 43 --condition X1H --arm N --event entry --last 10
bash phase5a_runner/launch.sh verify
```

Support `resume` and `publish-only` with separate, dependency-safe behavior. The historical inspector must also accept a UTC timestamp or an abstention/blocked filter and show the two emissions, reset, six q values, four expert predictions, both matched gate weights and directional probabilities, b, joint mass, accessible actions, state, submitted action, fill, exit reason and return if available. Keep individual traces private.

## 9. Reporting, publication and acceptance

### Review deliverables

Build results from saved machine-readable tables. Produce `review/REPORT.md`, `review/thesis/phase5a.tex` as an includable section, a standalone wrapper and `review/thesis/phase5a.pdf` compiled without shell escape. Inspect pages for overflow, clipping, unresolved references and sign/unit errors. Include a plain-language executive conclusion and thesis-ready explanation with equations, chronology, methods, controls, missingness, state uncertainty and limitations. Do not edit the main thesis or earlier advisor materials.

Required figures include the information flow with separate HMM and four-weight gate, state profiles and transition matrices by fold, uncertainty and occupancy, expert performance by state with support flags, the fraction of tradable minutes when any weights could alter the call, training stability, all nine paired Sharpe gaps and component changes, bootstrap intervals, annual risk and local linked wealth/drawdown plots. Report both gross outcomes and absolute changes. Explain the limited number of market years, overlapping labels, repeated development history, gross pricing and model-selection limitations. Avoid claiming market-state causality from annual variation alone.

Create `phase5a_regime_gate_review_small.zip` at the private run root. Target under 10 MiB. Include the protocol, compact source, tests, frozen configuration, provenance, summaries of HMM starts, trained HMM parameter summaries, checks, histories and diagnostics, all tables, report, TeX, figures, PDF, labeled compact daily cube and annual extrema, data dictionary and independent offline verifier. Preserve the full local checkpoints, minute posteriors, ledgers and logs outside the ZIP. Exclude raw prices, live material, credentials and row-level orders. No automatic external submission of this review file.

Verify safety, sorted manifest of paths, sizes and SHA-256 for all other members, CRC and clean extraction. In a separate network-isolated directory with no access to the project, recompute all four linked metrics, 10 contrasts and 30 intervals, counts, reachability and matching aggregates from saved sufficient statistics, with a different calculation from the primary reducers. Rebuild TeX. State what cannot be independently checked without private raw data, ledgers and checkpoints. Compress outputs if necessary without deleting required evidence. Never create a circular hash or include the final ZIP in itself.

### Authorized sanitized GitHub publication

The accompanying launch message authorizes reviewed Phase 5A text exports only to `https://github.com/vertico-defi/btc-regime-moe.git` via HTTPS on `main`. Use the existing `AGENTS.md` and `thesis/publication/README.md` in a clean isolated checkout of current main. Preserve dirty worktrees, prior exports and all unrelated work. Never change workflows, credentials or repository visibility, force-push, initialize Git in TradingUni, bypass ignore rules or stage broadly.

Publish three coherent milestones under `thesis/gate_hierarchical_moe/phase5a/<run_id>/{implementation,pilot,final_results}/`. Mark the first two incomplete. Export sanitized code, tests, protocol, runbook, approved aggregate counts and tables, results narrative, thesis LaTeX and aggregate-only figure sources. Include `EXPORT_MANIFEST.json` with source/export SHA-256 hashes, exclusions and sanitization. Count and check the manifest separately. No individual account records, raw data, historical or live time series, minute features, model parameters or checkpoints, private paths, operational logs, credentials, PDF, binary figures, ZIPs or other private files. Review generated content too.

Use a JSON allowlist of exact checkout-relative files and the documented scoped publisher. Confirm the current interface before use. From the isolated checkout the expected pattern is

```bash
python3 -B thesis/publication/publish.py --checkout "$CHECKOUT" --allowlist "$ALLOWLIST" --dry-run
python3 -B thesis/publication/publish.py --checkout "$CHECKOUT" --allowlist "$ALLOWLIST" --message "Publish Gate MoE Phase 5A regime gate milestone"
```

Independently fetch main and verify commit identities, parents, path scope, exact inventory, export hashes and Git objects from each file's own bytes using `git hash-object --stdin`. Verify reachability if main advances. Preserve immutable snapshots, allowlists and actual errors for safe retry. Publication failure must never block ongoing science or archive work. Resume publication only via the established workflow. Do not publish a prior phase to recover this one.

### Completion standard

- `SCIENCE_COMPLETE.json` binds validated sources, clocks, guards, freeze, tests, fit/selection records, pilot, recovery, counts, C slopes, all 108 annual paths, 36 linked paths, 39,456 dated returns, diagnostics, 10 contrasts, 30 intervals and compiled reporting.
- `ARCHIVE_VERIFIED.json` binds final ZIP name, absolute path, byte size, SHA-256, member hashes, independent offline results, extraction, CRC and TeX verification.
- `GITHUB_VERIFIED.json` binds all three verified milestones, paths, reviewed content hashes and remote commits.
- `PHASE5A_COMPLETE.json` binds hashes of all three validated receipts and final service-protection evidence. Verify the dependencies from disk. No unresolved integrity failure.

Report `PHASE5A_COMPLETE` only when all checks pass. Use `SCIENCE_COMPLETE_PUBLICATION_PENDING` only if science and archive are verified and publication alone remains. Otherwise state the actual status. A process exit code, synthetic test, launch, successful internal step or favorable result cannot replace the receipts.

In the final answer give the primary interval, absolute changes and interaction, all configurations' four economic metrics, year/seed sensitivity, state support, decision room, conditional expert rankings and observed stability, trade timing, runtime and safety checks, evidence counts, review and thesis paths, ZIP details, verified GitHub links and actual inspection commands. Recommend the next research step separately. Launch no further phase.

## 10. Decision about similar experts after 5A

The following is guidance for the report. It is not authorization to train new experts.

- If weights vary but probability spread rarely reaches an action threshold, the immediate bottleneck is the available forecasts. A sparse gate cannot change the convex hull of a fixed probability bank. Prioritize complementary experts.
- If there is room to change actions and the best expert differs across well-supported states with stable validation-to-E differences, propose a small test of soft regime specialization with shrinkage toward a global expert. Keep a matched all-condition baseline, hard routing and posterior weighting as controls. Never splice disconnected windows.
- If disagreement is frequent but state winners reverse out of sample, avoid interpreting disagreement as skill. Diagnose state stability, data support, gate overfit and the conditional-direction objective before scaling.
- For a future economically structured bank, compare a learnable trend rule using signed momentum with nonnegative response strength, a learnable reversion rule using negative standardized displacement and causal reversal confirmation, and only then other economically distinct views. Preserve neutrality as a legitimate fit. Include standalone expert quality, equal mixture and leave-one-out value. Different random seeds or a target weight balance alone cannot demonstrate specialization. No artificial sign flips or forced diversity at the expense of forecasting quality.

## Appendix A. Numerical reference for verification

This is ordinary source text for inspection and adaptation. Run it on isolated test fixtures under the guard. Use float64 arrays. Supply only standardized A-fit observations to `em_step`. Use the exact same initial parameters to test the optimized kernel. `forward` returns filtered state weights, per-row log prediction densities and reset flags. The example initializes at the first provided row. A production continuation across a contiguous chunk must restore the previous filtered posterior. Validate callers, input provenance, row axes, probability simplex and timestamps separately. The contrast helper accepts linked Sharpe tensors with the last four axes ordered e, g, X1/X1H, A/N.

```python
"""NumPy reference, CPU float64. No files or launcher. Use on small fixtures.
Parameters theta = (initial, transition, mean, variance). Rows are time.
Timestamp unit is UTC milliseconds. Inputs z are already standardized.
"""
import numpy as np

def init(r):
    # State order for initialization only, sorted again after selection.
    grid = ([(v,m) for v in (-.7,.7) for m in (-1.,0.,1.)],
            [(v,m) for v in (-1.,0.,1.) for m in (-.7,.7)],
            [(v,m) for v in (-.5,.5) for m in (-1.25,0.,1.25)])
    stay = (.93,.93,.75)[r]
    P = np.full((6,6), (1.-stay)/5.)
    np.fill_diagonal(P,stay)
    return np.full(6,1./6),P,np.array(grid[r]),np.ones((6,2))

def forward(t,z,theta):
    # Fresh sequence(s). Do not restart at a storage boundary in production.
    pi,P,mu,var = theta
    t,z = np.asarray(t),np.asarray(z,dtype=np.float64)
    if (t.dtype!=np.int64 or t.ndim!=1 or not t.size or
        z.shape!=(len(t),2) or not np.isfinite(z).all() or
        np.any(t%60000) or np.any(np.diff(t)<=0)):
        raise ValueError("invalid input clock or values")
    if (pi.shape!=(6,) or P.shape!=(6,6) or mu.shape!=(6,2) or
        var.shape!=(6,2) or not all(np.isfinite(a).all() for a in theta)
        or np.any(var<=0) or np.any(P<=0) or np.any(pi<=0)
        or abs(pi.sum()-1)>1e-12 or np.max(abs(P.sum(1)-1))>1e-12):
        raise ValueError("invalid parameters")
    reset = np.r_[True,np.diff(t)!=60000]
    ell = -.5*(np.log(2*np.pi*var)+(z[:,None,:]-mu)**2/var).sum(2)
    q = np.empty_like(ell)
    scores = np.empty(len(t))
    for i in range(len(t)):
        prior = pi if reset[i] else q[i-1] @ P
        u = np.log(prior)+ell[i]
        m = u.max()
        a = np.exp(u-m)
        c = a.sum()
        scores[i] = m+np.log(c)
        q[i] = a/c
    if not np.isfinite(scores).all() or np.max(abs(q.sum(1)-1))>1e-12:
        raise ArithmeticError("invalid filter")
    return q, scores, reset

def em_step(t,z,theta):
    # Training block only. Smoothed values must never be gate inputs.
    _,P,_,_ = theta
    q,_,reset = forward(t,z,theta)
    g = q.copy()
    counts = np.zeros((6,6))
    for i in range(len(t)-2,-1,-1):
        if reset[i+1]:
            continue
        joint = q[i,:,None]*P*(g[i+1]/(q[i]@P))[None,:]
        joint /= joint.sum()
        g[i] = joint.sum(1)
        counts += joint
    mass = g.sum(0)
    if np.min(mass)<=0:
        raise ArithmeticError("zero state mass")
    pi = g[reset].sum(0)+.001
    C = counts+.001
    mean = (g.T@z)/mass[:,None]
    var = np.array([g[:,j]@((z-mean[j])**2)/mass[j] for j in range(6)])
    return pi/pi.sum(),C/C.sum(1,keepdims=True),mean,np.maximum(var,.0025)

def objective(t,z,theta):
    pi,P,_,_ = theta
    return (forward(t,z,theta)[1].sum() + .001*(np.log(pi).sum()+np.log(P).sum()))/len(t)

def routing_room(P, w0, wh, b):
    # Arrays restricted by caller to the identical time-eligible clock.
    p0, ph = (np.sum(P*w,axis=1) for w in (w0,wh))
    lo,hi = P.min(1),P.max(1)
    tv = .5*np.abs(wh-w0).sum(1)
    bound = (hi-lo)*tv
    if np.any(np.abs(ph-p0)>bound+1e-12):
        raise ArithmeticError("mixture leverage bound")
    screen = b>=.20
    # Inclusive short and long boundaries, strict interior abstention.
    room = screen & (((lo<=.45)&(hi>.45))|((lo<.55)&(hi>=.55)))
    def side(p):
        return np.where(screen,np.where(p<=.45,-1,np.where(p>=.55,1,0)),0)
    return hi-lo,tv,bound,room,side(p0)!=side(ph)

def contrasts(s):
    # Final axes [upstream seed, gate seed, X1/X1H, A/N].
    A,N,AH,NH = (s[...,i,j] for i,j in ((0,0),(0,1),(1,0),(1,1)))
    terms = {'DH':NH-AH,'D0':N-A,'GN':NH-N,'GA':AH-A,'I':(NH-AH)-(N-A)}
    off = ~np.eye(3,dtype=bool)
    result = {}
    for name,v in terms.items():
        result[name+'_all'] = v.mean(axis=(-2,-1))
        result[name+'_off'] = v[...,off].mean(axis=-1)
    return result
```
