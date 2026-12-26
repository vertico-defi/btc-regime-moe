# Phase 6A — regime specialization

Primary linked P − G Sharpe difference: 0.4670, seven-day 95% interval [-0.4127, 1.2850]: inconclusive because the interval includes zero.
Secondary linked P − GC Sharpe difference: 0.4670, interval [-0.4127, 1.2850]: inconclusive because the interval includes zero.

Retrospective chronological walk-forward results; gross midpoint execution with zero fees, funding and slippage. Seeds share the same history. Intervals are pointwise and conditional on the fitted models.

| Linked policy | Gross return | Sharpe | Maximum drawdown | Turnover |
|---|---:|---:|---:|---:|
| G | 0.1706 | 0.5313 | 0.1393 | 5316.6667 |
| GC | 0.1706 | 0.5313 | 0.1393 | 5316.6667 |
| H | 0.3003 | 1.2533 | 0.0755 | 2743.3333 |
| S | 0.2896 | 1.2055 | 0.0833 | 2776.0000 |
| P | 0.3065 | 0.9983 | 0.1305 | 3611.3333 |

## Annual mean metrics

| Year | Policy | Gross return | Sharpe | Maximum drawdown | Turnover |
|---|---|---:|---:|---:|---:|
| 2023 | G | 0.0353 | 0.4151 | 0.0834 | 1662.6667 |
| 2023 | GC | 0.0353 | 0.4151 | 0.0834 | 1662.6667 |
| 2023 | H | 0.1093 | 1.3757 | 0.0552 | 1200.0000 |
| 2023 | S | 0.1172 | 1.4473 | 0.0526 | 1194.0000 |
| 2023 | P | 0.1926 | 1.9956 | 0.0603 | 1369.3333 |
| 2024 | G | 0.1383 | 0.9458 | 0.1393 | 2896.0000 |
| 2024 | GC | 0.1383 | 0.9458 | 0.1393 | 2896.0000 |
| 2024 | H | 0.1521 | 1.7890 | 0.0504 | 988.6667 |
| 2024 | S | 0.1372 | 1.6135 | 0.0525 | 1027.3333 |
| 2024 | P | 0.0693 | 0.6088 | 0.1305 | 1675.3333 |
| 2025 | G | -0.0067 | -0.0531 | 0.0800 | 758.0000 |
| 2025 | GC | -0.0067 | -0.0531 | 0.0800 | 758.0000 |
| 2025 | H | 0.0175 | 0.3460 | 0.0482 | 554.6667 |
| 2025 | S | 0.0152 | 0.3063 | 0.0504 | 554.6667 |
| 2025 | P | 0.0245 | 0.4528 | 0.0543 | 566.6667 |

## Seven-day paired comparisons

| Difference | Metric | Estimate | Lower | Upper | Defined draws |
|---|---|---:|---:|---:|---:|
| P-G | sharpe | 0.4670 | -0.4127 | 1.2850 | 5000/5000 |
| P-GC | sharpe | 0.4670 | -0.4127 | 1.2850 | 5000/5000 |
| GC-G | sharpe | 0.0000 | 0.0000 | 0.0000 | 5000/5000 |
| H-G | sharpe | 0.7221 | -0.4059 | 1.8385 | 5000/5000 |
| S-G | sharpe | 0.6743 | -0.4486 | 1.7575 | 5000/5000 |
| S-H | sharpe | -0.0478 | -0.2332 | 0.1174 | 5000/5000 |
| P-S | sharpe | -0.2072 | -0.9340 | 0.4626 | 5000/5000 |
| P-G | log_loss | 0.0002 | -0.0001 | 0.0004 | 5000/5000 |
| P-GC | log_loss | 0.0002 | -0.0001 | 0.0004 | 5000/5000 |
| GC-G | log_loss | 0.0000 | 0.0000 | 0.0000 | 5000/5000 |
| H-G | log_loss | 0.0006 | 0.0001 | 0.0011 | 5000/5000 |
| S-G | log_loss | 0.0006 | 0.0001 | 0.0011 | 5000/5000 |
| S-H | log_loss | -0.0000 | -0.0000 | -0.0000 | 5000/5000 |
| P-S | log_loss | -0.0004 | -0.0007 | -0.0001 | 5000/5000 |

## Expert contribution

Head neutralization counts are forecast and raw-call diagnostics; they do not represent counterfactual portfolio returns. Counts can overlap across heads.

| Expert | P calls enabled | P calls vetoed | P flips | Changes when P available | Cells with changes on at least 2 dates |
|---|---:|---:|---:|---:|---:|
| E1 | 7327 | 0 | 0 | 4955 | 9 |
| E2 | 0 | 0 | 0 | 0 | 0 |
| E3 | 0 | 0 | 0 | 0 | 0 |
| E4 | 5248 | 13 | 0 | 4033 | 9 |
| E5 | 921 | 816 | 0 | 1072 | 9 |
| E6 | 82 | 98 | 0 | 92 | 9 |

