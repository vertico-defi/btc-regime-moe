# Phase 3A: four-expert dense routing

This retrospective, gross-of-costs BTC/USDT development study uses chronological 2023–2025 evaluation with all idle days included. Four unrestricted 89-parameter directional experts share an input design but have independent starts and training orders. A 24-parameter affine gate and an 84-parameter nonlinear gate pool their fixed probabilities; a 441-parameter single network is a capacity comparator. U is the frozen Phase 2 logistic control. All seeds share the same historical market path.

## Method and execution

Experts and S minimise conditional binary log loss on A-fit observed hits and are selected on A-validation. Allocators are trained on the frozen expert forecasts on B-fit and selected on B-validation. K is a constrained constant simplex mixture and F is uniform. Given breakout probability b, raw conditional p and mixture weights w, p=sum(w_j p_j), and the three-outcome probabilities are (bp,b(1-p),1-b). C is used solely for diagnostic calibration; raw direction and the common frozen breakout score drive the trading policy. Entries use the prescribed 0.45/0.55 directional thresholds and fold-specific breakout cutoffs; exits use barrier, expiry and recovery rules. The period is repeatedly examined development data, not untouched confirmation.

## Linked financial metrics

| arm | gross_return | sharpe | max_drawdown_fine | max_drawdown_daily | turnover |
| --- | --- | --- | --- | --- | --- |
| A | 0.31603 | 0.4352 | 0.35999 | 0.33941 | 53151 |
| E1 | 0.28207 | 0.41221 | 0.36277 | 0.34313 | 53461 |
| E2 | 0.133 | 0.27795 | 0.38595 | 0.36917 | 53567 |
| E3 | 0.28737 | 0.42615 | 0.358 | 0.34113 | 53879 |
| E4 | 0.19602 | 0.34365 | 0.40702 | 0.3877 | 53515 |
| F | 0.35682 | 0.46722 | 0.38889 | 0.3688 | 53131 |
| K | 0.11785 | 0.26574 | 0.39998 | 0.38057 | 53027 |
| N | 0.373 | 0.49184 | 0.36946 | 0.34812 | 53249 |
| S | 0.35339 | 0.48956 | 0.36956 | 0.34083 | 54003 |
| U | 0.19984 | 0.35219 | 0.28738 | 0.26981 | 52660 |

## Paired linked Sharpe contrasts

| contrast | block_days | estimate | lower | upper | valid_draws | undefined_draws | interval_condition |
| --- | --- | --- | --- | --- | --- | --- | --- |
| N-A | 7 | 0.056642 | -0.046523 | 0.17823 | 5000 | 0 | all replicates defined |
| N-A | 3 | 0.056642 | -0.03923 | 0.17378 | 5000 | 0 | all replicates defined |
| N-A | 14 | 0.056642 | -0.046271 | 0.18124 | 5000 | 0 | all replicates defined |
| N-F | 7 | 0.024617 | -0.072877 | 0.12653 | 5000 | 0 | all replicates defined |
| N-F | 3 | 0.024617 | -0.077172 | 0.13041 | 5000 | 0 | all replicates defined |
| N-F | 14 | 0.024617 | -0.073342 | 0.12426 | 5000 | 0 | all replicates defined |
| N-K | 7 | 0.2261 | 0.044172 | 0.43514 | 5000 | 0 | all replicates defined |
| N-K | 3 | 0.2261 | 0.027576 | 0.4468 | 5000 | 0 | all replicates defined |
| N-K | 14 | 0.2261 | 0.06213 | 0.44244 | 5000 | 0 | all replicates defined |
| N-S | 7 | 0.0022811 | -0.31924 | 0.33376 | 5000 | 0 | all replicates defined |
| N-S | 3 | 0.0022811 | -0.35716 | 0.35517 | 5000 | 0 | all replicates defined |
| N-S | 14 | 0.0022811 | -0.31604 | 0.34644 | 5000 | 0 | all replicates defined |
| N-U | 7 | 0.13965 | -0.53679 | 0.77602 | 5000 | 0 | all replicates defined |
| N-U | 3 | 0.13965 | -0.51201 | 0.79434 | 5000 | 0 | all replicates defined |
| N-U | 14 | 0.13965 | -0.52376 | 0.80765 | 5000 | 0 | all replicates defined |
| N-E1 | 7 | 0.079625 | -0.16116 | 0.33525 | 5000 | 0 | all replicates defined |
| N-E1 | 3 | 0.079625 | -0.17489 | 0.34734 | 5000 | 0 | all replicates defined |
| N-E1 | 14 | 0.079625 | -0.12918 | 0.33235 | 5000 | 0 | all replicates defined |
| N-E2 | 7 | 0.21389 | -0.033291 | 0.4639 | 5000 | 0 | all replicates defined |
| N-E2 | 3 | 0.21389 | -0.060629 | 0.48569 | 5000 | 0 | all replicates defined |
| N-E2 | 14 | 0.21389 | -0.018203 | 0.46575 | 5000 | 0 | all replicates defined |
| N-E3 | 7 | 0.065693 | -0.209 | 0.32046 | 5000 | 0 | all replicates defined |
| N-E3 | 3 | 0.065693 | -0.20958 | 0.3245 | 5000 | 0 | all replicates defined |
| N-E3 | 14 | 0.065693 | -0.19613 | 0.30235 | 5000 | 0 | all replicates defined |
| N-E4 | 7 | 0.14818 | -0.093688 | 0.38233 | 5000 | 0 | all replicates defined |
| N-E4 | 3 | 0.14818 | -0.11639 | 0.40528 | 5000 | 0 | all replicates defined |
| N-E4 | 14 | 0.14818 | -0.070546 | 0.38351 | 5000 | 0 | all replicates defined |
| A-K | 7 | 0.16946 | -0.022213 | 0.37274 | 5000 | 0 | all replicates defined |
| A-K | 3 | 0.16946 | -0.033642 | 0.38093 | 5000 | 0 | all replicates defined |
| A-K | 14 | 0.16946 | -0.0022924 | 0.37306 | 5000 | 0 | all replicates defined |
| K-F | 7 | -0.20148 | -0.40274 | -0.019963 | 5000 | 0 | all replicates defined |
| K-F | 3 | -0.20148 | -0.41211 | -0.0025348 | 5000 | 0 | all replicates defined |
| K-F | 14 | -0.20148 | -0.4166 | -0.035945 | 5000 | 0 | all replicates defined |

