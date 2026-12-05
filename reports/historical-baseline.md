# Extended 16-feature midpoint baseline

Four chronological evaluation quarters, three seeds. MAE in USDT; rows average seed MAEs. Each seed/model selected learning rate and epoch from a 30-day inner validation slice. Bounded maximum is 20 epochs, with patience four per learning rate. Scaling uses only earlier training examples. Evaluation dates end before July 2026.

| Evaluation start | Persistence | Linear | Single nonlinear | Dynamic MoE |
|---|---:|---:|---:|---:|
| 2025-07-01 | 29.41861 | 29.14463 | 29.03985 | 29.05891 |
| 2025-10-01 | 40.88684 | 40.68799 | 40.63209 | 40.63615 |
| 2026-01-01 | 34.04714 | 33.92081 | 33.85911 | 33.86145 |
| 2026-04-01 | 24.91875 | 24.76582 | 24.74819 | 24.75711 |

Pooled paired MoE minus linear MAE: -0.05148 USDT, 95% seven-day block-bootstrap interval [-0.06556, -0.03787].
Pooled paired MoE minus nonlinear MAE: +0.00864 USDT, 95% interval [+0.00174, +0.01526].

Intervals use circular blocks of seven evaluation dates, pooling same-day seed loss sums before resampling; seeds are not treated as independent days. The intervals are conditional on this development design, which was informed by prior studies. The selected epoch for seeds 11, 23, 37 appears below.

| Fold | Linear epochs | Nonlinear epochs | MoE epochs |
|---|---|---|---|
| 2025-07-01 | 20, 19, 20 | 18, 15, 10 | 19, 20, 18 |
| 2025-10-01 | 20, 19, 20 | 7, 17, 11 | 20, 18, 19 |
| 2026-01-01 | 18, 3, 4 | 7, 8, 3 | 7, 9, 20 |
| 2026-04-01 | 20, 20, 20 | 14, 5, 8 | 10, 14, 10 |

Several selections reached the 20-epoch boundary, so convergence is not established. The deeper-liquidity, longer-horizon, delayed-OKX, and quote-opportunity experiments are running separately and are not represented by these results.

Per-origin forecasts and resumable training checkpoints are local. Raw archives and July–August 2026 are excluded.

The selected candidate's actual training stop epoch and reason for every fold, seed, and model are in `historical-baseline-stops.json`; 19 of 36 selected candidates reached the epoch limit and 17 stopped by patience.
