# Gate 60-second midpoint: Albers Equation (3) with top-20-calibrated order sizes

The requested four-quarter comparison is **not supported by the available complete book walks**. In the January–March 2026 quarter only 774 of 255,280 otherwise eligible evaluation decisions have all four features. In the April–June quarter the matched inner-validation slice has only 347 decisions. The training command skips a fold if any of training, validation or evaluation has fewer than 1,000 matched origins. It does not change order sizes after observing outcomes. No four-quarter pooled estimate or general conclusion is claimed.

The 18-input baseline and the 22-input two-expert MoE were refitted on identical matched origins for the first two quarters, with training-only scaling, three seeds, expanding folds, 30-day inner validation, two learning rates, maximum 20 epochs, and patience four. The additional inputs enter the relevant Gate expert, cross-exchange expert and router. This increases the parameter count from 517 to 613; a difference can reflect both the inputs and increased capacity. Persistence predicts the current Gate midpoint. These are exploratory results on the selected complete-depth subset, not the original full population. Seeds are combined within dates for the paired seven-day circular block bootstrap.

| Evaluation quarter | Matched origins | Persistence MAE USDT | 18-input MoE MAE | 22-input MoE MAE | 22 minus 18 MAE | Paired 95% seven-day interval |
|---|---:|---:|---:|---:|---:|---:|
| 2025 Q3 | 61,525 | 27.0914 | 27.0076 | 26.9936 | -0.0140 | [-0.0221, -0.0065] |
| 2025 Q4 | 21,302 | 39.2978 | 39.0906 | 39.0776 | -0.0130 | [-0.0267, 0.0019] |
| 2026 Q1 | 774 | — | — | — | — | Too few matched evaluation origins |
| 2026 Q2 | 27,081 | — | — | — | — | Only 347 matched inner-validation origins |

The complete four-feature coverage is 23.46%, 8.15%, 0.30%, and 10.45% respectively. The 2026 Q1 774 origins fall on 66 days; 264 occur on the first two days. The Q1 matched training and validation counts are 92,983 and 1,284; Q2 counts are 115,794 and 347. These counts do not include repeated seeds.

## Where the fixed notional would fill

Percentages are pooled over the 1,038,173 distinct otherwise eligible development-quarter decision times, before the four-feature filter. A snapshot belongs to exactly one category per venue and side. Buys walk asks, sells walk bids.

| Feature | Level 1 | Levels 2–20 | Exceeds visible depth |
|---|---:|---:|---:|
| Gate buy | 22.76% | 36.66% | 40.59% |
| Gate sell | 23.58% | 36.95% | 39.47% |
| OKX buy | 12.79% | 39.21% | 48.00% |
| OKX sell | 12.15% | 37.97% | 49.88% |

All four features are simultaneously available for **110,682 / 1,038,173 decisions (10.66%)**. Per-quarter side counts and feature variation are in [btc-bookwalk-coverage.json](btc-bookwalk-coverage.json). The paired partial-quarter results are in [btc-bookwalk-results.json](btc-bookwalk-results.json). The five-basis-point order-size calibration is limited to observed top-20 depth, and the band is usually not fully covered; see [liquidity-eth-start.md](liquidity-eth-start.md).

The two observed quarters each favor the extra inputs by about 0.014 USDT, with the second interval including zero. The low and uneven coverage prevents deciding whether this holds across the four quarters or across the original decision population. July–August 2026 and all registered confirmation dates were excluded.