## Primary contrast by year, seed and omitted year

| period | seed | contrast | estimate |
| --- | --- | --- | --- |
| linked | 42 | N-A | 0.12058 |
| linked | 43 | N-A | -0.012985 |
| linked | 44 | N-A | 0.062327 |
| linked | mean | N-A | 0.056642 |
| 2023 | 42 | N-A | 0.50211 |
| 2023 | 43 | N-A | -0.045019 |
| 2023 | 44 | N-A | -0.31688 |
| 2023 | mean | N-A | 0.046736 |
| 2024 | 42 | N-A | 0.12605 |
| 2024 | 43 | N-A | 0.020196 |
| 2024 | 44 | N-A | 0.37624 |
| 2024 | mean | N-A | 0.17416 |
| 2025 | 42 | N-A | -0.11167 |
| 2025 | 43 | N-A | -0.024172 |
| 2025 | 44 | N-A | -0.040462 |
| 2025 | mean | N-A | -0.058767 |
| exclude_2023 | mean | N-A | 0.062113 |
| exclude_2024 | mean | N-A | -0.020126 |
| exclude_2025 | mean | N-A | 0.12336 |

The primary N minus A estimate is 0.056642, with seven-day 95% interval [-0.046523, 0.17823]; 5000 draws were defined and 0 were undefined. The result is inconclusive because the interval spans zero.

## Mechanism and attribution

### Historical Phase 2 T/M controls

Full fold- and seed-keyed observations: `historical_controls.csv` (6 aggregate rows).

| seed | cell | arm | gross_return | sharpe | max_drawdown_fine | max_drawdown_daily | turnover | interpretation |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 42 | phase2 | M | 0 | undefined | 0 | 0 | 0 | Phase 2 historical control; not a controlled Phase 2 versus Phase 3A comparison |
| 42 | phase2 | T | -0.3463 | -0.33672 | 0.55584 | 0.54563 | 48176 | Phase 2 historical control; not a controlled Phase 2 versus Phase 3A comparison |
| 43 | phase2 | M | 0 | undefined | 0 | 0 | 0 | Phase 2 historical control; not a controlled Phase 2 versus Phase 3A comparison |
| 43 | phase2 | T | -0.32154 | -0.29092 | 0.55623 | 0.546 | 49042 | Phase 2 historical control; not a controlled Phase 2 versus Phase 3A comparison |
| 44 | phase2 | M | 0 | undefined | 0 | 0 | 0 | Phase 2 historical control; not a controlled Phase 2 versus Phase 3A comparison |
| 44 | phase2 | T | -0.28789 | -0.23786 | 0.56963 | 0.55971 | 48552 | Phase 2 historical control; not a controlled Phase 2 versus Phase 3A comparison |

### U control reproduction

Full fold- and seed-keyed observations: `U_reproduction.csv` (9 aggregate rows).

| fold | seed | status | economic_and_decision_trace_equal |
| --- | --- | --- | --- |
| 1 | 42 | pass | True |
| 1 | 43 | pass | True |
| 1 | 44 | pass | True |
| 2 | 42 | pass | True |
| 2 | 43 | pass | True |
| 2 | 44 | pass | True |
| 3 | 42 | pass | True |
| 3 | 43 | pass | True |
| 3 | 44 | pass | True |

### Forecast diversity

Full fold- and seed-keyed observations: `diversity.csv` (216 aggregate rows).

| fold | year | seed | subset | expert_left | expert_right | origins | correlation | mean_abs_difference | non_tie | side_disagreement | opposing_threshold | left_ties | right_ties | left_constant | right_constant | duplicate | mean_row_range | mean_between_std | both_sides |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 2023 | 42 | all | E1 | E2 | 516535 | 0.97799 | 0.019392 | 516535 | 35625 | 5 | 0 | 0 | False | False | False | 0.04825 | 0.01898 | 103763 |
| 1 | 2023 | 42 | all | E1 | E3 | 516535 | 0.96264 | 0.026782 | 516535 | 73103 | 217 | 0 | 0 | False | False | False | 0.04825 | 0.01898 | 103763 |
| 1 | 2023 | 42 | all | E1 | E4 | 516535 | 0.94607 | 0.036089 | 516535 | 90192 | 734 | 0 | 0 | False | False | False | 0.04825 | 0.01898 | 103763 |
| 1 | 2023 | 42 | all | E2 | E3 | 516535 | 0.95462 | 0.025823 | 516535 | 58616 | 482 | 0 | 0 | False | False | False | 0.04825 | 0.01898 | 103763 |
| 1 | 2023 | 42 | all | E2 | E4 | 516535 | 0.94671 | 0.032678 | 516535 | 70187 | 1242 | 0 | 0 | False | False | False | 0.04825 | 0.01898 | 103763 |
| 1 | 2023 | 42 | all | E3 | E4 | 516535 | 0.96526 | 0.021237 | 516535 | 33413 | 22 | 0 | 0 | False | False | False | 0.04825 | 0.01898 | 103763 |
| 1 | 2023 | 42 | calendar_permitted | E1 | E2 | 516525 | 0.97799 | 0.019392 | 516525 | 35625 | 5 | 0 | 0 | False | False | False | 0.04825 | 0.01898 | 103759 |
| 1 | 2023 | 42 | calendar_permitted | E1 | E3 | 516525 | 0.96264 | 0.026782 | 516525 | 73099 | 217 | 0 | 0 | False | False | False | 0.04825 | 0.01898 | 103759 |
| 1 | 2023 | 42 | calendar_permitted | E1 | E4 | 516525 | 0.94606 | 0.036089 | 516525 | 90190 | 734 | 0 | 0 | False | False | False | 0.04825 | 0.01898 | 103759 |
| 1 | 2023 | 42 | calendar_permitted | E2 | E3 | 516525 | 0.95462 | 0.025823 | 516525 | 58612 | 482 | 0 | 0 | False | False | False | 0.04825 | 0.01898 | 103759 |
| 1 | 2023 | 42 | calendar_permitted | E2 | E4 | 516525 | 0.94671 | 0.032678 | 516525 | 70185 | 1242 | 0 | 0 | False | False | False | 0.04825 | 0.01898 | 103759 |
| 1 | 2023 | 42 | calendar_permitted | E3 | E4 | 516525 | 0.96526 | 0.021238 | 516525 | 33411 | 22 | 0 | 0 | False | False | False | 0.04825 | 0.01898 | 103759 |