## State occupancy and support

| Fold | Role | Origins | Mean posterior entropy | Mean dominant mass | Contiguous switches |
|---:|---|---:|---:|---:|---:|
| 1 | A_fit_unsupervised | 240738 | 0.0990 | 0.9616 | 10928 |
| 1 | W | 153088 | 0.1026 | 0.9602 | 7420 |
| 1 | B_validation | 17114 | 0.0756 | 0.9703 | 573 |
| 1 | C | 83491 | 0.0537 | 0.9791 | 2121 |
| 1 | E | 516525 | 0.0652 | 0.9747 | 15715 |
| 2 | A_fit_unsupervised | 673394 | 0.0912 | 0.9649 | 26025 |
| 2 | W | 235036 | 0.0707 | 0.9727 | 7088 |
| 2 | B_validation | 19862 | 0.0953 | 0.9633 | 784 |
| 2 | C | 82664 | 0.0943 | 0.9640 | 2982 |
| 2 | E | 506520 | 0.0967 | 0.9627 | 19677 |
| 3 | A_fit_unsupervised | 1098970 | 0.1247 | 0.9522 | 51632 |
| 3 | W | 312005 | 0.1338 | 0.9488 | 15495 |
| 3 | B_validation | 19611 | 0.1181 | 0.9557 | 868 |
| 3 | C | 86900 | 0.1306 | 0.9503 | 4166 |
| 3 | E | 522715 | 0.1289 | 0.9509 | 24523 |

Fitted emission descriptions are fold-specific and use the original feature units. Each state is described by the mean and standard deviation of log volatility and signed displacement; state numbers are not aligned across folds.

| Fold | State | Log volatility mean | Log volatility SD | Signed displacement mean | Signed displacement SD |
|---:|---:|---:|---:|---:|---:|
| 1 | 0 | -8.1100 | 0.1863 | 0.0079 | 0.9965 |
| 1 | 1 | -7.7464 | 0.0858 | -0.0069 | 0.9668 |
| 1 | 2 | -7.4892 | 0.0759 | -0.0141 | 0.9438 |
| 1 | 3 | -7.2383 | 0.0795 | -0.0161 | 0.9778 |
| 1 | 4 | -6.9480 | 0.1021 | -0.0258 | 0.9939 |
| 1 | 5 | -6.4159 | 0.2971 | -0.0268 | 1.0503 |
| 2 | 0 | -8.6254 | 0.3364 | -0.0076 | 0.9795 |
| 2 | 1 | -8.0312 | 0.1147 | 0.0144 | 0.9659 |
| 2 | 2 | -7.7100 | 0.0889 | -0.0019 | 0.9610 |
| 2 | 3 | -7.4187 | 0.0908 | -0.0056 | 0.9676 |
| 2 | 4 | -7.0930 | 0.1139 | -0.0007 | 0.9835 |
| 2 | 5 | -6.5349 | 0.3186 | -0.0239 | 1.0614 |
| 3 | 0 | -8.8624 | 0.4931 | 0.0014 | 1.0877 |
| 3 | 1 | -8.1647 | 0.1357 | -0.0053 | 0.9621 |
| 3 | 2 | -7.7350 | 0.1354 | 0.7491 | 0.6396 |
| 3 | 3 | -7.7286 | 0.1342 | -0.7187 | 0.6426 |
| 3 | 4 | -7.3145 | 0.1215 | 0.0103 | 0.9688 |
| 3 | 5 | -6.7251 | 0.3348 | -0.0112 | 1.0398 |
Fold 1: supported global heads 6/6; hard state-head responses 33/36; soft state-head responses 33/36; GC alpha 1.0000.
Fold 2: supported global heads 6/6; hard state-head responses 33/36; soft state-head responses 33/36; GC alpha 1.0000.
Fold 3: supported global heads 6/6; hard state-head responses 27/36; soft state-head responses 28/36; GC alpha 1.0000.
Predictive P − G log-loss difference: 0.0002 [-0.0001, 0.0004]; P − GC: 0.0002 [-0.0001, 0.0004]. Lower is better.

The neutralized-head counts are pooled across folds and seeds, which share market dates. A change in the raw call alone does not establish a causal or tradable advantage. The data in the diagnostic tables should be examined for date concentration, support and exposure differences before proposing a learned gate.

G uses global gains fitted on W. GC shrinks G using C. H and S fit hard and soft state memberships respectively; P pools supported S gains toward G by effective-date mass. All heads retain equal 1/6 allocation, and all inferences use filtered state probabilities. No new learned gating network is evaluated.

See the accompanying JSON tables for all annual and linked seed paths, 42 intervals, support/fallback records, score denominators and matched-fill diagnostics.
