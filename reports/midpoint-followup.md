# Midpoint follow-up

The frozen held-out sample has 99,450 origins over 35 UTC dates. The MoE won 34 days; persistence won 1. The pooled persistence-minus-MoE MAE is 0.087198 USDT, with 95% UTC-day cluster bootstrap interval [0.076411, 0.097762] using 10,000 draws. Days are resampled as independent clusters; uncertainty from dependence across days is not modeled.

| Sample | n | Persistence | Difference-only | MoE |
|---|---:|---:|---:|---:|
| 2025-07-01 to 2025-10-01 (exclusive) | 262,303 | 29.418607 | 29.377242 | 29.349613 |
| 2025-10-01 to 2026-01-01 (exclusive) | 261,416 | 40.886840 | 40.857180 | 40.785896 |
| 2026-01-01 to 2026-04-01 (exclusive) | 255,280 | 34.047145 | 34.026495 | 33.928455 |
| 2026-04-01 to 2026-07-01 (exclusive) | 259,174 | 24.918745 | 24.875823 | 24.816172 |

Held-out frozen model: persistence 17.859440; contemporaneous 17.772242; original delay 17.891879; corrected delay 17.858143 USDT MAE. All four use the same origins.

The corrected delay uses the previous valid archived 30-second OKX feature row, recomputes its midpoint minus the current Gate midpoint, and recomputes age from the prior OKX exchange timestamp at the current decision. The older test shifted the already-computed cross-venue difference and age. Both assume the exchange timestamp was immediately observable; actual historical feed receipt times are unavailable.

The four expanding training folds end at each validation start, and training labels reaching the cutoff are excluded. The difference-only model is intercept plus OKX–Gate midpoint difference, fitted by minimizing training absolute error; the full MoE uses the previously selected 336-step architecture and a fixed three-epoch schedule. Both use identical validation origins. The model design and context were informed by earlier development on some of these dates, so these comparisons are exploratory. July–August 2026 has already been used for the prior held-out study and for the frozen analysis here. No fresh eligible later dates were available locally for independent confirmation.

Frozen checkpoint SHA-256: `bde634658886df9213d9bd025e82f4f3a55c51675c3afefd770f3e4558624afc`. Original artifacts are unchanged; per-origin records remain local.
