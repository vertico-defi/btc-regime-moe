# Expected net payoff study

Primary rule fixed before evaluation: enter only if predicted net P&L exceeds zero. Predictions use 16 historical inputs, training-only scaling, sampled outcomes including fees, the same four chronological development folds, three seeds, MSE and the same learning-rate and early-stopping budget. Timeout, slipped, and target outcomes all train the models. Sampled inputs do not resolve native first passage or 500 ms fills. A conservative 62-bar exit purge excludes labels crossing split boundaries. July–August 2026 and later dates are excluded.

Per-eligible P&L assigns zero to abstentions and uses resolved-outcome decisions as its denominator; selected coverage reports missing outcomes. Values average seeds by pooling repeated origins. Native and common scopes use nine prespecified development dates, not fresh confirmation.

| Scope | Rule | Eligible / seed | Entries / seed | Entry rate | Entry coverage | P&L / selected | P&L / eligible | Timeout contribution / selected |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| sampled | always_enter | 1,037,933 | 1,037,933.0 | 100.00% | 99.63% | -1.0292 | -1.0292 | -1.5062 |
| sampled | always_abstain | 1,037,933 | 0.0 | 0.00% | — | — | +0.0000 | — |
| sampled | payoff_linear | 1,037,933 | 127.7 | 0.01% | 94.26% | +2.0685 | +0.0002 | -1.2637 |
| sampled | payoff_nonlinear | 1,037,933 | 112.0 | 0.01% | 93.75% | +1.3085 | +0.0001 | -1.4802 |
| sampled | payoff_moe | 1,037,933 | 1,052.3 | 0.10% | 98.16% | -0.6055 | -0.0006 | -2.2298 |
| sampled | prob_volatility | 1,037,933 | 109,289.0 | 10.53% | 99.29% | -1.0164 | -0.1067 | -2.0980 |
| sampled | prob_nonlinear | 1,037,933 | 108,665.3 | 10.47% | 99.32% | -1.0403 | -0.1086 | -2.1389 |
| sampled | prob_moe | 1,037,933 | 110,634.7 | 10.66% | 99.29% | -1.0402 | -0.1105 | -2.1196 |
| native | always_enter | 25,918 | 25,918.0 | 100.00% | 100.00% | -1.2074 | -1.2074 | -1.7120 |
| native | always_abstain | 25,918 | 0.0 | 0.00% | — | — | +0.0000 | — |
| native | payoff_linear | 25,918 | 0.3 | 0.00% | 100.00% | +1.9484 | +0.0000 | +0.0000 |
| native | payoff_nonlinear | 25,918 | 1.7 | 0.01% | 100.00% | +2.2700 | +0.0001 | +0.0000 |
| native | payoff_moe | 25,918 | 5.3 | 0.02% | 100.00% | +1.9912 | +0.0004 | -0.1149 |
| native | prob_volatility | 25,918 | 679.0 | 2.62% | 100.00% | -1.3715 | -0.0359 | -2.6663 |
| native | prob_nonlinear | 25,918 | 1,154.3 | 4.45% | 100.00% | -0.6130 | -0.0273 | -1.9389 |
| native | prob_moe | 25,918 | 979.0 | 3.78% | 100.00% | -0.8000 | -0.0302 | -2.0251 |
| native_common | always_enter | 25,918 | 25,918.0 | 100.00% | 99.80% | -1.2129 | -1.2129 | -1.7171 |
| native_common | always_abstain | 25,918 | 0.0 | 0.00% | — | — | +0.0000 | — |
| native_common | payoff_linear | 25,918 | 0.3 | 0.00% | 0.00% | — | +0.0000 | — |
| native_common | payoff_nonlinear | 25,918 | 1.7 | 0.01% | 100.00% | +2.2700 | +0.0001 | +0.0000 |
| native_common | payoff_moe | 25,918 | 5.3 | 0.02% | 100.00% | +1.9912 | +0.0004 | -0.1149 |
| native_common | prob_volatility | 25,918 | 679.0 | 2.62% | 99.85% | -1.3742 | -0.0360 | -2.6709 |
| native_common | prob_nonlinear | 25,918 | 1,154.3 | 4.45% | 99.80% | -0.6166 | -0.0275 | -1.9433 |
| native_common | prob_moe | 25,918 | 979.0 | 3.78% | 99.73% | -0.8068 | -0.0305 | -2.0309 |
| sampled_common | always_enter | 25,918 | 25,918.0 | 100.00% | 99.80% | -1.2018 | -1.2018 | -1.7496 |
| sampled_common | always_abstain | 25,918 | 0.0 | 0.00% | — | — | +0.0000 | — |
| sampled_common | payoff_linear | 25,918 | 0.3 | 0.00% | 0.00% | — | +0.0000 | — |
| sampled_common | payoff_nonlinear | 25,918 | 1.7 | 0.01% | 100.00% | +4.2788 | +0.0003 | +0.0000 |
| sampled_common | payoff_moe | 25,918 | 5.3 | 0.02% | 100.00% | +4.0670 | +0.0008 | -0.0974 |
| sampled_common | prob_volatility | 25,918 | 679.0 | 2.62% | 99.85% | -1.2462 | -0.0327 | -2.8569 |
| sampled_common | prob_nonlinear | 25,918 | 1,154.3 | 4.45% | 99.80% | -0.4978 | -0.0222 | -2.0938 |
| sampled_common | prob_moe | 25,918 | 979.0 | 3.78% | 99.73% | -0.7362 | -0.0278 | -2.1676 |

