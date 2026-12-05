# Sampled 15-minute opportunity probabilities

The earlier Gate study’s primary scenario used a +20 bps net target, no stop and a 30-minute timeout. Its documented sensitivity used a −25 bps stop and a 15-minute timeout. This experiment uses that sensitivity as a 30-second sampled-trigger proxy, not the primary scenario or a recreation of its continuous feed and 500 ms fills. Entry uses the first subsequent grid snapshot whose book was available at least 500 ms after decision. The timeout is 15 minutes after that sampled entry. Profit or stop coinciding with the timeout grid point is excluded as an ambiguous tie.

Fixed-size assumptions: 0.001 BTC, displayed top size on both sides, 5 bps on each side; P&L thresholds use entry gross notional. A target/loss outcome means an observed grid mark, not a confirmed delayed fill. Missing entry, missing or insufficient quote depth before the first observed outcome, and deadline ties are excluded and counted; continuous intrabar first passage, slippage, queue and market impact are unresolved for every case. The label window conservatively purges 31 bars before splits.

## Evaluation

Multiclass Brier is the mean sum of squared errors across target-first, stop-first and timeout probabilities; target Brier is the binary score for target-first. Lower is better. The selected group uses each model’s 95th-percentile target probability on inner validation; evaluation rates can differ. Downside is the minimum sampled net quote return through the first observed outcome, clipped at zero.

| Model | Origins per seed | Multiclass Brier | Target Brier | Selected per seed | Actual signal rate | Target-first selected | Mean downside selected |
|---|---:|---:|---:|---:|---:|---:|---:|
| moe | 1,014,273 | 0.45506 | 0.07751 | 103,006 | 10.16% | 23.07% | -0.227% |
| nonlinear | 1,014,273 | 0.45749 | 0.07835 | 107,532 | 10.60% | 23.13% | -0.227% |
| volatility | 1,014,273 | 0.46039 | 0.07783 | 108,019 | 10.65% | 22.77% | -0.226% |

## Paired seven-day intervals

| Comparison | Difference | 95% interval |
|---|---:|---|
| moe_minus_nonlinear_brier | -0.002435 | [-0.004658, -0.000338] |
| moe_minus_volatility_brier | -0.005331 | [-0.007517, -0.002907] |
| moe_minus_nonlinear_target_brier | -0.000837 | [-0.001452, -0.000288] |
| moe_minus_volatility_target_brier | -0.000312 | [-0.000679, +0.000076] |
| moe − volatility target_first_selected | +0.3014% | [-0.3069%, +0.9172%] |
| moe − volatility downside_selected | -0.0015% | [-0.0028%, -0.0002%] |
| nonlinear − volatility target_first_selected | +0.3623% | [-0.2518%, +0.9564%] |
| nonlinear − volatility downside_selected | -0.0015% | [-0.0027%, -0.0003%] |
| moe − nonlinear target_first_selected | -0.0609% | [-0.2357%, +0.1312%] |
| moe − nonlinear downside_selected | -0.0000% | [-0.0004%, +0.0004%] |

## Label accounting

Reason counts below cover all UTC grid decisions in the four evaluation quarters with a full 31-bar split purge, before feature eligibility. `entry_missing`, `path_missing_or_depth`, and `barrier_timeout_tie` are unresolved and not assigned a class. A target or loss observed before a later missing quote retains its already-observed class.

| Evaluation start | Target | Stop | Timeout | Entry missing | Path missing/depth | Deadline tie |
|---|---:|---:|---:|---:|---:|---:|
| 2025-07-01 | 11,511 | 51,388 | 195,140 | 797 | 4,075 | 2,018 |
| 2025-10-01 | 28,204 | 85,570 | 146,138 | 928 | 1,616 | 2,473 |
| 2026-01-01 | 32,492 | 89,915 | 130,655 | 1,469 | 2,269 | 2,369 |
| 2026-04-01 | 21,028 | 71,123 | 160,189 | 1,144 | 6,327 | 2,238 |

Calibration bins and fold/seed counts are in `opportunity-probability.json`. Scores are conditional on labels being observable; excluded paths can differ systematically. Data and model design remain developmental. July–August 2026 and later dates are excluded from selection.

Exact source protocol: `studies/gate_target_replay/PROTOCOL.md` in the local research workspace. The earlier sensitivity used 1,000 USDT gross notional, multi-level fills, 500 ms order latency, and continuous sequence-validated updates; this proxy instead uses the requested 0.001 BTC top-level scenario and coarse 30-second observations.
