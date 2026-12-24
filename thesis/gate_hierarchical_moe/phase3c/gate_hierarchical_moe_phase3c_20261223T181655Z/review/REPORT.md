# Gate BTC/USDT | Phase 3C

## Findings

At the original cutoffs, the mean linked Sharpe difference for N minus A was 0.0566 with a 95% interval of [-0.0465, 0.1782] (compatible with either sign or zero). For Nj minus Aj it was 0.1153 with a 95% interval of [-0.0340, 0.2872] (compatible with either sign or zero). Only the first pair shares a fixed bank.

Of 614,241 N decisions passing the calendar and native breakout screens, 98,010 (15.96%) admitted more than one directional call under convex weighting. N changed 5,000 equal-weight calls (5.10% of feasible cases). The mean correlation across 54 defined original-bank expert pairs on eligible minutes was 0.9811.

On 148,840 common screened minutes when both accounts could enter, N and A issued different calls 1,145 times. They shared 77,818 of 81,781 distinct entry-time and side keys. Of 3,951 one-sided entry times, 2,812 coincided with the other account being unavailable.

Moving N to a 20% breakout cutoff changed linked Sharpe by 0.1723 with a 95% interval of [-0.6011, 1.0543] (compatible with either sign or zero). The corresponding change in the N minus A difference was 0.0390 with a 95% interval of [-0.0421, 0.1148] (compatible with either sign or zero).

Time exposed moved from 15.05% to 6.91%. Entries changed from 79,873 to 39,411. The alternative omitted 54,864 original entries, including 5,344 favorable hits and 3,324 adverse hits. It introduced 14,402 new entries through changed availability.

At the original rule, the mean forecast and observed hit rate were 21.56% and 22.66% across 79,454 known N entries. A further 419 were censored. At 20%, the mean forecast and observed hit rate were 32.57% and 33.59% across 39,185 known N entries. A further 226 were censored. Across the three linked seeds, the mean change in log wealth from hit, timeout and recovery exits was -2.16688, 2.27834, -0.06019, respectively. These terms describe wealth growth. They cannot be added to obtain Sharpe differences.

## Interpretation

Assess specialization using feasible calls, actual changes and realized portfolio differences together. The jointly optimized comparison combines bank and routing effects. A restricted gate has little scope when all expert probabilities lead to one call. A stricter cutoff can free later opportunities. Timeout returns may have either sign. The inspected years cannot select a confirmatory threshold. Preserve the forward rules and test any future candidate separately on unseen observations.

## Design

The retrospective Phase 3C analysis of Gate BTC/USDT follows three calendar folds from 2023 through 2025. Three training seeds share 1,096 UTC dates. The 396 annual accounts form 132 linked paths. Counts pool repeated seed observations, so they do not represent independent market episodes. Minute labels overlap. The original cutoffs vary by fold. F uses fixed uniform weights, A an affine gate, N a neural gate and S a single network. Aj and Nj update their experts jointly with the gate. Each eq control restores uniform weights only at inference on its own trained bank.

The rule tests the calibrated probability of hitting either 0.5% barrier in ten minutes. Conditional upper probabilities at or above 0.55 trigger long calls, and those at or below 0.45 trigger short calls. Only flat, available accounts may enter. Orders use the next 100 ms midpoint. A hit on the final tick takes priority over expiry. Accounts retain gap exposure through recovery. The comparison replays complete paths with the same forecasts. The gross simulation excludes all costs.

The original 2023, 2024 and 2025 cutoffs were 15.0432%, 10.2516%, 7.6489%. The 20% screen was the lowest fixed cutoff stricter than all three.

Returns compound across years. Drawdown uses the running peak on the valid fine grid, including prior years. Turnover counts absolute changes in position. The paired statistic averages within-seed linked Sharpe differences. Non-wrapping moving blocks are sampled within year with shared indices across seeds and policies. Seeds with undefined Sharpe make the whole paired draw undefined. No multiplicity adjustment was applied.

The comparison uses 5,000 paired draws per width. The seven-day table has 0 of 78 comparisons with undefined draws. Limits use defined draws only. NA indicates an undefined quantity. Results for three and fourteen days accompany the main table.

## Linked gross outcomes at original cutoffs. SD is across seeds.

| Arm | Return (%) | Sharpe | SD | Drawdown (%) | Turnover |
| --- | --- | --- | --- | --- | --- |
| F | 35.68 | 0.4672 | 0.2867 | 38.89 | 53,130.7 |
| A | 31.60 | 0.4352 | 0.2670 | 36.00 | 53,150.7 |
| N | 37.30 | 0.4918 | 0.2001 | 36.95 | 53,248.7 |
| S | 35.34 | 0.4896 | 0.0714 | 36.96 | 54,002.7 |
| Aj | -7.63 | 0.0395 | 0.1928 | 39.36 | 54,458.7 |
| Nj | 1.61 | 0.1548 | 0.1736 | 39.83 | 54,372.0 |
| Aj_eq | 17.26 | 0.3151 | 0.1706 | 38.33 | 54,466.7 |
| Nj_eq | 11.61 | 0.2568 | 0.1803 | 39.38 | 54,322.0 |

