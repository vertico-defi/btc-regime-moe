# OKX sub-bar trade timing: exploratory 60-second midpoint forecast

See the [registered protocol](okx-trade-timing-protocol.md). Generalist forecasts are frozen; identical reconciled origins are used for each model. Negative differences favor the timing correction. Paired 95% intervals resample seven-day calendar blocks, grouping seeds within dates.

| Fold | Calibration origins | Scoring origins / before | Generalist | Whole-bar correction | Timing correction | Timing − whole [95%] | Timing − generalist [95%] |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2025-07-01 | 85,929 | 176,132 / 176,132 | 28.1470 | 28.1469 | 28.1475 | +0.00063 [-0.00089, +0.00218] | +0.00047 [-0.00109, +0.00196] |
| 2025-10-01 | 85,454 | 175,720 / 175,720 | 39.3394 | 39.3393 | 39.3416 | +0.00235 [+0.00130, +0.00338] | +0.00220 [+0.00047, +0.00390] |
| 2026-01-01 | 84,733 | 170,335 / 170,335 | 37.2554 | 37.2547 | 37.2544 | -0.00026 [-0.00065, +0.00014] | -0.00099 [-0.00215, +0.00020] |
| 2026-04-01 | 84,161 | 174,771 / 174,771 | 24.6911 | 24.6914 | 24.6922 | +0.00084 [+0.00007, +0.00159] | +0.00114 [-0.00158, +0.00413] |
| pooled | 340,277 | 696,958 / 696,958 | 32.3283 | 32.3282 | 32.3291 | +0.00090 [+0.00031, +0.00151] | +0.00072 [-0.00031, +0.00177] |

[Aggregate JSON](okx-trade-timing-results.json) includes percentage improvements, full per-month reconciliation counts and coverage. Historical exchange timestamps proxy receipt time; no local receipt timestamps are available. Verified empty subwindows are zero; incomplete or unreconciled bars are excluded. Raw trades and per-origin records remain local.

The timing correction did not beat both controls. Pooled, it was 0.000898 USDT worse than the whole-bar correction, a 0.00278% deterioration, with paired interval [+0.000307, +0.001507]. It was 0.000716 USDT worse than the generalist, a 0.00222% deterioration, with interval [-0.000309, +0.001767], which includes zero. The whole-bar correction itself differed from the generalist by -0.000181 USDT, interval [-0.000921, +0.000617]. These are exploratory development results.

The local scan examined 1,137,600 full bars from June 2025 through June 2026; 1,137,596 reconciled and four were marked missing due to count/volume mismatches. None of those four occurred among the eligible calibration or scoring origins: all 340,277 calibration and 696,958 scoring origins survived. The scan found 21 verified empty preceding-25-second windows and 40,762 verified empty last-five-second windows; these are valid zeros, not missing data.

For an independent raw-tape example at decision 2025-07-01 00:00:30 UTC, the preceding 25 seconds had 310 trades and signed volume -0.89521998 BTC; the last five seconds had 70 trades and signed volume +0.31255370 BTC. Whole-bar signed volume was -0.58266628 BTC and the timing feature was +0.0983195392 BTC/s. All timestamps are exchange timestamps, not observed local receipt times.
