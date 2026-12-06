# Frozen-expert router history study

See the [registered protocol](router-history-protocol.md). Lower MAE is better; all comparisons use identical origins and the frozen experts evaluated on the real ordered history. Error differences are USDT, with paired seven-day intervals.

| Fold | Origins | Persistence | Original router | Control router | History router | Single temporal | History − control [95%] | History − single [95%] |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2025-07-01 | 262,063 | 29.4086 | 29.0039 | 29.0096 | 29.0023 | 28.9943 | -0.0073 [-0.0123, -0.0021] | +0.0080 [-0.0011, +0.0169] |
| 2025-10-01 | 261,176 | 40.8757 | 40.5970 | 40.5944 | 40.5947 | 40.5759 | +0.0003 [-0.0046, +0.0056] | +0.0188 [+0.0124, +0.0251] |
| 2026-01-01 | 255,070 | 34.0400 | 33.8212 | 33.8148 | 33.8117 | 33.8087 | -0.0032 [-0.0062, +0.0002] | +0.0029 [-0.0036, +0.0091] |
| 2026-04-01 | 258,934 | 24.9220 | 24.7284 | 24.7276 | 24.7262 | 24.7149 | -0.0015 [-0.0036, +0.0006] | +0.0112 [+0.0064, +0.0158] |
| pooled | 1,037,243 | 32.3149 | 32.0404 | 32.0394 | 32.0365 | 32.0262 | -0.0029 [-0.0051, -0.0007] | +0.0103 [+0.0065, +0.0142] |

[Aggregate JSON](router-history-results.json) includes the direct history-versus-original-router intervals. Per-origin records, caches and checkpoints remain local.

The history router reduced pooled MAE by 0.00290 USDT relative to the repeated-row control, with paired 95% interval [-0.00514, -0.00074]. Its point estimate was better in three of four quarters; only the 2025 Q3 quarterly interval excludes zero. The history router was 0.00389 USDT better than the original router pooled, interval [-0.00634, -0.00142].

The history router did not close the gap to the single temporal network: its pooled MAE was 0.01028 USDT higher, interval [+0.00650, +0.01417]. All twelve frozen checkpoint caches reproduced their saved original-router forecasts exactly; their local metadata records source and cache SHA-256 values. The control and history routers always mix identical expert predictions from real ordered history. Expert forecasts were trained on the training slice, so the new router training uses in-sample expert outputs; the inner-validation and evaluation periods remain disjoint and chronological.