### Router weights and utilisation

Full fold- and seed-keyed observations: `routing.csv` (432 aggregate rows).

| fold | year | seed | arm | subset | expert | origins | mean_weight | q05 | q25 | median | q75 | q95 | std_weight | fraction_over_090 | fractional_max_utilisation | mean_effective_experts | mean_max_weight | mean_row_entropy | entropy_mean_weights |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 2023 | 42 | K | all | E1 | 516535 | 0.657 | 0.657 | 0.657 | 0.657 | 0.657 | 0.657 | 9.992e-16 | 0 | 1 | 1.9022 | 0.657 | 0.643 | 0.643 |
| 1 | 2023 | 42 | K | all | E2 | 516535 | 0.343 | 0.343 | 0.343 | 0.343 | 0.343 | 0.343 | 2.7756e-16 | 0 | 0 | 1.9022 | 0.657 | 0.643 | 0.643 |
| 1 | 2023 | 42 | K | all | E3 | 516535 | 2.3916e-16 | 2.3916e-16 | 2.3916e-16 | 2.3916e-16 | 2.3916e-16 | 2.3916e-16 | 0 | 0 | 0 | 1.9022 | 0.657 | 0.643 | 0.643 |
| 1 | 2023 | 42 | K | all | E4 | 516535 | 3.1397e-17 | 3.1397e-17 | 3.1397e-17 | 3.1397e-17 | 3.1397e-17 | 3.1397e-17 | 0 | 0 | 0 | 1.9022 | 0.657 | 0.643 | 0.643 |
| 1 | 2023 | 42 | K | calendar_permitted | E1 | 516525 | 0.657 | 0.657 | 0.657 | 0.657 | 0.657 | 0.657 | 9.992e-16 | 0 | 1 | 1.9022 | 0.657 | 0.643 | 0.643 |
| 1 | 2023 | 42 | K | calendar_permitted | E2 | 516525 | 0.343 | 0.343 | 0.343 | 0.343 | 0.343 | 0.343 | 2.7756e-16 | 0 | 0 | 1.9022 | 0.657 | 0.643 | 0.643 |
| 1 | 2023 | 42 | K | calendar_permitted | E3 | 516525 | 2.3916e-16 | 2.3916e-16 | 2.3916e-16 | 2.3916e-16 | 2.3916e-16 | 2.3916e-16 | 4.9304e-32 | 0 | 0 | 1.9022 | 0.657 | 0.643 | 0.643 |
| 1 | 2023 | 42 | K | calendar_permitted | E4 | 516525 | 3.1397e-17 | 3.1397e-17 | 3.1397e-17 | 3.1397e-17 | 3.1397e-17 | 3.1397e-17 | 0 | 0 | 0 | 1.9022 | 0.657 | 0.643 | 0.643 |
| 1 | 2023 | 42 | K | breakout_pass | E1 | 40040 | 0.657 | 0.657 | 0.657 | 0.657 | 0.657 | 0.657 | 0 | 0 | 1 | 1.9022 | 0.657 | 0.643 | 0.643 |
| 1 | 2023 | 42 | K | breakout_pass | E2 | 40040 | 0.343 | 0.343 | 0.343 | 0.343 | 0.343 | 0.343 | 5.5511e-17 | 0 | 0 | 1.9022 | 0.657 | 0.643 | 0.643 |
| 1 | 2023 | 42 | K | breakout_pass | E3 | 40040 | 2.3916e-16 | 2.3916e-16 | 2.3916e-16 | 2.3916e-16 | 2.3916e-16 | 2.3916e-16 | 4.9304e-32 | 0 | 0 | 1.9022 | 0.657 | 0.643 | 0.643 |
| 1 | 2023 | 42 | K | breakout_pass | E4 | 40040 | 3.1397e-17 | 3.1397e-17 | 3.1397e-17 | 3.1397e-17 | 3.1397e-17 | 3.1397e-17 | 0 | 0 | 0 | 1.9022 | 0.657 | 0.643 | 0.643 |

### Forecast and decision influence

Full fold- and seed-keyed observations: `influence.csv` (90 aggregate rows).

