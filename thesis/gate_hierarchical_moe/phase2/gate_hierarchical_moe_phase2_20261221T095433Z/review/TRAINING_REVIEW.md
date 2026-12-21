# Interim training review — not an E performance result

This is an interim review of frozen A/B/C preparation. No Phase 2 pilot or production performance has been inspected. The constrained M boundary was independently checked from purged A-fit labels and features: derivative at zero is nonnegative, and curvature is strictly positive because the fixed penalty is positive. The stored second-method field alone is not used as evidence.

| Fold | A-fit hits | Upper | Lower | Active hits | M gain | M derivative at zero | Curvature at zero |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 35907 | 17688 | 18219 | 9667 | 0 | 0.0251083579 | 0.156200078 |
| 2 | 68611 | 33679 | 34932 | 18427 | 0 | 0.0388435694 | 0.163385293 |
| 3 | 83509 | 41062 | 42447 | 22388 | 0 | 0.044029721 | 0.164655783 |

Each row below records the original scalar gains and derivatives at zero and the original A-validation losses. These are diagnostic results, not model-selection criteria.

| Fold | Gains: T, M, −Z, active J | Derivatives at zero: T, M, −Z, active J | Validation log loss: T, M, −Z, active J, U |
|---:|---|---|---|
| 1 | 0.14329232, 0, 0, 0 | -0.048075, 0.025108358, 0.10782819, 0.008877076 | 0.6877635, 0.69314718, 0.69314718, 0.69314718, 0.68091849 |
| 2 | 0.22091868, 0, 0, 0 | -0.077910146, 0.038843569, 0.16030224, 0.015404742 | 0.66041107, 0.69314718, 0.69314718, 0.69314718, 0.63711837 |
| 3 | 0.25244104, 0, 0, 0 | -0.091036771, 0.044029721, 0.18476408, 0.01879817 | 0.68342553, 0.69314718, 0.69314718, 0.69314718, 0.66900157 |

| Fold | Seed | Arm | B-fit hits | B-validation hits | Best epoch | Final epoch | Cap hit |
|---:|---:|---|---:|---:|---:|---:|---|
| 1 | 42 | A | 8467 | 567 | 300 | 300 | True |
| 1 | 42 | A0 | 8467 | 567 | 300 | 300 | True |
| 1 | 42 | N | 8467 | 567 | 66 | 86 | False |
| 1 | 42 | N0 | 8467 | 567 | 66 | 86 | False |
| 1 | 43 | A | 8467 | 567 | 256 | 276 | False |
| 1 | 43 | A0 | 8467 | 567 | 256 | 276 | False |
| 1 | 43 | N | 8467 | 567 | 67 | 87 | False |
| 1 | 43 | N0 | 8467 | 567 | 67 | 87 | False |
| 1 | 44 | A | 8467 | 567 | 263 | 283 | False |
| 1 | 44 | A0 | 8467 | 567 | 263 | 283 | False |
| 1 | 44 | N | 8467 | 567 | 34 | 54 | False |
| 1 | 44 | N0 | 8467 | 567 | 34 | 54 | False |
| 2 | 42 | A | 2213 | 1286 | 300 | 300 | True |
| 2 | 42 | A0 | 2213 | 1286 | 300 | 300 | True |
| 2 | 42 | N | 2213 | 1286 | 300 | 300 | True |
| 2 | 42 | N0 | 2213 | 1286 | 300 | 300 | True |
| 2 | 43 | A | 2213 | 1286 | 300 | 300 | True |
| 2 | 43 | A0 | 2213 | 1286 | 300 | 300 | True |
| 2 | 43 | N | 2213 | 1286 | 300 | 300 | True |
| 2 | 43 | N0 | 2213 | 1286 | 300 | 300 | True |
| 2 | 44 | A | 2213 | 1286 | 300 | 300 | True |
| 2 | 44 | A0 | 2213 | 1286 | 300 | 300 | True |
| 2 | 44 | N | 2213 | 1286 | 123 | 143 | False |
| 2 | 44 | N0 | 2213 | 1286 | 123 | 143 | False |
| 3 | 42 | A | 8729 | 504 | 111 | 131 | False |
| 3 | 42 | A0 | 8729 | 504 | 111 | 131 | False |
| 3 | 42 | N | 8729 | 504 | 41 | 61 | False |
| 3 | 42 | N0 | 8729 | 504 | 41 | 61 | False |
| 3 | 43 | A | 8729 | 504 | 179 | 199 | False |
| 3 | 43 | A0 | 8729 | 504 | 179 | 199 | False |
| 3 | 43 | N | 8729 | 504 | 40 | 60 | False |
| 3 | 43 | N0 | 8729 | 504 | 40 | 60 | False |
| 3 | 44 | A | 8729 | 504 | 108 | 128 | False |
| 3 | 44 | A0 | 8729 | 504 | 108 | 128 | False |
| 3 | 44 | N | 8729 | 504 | 29 | 49 | False |
| 3 | 44 | N0 | 8729 | 504 | 29 | 49 | False |

A zero M gain is a valid boundary estimate: the expert is neutral, and the gate can attenuate trend confidence but cannot reverse its side. See [training reconciliation](training_reconciliation.json), [gate verification](gate_verification.json), [label scan](training_label_scan.json), [input verification](input_verification.json), and [stream verification](E_stream_verification.json).
