# Phase 3B: joint four-expert directional learning

This retrospective BTC/USDT development study evaluates gross performance from 2023 to 2025. Four independently fitted Phase 3A experts and a single-network comparator are inherited unchanged at initialization. Af and Nf train only new affine or neural gates; Fj, Aj and Nj jointly update cloned experts with fixed, affine or nonlinear allocation. Sj continues the cloned single network. The breakout model, execution policy and U control remain fixed.

## Design and execution

The six optimization tasks per fold and seed use B-fit observed first-hit labels, B-validation selection including the exact epoch-zero state, matched deterministic permutations and fresh Adam optimizers. The conditional mixture loss is the negative log of the weighted mean expert likelihood, with live expert gradients in joint arms. C calibration is scoring only. Raw conditional probabilities and the inherited breakout score drive the policy. Years are linked within seed before three paired seed-level contrasts are averaged.

## Linked financial metrics

| arm | gross_return | sharpe | max_drawdown_fine | max_drawdown_daily | turnover |
| --- | --- | --- | --- | --- | --- |
| Ff | 0.35682 | 0.46722 | 0.38889 | 0.3688 | 53131 |
| Af | 0.30992 | 0.42989 | 0.36229 | 0.34182 | 53153 |
| Nf | 0.36105 | 0.48333 | 0.36863 | 0.34729 | 53255 |
| Fj | -0.026513 | 0.10189 | 0.39399 | 0.38067 | 54344 |
| Aj | -0.076313 | 0.039476 | 0.39355 | 0.3785 | 54459 |
| Nj | 0.016053 | 0.15478 | 0.39826 | 0.38346 | 54372 |
| Sf | 0.35339 | 0.48956 | 0.36956 | 0.34083 | 54003 |
| Sj | 0.063771 | 0.15791 | 0.37935 | 0.36685 | 54575 |
| U | 0.19984 | 0.35219 | 0.28738 | 0.26981 | 52660 |

## Paired contrasts

| contrast | block_days | estimate | lower | upper | valid_draws | undefined_draws | interval_condition |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C01 | 7 | 0.1153 | -0.033981 | 0.28723 | 5000 | 0 | all replicates defined |
| C01 | 3 | 0.1153 | -0.049163 | 0.27837 | 5000 | 0 | all replicates defined |
| C01 | 14 | 0.1153 | -0.027631 | 0.27775 | 5000 | 0 | all replicates defined |
| C02 | 7 | 0.053437 | -0.051251 | 0.17805 | 5000 | 0 | all replicates defined |
| C02 | 3 | 0.053437 | -0.046279 | 0.17226 | 5000 | 0 | all replicates defined |
| C02 | 14 | 0.053437 | -0.0519 | 0.17942 | 5000 | 0 | all replicates defined |
| C03 | 7 | 0.061867 | -0.12879 | 0.25508 | 5000 | 0 | all replicates defined |
| C03 | 3 | 0.061867 | -0.13357 | 0.24523 | 5000 | 0 | all replicates defined |
| C03 | 14 | 0.061867 | -0.13211 | 0.25646 | 5000 | 0 | all replicates defined |
| C04 | 7 | -0.32855 | -0.78535 | 0.10973 | 5000 | 0 | all replicates defined |
| C04 | 3 | -0.32855 | -0.81878 | 0.1316 | 5000 | 0 | all replicates defined |
| C04 | 14 | -0.32855 | -0.79237 | 0.072781 | 5000 | 0 | all replicates defined |
| C05 | 7 | -0.39042 | -0.87206 | 0.08472 | 5000 | 0 | all replicates defined |
| C05 | 3 | -0.39042 | -0.90277 | 0.10308 | 5000 | 0 | all replicates defined |
| C05 | 14 | -0.39042 | -0.85901 | 0.024505 | 5000 | 0 | all replicates defined |
| C06 | 7 | -0.36533 | -0.84661 | 0.090852 | 5000 | 0 | all replicates defined |
| C06 | 3 | -0.36533 | -0.85424 | 0.11697 | 5000 | 0 | all replicates defined |
| C06 | 14 | -0.36533 | -0.84128 | 0.051594 | 5000 | 0 | all replicates defined |
| C07 | 7 | -0.33165 | -0.85814 | 0.16245 | 5000 | 0 | all replicates defined |
| C07 | 3 | -0.33165 | -0.81759 | 0.20162 | 5000 | 0 | all replicates defined |
| C07 | 14 | -0.33165 | -0.88073 | 0.12917 | 5000 | 0 | all replicates defined |
| C08 | 7 | 0.052893 | -0.15475 | 0.2977 | 5000 | 0 | all replicates defined |
| C08 | 3 | 0.052893 | -0.14219 | 0.25902 | 5000 | 0 | all replicates defined |
| C08 | 14 | 0.052893 | -0.16874 | 0.31639 | 5000 | 0 | all replicates defined |
| C09 | 7 | -0.062411 | -0.20776 | 0.098077 | 5000 | 0 | all replicates defined |
| C09 | 3 | -0.062411 | -0.20864 | 0.088699 | 5000 | 0 | all replicates defined |
| C09 | 14 | -0.062411 | -0.21868 | 0.10972 | 5000 | 0 | all replicates defined |
| C10 | 7 | -0.0031296 | -0.46404 | 0.45602 | 5000 | 0 | all replicates defined |
| C10 | 3 | -0.0031296 | -0.47182 | 0.427 | 5000 | 0 | all replicates defined |
| C10 | 14 | -0.0031296 | -0.46093 | 0.5003 | 5000 | 0 | all replicates defined |
| C11 | 7 | -0.31244 | -0.76164 | 0.12271 | 5000 | 0 | all replicates defined |
| C11 | 3 | -0.31244 | -0.79671 | 0.14951 | 5000 | 0 | all replicates defined |
| C11 | 14 | -0.31244 | -0.78675 | 0.095984 | 5000 | 0 | all replicates defined |
| C12 | 7 | -0.19741 | -0.87368 | 0.42944 | 5000 | 0 | all replicates defined |
| C12 | 3 | -0.19741 | -0.86299 | 0.45908 | 5000 | 0 | all replicates defined |
| C12 | 14 | -0.19741 | -0.85095 | 0.43897 | 5000 | 0 | all replicates defined |
| C13 | 7 | 0.016107 | -0.078221 | 0.11555 | 5000 | 0 | all replicates defined |
| C13 | 3 | 0.016107 | -0.084249 | 0.12229 | 5000 | 0 | all replicates defined |
| C13 | 14 | 0.016107 | -0.077437 | 0.11311 | 5000 | 0 | all replicates defined |

