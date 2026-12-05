# Native versus sampled opportunity outcomes: retained evidence

The requested all-origins native replay is blocked: the original hourly Gate source books are no longer in the local archive. Prior scan metadata shows 324 fully valid native days among 365 development dates, but zero development days have all 26 native source hours needed for a buffered replay. All 365 dates have out-of-fold forecasts. Four retained native pilot tapes predate the forecast development year. The 30-second books cannot replace the original event sequence.

Before inspecting outcomes, the prespecified coverage-and-prior-trade-count selection identified these three candidate periods, if their native files are restored:
- 2026-06-27 through 2026-06-29: preceding-day mean trade count 132,904 (activity quantile 10%).
- 2025-09-26 through 2025-09-28: preceding-day mean trade count 234,109 (activity quantile 50%).
- 2026-06-02 through 2026-06-04: preceding-day mean trade count 454,186 (activity quantile 90%).

## Retained native account subset

The original account ledger retains native results for 62 exact-grid, out-of-fold decisions. They were admitted sequentially by an account, so this is not the requested census of overlapping counterfactual signals. All 62 also have resolved sampled outcomes; matching input timestamps does not remove selection bias. Native execution uses the original 500 ms latency, walk, separate 5 bps fees, single trigger and no-stop timeout. Sampled execution uses the next 30-second observations and cannot establish the native path.

Native outcomes: {'expiry': 44, 'target_fill': 14, 'target_slipped': 4}; sampled outcomes: {'expiry': 45, 'target_fill': 12, 'target_slipped': 5}. Native minus sampled mean entry VWAP: -15.55 USDT/BTC; exit VWAP: -31.93 USDT/BTC; P&L: -0.203 USDT per 1,000 USDT entry. Since actual exit times can differ, the exit-price difference is not a slippage estimate.

| Native outcome | Sampled expiry | Sampled target fill | Sampled slipped |
|---|---:|---:|---:|
| expiry | 43 | 0 | 1 |
| target_fill | 1 | 9 | 4 |
| target_slipped | 1 | 3 | 0 |

Frozen signals below use the original fold/seed thresholds. Each table entry averages the three seed-specific means, not three independent samples. P&L contributions sum to the corresponding mean, with each status total divided by all selected entries. The 8–16 selected examples per seed are too few and selective to support a ranking claim.

| Selector | Outcome source | Selected per seed | Mean P&L USDT | Target contribution | Slipped contribution | Timeout contribution |
|---|---|---:|---:|---:|---:|---:|
| volatility | native | 8–8 | -1.699 | +0.531 | +0.238 | -2.468 |
| volatility | sampled | 8–8 | -1.616 | +0.480 | +0.232 | -2.328 |
| nonlinear | native | 12–16 | -2.054 | +0.433 | +0.175 | -2.663 |
| nonlinear | sampled | 12–16 | -1.845 | +0.398 | +0.132 | -2.375 |
| moe | native | 12–15 | -1.935 | +0.459 | +0.138 | -2.531 |
| moe | sampled | 12–15 | -2.047 | +0.277 | +0.134 | -2.458 |

The tiny retained subset supports an execution-discrepancy audit, not a representative head-to-head decision-ranking comparison. Its native and sampled selector ordering is not stable enough to change the full sampled-study conclusion. Do not infer a sequential account return by summing overlapping hypothetical signal P&Ls.

Do not yet train an expected-net-P&L MoE as the next decisive test: first restore the prespecified native periods and measure whether model rankings survive realistic entry and exit paths. Timeout losses warrant inclusion in any later objective, but the currently available native subset is insufficient to validate such a model.

The companion JSON contains seed-specific counts, outcome categories, means and contributions. Per-decision joins and source market data remain local.
