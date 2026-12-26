# Phase 5C — E5 neutral-slot control

Primary 2025 K6 minus K6N paired Sharpe difference: -0.5246; seven-day 95% interval [-1.1346, 0.0346] (5000/5000 finite draws).

Retrospective gross midpoint execution, zero fees or funding. The three seeds share the same historical dates. This post hoc comparison concerns the frozen E5 vote at fixed weights; it does not establish tradability or the value of all L1 information.

| 2025 policy | Gross return | Sharpe | Fine-grid max drawdown | Turnover |
|---|---:|---:|---:|---:|
| E1 | -0.2647 | -1.7767 | 0.3662 | 4740.0000 |
| K6N | -0.1274 | -0.8318 | 0.2710 | 4124.6667 |
| K6 | -0.1904 | -1.3564 | 0.3070 | 4113.3333 |

## Registered 2025 comparisons

| Difference | Metric | Estimate | Lower 95% | Upper 95% | Defined |
|---|---|---:|---:|---:|---:|
| I | sharpe | -0.5246 | -1.1346 | 0.0346 | 5000/5000 |
| M | sharpe | 0.9449 | 0.0463 | 1.8844 | 5000/5000 |
| T | sharpe | 0.4203 | -0.3730 | 1.1907 | 5000/5000 |
| I | log_loss | 0.0001 | -0.0000 | 0.0002 | 5000/5000 |
| M | log_loss | -0.0032 | -0.0045 | -0.0024 | 5000/5000 |
| T | log_loss | -0.0031 | -0.0044 | -0.0022 | 5000/5000 |

## Interpretation

The primary trading increment is unresolved because its interval includes zero; this does not establish equivalence. The economic and predictive point-estimate directions agree, interpreting lower log loss as better.
The mechanical neutral-slot Sharpe difference is 0.9449. Across seeds, the E5 vote changed 997 screened raw calls; zero changed calls occurred when E5 was exactly neutral.

## Monthly 2025 sensitivity

| Month | K6 − K6N gross return | K6 − K6N conditional log loss | K6 fills | K6N fills |
|---|---:|---:|---:|---:|
| 2025-01 | -0.0027 | 0.0003 | 873 | 869 |
| 2025-02 | 0.0074 | 0.0003 | 812 | 821 |
| 2025-03 | 0.0134 | -0.0000 | 1036 | 1054 |
| 2025-04 | -0.0416 | 0.0000 | 741 | 717 |
| 2025-05 | -0.0070 | 0.0002 | 316 | 316 |
| 2025-06 | -0.0018 | -0.0005 | 184 | 182 |
| 2025-07 | 0.0016 | 0.0000 | 151 | 154 |
| 2025-08 | 0.0004 | 0.0000 | 150 | 153 |
| 2025-09 | 0.0027 | -0.0000 | 82 | 85 |
| 2025-10 | -0.0050 | 0.0000 | 545 | 541 |
| 2025-11 | -0.0239 | 0.0001 | 727 | 733 |
| 2025-12 | -0.0163 | 0.0003 | 553 | 562 |

I = K6 − K6N isolates the E5 vote; M = K6N − E1 is the mechanical neutral-slot effect; T = K6 − E1 is their sum. Positive log-loss differences are worse. Pointwise intervals are conditional on the fitted models.

K6N retains the frozen E5 weight but substitutes 0.5 for its probability. In 2025 its effective E1 thresholds are approximately 0.5619012240 and 0.4380987760. The p20 screen, stateful midpoint execution, barrier, timeout and chronological guards are unchanged. Identical 2023 and 2024 K6N paths are authenticated aliases, not new replications.

Detailed per-seed and annual metrics, all 36 intervals, monthly results, reliability bins, action cross-tabs and descriptive trade-matching totals are in the accompanying JSON tables. Trade log-wealth components are accounting descriptions, not an additive Sharpe or causal trade attribution. A single neural network versus a mixture remains untested.