## Year and seed sensitivity

| period | seed | contrast | estimate |
| --- | --- | --- | --- |
| linked | 42 | C01 | -0.2303 |
| linked | 43 | C01 | 0.29499 |
| linked | 44 | C01 | 0.28122 |
| linked | mean | C01 | 0.1153 |
| linked | 42 | C02 | 0.12542 |
| linked | 43 | C02 | -0.032599 |
| linked | 44 | C02 | 0.067487 |
| linked | mean | C02 | 0.053437 |
| linked | 42 | C03 | -0.35572 |
| linked | 43 | C03 | 0.32759 |
| linked | 44 | C03 | 0.21373 |
| linked | mean | C03 | 0.061867 |
| linked | 42 | C08 | -0.018402 |
| linked | 43 | C08 | 0.15844 |
| linked | 44 | C08 | 0.018644 |
| linked | mean | C08 | 0.052893 |
| linked | 42 | C10 | -0.56245 |
| linked | 43 | C10 | 0.4244 |
| linked | 44 | C10 | 0.12866 |
| linked | mean | C10 | -0.0031296 |
| 2023 | 42 | C01 | -0.79698 |
| 2023 | 43 | C01 | 0.90845 |
| 2023 | 44 | C01 | 1.0896 |
| 2023 | mean | C01 | 0.40036 |
| 2023 | 42 | C02 | 0.50211 |
| 2023 | 43 | C02 | -0.10034 |
| 2023 | 44 | C02 | -0.31688 |
| 2023 | mean | C02 | 0.028295 |
| 2023 | 42 | C03 | -1.2991 |
| 2023 | 43 | C03 | 1.0088 |
| 2023 | 44 | C03 | 1.4065 |
| 2023 | mean | C03 | 0.37206 |
| 2023 | 42 | C08 | -0.15579 |
| 2023 | 43 | C08 | 0.50862 |
| 2023 | 44 | C08 | 0.18857 |
| 2023 | mean | C08 | 0.18047 |
| 2023 | 42 | C10 | -1.653 |
| 2023 | 43 | C10 | 1.7173 |
| 2023 | 44 | C10 | 0.061588 |
| 2023 | mean | C10 | 0.041937 |
| 2024 | 42 | C01 | 0.022683 |
| 2024 | 43 | C01 | 0.086331 |
| 2024 | 44 | C01 | 0.011665 |
| 2024 | mean | C01 | 0.040226 |
| 2024 | 42 | C02 | 0.14507 |
| 2024 | 43 | C02 | -0.025388 |
| 2024 | 44 | C02 | 0.38734 |
| 2024 | mean | C02 | 0.16901 |
| 2024 | 42 | C03 | -0.12239 |
| 2024 | 43 | C03 | 0.11172 |
| 2024 | 44 | C03 | -0.37568 |
| 2024 | mean | C03 | -0.12878 |
| 2024 | 42 | C08 | 0.065579 |
| 2024 | 43 | C08 | 0.036074 |
| 2024 | 44 | C08 | -0.052933 |
| 2024 | mean | C08 | 0.01624 |
| 2024 | 42 | C10 | 0.18619 |
| 2024 | 43 | C10 | 0.25546 |
| 2024 | 44 | C10 | -0.0029745 |
| 2024 | mean | C10 | 0.14622 |
| 2025 | 42 | C01 | -0.14434 |
| 2025 | 43 | C01 | 0.055197 |
| 2025 | 44 | C01 | -0.015927 |
| 2025 | mean | C01 | -0.035024 |
| 2025 | 42 | C02 | -0.11358 |
| 2025 | 43 | C02 | 0 |
| 2025 | 44 | C02 | -0.040462 |
| 2025 | mean | C02 | -0.051348 |
| 2025 | 42 | C03 | -0.030759 |
| 2025 | 43 | C03 | 0.055197 |
| 2025 | 44 | C03 | 0.024535 |
| 2025 | mean | C03 | 0.016324 |
| 2025 | 42 | C08 | -0.017375 |
| 2025 | 43 | C08 | 0.012671 |
| 2025 | 44 | C08 | -0.031008 |
| 2025 | mean | C08 | -0.011904 |
| 2025 | 42 | C10 | -0.72094 |
| 2025 | 43 | C10 | -0.50943 |
| 2025 | 44 | C10 | 0.26335 |
| 2025 | mean | C10 | -0.32234 |
| exclude_2023 | mean | C01 | 0.0089549 |
| exclude_2023 | mean | C02 | 0.063233 |
| exclude_2023 | mean | C03 | -0.054278 |
| exclude_2023 | mean | C08 | 0.00084167 |
| exclude_2023 | mean | C10 | -0.025774 |
| exclude_2024 | mean | C01 | 0.17076 |
| exclude_2024 | mean | C02 | -0.022138 |
| exclude_2024 | mean | C03 | 0.1929 |
| exclude_2024 | mean | C08 | 0.07873 |
| exclude_2024 | mean | C10 | -0.14515 |
| exclude_2025 | mean | C01 | 0.18081 |
| exclude_2025 | mean | C02 | 0.11369 |
| exclude_2025 | mean | C03 | 0.067113 |
| exclude_2025 | mean | C08 | 0.086672 |
| exclude_2025 | mean | C10 | 0.11586 |

