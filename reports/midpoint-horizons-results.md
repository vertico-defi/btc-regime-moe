# Direct Gate midpoint forecasts by horizon

Development only; persisted midpoint is the baseline. Inputs, decision grid, chronological folds, seeds and tuning budget follow [the protocol](midpoint-horizons-protocol.md). The uncertainty intervals are paired seven-day calendar-block intervals on MAE differences in USDT; repeated seeds are grouped within dates.

| Horizon | Eligible decisions | Dates | Persistence MAE | MoE MAE | MoE skill | MoE − persistence 95% interval | Single MAE | Single skill | Single − persistence 95% interval |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 30s | 1,038,203 | 365 | 21.6204 | 21.3809 | +1.108% | [-0.2733, -0.2089] | 21.3947 | +1.044% | [-0.2593, -0.1949] |
| 60s | 1,038,173 | 365 | 32.3211 | 32.0632 | +0.798% | [-0.2973, -0.2218] | 32.0685 | +0.781% | [-0.2922, -0.2162] |
| 120s | 1,038,113 | 365 | 47.0459 | 46.8157 | +0.489% | [-0.2655, -0.1964] | 46.8085 | +0.504% | [-0.2724, -0.2039] |
| 300s | 1,037,933 | 365 | 75.4527 | 75.2642 | +0.250% | [-0.2203, -0.1576] | 75.2494 | +0.269% | [-0.2335, -0.1739] |
| 900s | 1,037,333 | 365 | 131.4799 | 131.2834 | +0.149% | [-0.2680, -0.1237] | 131.2570 | +0.170% | [-0.2911, -0.1563] |
| 5s / 15s | pending | — | — | — | — | — | — | — | — |

The fine-resolution Gate data currently available do not span the training and validation periods of the four folds. They cannot establish 5s or 15s model results. Full training, validation and evaluation counts are in [the coverage inventory](midpoint-horizons-coverage.json).

## Common-date comparison

All supported horizons share 365 evaluation dates. These are date-matched results; the intraday decision times can still differ.

| Horizon | Eligible decisions | Persistence MAE | MoE MAE | MoE skill | Single MAE | Single skill |
|---|---:|---:|---:|---:|---:|---:|
| 30s | 1,038,203 | 21.6204 | 21.3809 | +1.108% | 21.3947 | +1.044% |
| 60s | 1,038,173 | 32.3211 | 32.0632 | +0.798% | 32.0685 | +0.781% |
| 120s | 1,038,113 | 47.0459 | 46.8157 | +0.489% | 46.8085 | +0.504% |
| 300s | 1,037,933 | 75.4527 | 75.2642 | +0.250% | 75.2494 | +0.269% |
| 900s | 1,037,333 | 131.4799 | 131.2834 | +0.149% | 131.2570 | +0.170% |

See [the machine-readable results](midpoint-horizons-results.json) for all paired intervals, including MoE versus single network. Raw per-origin forecasts and checkpoints remain local.

## Direct MoE versus single-network comparison

These are paired seven-day block intervals for MoE MAE minus single-network MAE in USDT. Negative values favor the MoE.

| Horizon | Difference | 95% interval |
|---|---:|---:|
| 30s | -0.0138 | [-0.0193, -0.0084] |
| 60s | -0.0053 | [-0.0116, +0.0006] |
| 2m | +0.0072 | [+0.0044, +0.0102] |
| 5m | +0.0147 | [+0.0072, +0.0227] |
| 15m | +0.0263 | [+0.0127, +0.0406] |
