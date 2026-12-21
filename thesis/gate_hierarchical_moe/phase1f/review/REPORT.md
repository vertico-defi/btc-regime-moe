# Phase 1F. Probability calibration and trade timing

Phase 1E changed the breakout and direction probabilities together. This retrospective replay changed one at a time to measure how each affected the difference in annualised gross Sharpe. The comparison used the same Gate BTC/USDT development years (2023–2025), parameters and trading rules. The two original settings supplied 54 annual accounts, and the two mixed settings supplied 54 new accounts.

P2 follows a trend with strength conditioned on sign and volatility. Q follows displacement from the trailing mean. In the disagreement group D, trend and displacement have the same sign, so following trend conflicts with reverting to the mean. QD uses Q exactly in D and is neutral elsewhere.

In a two-digit cell, the first digit selects breakout calibration and the second direction calibration. Each 0 uses raw probabilities and each 1 applies the original calibration. The decision rule combines the training hit-rate cutoff with conditional direction cutoffs of 0.55 and 0.45. Only a flat account can enter. The midpoint replay uses synthetic shorts, 100 ms entry latency, barriers at ±0.5%, a ten-minute deadline, delayed exits and the original recovery rule. Costs are zero.

**Mean linked gross metrics, computed within each seed first.**

| Cell / arm | Return | Sharpe | Drawdown | Turnover |
| --- | --- | --- | --- | --- |
| 00 / P2 | -46.30% | -0.5956 | 67.81% | 56,930.7 |
| 00 / Q | -11.42% | +0.0065 | 47.33% | 66,242.7 |
| 00 / QD | -27.03% | -0.2152 | 57.36% | 64,912.0 |
| 10 / P2 | -24.89% | -0.2248 | 53.64% | 43,586.7 |
| 10 / Q | +26.99% | +0.4228 | 39.09% | 49,871.3 |
| 10 / QD | +8.91% | +0.2377 | 44.66% | 48,864.0 |
| 01 / P2 | -41.33% | -0.4495 | 56.82% | 64,212.0 |
| 01 / Q | -49.29% | -0.5861 | 64.73% | 70,464.0 |
| 01 / QD | -37.62% | -0.3747 | 59.57% | 68,098.7 |
| 11 / P2 | -14.36% | -0.0434 | 37.26% | 48,260.7 |
| 11 / Q | -21.57% | -0.1459 | 48.82% | 52,563.3 |
| 11 / QD | +1.32% | +0.1540 | 41.55% | 50,865.3 |

Each account compounds 1,096 UTC daily returns including idle days across three years. Sharpe uses the daily arithmetic mean divided by sample standard deviation, multiplied by the square root of 365. The risk-free rate is zero. Drawdown uses the 100 ms equity path with peaks carried across years. A round trip adds two turnover units. The three seeds share the same historical dates.

## Changing one probability scale at a time

For each pair, S is the first arm's linked Sharpe minus the second's, averaged over matched seeds. Each effect compares S across cells. For example, 10 minus 00 changes breakout calibration at raw direction probabilities. The interaction measures how much the effect of one calibration changes when the other is already active.

I = S11 − S10 − S01 + S00. The total change is (S10 − S00) + (S01 − S00) + I.

**Sharpe differences and changes with paired seven-day 95% intervals.**

| Setting or change | P2-Q | QD-Q | P2-QD |
| --- | --- | --- | --- |
| Both raw | -0.602 [-1.423, +0.092] | -0.222 [-0.492, +0.024] | -0.380 [-1.236, +0.374] |
| Breakout only | -0.648 [-1.388, -0.012] | -0.185 [-0.419, +0.036] | -0.462 [-1.215, +0.174] |
| Direction only | +0.137 [-0.559, +0.870] | +0.211 [-0.222, +0.642] | -0.075 [-0.709, +0.578] |
| Both calibrated | +0.102 [-0.524, +0.852] | +0.300 [-0.061, +0.709] | -0.197 [-0.768, +0.435] |
| 10 minus 00 | -0.045 [-0.504, +0.446] | +0.037 [-0.117, +0.220] | -0.082 [-0.550, +0.401] |
| 11 minus 01 | -0.034 [-0.430, +0.448] | +0.088 [-0.211, +0.409] | -0.123 [-0.499, +0.301] |
| 01 minus 00 | +0.739 [-0.102, +1.707] | +0.433 [-0.065, +0.958] | +0.306 [-0.527, +1.255] |
| 11 minus 10 | +0.750 [+0.069, +1.611] | +0.485 [+0.067, +0.928] | +0.265 [-0.395, +1.078] |
| Interaction | +0.011 [-0.520, +0.622] | +0.052 [-0.278, +0.384] | -0.040 [-0.542, +0.523] |
| Breakout mean | -0.040 [-0.368, +0.339] | +0.063 [-0.112, +0.264] | -0.102 [-0.430, +0.264] |
| Direction mean | +0.744 [+0.036, +1.621] | +0.459 [+0.032, +0.923] | +0.285 [-0.406, +1.108] |
| 11 minus 00 | +0.705 [-0.076, +1.712] | +0.522 [+0.081, +1.035] | +0.183 [-0.623, +1.129] |

