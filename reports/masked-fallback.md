# 60-second fixed fallback versus stale-masked MoE

Identical origins, four chronological development folds, and three fixed seeds. Current and one-bar-stale conditions are evaluated separately. The fixed rule uses the original nonlinear forecast when OKX is current and midpoint persistence when it is stale. The masked MoE uses the prior 50/50 mixed training design; for stale rows it removes all eight OKX features before the router and masks the cross-exchange expert. A perturbation test confirms stale OKX changes cannot affect its output. The 50/50 design is a stress test, not a measured latency distribution.

| Model | Current OKX MAE | Stale OKX MAE |
|---|---:|---:|
| Persistence | 32.321115 | 32.321115 |
| Fixed nonlinear/persistence rule | 32.072460 | 32.321115 |
| Gate-only network | 32.326546 | 32.326546 |
| Unchanged mixed MoE | 32.088060 | 32.325395 |
| Masked mixed MoE | 32.091912 | 32.328246 |

## Paired seven-day intervals

| Comparison | MAE difference USDT | 95% interval | Quarters below / above zero |
|---|---:|---|---:|
| current_masked_minus_fixed | +0.019451 | [+0.010758, +0.028254] | 0 / 4 |
| current_masked_minus_unchanged | +0.003852 | [+0.000899, +0.007071] | 1 / 3 |
| current_masked_minus_gate_only | -0.234633 | [-0.266692, -0.204290] | 4 / 0 |
| current_masked_minus_persistence | -0.229203 | [-0.262441, -0.197866] | 4 / 0 |
| delayed_masked_minus_fixed | +0.007130 | [+0.003793, +0.010844] | 1 / 3 |
| delayed_masked_minus_unchanged | +0.002852 | [+0.000756, +0.004905] | 1 / 3 |
| delayed_masked_minus_gate_only | +0.001700 | [-0.002289, +0.005924] | 3 / 1 |
| delayed_masked_minus_persistence | +0.007130 | [+0.003793, +0.010844] | 1 / 3 |

The fixed rule has lower pooled MAE than the masked MoE under both freshness conditions. Retain the fixed rule as the 60-second development benchmark and close this comparison. Historical freshness is a prescribed current-versus-one-bar stress condition, not observed network arrival latency. July–August 2026 and later dates were excluded from selection.

Paired intervals cluster daily losses in seven-day blocks with seeds combined within each date. Model design was informed by prior development and remains unconfirmed on fresh data. Per-origin records and checkpoints remain local.