## Q3 2024 omission

| contrast | estimate |
| --- | --- |
| C01 | 0.1187 |
| C02 | -0.027721 |
| C03 | 0.14642 |
| C08 | 0.051291 |
| C10 | -0.013404 |

## Selection

| arm | epoch_zero_wins | cap_hits | mean_best_epoch |
| --- | --- | --- | --- |
| Af | 2 | 1 | 71.778 |
| Aj | 0 | 0 | 15.111 |
| Fj | 0 | 0 | 19.444 |
| Nf | 5 | 0 | 24.333 |
| Nj | 0 | 0 | 11.111 |
| Sj | 0 | 0 | 18.889 |

The primary C01 estimate is 0.1153, with seven-day 95% interval [-0.033981, 0.28723]; 5000 draws were defined and 0 were undefined. The result is inconclusive because the interval includes zero.

## Mechanism and attribution

### Historical controls

Full fold- and seed-keyed aggregate table: `historical_controls.csv` (36 rows).

| seed | cell | arm | gross_return | sharpe | max_drawdown_fine | max_drawdown_daily | turnover | historical_phase | comparability |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 42 | phase3a | A | 0.039783 | 0.1879 | 0.46098 | 0.42998 | 53022 | gate_hierarchical_moe_phase3a_20261221T222741Z | saved historical result; not a controlled comparison with Phase 3B |
| 42 | phase3a | E1 | 0.24614 | 0.4011 | 0.29186 | 0.26596 | 53194 | gate_hierarchical_moe_phase3a_20261221T222741Z | saved historical result; not a controlled comparison with Phase 3B |
| 42 | phase3a | E2 | 0.30656 | 0.44721 | 0.33433 | 0.31723 | 53642 | gate_hierarchical_moe_phase3a_20261221T222741Z | saved historical result; not a controlled comparison with Phase 3B |
| 42 | phase3a | E3 | 0.21527 | 0.36862 | 0.32869 | 0.31113 | 53982 | gate_hierarchical_moe_phase3a_20261221T222741Z | saved historical result; not a controlled comparison with Phase 3B |
| 42 | phase3a | E4 | 0.2049 | 0.35561 | 0.40207 | 0.38816 | 53330 | gate_hierarchical_moe_phase3a_20261221T222741Z | saved historical result; not a controlled comparison with Phase 3B |
| 42 | phase3a | F | -0.0035096 | 0.14045 | 0.47995 | 0.44909 | 53058 | gate_hierarchical_moe_phase3a_20261221T222741Z | saved historical result; not a controlled comparison with Phase 3B |
| 42 | phase3a | K | 0.15665 | 0.31039 | 0.34449 | 0.33089 | 52932 | gate_hierarchical_moe_phase3a_20261221T222741Z | saved historical result; not a controlled comparison with Phase 3B |
| 42 | phase3a | N | 0.15519 | 0.30848 | 0.43405 | 0.39968 | 53172 | gate_hierarchical_moe_phase3a_20261221T222741Z | saved historical result; not a controlled comparison with Phase 3B |

### Expert directional loss

Full fold- and seed-keyed aggregate table: `bank_loss.csv` (720 rows).

| fold | year | seed | bank | period | kind | expert | hit_support | log_loss | uniform_log_loss | difference_from_uniform | expert_right | residual_correlation |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 2023 | 42 | P0 | E | expert | E1 | 21704 | 0.63314 | 0.63215 | 0.00098597 | undefined | undefined |
| 1 | 2023 | 42 | P0 | E | expert | E2 | 21704 | 0.63249 | 0.63215 | 0.00033865 | undefined | undefined |
| 1 | 2023 | 42 | P0 | E | expert | E3 | 21704 | 0.63125 | 0.63215 | -0.00090242 | undefined | undefined |
| 1 | 2023 | 42 | P0 | E | expert | E4 | 21704 | 0.63334 | 0.63215 | 0.0011871 | undefined | undefined |
| 1 | 2023 | 42 | P0 | E | pair | E1 | 21704 | undefined | undefined | undefined | E2 | 0.99931 |
| 1 | 2023 | 42 | P0 | E | pair | E1 | 21704 | undefined | undefined | undefined | E3 | 0.99908 |
| 1 | 2023 | 42 | P0 | E | pair | E1 | 21704 | undefined | undefined | undefined | E4 | 0.99821 |
| 1 | 2023 | 42 | P0 | E | pair | E2 | 21704 | undefined | undefined | undefined | E3 | 0.999 |

