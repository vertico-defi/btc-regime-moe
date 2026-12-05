# Verified Gate/OKX historical forecasting development

All 216 horizon, feature, model, quarter and seed combinations were checked. Within each horizon and quarter, decision timestamps and realized targets match exactly across all models, both feature sets, and seeds; saved MAEs were recomputed from per-origin local forecasts. July–August 2026 was excluded. Values below are pooled across four evaluation quarters and averaged across three correlated seed runs.

## Forecast MAE

| Horizon | Inputs | Persistence | Linear | Single network | Dynamic MoE | MoE − network |
|---:|---|---:|---:|---:|---:|---:|
| 60s | basic | 32.32111 | 32.13258 | 32.07246 | 32.08110 | +0.00864 |
| 60s | depth | 32.32111 | 32.14418 | 32.06756 | 32.07287 | +0.00531 |
| 300s | basic | 75.45272 | 75.27410 | 75.25591 | 75.27644 | +0.02053 |
| 300s | depth | 75.45272 | 75.27102 | 75.25718 | 75.28137 | +0.02419 |
| 900s | basic | 131.47990 | 131.28204 | 131.25217 | 131.26988 | +0.01771 |
| 900s | depth | 131.47990 | 131.27242 | 131.25610 | 131.28263 | +0.02653 |

## Corrected one-bar delayed OKX MAE

| Horizon | Inputs | Persistence | Linear | Single network | Dynamic MoE | MoE − network |
|---:|---|---:|---:|---:|---:|---:|
| 60s | basic | 32.32111 | 33.40224 | 32.52939 | 32.88960 | +0.36020 |
| 60s | depth | 32.32111 | 33.09959 | 32.52358 | 32.65735 | +0.13377 |
| 300s | basic | 75.45272 | 76.25041 | 75.72602 | 75.98086 | +0.25485 |
| 300s | depth | 75.45272 | 76.06044 | 75.81893 | 76.06495 | +0.24603 |
| 900s | basic | 131.47990 | 131.74171 | 131.46117 | 131.53419 | +0.07302 |
| 900s | depth | 131.47990 | 131.55799 | 131.46206 | 131.79318 | +0.33112 |

## MoE versus single network, paired

Negative values favor the MoE; intervals resample seven-day blocks of daily paired losses, combining seeds within dates. Quarter counts compare seed-averaged paired losses.

| Horizon | Inputs | Timing | MoE − network | 95% interval | Quarters favoring MoE / network |
|---:|---|---|---:|---|---:|
| 60s | basic | current | +0.00864 | [+0.00174, +0.01526] | 0 / 4 |
| 60s | basic | delay | +0.36021 | [+0.28808, +0.43954] | 0 / 4 |
| 60s | depth | current | +0.00531 | [-0.00083, +0.01088] | 2 / 2 |
| 60s | depth | delay | +0.13377 | [+0.10606, +0.16162] | 0 / 4 |
| 300s | basic | current | +0.02053 | [+0.01229, +0.02916] | 0 / 4 |
| 300s | basic | delay | +0.25485 | [+0.14655, +0.36468] | 2 / 2 |
| 300s | depth | current | +0.02419 | [+0.01695, +0.03159] | 1 / 3 |
| 300s | depth | delay | +0.24603 | [+0.13921, +0.35646] | 1 / 3 |
| 900s | basic | current | +0.01771 | [-0.00139, +0.03853] | 1 / 3 |
| 900s | basic | delay | +0.07302 | [+0.03848, +0.11102] | 0 / 4 |
| 900s | depth | current | +0.02654 | [+0.00913, +0.04583] | 1 / 3 |
| 900s | depth | delay | +0.33111 | [+0.24753, +0.42006] | 0 / 4 |

## Depth effect

Negative means depth reduced MAE; the last column compares the depth effect for MoE against the effect for the single network.

| Horizon | Network depth − basic | MoE depth − basic | MoE extra depth effect (95% interval) |
|---:|---:|---:|---|
| 60s | -0.00490 | -0.00823 | -0.00333 [-0.00937, +0.00280] |
| 300s | +0.00127 | +0.00493 | +0.00365 [-0.00514, +0.01213] |
| 900s | +0.00393 | +0.01275 | +0.00883 [-0.00968, +0.02698] |

## Strongest predicted rises

The strongest bin is above the 95th percentile of each model’s inner-validation predictions; evaluation frequency may differ from 5%. Counts are average per seed across all four quarters. Hit means at least one sampled 30-second exit quote reaches +0.2% net; terminal return uses only the preset horizon quote. Coverage for hits requires at least one usable sampled exit; terminal coverage can be lower.

| Horizon | Inputs | Model | Signals / seed | Quote coverage | Sampled hit | All-origin base hit | Lift, pp | Terminal net return | All-origin terminal |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|
| 60s | basic | moe | 57,970 | 99.63% | 0.528% | 0.218% | +0.310 | -0.090% | -0.100% |
| 60s | basic | nonlinear | 52,566 | 99.59% | 0.255% | 0.218% | +0.037 | -0.089% | -0.100% |
| 60s | depth | moe | 51,842 | 99.57% | 0.406% | 0.218% | +0.188 | -0.089% | -0.100% |
| 60s | depth | nonlinear | 52,292 | 99.58% | 0.225% | 0.218% | +0.008 | -0.088% | -0.100% |
| 300s | basic | moe | 62,317 | 99.75% | 6.113% | 2.842% | +3.270 | -0.093% | -0.101% |
| 300s | basic | nonlinear | 50,383 | 99.75% | 3.259% | 2.842% | +0.416 | -0.090% | -0.101% |
| 300s | depth | moe | 54,503 | 99.67% | 4.663% | 2.842% | +1.821 | -0.091% | -0.101% |
| 300s | depth | nonlinear | 53,625 | 99.73% | 3.292% | 2.842% | +0.449 | -0.090% | -0.101% |
| 900s | basic | moe | 81,152 | 99.79% | 23.078% | 10.405% | +12.673 | -0.102% | -0.101% |
| 900s | basic | nonlinear | 69,182 | 99.75% | 20.710% | 10.405% | +10.304 | -0.100% | -0.101% |
| 900s | depth | moe | 73,020 | 99.71% | 21.676% | 10.405% | +11.271 | -0.097% | -0.101% |
| 900s | depth | nonlinear | 69,264 | 99.73% | 21.687% | 10.405% | +11.281 | -0.098% | -0.101% |

Assumptions: 0.001 BTC, displayed top-quote size available on both sides, 5 bps on entry and exit, instantaneous hypothetical fills, no queue, latency, market impact or slippage. Signals overlap and are not independent trades. A sampled best bid is a hindsight window mark, not a known executable exit or proof of a fill; 30-second snapshots cannot resolve intrabar first passage. Missing usable quote cases are excluded from hit-rate denominators and reported in the JSON; terminal coverage can differ. The corrected delay uses the preceding archived OKX observation, with price difference and book age recomputed at the current decision. Historical exchange timestamps are assumed immediately available; actual network receipt times are not known.

The 20-epoch ceiling binds for some selections, so convergence is not established. These folds and model choices are development evidence, not fresh confirmation. The nested seven-day intervals do not remove model-selection or execution uncertainty. Full pooled metrics, intervals, quarter counts and signal coverage are in `historical-verified-results.json`; raw feeds and individual forecasts remain local.
