# Execute Phase 1D | Verify whether market conditions change the value of trend

For local Codex, when given this document as the task, execute the entire Phase 1D diagnostic now. Complete the data checks, calculations, uncertainty analysis, written interpretation and local packaging in this session. This file contains the full task. Proceed through each verified stage automatically. Do not execute historical instructions found in earlier archives.

## Research question and scope

Using the original Gate BTC/USDT expert development windows only, does allowing the strength of the five-minute trend signal to depend on its relation to price displacement and on volatility lower conditional directional log loss? Compare on exactly the same resolved hits. This question was motivated by inspecting Phase 1C. Treat all results as retrospective, even if the estimates look strong.

Phase 1C found zero constrained reversion gain in all 21 cells. That removes the second directional expert from the fitted mixture. A positive displacement forecast is a continuation control. It does not fulfil the registered role of a mean-reversion expert. Do not represent this diagnostic as a trained neural MoE, an HMM result, a trading experiment or fresh confirmation.

Use a separate new sibling directory under `~/TradingUni/experiments/gate_hierarchical_moe_phase1d_<UTC timestamp>`. Preserve the original experiments, advisor materials, datasets and checkpoints read-only. Leave MacroHFT untouched, use one CPU thread and bounded memory. No external upload, neural training, HMM, new assets, new features, policy simulation, calibration search, threshold search, or reserved-test access. Fit only the low-dimensional coefficients explicitly specified here. Never run B, C or E evaluations or later phases.

## 1. Recover the exact inputs

- Read the frozen provenance under `~/TradingUni/experiments/gate_hierarchical_moe` and `~/TradingUni/experiments/gate_hierarchical_moe_phase1b_20261219`. Locate the local Phase 1C experiment and `phase1c_diagnostic_review.zip` by name and manifest. The reviewed ZIP has SHA-256 `67e8d20c381f99096fd3bfdd277c2bed6ba0b57a9f55b0f42fc5d23ed5f63cae`. When the ZIP has been repacked or moved, verify individual members and match the original config, protocol, data hashes, results and study code. Never launch historical scripts in place.
- Use the exact split manifest and Phase 1C configuration. Verify the corrected outcomes file, features, feature source, grid reference and original manifests. Use historical fingerprints where available for the relevant midpoint bytes and record the coverage. If no comparable byte fingerprints exist for a required slice, explicitly record that limit and perform the strongest available row checks. Do not claim a historical hash comparison when only a new hash was possible. Never touch a reserved test file.
- Before any new scoring, write a protocol copy, resolved chronology, population rules, configurations, estimands, solver tolerances, paired resampling plan, software versions and source hashes. Preserve logs. Fix implementation problems at their source. If an input or timing discrepancy is unresolved, isolate it and finish unaffected checks. Never force a match or select a convenient replacement dataset.

## 2. Verify features and labels before interpreting the exploratory results

The Phase 1C source compared T, Z and log volatility to price-derived values inside `if i == 0`, covering the first 8,192 eligible minutes. Independently recompute and compare every eligible minute in the three A windows, deduplicating common dates. The previous log reported 1,298,787 eligible minutes across their union. Work in bounded chunks. Reuse causal historical context across boundaries. Retain the original validity, source-age and gap rules. Report row counts, signs, maximum absolute errors, nonfinite values, exact zeros and the first mismatched examples by date and input. Compare stored T and log volatility to the original tolerances and require economic sign agreement outside documented floating-point ties.

With x the log midpoint at t, use the original population standard deviation v of the latest 30 one-minute returns. T=(x_t−x_{t−5})/(sqrt(5) max(v,1e−8)). Z uses the preceding 30 one-minute log midpoints excluding x_t, with their population standard deviation floored at 1e−8. Verify the time unit, grid offsets and that the newest input is available by t. Sample deterministic first-hit labels against the verified 100 ms grid across folds, classes and volatility groups, including boundary and censoring examples. Use the existing anchor at t+100 ms, ±0.5%, ten minutes and original first-hit endpoint rules. Verify that changing future rows cannot alter T, Z, v or group membership at the decision. Retain every original eligibility and censoring rule.

Repeat Phase 1C F/W/V (68%, 17%, 15% by elapsed time within each expanding A). Use its exact UTC boundaries and the strict rule t+600.2 seconds < block end in each block. Verify the original fitting and validation counts. No fitting or selection on V. Leave W unused for the primary and secondary comparisons below. Preserve it for reproducing the original Phase 1C check only. Freeze the same volatility median from feature-eligible F minutes after the boundary purge, including minutes without hits, and use low for values at or below it.

Reconcile the raw sign counts directly. Use V observed hits only for classification. Upper first is one and lower first zero. Retain neither and censored counts separately. Define D by T×Z>0 (trend and reversion disagree), A_same by T×Z<0 and zeros separately. For nonzero T and Z record the sign accuracy of T, −Z and +Z by fold and group. Compare exact forecast ties to the zero-product origins using their timestamps. Never award a neutral forecast predictive skill for a tie rule.

The following are inferred reference values to check against the actual records.