| fold | year | seed | subset | comparison | origins | mean_abs_shift | sign_changes | threshold_changes | opposing_calls | N_-1_other_-1 | N_-1_other_0 | N_-1_other_1 | N_0_other_-1 | N_0_other_0 | N_0_other_1 | N_1_other_-1 | N_1_other_0 | N_1_other_1 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 2023 | 42 | all | N-A | 516535 | 0.0011199 | 3213 | 4230 | 6 | 167838 | 1557 | 0 | 1185 | 177685 | 923 | 6 | 559 | 166782 |
| 1 | 2023 | 42 | calendar_permitted | N-A | 516525 | 0.0011199 | 3213 | 4230 | 6 | 167838 | 1557 | 0 | 1185 | 177679 | 923 | 6 | 559 | 166778 |
| 1 | 2023 | 42 | breakout_pass | N-A | 40040 | 0.00080124 | 81 | 290 | 6 | 15176 | 145 | 0 | 9 | 12651 | 25 | 6 | 105 | 11923 |
| 1 | 2023 | 42 | all | N-K | 516535 | 0.0075555 | 19515 | 32514 | 0 | 167623 | 1772 | 0 | 14891 | 163705 | 1197 | 0 | 14654 | 152693 |
| 1 | 2023 | 42 | calendar_permitted | N-K | 516525 | 0.0075555 | 19514 | 32514 | 0 | 167623 | 1772 | 0 | 14891 | 163699 | 1197 | 0 | 14654 | 152689 |
| 1 | 2023 | 42 | breakout_pass | N-K | 40040 | 0.0073864 | 809 | 2738 | 0 | 13921 | 1400 | 0 | 431 | 11889 | 365 | 0 | 542 | 11492 |
| 1 | 2023 | 42 | all | N-F | 516535 | 0.0075206 | 19965 | 30747 | 0 | 152660 | 16735 | 0 | 332 | 166487 | 12974 | 0 | 706 | 166641 |
| 1 | 2023 | 42 | calendar_permitted | N-F | 516525 | 0.0075206 | 19965 | 30747 | 0 | 152660 | 16735 | 0 | 332 | 166481 | 12974 | 0 | 706 | 166637 |
| 1 | 2023 | 42 | breakout_pass | N-F | 40040 | 0.001606 | 285 | 656 | 0 | 15033 | 288 | 0 | 153 | 12413 | 119 | 0 | 96 | 11938 |
| 1 | 2023 | 42 | forecast_only_fixed_B_fit_mean | N-fixed_B_fit_mean | 516535 | 0.0033534 | 8331 | 13879 | 0 | 161732 | 7663 | 0 | 418 | 174056 | 5319 | 0 | 479 | 166868 |
| 1 | 2023 | 43 | all | N-A | 516535 | 0.00013605 | 246 | 436 | 0 | 141893 | 167 | 0 | 105 | 188057 | 126 | 0 | 38 | 186149 |
| 1 | 2023 | 43 | calendar_permitted | N-A | 516525 | 0.00013605 | 246 | 436 | 0 | 141893 | 167 | 0 | 105 | 188052 | 126 | 0 | 38 | 186144 |

### Market context

Full fold- and seed-keyed observations: `context.csv` (288 aggregate rows).

