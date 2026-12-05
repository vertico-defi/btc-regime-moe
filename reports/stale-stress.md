# Current versus mixed-age OKX stress test

Four chronological evaluation folds and three fixed seeds, on identical origins. The mixed models receive a timing indicator and corrected one-bar-old features on a 50/50 Bernoulli training draw; the draw order is identical for both mixed models. Original 16-input models have no timing indicator. Both mixed models use the same tuning budget and a fixed 50/50 inner-validation draw. The mix is a stress-test design, not an estimate of actual feed latency. July–August 2026 is excluded.

| Model | Current OKX MAE | Delayed OKX MAE |
|---|---:|---:|
| Persistence | 32.321115 | 32.321115 |
| Gate-only network | 32.326546 | 32.326546 |
| Original nonlinear | 32.072460 | 32.529392 |
| Mixed nonlinear | 32.086155 | 32.341599 |
| Original MoE | 32.081098 | 32.889596 |
| Mixed MoE | 32.088060 | 32.325395 |

## Paired differences

Negative mixed-minus-original means that mixed training reduced MAE; negative mixed-minus-Gate means the cross-venue model improved on the Gate-only model. Intervals use seven-day day-block resampling with seeds combined within each date.

| Comparison | MAE difference USDT | 95% interval | Quarters below / above zero |
|---|---:|---|---:|
| nonlinear_current_stress_minus_original | +0.013694 | [+0.008907, +0.018898] | 0 / 4 |
| nonlinear_current_stress_minus_gate | -0.240390 | [-0.275580, -0.207033] | 4 / 0 |
| nonlinear_current_original_minus_gate | -0.254084 | [-0.293214, -0.218635] | 4 / 0 |
| nonlinear_delayed_stress_minus_original | -0.187792 | [-0.213158, -0.161448] | 4 / 0 |
| nonlinear_delayed_stress_minus_gate | +0.015053 | [+0.008487, +0.022196] | 0 / 4 |
| nonlinear_delayed_original_minus_gate | +0.202845 | [+0.171976, +0.233253] | 0 / 4 |
| moe_current_stress_minus_original | +0.006963 | [+0.003198, +0.010760] | 1 / 3 |
| moe_current_stress_minus_gate | -0.238485 | [-0.271699, -0.208026] | 4 / 0 |
| moe_current_original_minus_gate | -0.245448 | [-0.280660, -0.213066] | 4 / 0 |
| moe_delayed_stress_minus_original | -0.564204 | [-0.668020, -0.469323] | 4 / 0 |
| moe_delayed_stress_minus_gate | -0.001153 | [-0.005911, +0.003501] | 3 / 1 |
| moe_delayed_original_minus_gate | +0.563052 | [+0.465722, +0.669757] | 0 / 4 |
| nonlinear_stress_delayed_minus_current | +0.255443 | [+0.221227, +0.293367] | 0 / 4 |
| nonlinear_original_delayed_minus_current | +0.456930 | [+0.398497, +0.520478] | 0 / 4 |
| moe_stress_delayed_minus_current | +0.237332 | [+0.203771, +0.273710] | 0 / 4 |
| moe_original_delayed_minus_current | +0.808500 | [+0.687920, +0.939556] | 0 / 4 |
| current_stress_moe_minus_nonlinear | +0.001905 | [-0.004955, +0.008077] | 1 / 3 |
| current_original_moe_minus_nonlinear | +0.008636 | [+0.001738, +0.015258] | 0 / 4 |
| delayed_stress_moe_minus_nonlinear | -0.016206 | [-0.021372, -0.011317] | 4 / 0 |
| delayed_original_moe_minus_nonlinear | +0.360207 | [+0.288083, +0.439536] | 0 / 4 |

Raw per-origin forecasts remain local; checkpoint states include optimizer, random state, preprocessing and input manifest. The input manifest hashes names and sizes, not content. Data and model design are developmental and do not constitute fresh confirmation. See `volatility-selector.md` for the separate 15-minute selector, downside and quote-coverage analysis.