### Expert diversity

Full fold- and seed-keyed aggregate table: `diversity.csv` (864 rows).

| fold | year | seed | bank | subset | expert_left | expert_right | origins | correlation | mean_abs_difference | non_tie | side_disagreement | opposing_threshold | left_ties | right_ties | left_constant | right_constant | duplicate | mean_row_range | mean_between_std | both_sides |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 2023 | 42 | P0 | eligible | E1 | E2 | 516535 | 0.97799 | 0.019392 | 516535 | 35625 | 5 | 0 | 0 | False | False | False | 0.04825 | 0.01898 | 103763 |
| 1 | 2023 | 42 | P0 | eligible | E1 | E3 | 516535 | 0.96264 | 0.026782 | 516535 | 73103 | 217 | 0 | 0 | False | False | False | 0.04825 | 0.01898 | 103763 |
| 1 | 2023 | 42 | P0 | eligible | E1 | E4 | 516535 | 0.94607 | 0.036089 | 516535 | 90192 | 734 | 0 | 0 | False | False | False | 0.04825 | 0.01898 | 103763 |
| 1 | 2023 | 42 | P0 | eligible | E2 | E3 | 516535 | 0.95462 | 0.025823 | 516535 | 58616 | 482 | 0 | 0 | False | False | False | 0.04825 | 0.01898 | 103763 |
| 1 | 2023 | 42 | P0 | eligible | E2 | E4 | 516535 | 0.94671 | 0.032678 | 516535 | 70187 | 1242 | 0 | 0 | False | False | False | 0.04825 | 0.01898 | 103763 |
| 1 | 2023 | 42 | P0 | eligible | E3 | E4 | 516535 | 0.96526 | 0.021237 | 516535 | 33413 | 22 | 0 | 0 | False | False | False | 0.04825 | 0.01898 | 103763 |
| 1 | 2023 | 42 | P0 | calendar_permitted | E1 | E2 | 516525 | 0.97799 | 0.019392 | 516525 | 35625 | 5 | 0 | 0 | False | False | False | 0.04825 | 0.01898 | 103759 |
| 1 | 2023 | 42 | P0 | calendar_permitted | E1 | E3 | 516525 | 0.96264 | 0.026782 | 516525 | 73099 | 217 | 0 | 0 | False | False | False | 0.04825 | 0.01898 | 103759 |

### Router utilization

Full fold- and seed-keyed aggregate table: `routing.csv` (576 rows).

| fold | year | seed | arm | subset | expert | origins | mean_weight | q05 | q25 | median | q75 | q95 | std_weight | fraction_over_090 | fractional_max_utilisation | mean_effective_experts | mean_max_weight | mean_row_entropy | entropy_mean_weights |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 2023 | 42 | Af | eligible | E1 | 516535 | 0.30768 | 0.2503 | 0.29488 | 0.30962 | 0.32514 | 0.35579 | 0.033084 | 0 | 0.076338 | 3.4693 | 0.41114 | 1.2367 | 1.2844 |
| 1 | 2023 | 42 | Af | eligible | E2 | 516535 | 0.40025 | 0.23226 | 0.33497 | 0.40067 | 0.46616 | 0.56416 | 0.101 | 0.00013745 | 0.86078 | 3.4693 | 0.41114 | 1.2367 | 1.2844 |
| 1 | 2023 | 42 | Af | eligible | E3 | 516535 | 0.17712 | 0.099816 | 0.14845 | 0.18056 | 0.20914 | 0.24252 | 0.043945 | 1.7424e-05 | 0.0050761 | 3.4693 | 0.41114 | 1.2367 | 1.2844 |
| 1 | 2023 | 42 | Af | eligible | E4 | 516535 | 0.11496 | 0.021923 | 0.056737 | 0.095213 | 0.15032 | 0.2765 | 0.083612 | 0 | 0.057804 | 3.4693 | 0.41114 | 1.2367 | 1.2844 |
| 1 | 2023 | 42 | Af | calendar_permitted | E1 | 516525 | 0.30768 | 0.2503 | 0.29488 | 0.30962 | 0.32514 | 0.35579 | 0.033085 | 0 | 0.076339 | 3.4693 | 0.41114 | 1.2367 | 1.2844 |
| 1 | 2023 | 42 | Af | calendar_permitted | E2 | 516525 | 0.40025 | 0.23226 | 0.33497 | 0.40067 | 0.46616 | 0.56416 | 0.10101 | 0.00013746 | 0.86078 | 3.4693 | 0.41114 | 1.2367 | 1.2844 |
| 1 | 2023 | 42 | Af | calendar_permitted | E3 | 516525 | 0.17712 | 0.099816 | 0.14845 | 0.18056 | 0.20914 | 0.24252 | 0.043946 | 1.7424e-05 | 0.0050762 | 3.4693 | 0.41114 | 1.2367 | 1.2844 |
| 1 | 2023 | 42 | Af | calendar_permitted | E4 | 516525 | 0.11496 | 0.021923 | 0.056737 | 0.095213 | 0.15032 | 0.27651 | 0.083613 | 0 | 0.057806 | 3.4693 | 0.41114 | 1.2367 | 1.2844 |

