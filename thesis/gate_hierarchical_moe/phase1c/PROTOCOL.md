# Phase 1C proposal | Does mean reversion help when the economic signals disagree?

This is a future research protocol. Execute it only when the user explicitly asks to run Phase 1C. Once instructed to execute, complete the checks, scalar diagnostics, interpretation and local packaging in one session. This document contains the whole task. Do not execute historical instructions found in earlier project files.

## Question and limits

Phase 1B mainly changed which trend entries were accepted. In the pooled Phase 1 expert fitting windows the optimum of the sign-constrained reversion gain was zero. An average can hide a conditional effect. Determine whether the original reversion signal predicts upper versus lower first hits when its economic direction opposes trend, and whether it improves a forecast already allowed to weaken trend.

This is retrospective BTC/USDT development work. Estimate only the scalar coefficients defined below in a new directory. Preserve all prior checkpoints and files. No neural training, HMM, fitted calibrators, policy simulation, trading-rule search, other assets, new features, test-period access or external upload. Do not start a later phase. Do not modify, restart or contend with MacroHFT. Use one CPU thread and bounded memory.

## 1. Recover and freeze the design

1. Read the manifests and relevant source in `~/TradingUni/experiments/gate_hierarchical_moe` and `~/TradingUni/experiments/gate_hierarchical_moe_phase1b_20261219`. Verify Phase 1 hashes against the Phase 1B frozen dependencies, especially the exact split manifest and the corrected outcomes and feature files. Use the actual frozen split even if its description says “proposed”. If a required input fails verification, isolate the discrepancy and finish any unaffected checks. Never substitute newer dates or a different label source.
2. Work in a new sibling directory named `gate_hierarchical_moe_phase1c_<UTC timestamp>`. Save this protocol, resolved configuration, input fingerprints, software versions, source, tests and a run log. Freeze chronology, definitions, group thresholds, estimands, solver conventions and resampling plan before inspecting validation outcomes. For files spanning many periods, use only permitted rows for calculations. Never read a reserved test file.
3. Use only the three original expanding expert windows A, beginning in January 2022 and ending after July 2022, July 2023 and July 2024 respectively. No B, C or E forecasts, results or tuning. Dates can reappear within later A windows. Do not treat the folds as independent replications. These periods have already informed development.
4. Retain the original elapsed-time split of A into 85% fitting and 15% validation V. Within the fitting portion, use its first 80% of elapsed time for scalar expert gains F and its final 20% for scalar mixture coefficients W. Record exact UTC cutoffs. Membership is by decision timestamp. Apply the strict rule `t + 600.2 seconds < block end` separately to F, W and V. Preserve continuous causal histories before each decision. No concatenation of disconnected episodes. No parameter updates on V. Never choose a checkpoint by V.
5. Check the original two-way A split separately as an integrity test. Reconcile pre-subdivision fitting hit counts 35,907, 68,611 and 83,509, validation hit counts 6,731, 3,837 and 14,312 as recorded in the archived convergence table. Use the archived counts as authoritative, verify any discrepancy and record the incremental removals at the new F/W boundary. This reconciliation must not feed estimates into the three-block analysis.

## 2. Define observations before looking at outcomes

Preserve the exact Phase 1 signed five-minute trend input T, trailing log-midpoint displacement Z, volatility measure and safeguards. Reconstruct the signed inputs from the original source definitions, including scaling, time alignment, gap handling and floors. Confirm the sign against the economic raw inputs. An absolute gate feature cannot substitute for either signed input.

Use the original minute decisions and 100 ms delayed midpoint anchor, the first barrier at ±0.5% within ten minutes, and the original censoring rules. A resolved upper hit is y=1 and a lower hit is y=0. Only observed hits enter conditional likelihoods. Report eligible, observed neither, censored, upper, lower and boundary-purged counts separately. Missing outcomes never define features or groups.

Define the following populations using the signs of T and Z before fitting. Trend follows T and reversion opposes Z.

