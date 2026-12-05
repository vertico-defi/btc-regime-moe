# Two-expert freshness fallback: development comparison

The candidate uses the saved two-neural-expert forecast when OKX is current and the current Gate midpoint when the OKX input is one bar stale. The incumbent uses its frozen original nonlinear forecast when current and the same persistence fallback when stale. The 521-parameter single network uses its saved current forecast and the same stale fallback. Every stale prediction was explicitly verified to equal zero change at every matched origin. These are separate counterfactual timing conditions using exchange timestamps as receipt proxies, not observed live network latency.

| Rule | Current MAE USDT | Stale MAE USDT |
|---|---:|---:|
| Two-neural-expert candidate | 32.06323 | 32.32111 |
| Incumbent fixed rule | 32.07246 | 32.32111 |
| 521-parameter single + fallback | 32.06853 | 32.32111 |

| Candidate minus comparator | Pooled MAE difference USDT | 95% seven-day interval | 2025 Q3 | 2025 Q4 | 2026 Q1 | 2026 Q2 |
|---|---:|---|---:|---:|---:|---:|
| candidate_minus_incumbent_current | -0.00923 | [-0.01520, -0.00375] | -0.01597 | -0.01238 | -0.01139 | +0.00290 |
| candidate_minus_single_current | -0.00530 | [-0.01156, +0.00064] | -0.01728 | -0.00726 | -0.00361 | +0.00716 |
| candidate_minus_incumbent_stale | +0.00000 | [+0.00000, +0.00000] | +0.00000 | +0.00000 | +0.00000 | +0.00000 |
| candidate_minus_single_stale | +0.00000 | [+0.00000, +0.00000] | +0.00000 | +0.00000 | +0.00000 | +0.00000 |

## Cross-exchange expert removal

Removal is from the frozen two-expert model with the remaining router weights renormalized. The stale rows describe the standalone MoE sensitivity, not the fallback policy, which uses persistence. Volatility cutoffs are calculated from each fold’s training data. Percent is removal MAE change divided by full-model MAE in that same group.

| OKX input | Volatility range | Origins / seed | Full MAE | Removal change USDT | Change / full MAE | Mean cross weight |
|---|---:|---:|---:|---:|---:|---:|
| current | 1 | 438,589 | 17.8320 | +0.1862 | +1.044% | 0.405 |
| current | 2 | 332,368 | 32.5823 | +0.3116 | +0.956% | 0.749 |
| current | 3 | 267,216 | 54.7758 | +0.4185 | +0.764% | 0.884 |
| delayed | 1 | 438,589 | 18.3355 | -0.0157 | -0.086% | 0.145 |
| delayed | 2 | 332,368 | 33.2204 | -0.0121 | -0.036% | 0.299 |
| delayed | 3 | 267,216 | 55.3003 | -0.0192 | -0.035% | 0.527 |

The comparison covers 1,038,173 matched origins per seed. Results are development evidence with repeated seeds combined within dates; expert removals are exploratory. July–August 2026 and later dates are not used in this comparison. The +0.2% scalp study is separate.
