# Routing benefit by absolute Gate–OKX midpoint difference

See the [preregistered protocol](router-price-difference-protocol.md) and [training-only thresholds](router-price-difference-thresholds.json). Negative MAE differences favor the learned MoE; counts are distinct decision times, with seeds combined.

| Fold | Group | Origins | Specialist weight | MoE − constant MAE | MoE − generalist MAE |
|---|---|---:|---:|---:|---:|
| 2025-07-01 | low | 112,663 | 4.61% | -0.00191 | -0.00269 |
| 2025-07-01 | middle | 99,991 | 4.61% | -0.00067 | -0.00043 |
| 2025-07-01 | high | 49,409 | 4.78% | +0.00114 | +0.00216 |
| 2025-10-01 | low | 107,430 | 2.73% | -0.00201 | -0.00334 |
| 2025-10-01 | middle | 96,994 | 2.87% | -0.00134 | -0.00261 |
| 2025-10-01 | high | 56,752 | 3.61% | -0.00322 | -0.00514 |
| 2026-01-01 | low | 91,848 | 20.53% | -0.00336 | -0.00336 |
| 2026-01-01 | middle | 90,967 | 20.59% | -0.00053 | -0.00053 |
| 2026-01-01 | high | 72,255 | 20.94% | -0.00604 | -0.00604 |
| 2026-04-01 | low | 85,862 | 5.10% | -0.00011 | -0.00051 |
| 2026-04-01 | middle | 87,896 | 5.05% | +0.00017 | -0.00013 |
| 2026-04-01 | high | 85,176 | 5.28% | +0.00123 | +0.00096 |
| pooled | low | 397,803 | 7.88% | -0.00188 | -0.00255 |
| pooled | middle | 375,848 | 8.13% | -0.00061 | -0.00095 |
| pooled | high | 263,592 | 9.12% | -0.00174 | -0.00204 |

Positive high-minus-low values mean routing benefit increases in the high-difference group. Paired 95% intervals resample seven-day blocks of the same dates for both groups.

| Fold | High − low benefit, USDT | 95% interval |
|---|---:|---:|
| 2025-07-01 | -0.00305 | [-0.00552, -0.00061] |
| 2025-10-01 | +0.00121 | [-0.00156, +0.00399] |
| 2026-01-01 | +0.00267 | [-0.01327, +0.01732] |
| 2026-04-01 | -0.00135 | [-0.00425, +0.00163] |
| pooled | -0.00015 | [-0.00475, +0.00401] |

The pooled high-minus-low benefit is -0.00015 USDT, with paired interval [-0.00475, +0.00401]; this does not establish that routing helps more when the absolute cross-venue difference is high. The quarter-specific estimates vary in sign, and the 2025 Q3 estimate favors the low-difference group. Specialist weights and differences are pooled across seeds at identical origins; inference used saved forecasts only. Gate and OKX source timestamps were checked strictly before decision, although historical exchange timestamps remain a proxy for receipt time.