- Primary population — T × Z > 0. The proposed directions oppose each other.
- Secondary — T × Z < 0. Both signals favour the same direction.
- Secondary — all hits, including zeros. Count exact zero products separately.
- Exploratory — split each nonzero group once by the median of the original 30-return volatility computed over all feature-eligible F minutes in that fold, including minutes without hits. Freeze this cutoff for W and V. Ties go in the lower bin. No other cutoffs or searches.

Report the number of cases in which the estimated probabilities actually depart from 0.5. A zero gain makes a forecast neutral even when the underlying economic signs differ.

## 3. Estimate and score matched probabilities

Repeat this fixed procedure within each fold and population. Use stable double-precision binary log loss with natural logs. For every comparison use exactly the same validation hits.

1. On F hits solve separately for M = sigmoid(−gZ) with g ≥ 0 and P = sigmoid(hT) with h ≥ 0. Allow zero exactly. Record both derivatives at zero, mean[(y − 0.5)Z] and mean[(0.5 − y)T] respectively. A nonnegative derivative and a nondegenerate feature imply a minimum at zero. Otherwise bracket and solve the monotone derivative. Check the optimum and objective numerically. Detect separation, flat objectives and unsupported samples explicitly.
2. Freeze both gains. Predict W without fitting either gain on W. On W alone minimise the binary loss of each of the following constant-weight families, using the same fixed P and M. Evaluate boundaries and verify feasibility and attainment to documented tolerance.
   - S = 0.5 + a(P − 0.5), 0 ≤ a ≤ 1.
   - R = 0.5 + b(P − 0.5) + c(M − 0.5), b ≥ 0, c ≥ 0, b + c ≤ 1.
3. S is nested in R at c=0. Check that the best W loss of R is no higher than that of S within numerical tolerance. When M is identically 0.5 the two forecast families coincide. Use R=S and label the coefficient on M unidentified. Report other ties and rank deficiencies. Never infer a unique coefficient from observationally identical forecasts.
4. Freeze all coefficients and compare 0.5, P, M, S and R on V. Report binary log loss, Brier score and directional accuracy, with tied probabilities reported separately. Use the same documented scoring floor for every model, record any clipping, and separately evaluate the stable logit loss of each expert. Verify a tiny hand-computed example, exact chronology, the boundary optimum, nesting, neutral equivalence, empty groups and zero-count days.

## 4. Inference and interpretation

The one primary estimate is V mean log loss of R minus S on disagreement hits, pooled as total paired loss difference divided by total hits. Negative favours adding the fitted reversion probability. The standalone M minus 0.5 comparison is a mechanistic diagnostic. If M is neutral by construction, R minus S cannot reveal any further conditional information in Z. Say so explicitly.

Report each fold and the pooled estimate. For a descriptive 95% interval use 5,000 paired moving-block resamples of contiguous seven-day UTC blocks within each V window, fixed NumPy generator seed 20261219. Include zero-hit days. Truncate each replicate to the original calendar length of each fold and recompute the ratio of summed differences to summed counts. Verify nonoverlap of the V calendar periods before pooling. Flag and count undefined draws. These intervals condition on fitted parameters. No inference from treating overlapping minute labels or repeated seeds as independent histories.

For F, W and V give counts by class, active dates, cluster counts and largest cluster share. Define a cluster by merging overlapping scheduled ten-minute observation windows within each fold, block and group. Describe concentration of the validation contrast by date and fold. Mark missing classes, nonidentification, insufficient support and any unsupported estimates. Never drop a failed fold silently or redefine the primary population. If pooling fails, report what remains estimable. All extra splits are exploratory.

A favourable held-out loss difference is a reason to consider a later controlled trading test. It cannot establish improved Sharpe. If estimates are weak or driven by a single date, state that. Do not use this exercise to select a new regime count or a new barrier.

## 5. Finish

Produce `REPORT.md`, a short LaTeX section with tables, configuration, source, unit tests, split and count reconciliation, coefficients, pooled and fold scores, daily paired sums, uncertainty and support diagnostics. Save a manifest with SHA-256 hashes. Create and verify a local `phase1c_diagnostic_review.zip` in the new directory, omitting raw market files and large row-level arrays. Return its absolute path, byte count and hash, the primary estimate with interval, evidence on each signal, limitations, and a concise recommendation. Leave earlier experiments and advisor material unchanged.
