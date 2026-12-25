# Phase 5A predictive scoring addendum

These are unweighted means of the three fold-level means, each of which averages nine crossed seed pairs. Dates repeat across seed pairs; these are descriptive summaries, not independent samples. Direction metrics use observed hits, and joint log loss includes observed neither outcomes. C-adjusted probabilities are scoring-only and do not change trades.

| Condition | Gate | Probability | Direction log loss | Direction Brier | Joint log loss |
|---|---|---|---:|---:|---:|
| X1 | A | raw | 0.655292 | 0.231660 | 0.191576 |
| X1 | A | C_adjusted | 0.652386 | 0.230428 | 0.191515 |
| X1 | N | raw | 0.655147 | 0.231599 | 0.191570 |
| X1 | N | C_adjusted | 0.652425 | 0.230445 | 0.191516 |
| X1H | A | raw | 0.655281 | 0.231656 | 0.191576 |
| X1H | A | C_adjusted | 0.652417 | 0.230441 | 0.191516 |
| X1H | N | raw | 0.655322 | 0.231676 | 0.191577 |
| X1H | N | C_adjusted | 0.652483 | 0.230472 | 0.191519 |

Complete per-fold, per-screen, raw and adjusted metrics, reliability bins, gate summaries, unique-bank expert scores, C slopes, and valid/undefined counts are in `predictive_scores.json`. These results are retrospective, gross and conditional on fixed fitted models.
