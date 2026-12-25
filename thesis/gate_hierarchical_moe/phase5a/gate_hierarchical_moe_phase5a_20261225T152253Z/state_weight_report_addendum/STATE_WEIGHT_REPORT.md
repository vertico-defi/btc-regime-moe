# Phase 5A state-weight diagnostic

The all-hit rows below include only validation- and evaluation-supported states. Each configuration has 45 repeated gate-seed rows representing 15 unique fold/upstream/state cells; shared dates and gate seeds are not independent. A positive log-loss difference means the validation-selected expert did worse than the equal mixture on evaluation hits.

| Condition | Gate | Mean selected weight | Mean selected-minus-equal log loss | Stable winner rows |
|---|---|---:|---:|---:|
| X1 | A | 0.236027 | +0.000637 | 6/45 |
| X1 | N | 0.253377 | +0.000637 | 6/45 |
| X1H | A | 0.239331 | +0.000637 | 6/45 |
| X1H | N | 0.254152 | +0.000637 | 6/45 |

Unsupported states retain the registered equal-mixture fallback. Complete rows and support flags are in `state_weights.json`. This descriptive comparison does not imply a causal effect of state labels or gate weights.