## N by breakout cutoff. Hits use known outcomes and timeout shares use all entries.

| Rule | Entries | Exposed (%) | Known | Hits (%) | Timeout (%) | Sharpe |
| --- | --- | --- | --- | --- | --- | --- |
| native | 79,873 | 15.05 | 79,454 | 22.66 | 76.93 | 0.4918 |
| p10 | 82,995 | 15.66 | 82,531 | 22.49 | 77.08 | 0.6853 |
| p15 | 55,288 | 10.05 | 54,943 | 28.40 | 71.15 | 0.7582 |
| p20 | 39,411 | 6.91 | 39,185 | 33.59 | 66.03 | 0.6641 |
| p30 | 21,583 | 3.53 | 21,454 | 42.62 | 57.04 | 0.4695 |
| p40 | 11,097 | 1.68 | 11,033 | 50.54 | 49.18 | 0.1887 |
| p50 | 4,625 | 0.62 | 4,603 | 59.79 | 40.02 | -0.2303 |

## Paired Sharpe comparisons. L and R denote the two estimates. Limits are pointwise.

| Pair | L | R | L minus R | 2.5% | 97.5% | Valid |
| --- | --- | --- | --- | --- | --- | --- |
| N-A | 0.4918 | 0.4352 | 0.0566 | -0.0465 | 0.1782 | 5000 |
| N-F | 0.4918 | 0.4672 | 0.0246 | -0.0729 | 0.1265 | 5000 |
| N-S | 0.4918 | 0.4896 | 0.0023 | -0.3192 | 0.3338 | 5000 |
| Nj-Aj | 0.1548 | 0.0395 | 0.1153 | -0.0340 | 0.2872 | 5000 |
| Nj-Nj_eq | 0.1548 | 0.2568 | -0.1020 | -0.2888 | 0.0795 | 5000 |
| Aj-Aj_eq | 0.0395 | 0.3151 | -0.2756 | -0.5254 | -0.0468 | 5000 |
| N(20)-N | 0.6641 | 0.4918 | 0.1723 | -0.6011 | 1.0543 | 5000 |
| N(20)-A(20) | 0.6641 | 0.5685 | 0.0956 | -0.0386 | 0.2438 | 5000 |
| N-A interaction | 0.0956 | 0.0566 | 0.0390 | -0.0421 | 0.1148 | 5000 |

## Routing on native breakout passes. Loss gain subtracts gate log loss from own-bank uniform log loss on observed hits. Effective count averages the exponential of entropy.

| Arm | Passes | Feasible (%) | Changed | Used (%) | Effective | Loss gain |
| --- | --- | --- | --- | --- | --- | --- |
| A | 614,241 | 15.96 | 5,256 | 5.36 | 3.702 | 0.000005 |
| N | 614,241 | 15.96 | 5,000 | 5.10 | 3.802 | 0.000005 |
| Aj | 614,241 | 25.05 | 16,939 | 11.01 | 3.858 | -0.000850 |
| Nj | 614,241 | 22.20 | 17,088 | 12.53 | 3.772 | -0.000858 |

## Figures

The private review includes these figures. From the public run directory, run `python3 -B src/report3c.py . ../phase3c_rendered` to recreate them in a new directory.

`figures/routing.pdf`  
Routing on native breakout passes. Bars average three seeds and dots show each seed. Variation is total variation from equal weights. Changes compare each gate with its own uniform mixture.

`figures/screen.pdf`  
N screening and reliability. Upper left pools nine cells. The other panels use year colors. Calibration uses observed calendar minutes. The final bin includes 80 to 100 percent. Log growth differences compare 20 percent with original thresholds. Dots denote seeds.

`figures/cutoffs.pdf`  
Linked seed means with one sample standard deviation. Base uses the original fold-dependent cutoffs. Other labels give percentages. The exposure and fill measures weight years by calendar days.

`figures/intervals.pdf`  
Seven-day paired intervals. The right panel measures changes from the corresponding baseline. Dashed limits condition on defined draws. Missing points or limits are undefined.

## Supporting evidence

The tables directory contains the full annual, linked, seed, sensitivity and contrast tables. The nine cell diagnostics contain screen counts, agreement, exposure, calibration, episode and exit tables. These aggregates cannot verify source quotes or individual fills. Historical provenance and replay checks are separate.
