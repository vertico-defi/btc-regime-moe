# Nested chronological midpoint comparison

Both models use the same 16 causal features and origins. Within each fold, the final 30 days before the evaluation quarter are reserved for learning-rate and epoch selection. The preceding data fit scaling and weights. Each row averages three fixed seeds; the quarter was not used for selection. Two Adam learning rates (0.001 and 0.005) and epochs 1–8 were tested under MAE. July–August 2026 was not loaded.

| Evaluation start | n per seed | Linear MAE | Dynamic MoE MAE | MoE − linear |
|---|---:|---:|---:|---:|
| 2025-07-01 | 262,303 | 29.17574 | 29.12885 | -0.04690 |
| 2025-10-01 | 261,416 | 40.70681 | 40.65354 | -0.05327 |
| 2026-01-01 | 255,280 | 33.91993 | 33.86227 | -0.05766 |
| 2026-04-01 | 259,174 | 24.77313 | 24.75828 | -0.01485 |

Pooled origin-weighted and seed-averaged MoE minus linear MAE: -0.04315 USDT. The 3 seed results per day are correlated reruns, not independent days; see `nested-daily.json` for paired daily results.

At learning rate 0.005, epoch 8 had lower inner-validation MAE than epoch 3 in all 12 fold/seed runs. Nine of 12 selected MoE runs chose epoch 8, the search boundary; this shows continued improvement in the tested range but does not establish that training had converged. The comparison remains developmental: features and architecture were chosen using earlier studies.

The raw learning-curve data and model checkpoints are local under `runs/nested/`; the aggregate figure is in `reports/figures/nested_learning_curves.png`.