Calibration plots group predictions into fixed USDT ranges; the mean predicted and realized P&L in each populated bin are reported in the companion JSON. Outcomes near each other in time and repeated seeds are dependent. Forecasts are overlapping hypothetical positions, not one-account P&L. Frozen probability thresholds were fitted on earlier validation dates and their results are evaluated on the same origin sets.

The native and sampled comparison uses the common subset with both outcomes known; the native-only scope also includes valid native outcomes with unknown sampled labels. Fresh confirmation dates remain untouched.

## Signal dependence and native one-position check

Seeds are alternative fitted models, not independent samples. The table counts distinct decision times across seeds; sampled counts include any signal even when its outcome is unknown. The interval is a paired seven-day calendar-block bootstrap on the sampled development dates, pooling the three seeds. It does not account for previous research selection.

| Model | Distinct sampled signal times | Distinct native signal times | Sampled days with resolved signals | Sampled mean P&L / selected: 95% block interval |
|---|---:|---:|---:|---|
| linear | 210 | 1 | 67 | [-0.847, +3.060] |
| nonlinear | 273 | 2 | 65 | [-0.153, +1.981] |
| moe | 2,291 | 14 | 83 | [-1.722, +0.518] |

For each model and seed, the original one-position rule accepts the first signal strictly after the previous exit. The account is reset between the three noncontiguous periods, never between consecutive days. The native replay rechecked each saved status and P&L when extracting the exit timestamp. These are development diagnostics, not a forward account performance estimate.

| Model | Seed | Signals | Account entries | Unresolved | Known P&L (USDT) |
|---|---:|---:|---:|---:|---:|
| linear | 11 | 1 | 1 | 0 | +1.948 |
| linear | 23 | 0 | 0 | 0 | +0.000 |
| linear | 37 | 0 | 0 | 0 | +0.000 |
| nonlinear | 11 | 1 | 1 | 0 | +2.385 |
| nonlinear | 23 | 2 | 2 | 0 | +4.483 |
| nonlinear | 37 | 2 | 2 | 0 | +4.483 |
| moe | 11 | 14 | 3 | 0 | +2.222 |
| moe | 23 | 1 | 1 | 0 | +2.385 |
| moe | 37 | 1 | 1 | 0 | +2.385 |

All three sampled seven-day intervals include zero. The apparent native gains come from very few distinct times and previously inspected development dates; the one-position check does not establish a repeatable positive edge. Preserve abstention as the decision benchmark until a separately registered test on fresh dates has enough independent signal episodes.