| fold | year | seed | period | context | level | origins | hit_support | vol_edge_1 | vol_edge_2 | side_disagreement | h0_edge_1 | h0_edge_2 | h1_edge_1 | h1_edge_2 | h2_edge_1 | h2_edge_2 | mean_h0 | mean_h1 | mean_h2 | mean_h3 | mean_h4 | E1_log_loss | K_mean_weight_E1 | A_mean_weight_E1 | N_mean_weight_E1 | E2_log_loss | K_mean_weight_E2 | A_mean_weight_E2 | N_mean_weight_E2 | E3_log_loss | K_mean_weight_E3 | A_mean_weight_E3 | N_mean_weight_E3 | E4_log_loss | K_mean_weight_E4 | A_mean_weight_E4 | N_mean_weight_E4 | uniform_log_loss | K_top_weight_loss | K_top_weight_beats_uniform_fraction | K_top_weight_ties | A_top_weight_loss | A_top_weight_beats_uniform_fraction | A_top_weight_ties | N_top_weight_loss | N_top_weight_beats_uniform_fraction | N_top_weight_ties |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 2023 | 42 | B_validation | I | 0 | 12630 | 409 | -7.5656 | -7.1013 | 2363 | -0.6904 | 0.39761 | -0.62656 | 0.17176 | -0.54353 | 0.28521 | -1.5462 | 0.02087 | -0.072209 | 0 | 0.70998 | 0.66168 | 0.657 | 0.30804 | 0.32922 | 0.66114 | 0.343 | 0.39543 | 0.39103 | 0.66138 | 2.3916e-16 | 0.17552 | 0.17451 | 0.65781 | 3.1397e-17 | 0.121 | 0.10524 | 0.66021 | 0.66168 | 0.49633 | 0 | 0.66194 | 0.52078 | 0 | 0.662 | 0.51834 | 0 |
| 1 | 2023 | 42 | B_validation | I | 1 | 4494 | 158 | -7.5656 | -7.1013 | 946 | -0.6904 | 0.39761 | -0.62656 | 0.17176 | -0.54353 | 0.28521 | -1.5891 | -0.18691 | 0.085467 | 1 | 0.69448 | 0.64495 | 0.657 | 0.31395 | 0.33544 | 0.64633 | 0.343 | 0.38189 | 0.40339 | 0.64672 | 2.3916e-16 | 0.20115 | 0.17147 | 0.65356 | 3.1397e-17 | 0.10301 | 0.089709 | 0.6472 | 0.64495 | 0.48101 | 0 | 0.64453 | 0.53165 | 0 | 0.64503 | 0.53797 | 0 |
| 1 | 2023 | 42 | B_validation | D | 0 | 5036 | 128 | -7.5656 | -7.1013 | 1445 | -0.6904 | 0.39761 | -0.62656 | 0.17176 | -0.54353 | 0.28521 | -1.5299 | -0.48603 | -0.62871 | 0.27264 | 0 | 0.67326 | 0.657 | 0.29369 | 0.32737 | 0.6793 | 0.343 | 0.37585 | 0.37822 | 0.67694 | 2.3916e-16 | 0.19404 | 0.18134 | 0.67407 | 3.1397e-17 | 0.13642 | 0.11307 | 0.67551 | 0.67326 | 0.55469 | 0 | 0.67916 | 0.44531 | 0 | 0.6781 | 0.46094 | 0 |
| 1 | 2023 | 42 | B_validation | D | 1 | 12088 | 439 | -7.5656 | -7.1013 | 1864 | -0.6904 | 0.39761 | -0.62656 | 0.17176 | -0.54353 | 0.28521 | -1.5689 | 0.1548 | 0.21825 | 0.25819 | 1 | 0.65228 | 0.657 | 0.31622 | 0.3323 | 0.65052 | 0.343 | 0.39856 | 0.40096 | 0.65157 | 2.3916e-16 | 0.17733 | 0.17053 | 0.65154 | 3.1397e-17 | 0.10789 | 0.096205 | 0.65107 | 0.65228 | 0.4738 | 0 | 0.65065 | 0.5467 | 0 | 0.6512 | 0.54214 | 0 |
| 1 | 2023 | 42 | B_validation | volatility_tertile | 0 | 12865 | 176 | -7.5656 | -7.1013 | 3040 | -0.6904 | 0.39761 | -0.62656 | 0.17176 | -0.54353 | 0.28521 | -2.1186 | -0.022984 | -0.021233 | 0.26592 | 0.70913 | 0.64116 | 0.657 | 0.31772 | 0.34278 | 0.64335 | 0.343 | 0.42718 | 0.42345 | 0.64734 | 2.3916e-16 | 0.16965 | 0.16115 | 0.64564 | 3.1397e-17 | 0.085452 | 0.072623 | 0.6438 | 0.64116 | 0.55682 | 0 | 0.64358 | 0.5625 | 0 | 0.64335 | 0.57955 | 0 |
| 1 | 2023 | 42 | B_validation | volatility_tertile | 1 | 3032 | 149 | -7.5656 | -7.1013 | 198 | -0.6904 | 0.39761 | -0.62656 | 0.17176 | -0.54353 | 0.28521 | -0.21915 | -0.08154 | -0.082372 | 0.25495 | 0.70515 | 0.67566 | 0.657 | 0.29572 | 0.31246 | 0.67336 | 0.343 | 0.3081 | 0.33591 | 0.67689 | 2.3916e-16 | 0.21604 | 0.20425 | 0.67315 | 3.1397e-17 | 0.18014 | 0.14739 | 0.67437 | 0.67566 | 0.44966 | 0 | 0.67396 | 0.57047 | 0 | 0.67363 | 0.5906 | 0 |
| 1 | 2023 | 42 | B_validation | volatility_tertile | 2 | 1227 | 242 | -7.5656 | -7.1013 | 71 | -0.6904 | 0.39761 | -0.62656 | 0.17176 | -0.54353 | 0.28521 | 1.019 | -0.027266 | -0.0040705 | 0.2445 | 0.674 | 0.65707 | 0.657 | 0.25862 | 0.25125 | 0.65689 | 0.343 | 0.22875 | 0.23261 | 0.65248 | 2.3916e-16 | 0.23088 | 0.22994 | 0.65445 | 3.1397e-17 | 0.28174 | 0.2862 | 0.65494 | 0.65707 | 0.47107 | 0 | 0.65652 | 0.46694 | 0 | 0.65733 | 0.44215 | 0 |
| 1 | 2023 | 42 | B_validation | h0_A_fit_tertile | 0 | 12865 | 176 | -7.5656 | -7.1013 | 3040 | -0.6904 | 0.39761 | -0.62656 | 0.17176 | -0.54353 | 0.28521 | -2.1186 | -0.022984 | -0.021233 | 0.26592 | 0.70913 | 0.64116 | 0.657 | 0.31772 | 0.34278 | 0.64335 | 0.343 | 0.42718 | 0.42345 | 0.64734 | 2.3916e-16 | 0.16965 | 0.16115 | 0.64564 | 3.1397e-17 | 0.085452 | 0.072623 | 0.6438 | 0.64116 | 0.55682 | 0 | 0.64358 | 0.5625 | 0 | 0.64335 | 0.57955 | 0 |
| 1 | 2023 | 42 | B_validation | h0_A_fit_tertile | 1 | 3032 | 149 | -7.5656 | -7.1013 | 198 | -0.6904 | 0.39761 | -0.62656 | 0.17176 | -0.54353 | 0.28521 | -0.21915 | -0.08154 | -0.082372 | 0.25495 | 0.70515 | 0.67566 | 0.657 | 0.29572 | 0.31246 | 0.67336 | 0.343 | 0.3081 | 0.33591 | 0.67689 | 2.3916e-16 | 0.21604 | 0.20425 | 0.67315 | 3.1397e-17 | 0.18014 | 0.14739 | 0.67437 | 0.67566 | 0.44966 | 0 | 0.67396 | 0.57047 | 0 | 0.67363 | 0.5906 | 0 |
| 1 | 2023 | 42 | B_validation | h0_A_fit_tertile | 2 | 1227 | 242 | -7.5656 | -7.1013 | 71 | -0.6904 | 0.39761 | -0.62656 | 0.17176 | -0.54353 | 0.28521 | 1.019 | -0.027266 | -0.0040705 | 0.2445 | 0.674 | 0.65707 | 0.657 | 0.25862 | 0.25125 | 0.65689 | 0.343 | 0.22875 | 0.23261 | 0.65248 | 2.3916e-16 | 0.23088 | 0.22994 | 0.65445 | 3.1397e-17 | 0.28174 | 0.2862 | 0.65494 | 0.65707 | 0.47107 | 0 | 0.65652 | 0.46694 | 0 | 0.65733 | 0.44215 | 0 |
| 1 | 2023 | 42 | B_validation | h1_A_fit_tertile | 0 | 5628 | 149 | -7.5656 | -7.1013 | 1310 | -0.6904 | 0.39761 | -0.62656 | 0.17176 | -0.54353 | 0.28521 | -1.5366 | -0.94212 | -0.40552 | 0.30473 | 0.55419 | 0.67803 | 0.657 | 0.29026 | 0.32141 | 0.67699 | 0.343 | 0.37622 | 0.38054 | 0.67833 | 2.3916e-16 | 0.19781 | 0.18398 | 0.67319 | 3.1397e-17 | 0.13571 | 0.11407 | 0.6763 | 0.67803 | 0.44966 | 0 | 0.67575 | 0.54362 | 0 | 0.67569 | 0.55034 | 0 |
| 1 | 2023 | 42 | B_validation | h1_A_fit_tertile | 1 | 5758 | 164 | -7.5656 | -7.1013 | 1261 | -0.6904 | 0.39761 | -0.62656 | 0.17176 | -0.54353 | 0.28521 | -1.549 | -0.26041 | -0.25415 | 0.26572 | 0.686 | 0.66326 | 0.657 | 0.30462 | 0.33036 | 0.66327 | 0.343 | 0.3907 | 0.39516 | 0.66284 | 2.3916e-16 | 0.18433 | 0.17385 | 0.66155 | 3.1397e-17 | 0.12034 | 0.10064 | 0.6624 | 0.66326 | 0.48171 | 0 | 0.66565 | 0.47561 | 0 | 0.66509 | 0.4939 | 0 |

### Predictive scores

Full fold- and seed-keyed observations: `forecast_scores.csv` (540 aggregate rows).

