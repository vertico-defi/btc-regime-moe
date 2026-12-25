# Phase 5A unique-package routing reachability

Each row is one distinct fold/upstream package, not six repeated gate-seed/arm comparisons. A reachable origin is a p20 pass whose expert-probability convex hull permits at least two assumed-flat actions.

| Fold | Upstream seed | Eligible | p20 | Reachable | Both sides | Threshold only |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 42 | 516525 | 27667 | 7309 | 43 | 0 |
| 1 | 43 | 516525 | 27682 | 10149 | 109 | 0 |
| 1 | 44 | 516525 | 27711 | 9524 | 326 | 0 |
| 2 | 42 | 506520 | 31946 | 9798 | 10 | 0 |
| 2 | 43 | 506520 | 31914 | 9352 | 11 | 0 |
| 2 | 44 | 506520 | 31958 | 11296 | 34 | 0 |
| 3 | 42 | 522715 | 34613 | 11192 | 8 | 0 |
| 3 | 43 | 522715 | 34586 | 12912 | 90 | 0 |
| 3 | 44 | 522715 | 34597 | 10329 | 20 | 0 |

Totals across the nine packages: 4,637,280 eligible, 282,674 p20, 91,861 reachable, 651 both-sides, and 0 threshold-only origins.

Expert probability and logit distributions, along with comparison-specific changed-call counts, are in `unique_forecasts.json`. Repeated histories are not independent samples.