The two mean effects average over the two orders of calibration and sum to the total. This divides the interaction equally by convention. The direct P2 minus Q difference equals P2 minus QD plus QD minus Q for each cell. Interval endpoints do not add.

For P2-Q, breakout calibration contributed -0.040 Sharpe units and direction calibration +0.744, averaged across change orders. The breakout effect retains its sign when direction calibration changes. The direction effect retains its sign when breakout calibration changes. The interaction interval includes zero.

For QD-Q, breakout calibration contributed +0.063 Sharpe units and direction calibration +0.459, averaged across change orders. The breakout effect retains its sign when direction calibration changes. The direction effect retains its sign when breakout calibration changes. The interaction interval includes zero.

## Which entries changed after abstention?

Each cell, year and seed was matched on entry timestamp and side. Skipping a call outside D may free an account for a later D trade. Net counts cannot identify a one-to-one substitution.

**Matched and unique entries across three seeds. A is the first arm, B the second.**

| Pair / cell | Common | A only in D | B only in D | B only outside D | Net in D |
| --- | --- | --- | --- | --- | --- |
| QD-Q / 00 | 91,044 | 6,324 | 3,000 | 5,320 | 3,324 |
| QD-Q / 10 | 68,898 | 4,398 | 2,038 | 3,871 | 2,360 |
| QD-Q / 01 | 86,926 | 15,222 | 9,168 | 9,602 | 6,054 |
| QD-Q / 11 | 67,567 | 8,731 | 4,996 | 6,282 | 3,735 |
| P2-QD / 00 | 46,116 | 39,280 | 51,252 | 0 | -11,972 |
| P2-QD / 10 | 37,610 | 27,770 | 35,686 | 0 | -7,916 |
| P2-QD / 01 | 55,338 | 40,980 | 46,810 | 0 | -5,830 |
| P2-QD / 11 | 44,113 | 28,278 | 32,185 | 0 | -3,907 |

Summing log(1 + trade return) gives linked log growth. Common trades cancel. Inside D we subtract unique Q trades from unique QD trades. Outside D only Q enters, so its contribution changes sign. These differences add for log growth alone.

**QD minus Q contributions in cumulative log units, averaged over seeds.**

| Cell | QD only in D | Less Q only in D | Net in D | Outside D | Total |
| --- | --- | --- | --- | --- | --- |
| 00 | -0.21030 | +0.12074 | -0.08956 | -0.10419 | -0.19375 |
| 10 | -0.12817 | +0.05405 | -0.07412 | -0.07926 | -0.15338 |
| 01 | +0.08650 | +0.09680 | +0.18330 | +0.02423 | +0.20752 |
| 11 | +0.15965 | +0.10639 | +0.26604 | -0.00969 | +0.25635 |

With both streams calibrated, QD recorded +3,735 net entries in D relative to Q. The changed set of D trades contributed +0.26604 log units, while abstaining elsewhere contributed -0.00969. Those contributions in the raw replay were -0.08956 and -0.10419 respectively.

**Why the other account missed an unmatched D trade.**