| fold | year | seed | arm | mode | subset | eligible | observed | censored | hits | upper | lower | ties | non_tie | non_tie_coverage | accuracy | tp | fp | fn | tn | precision_upper | recall_upper | F1_upper | selective_calls | selective_coverage | selective_accuracy | selective_tp | selective_fp | selective_fn | selective_tn | selective_precision_upper | selective_recall_upper | selective_F1_upper | direction_log_loss | direction_brier | joint_log_loss | joint_brier | breakout_log_loss | breakout_brier | breakout_cutoff | breakout_positive | breakout_true_positive | breakout_false_positive | breakout_false_negative | breakout_true_negative | breakout_precision | breakout_recall | breakout_F1 | breakout_accuracy |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 2023 | 42 | E1 | raw | all | 516525 | 515145 | 1380 | 21704 | 10675 | 11029 | 0 | 21704 | 1 | 0.65979 | 6181 | 2890 | 4494 | 8139 | 0.6814 | 0.57902 | 0.62605 | 15446 | 0.71167 | 0.71319 | 4828 | 1888 | 2542 | 6188 | 0.71888 | 0.65509 | 0.6855 | 0.63314 | 0.22078 | 0.16204 | 0.073129 | 0.13536 | 0.034837 | 0.15043 | 39854 | 10149 | 29705 | 11555 | 463736 | 0.25465 | 0.46761 | 0.32974 | 0.91991 |
| 1 | 2023 | 42 | E1 | raw | B_pass | 40040 | 39854 | 186 | 10149 | 5010 | 5139 | 0 | 10149 | 1 | 0.58341 | 2485 | 1703 | 2525 | 3436 | 0.59336 | 0.49601 | 0.54033 | 6054 | 0.59651 | 0.62851 | 1636 | 1007 | 1242 | 2169 | 0.61899 | 0.56845 | 0.59265 | 0.67393 | 0.24049 | 0.70986 | 0.3899 | 0.53824 | 0.17566 | 0.15043 | 39854 | 10149 | 29705 | 0 | 0 | 0.25465 | 1 | 0.40594 | 0.25465 |
| 1 | 2023 | 42 | E1 | raw | B_fail | 476485 | 475291 | 1194 | 11555 | 5665 | 5890 | 0 | 11555 | 1 | 0.72687 | 3696 | 1187 | 1969 | 4703 | 0.75691 | 0.65243 | 0.7008 | 9392 | 0.81281 | 0.76778 | 3192 | 881 | 1300 | 4019 | 0.7837 | 0.7106 | 0.74536 | 0.59731 | 0.20348 | 0.1161 | 0.046568 | 0.10158 | 0.023029 | 0.15043 | 0 | 0 | 0 | 11555 | 463736 | undefined | 0 | 0 | 0.97569 |
| 1 | 2023 | 42 | E1 | C_calibrated_score_only | all | 516525 | 515145 | 1380 | 21704 | 10675 | 11029 | 0 | 21704 | 1 | 0.65979 | 6181 | 2890 | 4494 | 8139 | 0.6814 | 0.57902 | 0.62605 | 18532 | 0.85385 | 0.68622 | 5454 | 2340 | 3475 | 7263 | 0.69977 | 0.61082 | 0.65228 | 0.61518 | 0.21315 | 0.16128 | 0.073129 | 0.13536 | 0.034837 | 0.15043 | 39854 | 10149 | 29705 | 11555 | 463736 | 0.25465 | 0.46761 | 0.32974 | 0.91991 |
| 1 | 2023 | 42 | E1 | C_calibrated_score_only | B_pass | 40040 | 39854 | 186 | 10149 | 5010 | 5139 | 0 | 10149 | 1 | 0.58341 | 2485 | 1703 | 2525 | 3436 | 0.59336 | 0.49601 | 0.54033 | 8114 | 0.79949 | 0.60316 | 2037 | 1348 | 1872 | 2857 | 0.60177 | 0.52111 | 0.55854 | 0.67299 | 0.24002 | 0.70962 | 0.39031 | 0.53824 | 0.17566 | 0.15043 | 39854 | 10149 | 29705 | 0 | 0 | 0.25465 | 1 | 0.40594 | 0.25465 |
| 1 | 2023 | 42 | E1 | C_calibrated_score_only | B_fail | 476485 | 475291 | 1194 | 11555 | 5665 | 5890 | 0 | 11555 | 1 | 0.72687 | 3696 | 1187 | 1969 | 4703 | 0.75691 | 0.65243 | 0.7008 | 10418 | 0.9016 | 0.75091 | 3417 | 992 | 1603 | 4406 | 0.77501 | 0.68068 | 0.72479 | 0.5644 | 0.18956 | 0.1153 | 0.046533 | 0.10158 | 0.023029 | 0.15043 | 0 | 0 | 0 | 11555 | 463736 | undefined | 0 | 0 | 0.97569 |
| 1 | 2023 | 42 | E2 | raw | all | 516525 | 515145 | 1380 | 21704 | 10675 | 11029 | 0 | 21704 | 1 | 0.66218 | 6397 | 3054 | 4278 | 7975 | 0.67686 | 0.59925 | 0.6357 | 15408 | 0.70992 | 0.71307 | 4942 | 1943 | 2478 | 6045 | 0.71779 | 0.66604 | 0.69095 | 0.63249 | 0.22049 | 0.16201 | 0.073135 | 0.13536 | 0.034837 | 0.15043 | 39854 | 10149 | 29705 | 11555 | 463736 | 0.25465 | 0.46761 | 0.32974 | 0.91991 |
| 1 | 2023 | 42 | E2 | raw | B_pass | 40040 | 39854 | 186 | 10149 | 5010 | 5139 | 0 | 10149 | 1 | 0.58666 | 2591 | 1776 | 2419 | 3363 | 0.59331 | 0.51717 | 0.55263 | 5993 | 0.5905 | 0.6264 | 1643 | 1004 | 1235 | 2111 | 0.6207 | 0.57088 | 0.59475 | 0.67441 | 0.24072 | 0.70998 | 0.38997 | 0.53824 | 0.17566 | 0.15043 | 39854 | 10149 | 29705 | 0 | 0 | 0.25465 | 1 | 0.40594 | 0.25465 |
| 1 | 2023 | 42 | E2 | raw | B_fail | 476485 | 475291 | 1194 | 11555 | 5665 | 5890 | 0 | 11555 | 1 | 0.72852 | 3806 | 1278 | 1859 | 4612 | 0.74862 | 0.67184 | 0.70816 | 9415 | 0.8148 | 0.76824 | 3299 | 939 | 1243 | 3934 | 0.77843 | 0.72633 | 0.75148 | 0.59566 | 0.20271 | 0.11606 | 0.046568 | 0.10158 | 0.023029 | 0.15043 | 0 | 0 | 0 | 11555 | 463736 | undefined | 0 | 0 | 0.97569 |
| 1 | 2023 | 42 | E2 | C_calibrated_score_only | all | 516525 | 515145 | 1380 | 21704 | 10675 | 11029 | 0 | 21704 | 1 | 0.66218 | 6397 | 3054 | 4278 | 7975 | 0.67686 | 0.59925 | 0.6357 | 18140 | 0.83579 | 0.68793 | 5527 | 2379 | 3282 | 6952 | 0.69909 | 0.62743 | 0.66132 | 0.61556 | 0.21332 | 0.1613 | 0.073142 | 0.13536 | 0.034837 | 0.15043 | 39854 | 10149 | 29705 | 11555 | 463736 | 0.25465 | 0.46761 | 0.32974 | 0.91991 |
| 1 | 2023 | 42 | E2 | C_calibrated_score_only | B_pass | 40040 | 39854 | 186 | 10149 | 5010 | 5139 | 0 | 10149 | 1 | 0.58666 | 2591 | 1776 | 2419 | 3363 | 0.59331 | 0.51717 | 0.55263 | 7796 | 0.76815 | 0.60403 | 2025 | 1320 | 1767 | 2684 | 0.60538 | 0.53402 | 0.56747 | 0.67378 | 0.24036 | 0.70982 | 0.39043 | 0.53824 | 0.17566 | 0.15043 | 39854 | 10149 | 29705 | 0 | 0 | 0.25465 | 1 | 0.40594 | 0.25465 |
| 1 | 2023 | 42 | E2 | C_calibrated_score_only | B_fail | 476485 | 475291 | 1194 | 11555 | 5665 | 5890 | 0 | 11555 | 1 | 0.72852 | 3806 | 1278 | 1859 | 4612 | 0.74862 | 0.67184 | 0.70816 | 10344 | 0.8952 | 0.75116 | 3502 | 1059 | 1515 | 4268 | 0.76781 | 0.69803 | 0.73126 | 0.56443 | 0.18957 | 0.1153 | 0.046537 | 0.10158 | 0.023029 | 0.15043 | 0 | 0 | 0 | 11555 | 463736 | undefined | 0 | 0 | 0.97569 |

