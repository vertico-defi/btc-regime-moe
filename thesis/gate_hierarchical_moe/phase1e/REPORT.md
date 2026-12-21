# Phase 1E: retrospective gross trading diagnostic

The prespecified calibrated P2-minus-Q linked annualized Sharpe difference is **+0.102485**, seven-day paired 95% interval **[-0.523650, +0.852487]** (5000 valid draws; 0 undefined). The paths are previously examined development years. Midpoint fills, zero costs and synthetic shorts are idealized; no executable profitability, fresh confirmation or nonlinear-gate conclusion follows.

| Calibrated contrast | Difference | 95% paired seven-day interval |
|---|---:|---:|
| P2-Q | +0.102485 | [-0.523650, +0.852487] |
| P2-P0 | -0.038851 | [-0.568089, +0.529715] |
| P1-P0 | -0.064288 | [-0.664015, +0.553198] |
| P2-P1 | +0.025437 | [-0.402491, +0.492959] |
| Q-P0 | -0.141336 | [-0.942460, +0.597322] |
| QD-Q | +0.299926 | [-0.060932, +0.709382] |
| P2-QD | -0.197442 | [-0.768324, +0.435238] |

| Arm | Mean seed gross return | Mean seed Sharpe | Mean fine-grid drawdown | Mean one-way turnover |
|---|---:|---:|---:|---:|
| P0 | -12.20% | -0.0046 | 45.00% | 51,716.0 |
| P1 | -17.97% | -0.0689 | 52.11% | 50,860.0 |
| P2 | -14.36% | -0.0434 | 37.26% | 48,260.7 |
| Q | -21.57% | -0.1459 | 48.82% | 52,563.3 |
| QD | +1.32% | 0.1540 | 41.55% | 50,865.3 |

## Coverage and limitations

Across fold/seed paths, low-volatility disagreement had 2,189,808 eligible minutes, 1,924 independently passing the breakout screen, 1,924 passing both thresholds and 1,525 actual fills. These counts repeat the three breakout seeds and do not represent independent market histories. Full hit/timeout/gap attribution and group definitions are in `entry_groups.csv`.

The resampling uses paired calendar days within each year and the same indices across arms and seeds; idle days remain included. The 3- and 14-day sensitivities, seed/year results, day-omission results, signal overlap, forecast scores, reliability counts and original quote-validity flags are supplied. Fine-grid drawdown is reconstructed from each year’s marked minimum, maximum and within-year drawdown; daily-mark drawdown is separate. Flat cash is valid at a missing quote boundary, and open positions are never valued using a future price.

The pilot verifies real nonzero fills and clean-boundary restart; the independent accounting check uses the trade ledger and compounded trade returns. Cached 100 ms exchange timestamps are not proof of local receipt or executable prices. This analysis tests confidence and neutrality under a fixed screen, not a learned nonlinear gate or a functioning mean-reversion expert.
