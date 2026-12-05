# Native versus sampled no-stop opportunity replay

Native and sampled P&L are paired on the same saved out-of-fold decisions resolved under both methods. Native uses sequence-validated full-book paths, 500 ms minimum order delay, 1,000 USDT walk, 5 bps on each side, one delayed target exit attempt and a 30-minute no-stop timeout. Sampled outcomes use 30-second books. All figures represent overlapping hypothetical entries, not an account return. Frozen thresholds and forecasts are unchanged. Selector counts pool the three seed-specific signal sets; the same decision can appear for multiple seeds.

| Period | Selector | Signals / seed | Matched / seed | Status changed | Native − sampled P&L | Native mean | Sampled mean |
|---|---|---:|---:|---:|---:|---:|---:|
| 2026-06-27–2026-06-29 | all | 8638.0 | 8616.0 | 9.9% | +0.041 | -1.027 | -1.068 |
| 2026-06-27–2026-06-29 | volatility | 31.0 | 31.0 | 3.2% | -0.496 | -4.026 | -3.530 |
| 2026-06-27–2026-06-29 | nonlinear | 75.0 | 75.0 | 20.0% | +0.053 | -1.666 | -1.719 |
| 2026-06-27–2026-06-29 | moe | 72.3 | 72.0 | 19.9% | -0.146 | -0.807 | -0.662 |
| 2025-09-26–2025-09-28 | all | 8640.0 | 8634.0 | 3.2% | -0.024 | -0.859 | -0.835 |
| 2025-09-26–2025-09-28 | volatility | 0.0 | 0 | unavailable | unavailable | unavailable | unavailable |
| 2025-09-26–2025-09-28 | nonlinear | 106.3 | 106.3 | 19.4% | +0.035 | -0.494 | -0.530 |
| 2025-09-26–2025-09-28 | moe | 147.0 | 147.0 | 17.7% | +0.005 | -0.821 | -0.826 |
| 2026-06-02–2026-06-04 | all | 8640.0 | 8615.0 | 16.3% | -0.051 | -1.754 | -1.703 |
| 2026-06-02–2026-06-04 | volatility | 648.0 | 647.0 | 23.2% | -0.110 | -1.247 | -1.137 |
| 2026-06-02–2026-06-04 | nonlinear | 973.0 | 970.7 | 27.7% | -0.149 | -0.549 | -0.400 |
| 2026-06-02–2026-06-04 | moe | 759.7 | 757.3 | 26.8% | -0.078 | -0.804 | -0.726 |

## P&L decomposition

Each contribution is the status-specific P&L sum divided by all paired resolved selected entries; contributions add to the mean.

| Period | Selector | Source | Target fill | Slipped exit | Timeout |
|---|---|---|---:|---:|---:|
| 2026-06-27 | all | native | +0.413 | +0.062 | -1.502 |
| 2026-06-27 | all | sampled | +0.396 | +0.061 | -1.526 |
| 2026-06-27 | volatility | native | +0.665 | +0.000 | -4.692 |
| 2026-06-27 | volatility | sampled | +1.000 | +0.064 | -4.594 |
| 2026-06-27 | nonlinear | native | +1.061 | +0.096 | -2.822 |
| 2026-06-27 | nonlinear | sampled | +1.264 | +0.117 | -3.099 |
| 2026-06-27 | moe | native | +1.201 | +0.142 | -2.150 |
| 2026-06-27 | moe | sampled | +1.524 | +0.147 | -2.332 |
| 2025-09-26 | all | native | +0.181 | +0.000 | -1.040 |
| 2025-09-26 | all | sampled | +0.161 | +0.038 | -1.035 |
| 2025-09-26 | volatility | native | unavailable | unavailable | unavailable |
| 2025-09-26 | volatility | sampled | unavailable | unavailable | unavailable |
| 2025-09-26 | nonlinear | native | +0.673 | +0.000 | -1.167 |
| 2025-09-26 | nonlinear | sampled | +0.346 | +0.272 | -1.148 |
| 2025-09-26 | moe | native | +0.600 | +0.000 | -1.421 |
| 2025-09-26 | moe | sampled | +0.309 | +0.248 | -1.383 |
| 2026-06-02 | all | native | +0.783 | +0.075 | -2.611 |
| 2026-06-02 | all | sampled | +0.843 | +0.145 | -2.690 |
| 2026-06-02 | volatility | native | +1.093 | +0.234 | -2.574 |
| 2026-06-02 | volatility | sampled | +1.475 | +0.162 | -2.774 |
| 2026-06-02 | nonlinear | native | +1.219 | +0.193 | -1.960 |
| 2026-06-02 | nonlinear | sampled | +1.525 | +0.195 | -2.120 |
| 2026-06-02 | moe | native | +1.154 | +0.180 | -2.138 |
| 2026-06-02 | moe | sampled | +1.386 | +0.193 | -2.304 |

The companion JSON records outcome transitions, unresolved counts and missing source hours. Mean VWAP differences compare potentially different fill times and are not estimates of exchange slippage. Restored source archives and per-decision ledgers are local.
