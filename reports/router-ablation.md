# Dynamic router ablation

All values are MAE in USDT on identical eligible validation origins. Constant weights are fitted on each fold’s training data by minimizing absolute error over the same frozen experts. Negative dynamic-minus-constant values favor the router. The 16-feature linear model is optimized with 25 epochs of stochastic Adam on absolute error; it is an approximate fit, not a certified exact L1 optimum.

| Validation fold | n | Persistence | Difference only | All-feature linear | Constant mixture | Dynamic MoE | Dynamic − constant |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2025-07-01 to 2025-10-01 (exclusive) | 262,303 | 29.41861 | 29.37724 | 29.13535 | 29.35696 | 29.34961 | -0.00735 |
| 2025-10-01 to 2026-01-01 (exclusive) | 261,416 | 40.88684 | 40.85718 | 40.68624 | 40.81210 | 40.78590 | -0.02621 |
| 2026-01-01 to 2026-04-01 (exclusive) | 255,280 | 34.04715 | 34.02649 | 33.89166 | 34.01636 | 33.92846 | -0.08790 |
| 2026-04-01 to 2026-07-01 (exclusive) | 259,174 | 24.91874 | 24.87582 | 24.76192 | 24.86555 | 24.81617 | -0.04938 |

Dynamic routing had lower daily MAE on 318 of 365 validation days; constant routing won 47. Daily paired differences for all baselines are in `router-daily.json`. The fold models were originally selected with some of these development dates in view; these are exploratory results, not independent confirmation.

The router plots group each fold by feature quantiles; colored lines are the mean persistence, Gate, and cross-exchange expert weights for each bin. Curves are associations, not causal effects. Spread and volatility are Gate features, and the difference is OKX midpoint minus Gate midpoint.

All figures and tabulated results exclude raw feeds and individual forecasts. The July–August 2026 holdout is not reused here. The original snapshots, forecasts, and checkpoints were not modified.