### Probability changes

Full fold- and seed-keyed aggregate table: `influence.csv` (297 rows).

| fold | year | seed | arm | subset | kind | origins | mean_signed_change | mean_abs_change | mean_gate_component | mean_expert_component | comparison | sign_changes | threshold_changes | opposing_calls | left_-1_right_-1 | left_-1_right_0 | left_-1_right_1 | left_0_right_-1 | left_0_right_0 | left_0_right_1 | left_1_right_-1 | left_1_right_0 | left_1_right_1 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 2023 | 42 | Aj | eligible | decomposition | 516535 | -0.049185 | 0.07181 | -0.037408 | -0.011777 | undefined | undefined | undefined | undefined | undefined | undefined | undefined | undefined | undefined | undefined | undefined | undefined | undefined |
| 1 | 2023 | 42 | Aj | calendar_permitted | decomposition | 516525 | -0.049186 | 0.071811 | -0.037409 | -0.011777 | undefined | undefined | undefined | undefined | undefined | undefined | undefined | undefined | undefined | undefined | undefined | undefined | undefined |
| 1 | 2023 | 42 | Aj | breakout_pass | decomposition | 40040 | -0.0017801 | 0.032218 | -0.0061216 | 0.0043415 | undefined | undefined | undefined | undefined | undefined | undefined | undefined | undefined | undefined | undefined | undefined | undefined | undefined |
| 1 | 2023 | 42 | Nj | eligible | decomposition | 516535 | -0.057337 | 0.075704 | -0.05656 | -0.00077741 | undefined | undefined | undefined | undefined | undefined | undefined | undefined | undefined | undefined | undefined | undefined | undefined | undefined |
| 1 | 2023 | 42 | Nj | calendar_permitted | decomposition | 516525 | -0.057338 | 0.075705 | -0.05656 | -0.00077786 | undefined | undefined | undefined | undefined | undefined | undefined | undefined | undefined | undefined | undefined | undefined | undefined | undefined |
| 1 | 2023 | 42 | Nj | breakout_pass | decomposition | 40040 | -0.0018281 | 0.031367 | -0.010804 | 0.0089763 | undefined | undefined | undefined | undefined | undefined | undefined | undefined | undefined | undefined | undefined | undefined | undefined | undefined |
| 1 | 2023 | 42 | undefined | eligible | comparison | 516535 | -0.0081522 | 0.012967 | undefined | undefined | Nj-Aj | 14854 | 31533 | 0 | 2.4315e+05 | 17022 | 0 | 3338 | 97679 | 10274 | 0 | 899 | 1.4417e+05 |
| 1 | 2023 | 42 | undefined | calendar_permitted | comparison | 516525 | -0.008152 | 0.012967 | undefined | undefined | Nj-Aj | 14854 | 31533 | 0 | 2.4315e+05 | 17022 | 0 | 3338 | 97675 | 10274 | 0 | 899 | 1.4417e+05 |

### Market context

Full fold- and seed-keyed aggregate table: `context.csv` (1728 rows).