### Matched trades

Full fold- and seed-keyed observations: `match_summary.csv` (36 aggregate rows).

| fold | year | seed | opposite_entry_pairs | contrast | common | left_only | right_only | net_fills | left_only_log | right_only_log | log_difference |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 2023 | 42 | 6 | N-A | 5116 | 206 | 167 | 39 | 0.070858 | -0.034497 | 0.10536 |
| 1 | 2023 | 42 | 0 | N-F | 4993 | 329 | 304 | 25 | 0.049554 | -0.055832 | 0.10539 |
| 1 | 2023 | 42 | 0 | N-S | 3644 | 1678 | 1644 | 34 | 0.0184 | -0.020934 | 0.039334 |
| 1 | 2023 | 42 | 26 | N-U | 2839 | 2483 | 2019 | 464 | 0.090369 | -0.042728 | 0.1331 |
| 1 | 2023 | 43 | 0 | N-A | 5304 | 26 | 26 | 0 | -0.0042966 | 0.0055581 | -0.0098547 |
| 1 | 2023 | 43 | 0 | N-F | 5301 | 29 | 37 | -8 | 0.0011088 | -0.0094109 | 0.01052 |
| 1 | 2023 | 43 | 0 | N-S | 4081 | 1249 | 1281 | -32 | 0.026309 | 0.089834 | -0.063525 |
| 1 | 2023 | 43 | 5 | N-U | 3077 | 2253 | 1907 | 346 | 4.4985e-05 | -0.11879 | 0.11884 |
| 1 | 2023 | 44 | 0 | N-A | 5168 | 284 | 251 | 33 | -0.049921 | 0.016404 | -0.066325 |
| 1 | 2023 | 44 | 0 | N-F | 4538 | 914 | 767 | 147 | -0.018737 | 0.1072 | -0.12594 |
| 1 | 2023 | 44 | 1 | N-S | 4232 | 1220 | 1261 | -41 | -0.024521 | 0.089052 | -0.11357 |
| 1 | 2023 | 44 | 41 | N-U | 2980 | 2472 | 1981 | 491 | -0.079007 | -0.043168 | -0.035839 |

### Entry funnel and exit contributions

Full fold- and seed-keyed observations: `entry_groups.csv` (540 aggregate rows).

