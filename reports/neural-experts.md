# Capacity-controlled neural experts

The architectures and pre-evaluation regime rules are specified in [the protocol](neural-experts-protocol.md). Each comparison uses the same 18 inputs, training, validation and evaluation origins, four chronological folds, three seeds, validation budget and target. Counts include biases. The linear-expert MoE is reused from the prior experiment. Current-trained checkpoints are evaluated both with current OKX and with the preceding OKX bar; exchange timestamps proxy receipt times. July–August 2026 and later dates are excluded.

| Model | Parameters | Current OKX MAE USDT | Stale OKX MAE USDT |
|---|---:|---:|---:|
| Persistence | — | 32.32111 | 32.32111 |
| Fixed rule | — | 32.07246 | 32.32111 |
| Linear-expert MoE | 296 | 32.07165 | 32.51957 |
| Two neural experts + persistence | 517 | 32.06323 | 32.61522 |
| Four neural experts + persistence | 523 | 32.06342 | 32.54393 |
| Single network | 521 | 32.06853 | 32.57649 |

## Paired model comparisons

Negative values favor the first model. Intervals use seven-day paired calendar blocks with seeds combined within each day.

| Comparison | MAE difference USDT | 95% interval | 2025 Q3 | 2025 Q4 | 2026 Q1 | 2026 Q2 |
|---|---:|---|---:|---:|---:|---:|
| two_minus_linear_current | -0.00841 | [-0.01216, -0.00488] | -0.01780 | -0.00719 | -0.00217 | -0.00630 |
| four_minus_two_current | +0.00018 | [-0.00209, +0.00245] | +0.00169 | +0.00428 | -0.00417 | -0.00119 |
| four_minus_single_current | -0.00511 | [-0.01027, -0.00020] | -0.01559 | -0.00298 | -0.00778 | +0.00596 |
| two_minus_linear_delayed | +0.09565 | [+0.06093, +0.13366] | +0.28583 | -0.00589 | +0.05404 | +0.04658 |
| four_minus_two_delayed | -0.07129 | [-0.10455, -0.04022] | -0.22754 | +0.06809 | -0.09768 | -0.02774 |
| four_minus_single_delayed | -0.03256 | [-0.05726, -0.00853] | -0.14720 | +0.07062 | -0.07036 | +0.01664 |

## Router weights and expert removal

Spread is the Gate quoted spread in USDT; volatility is the trailing standard deviation of 336 consecutive 30-second Gate midpoint changes in USDT. Their tercile boundaries are fitted only to each fold’s training data. Left-sided ties can create empty spread ranges. A positive removal difference means MAE increased when that expert was removed and the remaining router weights were renormalized. This is a frozen-mixture intervention, not an independently retrained expert. In the four-expert model, same-venue expert indices can permute across seeds and folds; index-level averages are descriptive and do not establish a stable expert identity. The table shows marginal spread and volatility ranges; the companion JSON contains joint spread/volatility cells, per-quarter statistics, training cutoffs and seven-day intervals.