| fold | year | seed | arm | bank | period | context | level | origins | hit_support | vol_edge_1 | vol_edge_2 | side_disagreement | h0_edge_1 | h0_edge_2 | h1_edge_1 | h1_edge_2 | h2_edge_1 | h2_edge_2 | mean_h0 | mean_h1 | mean_h2 | mean_h3 | mean_h4 | E1_log_loss | mean_weight_E1 | E2_log_loss | mean_weight_E2 | E3_log_loss | mean_weight_E3 | E4_log_loss | mean_weight_E4 | uniform_log_loss | error_corr_E1_E2 | error_corr_E1_E3 | error_corr_E1_E4 | error_corr_E2_E3 | error_corr_E2_E4 | error_corr_E3_E4 | top_weight_loss | top_weight_beats_uniform_fraction | top_weight_ties |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 2023 | 42 | Ff | P0 | E | I | 0 | 397437 | 15915 | -7.5656 | -7.1013 | 78377 | -0.6904 | 0.39761 | -0.62656 | 0.17176 | -0.54353 | 0.28521 | -1.789 | 0.041427 | 0.17689 | 0 | 0.70823 | 0.62966 | 0.25 | 0.62937 | 0.25 | 0.6284 | 0.25 | 0.62917 | 0.25 | 0.6288 | 0.99945 | 0.9992 | 0.99816 | 0.99911 | 0.99854 | 0.99895 | 0.62915 | 0.50196 | 15915 |
| 1 | 2023 | 42 | Ff | P0 | E | I | 1 | 119098 | 5789 | -7.5656 | -7.1013 | 25386 | -0.6904 | 0.39761 | -0.62656 | 0.17176 | -0.54353 | 0.28521 | -1.4447 | -0.14024 | 0.089515 | 1 | 0.6815 | 0.64269 | 0.25 | 0.64105 | 0.25 | 0.63907 | 0.25 | 0.64479 | 0.25 | 0.64137 | 0.99894 | 0.99877 | 0.99834 | 0.99875 | 0.99748 | 0.99807 | 0.6419 | 0.50022 | 5789 |
| 1 | 2023 | 42 | Ff | P0 | E | D | 0 | 153893 | 5542 | -7.5656 | -7.1013 | 44817 | -0.6904 | 0.39761 | -0.62656 | 0.17176 | -0.54353 | 0.28521 | -1.7332 | -0.49552 | -0.60454 | 0.24649 | 0 | 0.66657 | 0.25 | 0.67038 | 0.25 | 0.66709 | 0.25 | 0.66554 | 0.25 | 0.66708 | 0.99929 | 0.9992 | 0.99885 | 0.99923 | 0.99909 | 0.9991 | 0.66739 | 0.50117 | 5542 |
| 1 | 2023 | 42 | Ff | P0 | E | D | 1 | 362642 | 16162 | -7.5656 | -7.1013 | 58946 | -0.6904 | 0.39761 | -0.62656 | 0.17176 | -0.54353 | 0.28521 | -1.6995 | 0.20962 | 0.4798 | 0.22382 | 1 | 0.62167 | 0.25 | 0.61949 | 0.25 | 0.61896 | 0.25 | 0.62229 | 0.25 | 0.62017 | 0.99934 | 0.99904 | 0.99797 | 0.99892 | 0.99794 | 0.99856 | 0.6206 | 0.50161 | 16162 |
| 1 | 2023 | 42 | Ff | P0 | E | volatility_tertile | 0 | 382874 | 5332 | -7.5656 | -7.1013 | 94598 | -0.6904 | 0.39761 | -0.62656 | 0.17176 | -0.54353 | 0.28521 | -2.401 | 0.01755 | 0.22426 | 0.22092 | 0.70631 | 0.57255 | 0.25 | 0.5688 | 0.25 | 0.57347 | 0.25 | 0.57606 | 0.25 | 0.57213 | 0.99874 | 0.99891 | 0.99796 | 0.99819 | 0.9972 | 0.99819 | 0.57272 | 0.50614 | 5332 |
| 1 | 2023 | 42 | Ff | P0 | E | volatility_tertile | 1 | 88508 | 6080 | -7.5656 | -7.1013 | 5911 | -0.6904 | 0.39761 | -0.62656 | 0.17176 | -0.54353 | 0.28521 | -0.21903 | -0.048383 | -0.038508 | 0.26028 | 0.70005 | 0.61025 | 0.25 | 0.61041 | 0.25 | 0.60518 | 0.25 | 0.6115 | 0.25 | 0.60906 | 0.9994 | 0.99935 | 0.99893 | 0.99922 | 0.99879 | 0.99889 | 0.60934 | 0.50152 | 6080 |
| 1 | 2023 | 42 | Ff | P0 | E | volatility_tertile | 2 | 45153 | 10292 | -7.5656 | -7.1013 | 3254 | -0.6904 | 0.39761 | -0.62656 | 0.17176 | -0.54353 | 0.28521 | 1.2314 | -0.059246 | -0.033083 | 0.25418 | 0.67003 | 0.67804 | 0.25 | 0.67852 | 0.25 | 0.67658 | 0.25 | 0.67591 | 0.25 | 0.67689 | 0.99954 | 0.99923 | 0.99838 | 0.99931 | 0.99864 | 0.99887 | 0.67726 | 0.49908 | 10292 |
| 1 | 2023 | 42 | Ff | P0 | E | h0_A_fit_tertile | 0 | 382874 | 5332 | -7.5656 | -7.1013 | 94598 | -0.6904 | 0.39761 | -0.62656 | 0.17176 | -0.54353 | 0.28521 | -2.401 | 0.01755 | 0.22426 | 0.22092 | 0.70631 | 0.57255 | 0.25 | 0.5688 | 0.25 | 0.57347 | 0.25 | 0.57606 | 0.25 | 0.57213 | 0.99874 | 0.99891 | 0.99796 | 0.99819 | 0.9972 | 0.99819 | 0.57272 | 0.50614 | 5332 |

### Predictive scores

Full fold- and seed-keyed aggregate table: `forecast_scores.csv` (486 rows).