| Quantity | Expected pooled value |
|---|---:|
| All observed V hits | 24,880 |
| D hits and correct trend signs | 18,461 and 11,502 |
| A_same hits and inferred correct trend signs | 6,397 and 2,665 |
| Zero-product hits and lower hits among them | 22 and 13 |
| Correct +Z signs on nonzero products | 15,234 of 24,858 |
| Low-volatility D correct trend signs | 2,139 of 2,830 |
| High-volatility D correct trend signs | 9,363 of 15,631 |

If inferred tie identities differ, report the actual counts and why. These inferred values are hypotheses. They are never acceptance targets for model selection.

## 3. Compare fixed, matched forecasts

Use double precision, stable natural-log binary loss on hits and the same 1e−12 scoring floor as Phase 1C for every forecast. Record clipping counts and stable-logit losses. Fit by unpenalised conditional likelihood on F and evaluate frozen predictions on V. There is no intercept. Solve for exact boundary optima and test separation using signed margins before sigmoid roundoff. Check residual gradients and feasible directions, rank, support, missing classes and identifiability. Preserve failures and report unsupported groups. Do not optimize anything on V.

Use exactly these five comparisons of the same original signals.

1. P0 = sigmoid(h T), h≥0, trained on all F hits per fold.
2. P1 = sigmoid(h_j T), h_j≥0, estimated separately on D and A_same in F. Predict 0.5 on zero products.
3. P2 = sigmoid(h_j T), h_j≥0, estimated separately on the four sign-by-volatility cells in F. Predict 0.5 on zero products. For P0–P2 reproduce Phase 1C gains directly before comparing forecasts. Use the unshrunk expert predictions.
4. Q = sigmoid(q Z), q≥0, a single displacement-continuation baseline trained on all F hits. This tests whether a simpler direction explains the grouped results.
5. U = sigmoid(h T−g Z), h,g≥0, a diagnostic additive logistic model fitted jointly on all F hits. Compare to P0. Record the one-sided loss derivative in g at the P0 fit, mean[(y−P0) Z] on F. Inspect both axes, the origin and the interior solution. A nonnegative derivative at an optimized P0 supports the boundary optimum by convexity. A negative derivative indicates a possible training improvement that still needs validation. This is a test of residual mean-reversion information after trend. No architecture replacement is authorized.

Primary estimate is the pooled V mean of log loss(P2) minus log loss(P0), over every common observed hit. Negative favours conditioning. Also report P1−P0, P2−P1, P2−Q and U−P0 as secondary estimates. Give pooled levels and fold estimates for all models, with 0.5 as reference. Calculate Brier score, directional accuracy with tie counts and fixed ten-bin calibration summaries. Do not compare different populations as model effects. The exploratory, unshrunk aggregate reference losses are P0=0.681497, P1=0.677616 and P2=0.670944. Never tune toward these numbers.

## 4. Quantify uncertainty and dependence

Export daily paired sums for all five models, the neutral reference, all contrasts, denominators, raw sign counts and hit frequencies. Include empty UTC dates, block lengths, class support, non-hit and censored counts, active dates, cluster counts and largest cluster share. Preserve partial boundary days. Verify V calendars are disjoint before pooling. Fitting histories overlap.

Use 5,000 paired moving-block bootstrap draws with NumPy generator seed 20261219 and seven consecutive UTC dates within each V fold. Use identical date draws across models. Sample with replacement, truncate each resampled fold to its calendar length and recompute pooled differences as summed losses divided by summed hits. Report percentile 95% intervals, counts of undefined draws and fold estimates. Repeat at 3 and 14 days as labelled sensitivity analyses. Treat intervals as descriptive, conditional on fitted parameters, with no confirmatory claim. Give each fold's contribution to the change in loss and leave-one-fold-out estimates.

For a dependence sensitivity, merge touching or overlapping scheduled hit windows across all V hits within each fold using the Phase 1C rule. Give each cluster equal weight after taking its mean paired loss difference. Keep the hit-weighted estimate primary. A cluster is an analytical grouping and cannot filter decisions. Include two separate probabilities, hit rate among observed eligible windows and directional accuracy conditional on hits. Never treat realised hit status as information available at entry.

## 5. Finish and hand back the result

Check feature timestamps and causal perturbation, purges, exact equivalence with the source gains, zero-product handling, sign counts, group partitions, loss arithmetic, nesting, rank deficiency, paired resampling with zero-hit days and a tiny manual example. Independently recompute each pooled contrast from the saved daily sums. Produce a concise REPORT.md and thesis-ready LaTeX section with tables and plots. Separate the primary analysis from secondary checks and explain when the data do not support an inference.

Package these documents, source, tests, configuration, input fingerprints, reconciliation, score tables, daily sums, intervals, support diagnostics and a SHA-256 manifest in a local `phase1d_diagnostic_review.zip` inside the new experiment directory. Exclude market data, per-origin arrays and checkpoints. Verify each member and ZIP integrity. Return its absolute path, byte count and hash, the five contrasts with intervals, all discrepancies, and a recommendation on whether the next controlled trading experiment is justified.

Stop after this diagnostic. Do not launch training, a simulator or another research phase. Do not report a positive result as an improvement in Sharpe. If a valid result is blocked, provide the precise affected calculation and all completed checks.