| Model | Feed | Range | Expert removed | Origins / seed | Mean weight | Removal MAE change USDT |
|---|---|---|---|---:|---:|---:|
| four | current | spread 1 | cross_1 | 1,035,865 | 0.263 | +0.11491 |
| four | current | spread 3 | cross_1 | 2,308 | 0.219 | +0.12795 |
| four | current | volatility 1 | cross_1 | 438,589 | 0.248 | +0.14031 |
| four | current | volatility 2 | cross_1 | 332,368 | 0.268 | +0.10428 |
| four | current | volatility 3 | cross_1 | 267,216 | 0.281 | +0.08657 |
| four | current | spread 1 | cross_2 | 1,035,865 | 0.239 | +0.14934 |
| four | current | spread 3 | cross_2 | 2,308 | 0.364 | +0.42854 |
| four | current | volatility 1 | cross_2 | 438,589 | 0.170 | +0.13052 |
| four | current | volatility 2 | cross_2 | 332,368 | 0.277 | +0.17864 |
| four | current | volatility 3 | cross_2 | 267,216 | 0.306 | +0.14618 |
| four | current | spread 1 | gate_1 | 1,035,865 | 0.117 | +0.05734 |
| four | current | spread 3 | gate_1 | 2,308 | 0.178 | +0.12753 |
| four | current | volatility 1 | gate_1 | 438,589 | 0.084 | +0.05879 |
| four | current | volatility 2 | gate_1 | 332,368 | 0.136 | +0.06590 |
| four | current | volatility 3 | gate_1 | 267,216 | 0.147 | +0.04492 |
| four | current | spread 1 | gate_2 | 1,035,865 | 0.187 | +0.07690 |
| four | current | spread 3 | gate_2 | 2,308 | 0.212 | +0.13694 |
| four | current | volatility 1 | gate_2 | 438,589 | 0.140 | +0.07394 |
| four | current | volatility 2 | gate_2 | 332,368 | 0.206 | +0.08689 |
| four | current | volatility 3 | gate_2 | 267,216 | 0.243 | +0.06983 |
| four | current | spread 1 | persistence | 1,035,865 | 0.194 | +0.02883 |
| four | current | spread 3 | persistence | 2,308 | 0.026 | -0.00426 |
| four | current | volatility 1 | persistence | 438,589 | 0.358 | +0.06238 |
| four | current | volatility 2 | persistence | 332,368 | 0.114 | +0.00625 |
| four | current | volatility 3 | persistence | 267,216 | 0.023 | +0.00158 |
| four | delayed | spread 1 | cross_1 | 1,035,865 | 0.203 | +0.04385 |
| four | delayed | spread 3 | cross_1 | 2,308 | 0.209 | -0.03539 |
| four | delayed | volatility 1 | cross_1 | 438,589 | 0.205 | +0.08942 |
| four | delayed | volatility 2 | cross_1 | 332,368 | 0.195 | +0.02083 |
| four | delayed | volatility 3 | cross_1 | 267,216 | 0.208 | -0.00299 |
| four | delayed | spread 1 | cross_2 | 1,035,865 | 0.149 | -0.04676 |
| four | delayed | spread 3 | cross_2 | 2,308 | 0.325 | -0.10987 |
| four | delayed | volatility 1 | cross_2 | 438,589 | 0.091 | -0.03170 |
| four | delayed | volatility 2 | cross_2 | 332,368 | 0.155 | -0.05440 |
| four | delayed | volatility 3 | cross_2 | 267,216 | 0.239 | -0.06251 |
| four | delayed | spread 1 | gate_1 | 1,035,865 | 0.188 | -0.02798 |
| four | delayed | spread 3 | gate_1 | 2,308 | 0.207 | -0.03635 |
| four | delayed | volatility 1 | gate_1 | 438,589 | 0.145 | -0.02105 |
| four | delayed | volatility 2 | gate_1 | 332,368 | 0.201 | -0.03161 |
| four | delayed | volatility 3 | gate_1 | 267,216 | 0.242 | -0.03490 |
| four | delayed | spread 1 | gate_2 | 1,035,865 | 0.147 | -0.04528 |
| four | delayed | spread 3 | gate_2 | 2,308 | 0.152 | -0.02313 |
| four | delayed | volatility 1 | gate_2 | 438,589 | 0.129 | -0.05435 |
| four | delayed | volatility 2 | gate_2 | 332,368 | 0.153 | -0.04380 |
| four | delayed | volatility 3 | gate_2 | 267,216 | 0.167 | -0.03204 |
| four | delayed | spread 1 | persistence | 1,035,865 | 0.314 | +0.18140 |
| four | delayed | spread 3 | persistence | 2,308 | 0.107 | +0.04852 |
| four | delayed | volatility 1 | persistence | 438,589 | 0.429 | +0.29677 |
| four | delayed | volatility 2 | persistence | 332,368 | 0.296 | +0.13551 |
| four | delayed | volatility 3 | persistence | 267,216 | 0.143 | +0.04797 |
| two | current | spread 1 | cross | 1,035,865 | 0.638 | +0.28500 |
| two | current | spread 3 | cross | 2,308 | 0.776 | +0.78344 |
| two | current | volatility 1 | cross | 438,589 | 0.405 | +0.18616 |
| two | current | volatility 2 | cross | 332,368 | 0.749 | +0.31160 |
| two | current | volatility 3 | cross | 267,216 | 0.884 | +0.41847 |
| two | current | spread 1 | gate | 1,035,865 | 0.067 | +0.03367 |
| two | current | spread 3 | gate | 2,308 | 0.193 | +0.14639 |
| two | current | volatility 1 | gate | 438,589 | 0.046 | +0.03281 |
| two | current | volatility 2 | gate | 332,368 | 0.078 | +0.04306 |
| two | current | volatility 3 | gate | 267,216 | 0.089 | +0.02436 |
| two | current | spread 1 | persistence | 1,035,865 | 0.295 | +0.12502 |
| two | current | spread 3 | persistence | 2,308 | 0.031 | +0.00365 |
| two | current | volatility 1 | persistence | 438,589 | 0.549 | +0.26804 |
| two | current | volatility 2 | persistence | 332,368 | 0.172 | +0.03259 |
| two | current | volatility 3 | persistence | 267,216 | 0.027 | +0.00421 |
| two | delayed | spread 1 | cross | 1,035,865 | 0.292 | -0.01540 |
| two | delayed | spread 3 | cross | 2,308 | 0.551 | -0.03095 |
| two | delayed | volatility 1 | cross | 438,589 | 0.145 | -0.01569 |
| two | delayed | volatility 2 | cross | 332,368 | 0.299 | -0.01209 |
| two | delayed | volatility 3 | cross | 267,216 | 0.527 | -0.01919 |
| two | delayed | spread 1 | gate | 1,035,865 | 0.180 | -0.17528 |
| two | delayed | spread 3 | gate | 2,308 | 0.272 | -0.22710 |
| two | delayed | volatility 1 | gate | 438,589 | 0.118 | -0.18446 |
| two | delayed | volatility 2 | gate | 332,368 | 0.204 | -0.19713 |
| two | delayed | volatility 3 | gate | 267,216 | 0.250 | -0.13348 |
| two | delayed | spread 1 | persistence | 1,035,865 | 0.528 | +0.51297 |
| two | delayed | spread 3 | persistence | 2,308 | 0.177 | +0.15647 |
| two | delayed | volatility 1 | persistence | 438,589 | 0.737 | +0.86121 |
| two | delayed | volatility 2 | persistence | 332,368 | 0.496 | +0.35378 |
| two | delayed | volatility 3 | persistence | 267,216 | 0.223 | +0.13634 |