| Pair / cell | Direction only | State only | Both | Neither |
| --- | --- | --- | --- | --- |
| QD-Q / 00 | 0 | 9,324 | 0 | 0 |
| QD-Q / 10 | 0 | 6,436 | 0 | 0 |
| QD-Q / 01 | 0 | 24,390 | 0 | 0 |
| QD-Q / 11 | 0 | 13,727 | 0 | 0 |
| P2-QD / 00 | 37,582 | 37,939 | 15,011 | 0 |
| P2-QD / 10 | 27,458 | 26,430 | 9,568 | 0 |
| P2-QD / 01 | 30,270 | 43,644 | 13,876 | 0 |
| P2-QD / 11 | 22,848 | 28,586 | 9,029 | 0 |

State includes open positions, pending exits and closing ticks. Inside D, QD and Q call identically. P2 and QD can differ at the direction threshold.

## Consistency across years and resampling horizons

**Annual differences and calibration effects in Sharpe units.**

| Pair / year | 00 | 10 | 01 | 11 | Breakout | Direction | Interaction |
| --- | --- | --- | --- | --- | --- | --- | --- |
| P2-Q / 2023 | +0.217 | +0.304 | +0.191 | -0.347 | -0.225 | -0.338 | -0.625 |
| P2-Q / 2024 | -0.529 | -0.851 | +0.129 | +0.389 | -0.031 | +0.949 | +0.582 |
| P2-Q / 2025 | -1.025 | -0.791 | +0.328 | +0.241 | +0.074 | +1.193 | -0.322 |
| QD-Q / 2023 | +0.285 | +0.120 | +0.495 | +0.221 | -0.219 | +0.155 | -0.109 |
| QD-Q / 2024 | -0.345 | -0.175 | +0.074 | +0.536 | +0.315 | +0.565 | +0.292 |
| QD-Q / 2025 | -0.551 | -0.504 | +0.225 | +0.081 | -0.049 | +0.680 | -0.192 |
| P2-QD / 2023 | -0.068 | +0.184 | -0.303 | -0.568 | -0.006 | -0.493 | -0.517 |
| P2-QD / 2024 | -0.184 | -0.676 | +0.055 | -0.147 | -0.347 | +0.384 | +0.290 |
| P2-QD / 2025 | -0.474 | -0.287 | +0.104 | +0.160 | +0.122 | +0.513 | -0.131 |

For P2-Q, the change from 00 to 11 changes sign across years. The annual values are -0.563, +0.918, +1.266. Sign reversals occurred in the mean breakout and direction effects.

For QD-Q, the change from 00 to 11 changes sign across years. The annual values are -0.064, +0.880, +0.632. Sign reversals occurred in the mean breakout effect.

Annual estimates are descriptive. Linking all years produces a different mean and volatility. Each of 5,000 draws per width resampled contiguous UTC day blocks with replacement inside each year, truncated to that year's length. Matched dates across cells, arms and seeds preserved pairing. All changes were recomputed within each draw.

**Pointwise percentile 95% intervals by block length.**

| Comparison | Three days | Seven days | Fourteen days |
| --- | --- | --- | --- |
| P2-Q / Breakout mean | [-0.386, +0.326] | [-0.368, +0.339] | [-0.374, +0.317] |
| P2-Q / Direction mean | [+0.005, +1.577] | [+0.036, +1.621] | [+0.056, +1.594] |
| P2-Q / Interaction | [-0.572, +0.572] | [-0.520, +0.622] | [-0.435, +0.612] |
| P2-Q / 11 minus 00 | [-0.111, +1.610] | [-0.076, +1.712] | [-0.068, +1.690] |
| QD-Q / Breakout mean | [-0.120, +0.248] | [-0.112, +0.264] | [-0.083, +0.270] |
| QD-Q / Direction mean | [+0.031, +0.902] | [+0.032, +0.923] | [+0.056, +0.957] |
| QD-Q / Interaction | [-0.278, +0.359] | [-0.278, +0.384] | [-0.237, +0.411] |
| QD-Q / 11 minus 00 | [+0.069, +0.989] | [+0.081, +1.035] | [+0.102, +1.090] |

All comparisons had 5,000 valid draws at each block length.

These comparisons followed inspection of Phase 1E on previously studied years. Their intervals are exploratory and unadjusted for multiple comparisons. The original calibrated P2 minus Q result remains the Phase 1E comparison. The replay cannot establish net profitability, a learned reversion effect or an advantage from nonlinear gating. No calibration setting was selected.
