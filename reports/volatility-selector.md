# 15-minute forecast direction versus volatility

All selectors use the same eligible decision population. Each selects above its own 95th percentile on the fold’s inner validation; the evaluation signal rates differ. The full-path sample requires 0.001 BTC displayed at entry and each of 30 sampled exits; incomplete paths are excluded and counted. Three seed runs are correlated, not independent samples.

| Group | Selected per seed (11 / 23 / 37) | Full path coverage | Sampled +0.2% net hit | Mean sampled downside | Mean net terminal |
|---|---|---:|---:|---:|---:|
| all | 1,037,333 / 1,037,333 / 1,037,333 | 97.85% | 10.165% | -0.226% | -0.101% |
| volatility | 109,684 / 109,684 / 109,684 | 95.45% | 27.418% | -0.327% | -0.100% |
| nonlinear | 67,352 / 68,613 / 71,581 | 95.92% | 20.331% | -0.286% | -0.095% |
| moe | 82,657 / 81,102 / 79,697 | 95.51% | 22.525% | -0.305% | -0.097% |

The volatility selector is the standard deviation of past Gate midpoint changes over the prior 336 steps. Downside is the minimum sampled bid-based net return along the same 15-minute path, clipped at zero. Terminal return uses only the preset 15-minute bid. Seven-day paired day-block comparisons below resample the same days for each selector; selection sets differ.

| Comparison | Metric | Difference | 95% interval |
|---|---|---:|---|
| moe − volatility | hit_rate | -4.89301% | [-7.91020%, -2.68758%] |
| moe − volatility | mean_downside | +0.02160% | [+0.00715%, +0.04135%] |
| moe − volatility | mean_terminal | +0.00224% | [-0.00609%, +0.01099%] |
| nonlinear − volatility | hit_rate | -7.08687% | [-9.94764%, -5.00479%] |
| nonlinear − volatility | mean_downside | +0.04076% | [+0.02690%, +0.05994%] |
| nonlinear − volatility | mean_terminal | +0.00497% | [-0.00395%, +0.01412%] |
| moe − nonlinear | hit_rate | +2.19386% | [+1.37048%, +3.06425%] |
| moe − nonlinear | mean_downside | -0.01916% | [-0.02493%, -0.01355%] |
| moe − nonlinear | mean_terminal | -0.00273% | [-0.00633%, +0.00087%] |

Assumptions: 0.001 BTC, displayed top size at entry and all exits, 5 bps on each side, immediate hypothetical fills, no queue, latency, impact, or slippage. Signals overlap. Sampled quote hits are not verified trades and may miss intrabar paths. Data are development folds only; July–August 2026 and later dates are excluded.