| fold | year | seed | arm | mode | subset | eligible | observed | censored | hits | upper | lower | ties | non_tie | non_tie_coverage | accuracy | tp | fp | fn | tn | precision_upper | recall_upper | F1_upper | selective_calls | selective_coverage | selective_accuracy | selective_tp | selective_fp | selective_fn | selective_tn | selective_precision_upper | selective_recall_upper | selective_F1_upper | direction_log_loss | direction_brier | joint_log_loss | joint_brier | breakout_log_loss | breakout_brier | breakout_cutoff | breakout_positive | breakout_true_positive | breakout_false_positive | breakout_false_negative | breakout_true_negative | breakout_precision | breakout_recall | breakout_F1 | breakout_accuracy |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 2023 | 42 | Ff | raw | all | 516525 | 515145 | 1380 | 21704 | 10675 | 11029 | 0 | 21704 | 1 | 0.66573 | 6446 | 3026 | 4229 | 8003 | 0.68053 | 0.60384 | 0.6399 | 15476 | 0.71305 | 0.71175 | 5001 | 1960 | 2501 | 6014 | 0.71843 | 0.66662 | 0.69156 | 0.63215 | 0.22028 | 0.162 | 0.073116 | 0.13536 | 0.034837 | 0.15043 | 39854 | 10149 | 29705 | 11555 | 463736 | 0.25465 | 0.46761 | 0.32974 | 0.91991 |
| 1 | 2023 | 42 | Ff | raw | B_pass | 40040 | 39854 | 186 | 10149 | 5010 | 5139 | 0 | 10149 | 1 | 0.5904 | 2577 | 1724 | 2433 | 3415 | 0.59916 | 0.51437 | 0.55354 | 6324 | 0.62312 | 0.62239 | 1706 | 1046 | 1342 | 2230 | 0.61991 | 0.55971 | 0.58828 | 0.67245 | 0.23976 | 0.70948 | 0.38974 | 0.53824 | 0.17566 | 0.15043 | 39854 | 10149 | 29705 | 0 | 0 | 0.25465 | 1 | 0.40594 | 0.25465 |
| 1 | 2023 | 42 | Ff | raw | B_fail | 476485 | 475291 | 1194 | 11555 | 5665 | 5890 | 0 | 11555 | 1 | 0.73189 | 3869 | 1302 | 1796 | 4588 | 0.74821 | 0.68297 | 0.7141 | 9152 | 0.79204 | 0.77349 | 3295 | 914 | 1159 | 3784 | 0.78285 | 0.73978 | 0.76071 | 0.59676 | 0.20318 | 0.11609 | 0.046567 | 0.10158 | 0.023029 | 0.15043 | 0 | 0 | 0 | 11555 | 463736 | undefined | 0 | 0 | 0.97569 |
| 1 | 2023 | 42 | Ff | C_calibrated_score_only | all | 516525 | 515145 | 1380 | 21704 | 10675 | 11029 | 0 | 21704 | 1 | 0.66573 | 6446 | 3026 | 4229 | 8003 | 0.68053 | 0.60384 | 0.6399 | 18399 | 0.84772 | 0.68971 | 5641 | 2422 | 3287 | 7049 | 0.69962 | 0.63183 | 0.664 | 0.61364 | 0.21242 | 0.16122 | 0.073113 | 0.13536 | 0.034837 | 0.15043 | 39854 | 10149 | 29705 | 11555 | 463736 | 0.25465 | 0.46761 | 0.32974 | 0.91991 |
| 1 | 2023 | 42 | Ff | C_calibrated_score_only | B_pass | 40040 | 39854 | 186 | 10149 | 5010 | 5139 | 0 | 10149 | 1 | 0.5904 | 2577 | 1724 | 2433 | 3415 | 0.59916 | 0.51437 | 0.55354 | 8167 | 0.80471 | 0.60622 | 2099 | 1361 | 1855 | 2852 | 0.60665 | 0.53085 | 0.56623 | 0.67134 | 0.23922 | 0.7092 | 0.3901 | 0.53824 | 0.17566 | 0.15043 | 39854 | 10149 | 29705 | 0 | 0 | 0.25465 | 1 | 0.40594 | 0.25465 |
| 1 | 2023 | 42 | Ff | C_calibrated_score_only | B_fail | 476485 | 475291 | 1194 | 11555 | 5665 | 5890 | 0 | 11555 | 1 | 0.73189 | 3869 | 1302 | 1796 | 4588 | 0.74821 | 0.68297 | 0.7141 | 10232 | 0.8855 | 0.75635 | 3542 | 1061 | 1432 | 4197 | 0.7695 | 0.7121 | 0.73969 | 0.56297 | 0.18888 | 0.11527 | 0.046533 | 0.10158 | 0.023029 | 0.15043 | 0 | 0 | 0 | 11555 | 463736 | undefined | 0 | 0 | 0.97569 |
| 1 | 2023 | 42 | Af | raw | all | 516525 | 515145 | 1380 | 21704 | 10675 | 11029 | 0 | 21704 | 1 | 0.66642 | 6431 | 2996 | 4244 | 8033 | 0.68219 | 0.60244 | 0.63984 | 15477 | 0.71309 | 0.71332 | 4958 | 1947 | 2490 | 6082 | 0.71803 | 0.66568 | 0.69087 | 0.63168 | 0.22007 | 0.16198 | 0.07311 | 0.13536 | 0.034837 | 0.15043 | 39854 | 10149 | 29705 | 11555 | 463736 | 0.25465 | 0.46761 | 0.32974 | 0.91991 |
| 1 | 2023 | 42 | Af | raw | B_pass | 40040 | 39854 | 186 | 10149 | 5010 | 5139 | 0 | 10149 | 1 | 0.59267 | 2612 | 1736 | 2398 | 3403 | 0.60074 | 0.52136 | 0.55824 | 6230 | 0.61385 | 0.62424 | 1689 | 1043 | 1298 | 2200 | 0.61823 | 0.56545 | 0.59066 | 0.67219 | 0.23963 | 0.70942 | 0.38966 | 0.53824 | 0.17566 | 0.15043 | 39854 | 10149 | 29705 | 0 | 0 | 0.25465 | 1 | 0.40594 | 0.25465 |

### Trade matching

Full fold- and seed-keyed aggregate table: `match_summary.csv` (63 rows).

