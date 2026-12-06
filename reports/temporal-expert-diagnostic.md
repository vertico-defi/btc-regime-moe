# Temporal MoE expert decomposition

Inference only; identical development decisions, three seeds. Hindsight bound is the minimum absolute error achievable by any convex average of the three fixed expert outputs after observing the outcome. It is not a forecast. Errors are USDT.

| Evaluation | Origins | Persistence | Gate expert | Cross expert | Learned mixture | Single temporal | Hindsight bound |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2025-07-01 | 262,063 | 29.4086 | 32.1799 | 30.0103 | 29.0039 | 28.9943 | 22.6231 |
| 2025-10-01 | 261,176 | 40.8757 | 42.6732 | 41.6600 | 40.5970 | 40.5759 | 32.9057 |
| 2026-01-01 | 255,070 | 34.0400 | 35.2369 | 34.2444 | 33.8212 | 33.8087 | 28.9613 |
| 2026-04-01 | 258,934 | 24.9220 | 26.4623 | 25.4326 | 24.7284 | 24.7149 | 19.5319 |
| pooled | 1,037,243 | 32.3149 | 34.1465 | 32.8421 | 32.0404 | 32.0262 | 25.9992 |

See [the aggregate JSON](temporal-expert-diagnostic.json) for mean router weights, per-seed replay checks and comparisons. Checkpoints, source data and per-origin forecasts remain local.

All 12 fold/seed checkpoints reproduced the saved mixture prediction exactly (maximum absolute change difference 0 USDT). Mean router weights pooled across seeds and origins were 30.25% persistence, 25.13% Gate, and 44.62% cross-exchange. The Gate and cross-exchange experts alone have larger pooled MAE than persistence, whereas the learned mixture improves on persistence.

The theoretical bound is 6.0411 USDT below the learned mixture and 6.0270 USDT below the single network on the pooled matched population. It is below the single network on 93.91% of forecast/seed pairs; on 6.09% the single network falls below the fixed-expert convex bound. The realized change lies within the range spanned by the three expert outputs on 24.91% of forecast/seed pairs, where the bound is zero. These are hindsight quantities and are not estimates of achievable live improvement.

The temporal MoE minus single temporal network paired MAE difference is +0.01417 USDT, with 95% seven-day block interval [+0.01055, +0.01792]. The single network has lower MAE in every quarter. Pooled, it has lower absolute error on 50.21% of forecast/seed pairs, so the small average advantage does not arise from universal outperformance.

One follow-up is to give the router a causal summary of the same 32-row history available to the experts, while keeping the experts frozen and comparing against the existing current-row router on identical chronological origins. The hindsight bound shows that the fixed experts span useful outcomes, but does not show that a router can predict the needed weights; this test would measure that directly without conflating the result with expert retraining. The single temporal model remains the benchmark.
