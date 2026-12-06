# 60-second midpoint: temporal expert comparison

See the [registered protocol](temporal-moe-protocol.md). Errors are USDT; negative paired differences favor the temporal MoE. All models use identical origins within each fold.

| Fold | Origins | Persistence | Original | Matched latest | Temporal MoE | Single temporal | Primary Δ [95%] |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2025-07-01 | 262,063 | 29.4086 | 29.0214 | 29.0044 | 29.0039 | 28.9943 | -0.0005 [-0.0108, +0.0096] |
| 2025-10-01 | 261,176 | 40.8757 | 40.6006 | 40.6039 | 40.5970 | 40.5759 | -0.0069 [-0.0130, -0.0003] |
| 2026-01-01 | 255,070 | 34.0400 | 33.8448 | 33.8373 | 33.8212 | 33.8087 | -0.0161 [-0.0268, -0.0060] |
| 2026-04-01 | 258,934 | 24.9220 | 24.7520 | 24.7485 | 24.7284 | 24.7149 | -0.0201 [-0.0236, -0.0164] |
| pooled | 1,037,243 | 32.3149 | 32.0573 | 32.0512 | 32.0404 | 32.0262 | -0.0108 [-0.0155, -0.0062] |

The [machine-readable aggregate](temporal-moe-results.json) includes skill versus persistence and paired temporal-versus-single and temporal-versus-original intervals. Raw forecasts and checkpoints remain local.