| fold | year | seed | opposite_entry_pairs | contrast | common | left_only | right_only | net_fills | left_only_log | right_only_log | log_difference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 2023 | 42 | 0 | Nj-Aj | 4791 | 876 | 868 | 8 | -0.11168 | 0.065268 | -0.17695 |
| 1 | 2023 | 42 | 1 | Nj-Nf | 3323 | 2344 | 1999 | 345 | -0.34688 | 0.067288 | -0.41417 |
| 1 | 2023 | 42 | 0 | Nj-Fj | 4585 | 1082 | 1057 | 25 | 0.094699 | 0.12284 | -0.028138 |
| 1 | 2023 | 42 | 9 | Nj-Sj | 4073 | 1594 | 1579 | 15 | -0.17511 | 0.19912 | -0.37423 |
| 1 | 2023 | 42 | 2 | Nj-Ff | 3322 | 2345 | 1975 | 370 | -0.33609 | -0.027312 | -0.30878 |
| 1 | 2023 | 42 | 97 | Nj-U | 2789 | 2878 | 2069 | 809 | -0.15489 | 0.12618 | -0.28107 |
| 1 | 2023 | 42 | 6 | Nf-Af | 5116 | 206 | 167 | 39 | 0.070858 | -0.034497 | 0.10536 |
| 1 | 2023 | 43 | 0 | Nj-Aj | 4840 | 857 | 946 | -89 | 0.21781 | 0.014956 | 0.20285 |

### Entry and exit attribution

Full fold- and seed-keyed aggregate table: `entry_groups.csv` (486 rows).

| fold | year | seed | arm | group | scheduled_minutes | eligible | calendar_permitted | breakout_pass | breakout_pass_post | direction_pass | direction_pass_post | joint_pass | joint_pass_post | flat_opportunities | orders | cancellations | fills | exposure_decisions | held_seconds | hit_count | hit_log_growth | hit_mean_log_bp | timeout_count | timeout_log_growth | timeout_mean_log_bp | gap_count | gap_log_growth | gap_mean_log_bp | gap_zeroed_log_growth |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 2023 | 42 | Ff | -1 | 5.256e+05 | 516535 | 516525 | 40040 | 40040 | 332607 | 332603 | 27243 | 27243 | 471866 | 5297 | 0 | 5297 | 44659 | 2.7296e+06 | 1397 | 1.802 | 12.899 | 3869 | -1.8228 | -4.7112 | 31 | 0.072233 | 23.301 | -0.020769 |
| 1 | 2023 | 42 | Ff | 0 | undefined | 194322 | 194322 | 21314 | 21314 | 152806 | 152806 | 15162 | 15162 | 170324 | 2920 | 0 | 2920 | 23998 | 1.4797e+06 | 810 | 1.0062 | 12.422 | 2087 | -1.2603 | -6.0388 | 23 | 0.037573 | 16.336 | -0.25412 |
| 1 | 2023 | 42 | Ff | 1 | undefined | 25809 | 25807 | 1050 | 1050 | 184 | 184 | 24 | 24 | 25162 | 13 | 0 | 13 | 645 | 3736.7 | 9 | 0.0046819 | 5.2021 | 4 | 0.00034202 | 0.85505 | 0 | 0 | undefined | 0.005024 |
| 1 | 2023 | 42 | Ff | 2 | undefined | 49847 | 49845 | 736 | 736 | 11 | 11 | 4 | 4 | 49343 | 3 | 0 | 3 | 502 | 896.7 | 2 | 0.010276 | 51.379 | 1 | 0.00073909 | 7.3909 | 0 | 0 | undefined | 0.011015 |
| 1 | 2023 | 42 | Ff | 3 | undefined | 28107 | 28107 | 921 | 921 | 370 | 370 | 9 | 9 | 27472 | 8 | 0 | 8 | 635 | 4562.1 | 0 | 0 | undefined | 7 | 0.000383 | 0.54714 | 1 | -1.0199e-05 | -0.10199 | 0.000383 |
| 1 | 2023 | 42 | Ff | 4 | undefined | 218450 | 218444 | 16019 | 16019 | 179236 | 179232 | 12044 | 12044 | 199565 | 2353 | 0 | 2353 | 18879 | 1.2407e+06 | 576 | 0.78086 | 13.557 | 1770 | -0.56393 | -3.186 | 7 | 0.03467 | 49.528 | 0.21693 |
| 1 | 2023 | 42 | Af | -1 | 5.256e+05 | 516535 | 516525 | 40040 | 40040 | 336734 | 336730 | 27139 | 27139 | 471902 | 5283 | 0 | 5283 | 44623 | 2.7276e+06 | 1388 | 1.805 | 13.004 | 3864 | -1.8249 | -4.7228 | 31 | 0.071367 | 23.022 | -0.019873 |
| 1 | 2023 | 42 | Af | 0 | undefined | 194322 | 194322 | 21314 | 21314 | 161784 | 161784 | 15180 | 15180 | 170263 | 2923 | 0 | 2923 | 24059 | 1.4872e+06 | 801 | 1.0366 | 12.941 | 2099 | -1.2801 | -6.0987 | 23 | 0.036687 | 15.951 | -0.24351 |

## Limitations and next step

Sharpe uses daily simple returns with sample standard deviation. Fine drawdown uses the marked path; gross return and drawdown are not annualized. Non-wrapping moving blocks use the same dates for every arm and seed, 5,000 draws and three widths. Intervals are pointwise and unadjusted, conditional on fixed fits and one shared market history. Trading fees, spread, slippage, fit uncertainty and untouched confirmation are not represented. Joint-system differences do not isolate a pure gate effect.

Investigate expert differentiation and cost sensitivity before claiming an incremental nonlinear-gate advantage.
