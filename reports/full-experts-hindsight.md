# Full-experts convex-blend hindsight bound

Inference only on saved development forecasts. The bound chooses the realized change when it falls between the two predictions and otherwise chooses the nearer prediction. It uses the outcome and is not an achievable forecast. Paired 95% intervals use seven-day daily blocks, grouping seeds within dates.

| Fold | Origins | Generalist | Specialist | Constant | Router | Hindsight bound | Disagreement | Bracket | Router − bound [95%] |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2025-07-01 | 262,063 | 28.9943 | 29.5974 | 28.9943 | 28.9934 | 26.9838 | 4.6242 | 9.31% | +2.0096 [+1.9267, +2.0857] |
| 2025-10-01 | 261,176 | 40.5759 | 41.7020 | 40.5745 | 40.5725 | 37.1620 | 7.9539 | 9.99% | +3.4105 [+3.2048, +3.6045] |
| 2026-01-01 | 255,070 | 33.8087 | 34.0357 | 33.8087 | 33.8056 | 31.9893 | 3.8659 | 7.03% | +1.8163 [+1.6885, +1.9676] |
| 2026-04-01 | 258,934 | 24.7149 | 25.2750 | 24.7146 | 24.7150 | 22.8216 | 4.3467 | 9.00% | +1.8934 [+1.7942, +2.0103] |
| pooled | 1,037,243 | 32.0262 | 32.6577 | 32.0257 | 32.0243 | 29.7385 | 5.2068 | 8.84% | +2.2858 [+2.1032, +2.4821] |

[Aggregate JSON](full-experts-hindsight.json) gives paired intervals for available room and captured improvement, as well as router versus constant. Forecasts remain local.

Pooled, the hindsight improvement over the generalist is 2.28766 USDT MAE, paired 95% interval [2.10494, 2.48429]. The actual generalist-minus-router improvement is 0.00184 USDT, interval [-0.00007, 0.00375], or about 0.08% of the point-estimated hindsight room. This ratio describes the magnitude of the observed point estimates; the bound uses the outcome and is not an achievable expected gain. The router-minus-constant pooled difference is -0.00139 USDT, interval [-0.00325, 0.00045].

The 12 saved router forecasts recombine from the stored generalist, specialist and weight within 0.000003 USDT; tiny differences arise because the stored generalist prediction comes from a separate saved inference pass. The generalist and specialist predictions bracket the outcome on 8.84% of forecast/seed pairs. Identical origins and outcomes were verified across seeds within each fold; fresh confirmation dates were not accessed.