Empty cells by fold and dimension (zero-based bin indices; joint index is spread × 3 + volatility): [{"bin": 1, "dimension": "spread", "fold": "2025-07-01"}, {"bin": 3, "dimension": "joint", "fold": "2025-07-01"}, {"bin": 4, "dimension": "joint", "fold": "2025-07-01"}, {"bin": 5, "dimension": "joint", "fold": "2025-07-01"}, {"bin": 1, "dimension": "spread", "fold": "2025-10-01"}, {"bin": 3, "dimension": "joint", "fold": "2025-10-01"}, {"bin": 4, "dimension": "joint", "fold": "2025-10-01"}, {"bin": 5, "dimension": "joint", "fold": "2025-10-01"}, {"bin": 1, "dimension": "spread", "fold": "2026-01-01"}, {"bin": 3, "dimension": "joint", "fold": "2026-01-01"}, {"bin": 4, "dimension": "joint", "fold": "2026-01-01"}, {"bin": 5, "dimension": "joint", "fold": "2026-01-01"}, {"bin": 1, "dimension": "spread", "fold": "2026-04-01"}, {"bin": 3, "dimension": "joint", "fold": "2026-04-01"}, {"bin": 4, "dimension": "joint", "fold": "2026-04-01"}, {"bin": 5, "dimension": "joint", "fold": "2026-04-01"}]

Evaluation covers 1,038,173 matched origins per seed. The ablations are exploratory, include many comparisons and do not establish expert causation or fresh confirmation. Per-origin records and checkpoints remain local.