| fold | year | seed | arm | group | scheduled_minutes | eligible | calendar_permitted | breakout_pass | breakout_pass_post | direction_pass | direction_pass_post | joint_pass | joint_pass_post | flat_opportunities | orders | cancellations | fills | exposure_decisions | held_seconds | hit_count | hit_log_growth | hit_mean_log_bp | timeout_count | timeout_log_growth | timeout_mean_log_bp | gap_count | gap_log_growth | gap_mean_log_bp | gap_zeroed_log_growth |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 2023 | 42 | E1 | -1 | 5.256e+05 | 516535 | 516525 | 40040 | 40040 | 327905 | 327901 | 26210 | 26210 | 472372 | 5211 | 0 | 5211 | 44153 | 2.6981e+06 | 1362 | 1.7351 | 12.739 | 3818 | -1.7948 | -4.7009 | 31 | 0.068917 | 22.231 | -0.059727 |
| 1 | 2023 | 42 | E1 | 0 | undefined | 194322 | 194322 | 21314 | 21314 | 171421 | 171421 | 14251 | 14251 | 170498 | 2885 | 0 | 2885 | 23824 | 1.4744e+06 | 790 | 1.0179 | 12.885 | 2071 | -1.2681 | -6.1231 | 24 | 0.035656 | 14.857 | -0.25015 |
| 1 | 2023 | 42 | E1 | 1 | undefined | 25809 | 25807 | 1050 | 1050 | 7219 | 7219 | 82 | 82 | 25104 | 37 | 0 | 37 | 703 | 7107.7 | 34 | 0.008426 | 2.4782 | 3 | 0.0041251 | 13.75 | 0 | 0 | undefined | 0.012551 |
| 1 | 2023 | 42 | E1 | 2 | undefined | 49847 | 49845 | 736 | 736 | 4259 | 4259 | 22 | 22 | 49351 | 19 | 0 | 19 | 494 | 7140.7 | 10 | -0.0010701 | -1.0701 | 7 | 0.0015293 | 2.1848 | 2 | 0.0008495 | 4.2475 | 0.00045923 |
| 1 | 2023 | 42 | E1 | 3 | undefined | 28107 | 28107 | 921 | 921 | 506 | 506 | 8 | 8 | 27471 | 3 | 0 | 3 | 636 | 1800.3 | 0 | 0 | undefined | 3 | 0.0080114 | 26.705 | 0 | 0 | undefined | 0.0080114 |
| 1 | 2023 | 42 | E1 | 4 | undefined | 218450 | 218444 | 16019 | 16019 | 144500 | 144496 | 11847 | 11847 | 199948 | 2267 | 0 | 2267 | 18496 | 1.2076e+06 | 528 | 0.70976 | 13.442 | 1734 | -0.54035 | -3.1162 | 5 | 0.032411 | 64.822 | 0.1694 |
| 1 | 2023 | 42 | E2 | -1 | 5.256e+05 | 516535 | 516525 | 40040 | 40040 | 356274 | 356268 | 25999 | 25999 | 472220 | 5251 | 0 | 5251 | 44305 | 2.7073e+06 | 1376 | 1.7182 | 12.487 | 3843 | -1.7332 | -4.5099 | 32 | 0.075408 | 23.565 | -0.01495 |
| 1 | 2023 | 42 | E2 | 0 | undefined | 194322 | 194322 | 21314 | 21314 | 161293 | 161293 | 14026 | 14026 | 170657 | 2864 | 0 | 2864 | 23665 | 1.4493e+06 | 800 | 0.96156 | 12.02 | 2040 | -1.2049 | -5.9061 | 24 | 0.036374 | 15.156 | -0.24329 |
| 1 | 2023 | 42 | E2 | 1 | undefined | 25809 | 25807 | 1050 | 1050 | 9538 | 9536 | 79 | 79 | 25087 | 39 | 0 | 39 | 720 | 11286 | 27 | 0.0040361 | 1.4948 | 12 | -0.0033605 | -2.8004 | 0 | 0 | undefined | 0.00067561 |
| 1 | 2023 | 42 | E2 | 2 | undefined | 49847 | 49845 | 736 | 736 | 11627 | 11627 | 18 | 18 | 49350 | 14 | 0 | 14 | 495 | 4189.4 | 9 | 0.0059656 | 6.6285 | 4 | 0.0020065 | 5.0163 | 1 | 0.0028349 | 28.349 | 0.0079722 |
| 1 | 2023 | 42 | E2 | 3 | undefined | 28107 | 28107 | 921 | 921 | 641 | 641 | 11 | 11 | 27445 | 9 | 0 | 9 | 662 | 4628.6 | 1 | 0.0051521 | 51.521 | 7 | -0.00030228 | -0.43182 | 1 | -1.0199e-05 | -0.10199 | 0.0048498 |
| 1 | 2023 | 42 | E2 | 4 | undefined | 218450 | 218444 | 16019 | 16019 | 173175 | 173171 | 11865 | 11865 | 199681 | 2325 | 0 | 2325 | 18763 | 1.2379e+06 | 539 | 0.7415 | 13.757 | 1780 | -0.52666 | -2.9588 | 6 | 0.03621 | 60.349 | 0.21484 |

Exit contributions are additive in log growth, not Sharpe. Forecast scores do not imply execution or fills. See the accompanying complete tables for all fold and seed strata.

## Limitations and next step

Sharpe is annualised using daily simple returns with sample standard deviation; gross return and drawdowns are not annualised. Fine drawdown uses the marked path. The eleven prespecified contrasts use common-date non-wrapping moving blocks independently within years, 5,000 draws and three widths; intervals are pointwise, unadjusted and conditional on defined draws. Fit uncertainty, fees, spread, slippage, live fills and independent market histories are not represented. A difference from F alone does not establish a nonlinear advantage over A. S also differs in training chronology. Expert identities do not align across independently fitted banks.

Assess bank diversity and the N versus A comparison together before deciding whether a later sparse-routing test is warranted. No subsequent experiment is launched here.

## Result interpretation and research priority

U reproduced the saved Phase 2 economic and decision traces for all nine fold/seed keys. Across the 54 within-bank expert pairs on eligible evaluation origins, the mean probability correlation was 0.9811 and the mean absolute probability difference was 0.0197; no pair was exactly duplicate. Pairwise directional sides disagreed on 5.73% of non-tie origins. These summaries compare pairs within banks and do not identify expert slots across independently fitted banks. The mean effective number of experts was 3.62 for N and 3.50 for A.

The linked gross Sharpe difference N minus A was 0.0566, with a seven-day paired 95% interval from -0.0465 to 0.1782, so the data do not establish an improvement over A. The 2025 mean gross returns were -24.81% for N, -23.20% for A and -13.80% for U. Across the nine N accounts, 61,446 exits were timeouts, 18,008 were hits and 419 were gap recoveries; their additive log-growth contributions were -15.934, +16.611 and +0.242 respectively. These are aggregate contributions across overlapping development histories and seeds, not independent samples or Sharpe contributions.

Top-two routing is not yet a priority: the nonlinear-versus-affine interval includes zero and the expert forecasts are highly correlated, despite nonzero disagreement. First investigate where experts make different errors and assess transaction-cost sensitivity on the existing development results. A later sparse-routing experiment could be exploratory after that analysis; no subsequent experiment is launched here.
