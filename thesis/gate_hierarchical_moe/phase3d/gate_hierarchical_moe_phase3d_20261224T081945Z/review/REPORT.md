# Phase 3D. Estimating the value of entering a trade

This retrospective Gate BTC/USDT study compares 12 entry policies across 2024 and 2025. Each seed used forecasts from the appropriate historical fold. F combined four frozen experts equally, A used affine gating and N used neural gating. The models and exit rules stayed fixed.

For N, the payoff screen relative to the frequency control changed mean linked Sharpe by -0.3420 with a paired seven-day 95% interval of [-1.2989, 0.4646]. The pointwise interval includes zero. Annual differences were -0.7693 in 2024 and 0.0158 in 2025.

With the payoff screen, neural relative to affine gating changed mean linked Sharpe by -0.0308 with a paired seven-day 95% interval of [-0.1476, 0.0911]. The pointwise interval includes zero. Annual differences were -0.1222 in 2024 and 0.0913 in 2025.

The neural advantage under the payoff screen relative to its original advantage changed mean linked Sharpe by -0.0929 with a paired seven-day 95% interval of [-0.2798, 0.0700]. The pointwise interval includes zero. Annual differences were -0.2964 in 2024 and 0.1501 in 2025.

The N payoff and frequency rules filled 50,784 and 38,751 entries across three seeds. Of the payoff entries, 38,047 were absent from the frequency control, including 13,924 when that account was occupied. The prior-quarter match does not ensure equal evaluation activity. Differences in turnover and time exposed can also affect returns.

| Linked policy | Gross % | Sharpe | Seed SD | Max DD % | Turnover |
| --- | --- | --- | --- | --- | --- |
| N@native | 17.45 | 0.3939 | 0.2259 | 36.95 | 42,512.7 |
| N@p20 | 28.58 | 0.6507 | 0.3165 | 22.18 | 18,640.7 |
| N@matched | 34.64 | 0.6520 | 0.4379 | 27.49 | 25,834.0 |
| N@value | 11.15 | 0.3099 | 0.2016 | 34.71 | 33,856.0 |
| A@value | 13.07 | 0.3407 | 0.1865 | 33.88 | 33,790.0 |
| F@value | 7.06 | 0.2350 | 0.2868 | 35.55 | 33,850.0 |

All economics are gross of costs. Maximum drawdown uses intraday marks. Seed SD measures Sharpe dispersion among three fits sharing 731 dates. These years had already been inspected. The evidence is exploratory and cannot establish net profitability or justify changing an active policy.

## Chronology and payoff target

The 2024 regressions used January through September 2023. The 2025 fits used January 2023 through September 2024. The preceding fourth quarter in each case determined the frequency control. Inputs came from each origin's historical model vintage. Only settled outcomes before the applicable cutoff entered a fit. The three seeds never shared a fitted regression.

Every eligible F proposal with conditional upward probability p at least 0.55 or at most 0.45 contributed a long or short training candidate before any breakout filter. Each hypothetical order assumed a flat account. An unavailable next 100 ms entry canceled for zero payoff. Actual exits used the first inclusive 0.5% barrier or ten-minute expiry followed by a one-slot delay. A final-slot hit had priority. Positions remained exposed through gaps until recovery.

Let b denote the breakout forecast, q the conditional probability favoring the proposed side, m equal twice q minus one and s the side sign. Within each training window the regression standardized the three inputs by population moments. Near-constant columns received zero. The intercept was unpenalized.

$$
x_i=(b_i,m_i,b_i m_i),\quad z_i=(x_i-\mu)/\sigma,\quad v_i=\alpha+z_i^\top\beta,
$$

$$
y_i=10^4 s_i(P_{\rm exit}/P_{\rm entry}-1),\qquad \min_{\alpha,\beta}\ n^{-1}\sum_{i=1}^{n}(y_i-v_i)^2+0.01\|\beta\|_2^2.
$$

The fitted response estimates isolated submission payoff in basis points. It assumes conditional symmetry of long and short proposals. It cannot value the next opportunity or optimize Sharpe. Each fit transfers unchanged from F to A and N. Overlapping targets are dependent.

## Historical frequency control

Native uses the original fold cutoff. The p20 rule requires a breakout probability of at least 20%. Value adds a strictly positive predicted payoff to native eligibility. Matched adds a breakout cutoff chosen by comparing actual prior-quarter N fill counts on a 0.005 grid from zero to one. The smallest cutoff wins ties. A zero target turns matching off and the matched account abstains. Each simulation starts flat, permits one open position and forbids direct reversal.

| Year/seed | Fit rows | Cutoff | Q4 goal | Q4 fills | N value | N matched |
| --- | --- | --- | --- | --- | --- | --- |
| 2024/42 | 246,284 | 0.185 | 797 | 813 | 7794 | 5367 |
| 2024/43 | 243,255 | 0.170 | 951 | 968 | 8551 | 5857 |
| 2024/44 | 236,177 | 0.170 | 999 | 994 | 8686 | 5828 |
| 2025/42 | 639,634 | 0.170 | 1484 | 1496 | 6473 | 5429 |
| 2025/43 | 638,133 | 0.105 | 2557 | 2532 | 10350 | 8610 |
| 2025/44 | 632,029 | 0.120 | 2165 | 2200 | 8930 | 7660 |

The last two columns give evaluation-year fills. The cutoff is the added threshold before the upcoming year's native floor. The prior quarter uses its own historical floor.

Figure [selection](figures/selection.pdf). N frequency matching and realized activity. Labels show year and seed. Quarterly rates include all 92 days. Annual rates include all calendar days.

## Payoff ranking and portfolio selection

N assigned positive scores to 261,823 settled proposals averaging 0.085 bp. The other 106,918 averaged 0.088 bp. The approved group had lower mean gross payoff on this historical sample. This pooled comparison includes overlapping and blocked proposals.

| Arm | Group | Settled | Predicted bp | Actual bp | Bias bp |
| --- | --- | --- | --- | --- | --- |
| F | accepted | 261,990 | 0.182 | 0.082 | 0.100 |
| F | vetoed | 107,100 | -0.177 | 0.089 | -0.267 |
| A | accepted | 261,247 | 0.182 | 0.075 | 0.106 |
| A | vetoed | 107,017 | -0.178 | 0.087 | -0.265 |
| N | accepted | 261,823 | 0.182 | 0.085 | 0.097 |
| N | vetoed | 106,918 | -0.179 | 0.088 | -0.267 |

Counts cover hypothetical direction-qualified native proposals pooled over both years and seeds. Bias is prediction minus outcome. Unsettled proposals are excluded from payoff means. These overlapping observations cannot be compounded as a portfolio.

Figure [payoffs](figures/payoffs.pdf). N predictions and isolated payoffs with support by score bin. An empty bin has no mean. An exact zero belongs to the nonnegative bin and is vetoed.

## Account paths and exit mechanisms

Entry matching uses execution timestamp and side. An omitted trade can free capacity for another signal. The table compares N value to each alternative. Replacement counts refer to N value entries when the comparison account was occupied.

| Comparator | Common | Value only | Other only | Replacement |
| --- | --- | --- | --- | --- |
| N@matched | 12,737 | 38,047 | 26,014 | 13,924 |
| N@native | 35,581 | 15,203 | 28,188 | 15,203 |
| N@p20 | 7,677 | 43,107 | 20,284 | 10,494 |
| A@value | 49,386 | 1,398 | 1,299 | 865 |

| Policy | Fills | Exposed % | Hit log | Expiry log | Gap log |
| --- | --- | --- | --- | --- | --- |
| F@native | 63,756 | 18.18 | 3.5358 | -3.4146 | 0.0076 |
| F@p20 | 27,952 | 7.38 | 1.8300 | -1.6222 | -0.0075 |
| F@value | 50,775 | 14.71 | 2.8847 | -2.8333 | 0.0076 |
| F@matched | 38,741 | 10.61 | 2.3127 | -2.0503 | -0.0053 |
| A@native | 63,694 | 18.15 | 3.5483 | -3.4447 | 0.0093 |
| A@p20 | 27,901 | 7.36 | 1.8131 | -1.6217 | -0.0058 |
| A@value | 50,685 | 14.68 | 2.8702 | -2.7603 | 0.0093 |
| A@matched | 38,694 | 10.60 | 2.3003 | -2.0662 | -0.0027 |
| N@native | 63,769 | 18.19 | 3.5748 | -3.4301 | 0.0090 |
| N@p20 | 27,961 | 7.38 | 1.8752 | -1.6234 | -0.0072 |
| N@value | 50,784 | 14.71 | 2.9004 | -2.8087 | 0.0095 |
| N@matched | 38,751 | 10.62 | 2.3522 | -2.0673 | -0.0042 |

Fills pool six annual accounts per policy. Exposure uses elapsed time. The last three columns sum log wealth by exit mechanism within a seed and then average over seeds. They add to mean log wealth and cannot decompose Sharpe. A known hit can still lead to delayed execution during a gap.

Figure [wealth](figures/wealth.pdf). N gross wealth and daily-close drawdown by seed. The 2025 account starts flat with prior wealth carried forward. The primary drawdown measure uses finer marks.

## Annual and linked gross performance

Returns compound across calendar dates. Sharpe uses the daily mean divided by the sample standard deviation and scaled by the square root of 365. The risk-free rate is zero. Fine-grid drawdown carries earlier peaks across the year boundary. Turnover sums absolute changes in position, two per round trip. The tables average annual or linked metrics across seeds. An undefined Sharpe propagates as NA.

| 2024 policy | Gross % | Sharpe | Seed SD | Max DD % | Turnover |
| --- | --- | --- | --- | --- | --- |
| F@native | 53.47 | 1.3733 | 0.3900 | 27.25 | 20,437.3 |
| F@p20 | 34.50 | 1.3610 | 0.3974 | 20.31 | 9,440.7 |
| F@value | 21.10 | 0.8014 | 0.1786 | 31.47 | 16,695.3 |
| F@matched | 43.05 | 1.4563 | 0.6943 | 21.43 | 11,346.7 |
| A@native | 46.69 | 1.2590 | 0.3657 | 28.53 | 20,408.7 |
| A@p20 | 29.99 | 1.2325 | 0.3339 | 21.59 | 9,414.0 |
| A@value | 26.69 | 0.9424 | 0.2826 | 30.24 | 16,624.0 |
| A@matched | 35.56 | 1.2938 | 0.4599 | 21.76 | 11,326.7 |
| N@native | 55.89 | 1.4331 | 0.3212 | 25.48 | 20,462.0 |
| N@p20 | 38.28 | 1.5088 | 0.2282 | 19.05 | 9,459.3 |
| N@value | 21.66 | 0.8201 | 0.1817 | 31.50 | 16,687.3 |
| N@matched | 46.72 | 1.5894 | 0.5435 | 20.36 | 11,368.0 |

| 2025 policy | Gross % | Sharpe | Seed SD | Max DD % | Turnover |
| --- | --- | --- | --- | --- | --- |
| F@native | -25.39 | -0.8107 | 0.0838 | 34.29 | 22,066.7 |
| F@p20 | -8.72 | -0.3292 | 0.3806 | 20.41 | 9,194.0 |
| F@value | -11.85 | -0.4012 | 0.4603 | 26.66 | 17,154.7 |
| F@matched | -8.41 | -0.2533 | 0.3922 | 24.19 | 14,480.7 |
| A@native | -23.20 | -0.7250 | 0.0247 | 32.95 | 22,054.0 |
| A@p20 | -7.02 | -0.2530 | 0.3113 | 19.69 | 9,186.7 |
| A@value | -10.62 | -0.3486 | 0.3441 | 25.54 | 17,166.0 |
| A@matched | -6.36 | -0.1629 | 0.3582 | 23.60 | 14,469.3 |
| N@native | -24.81 | -0.7838 | 0.0671 | 33.75 | 22,050.7 |
| N@p20 | -7.32 | -0.2616 | 0.4039 | 20.66 | 9,181.3 |
| N@value | -8.84 | -0.2572 | 0.2750 | 24.85 | 17,168.7 |
| N@matched | -8.88 | -0.2731 | 0.3754 | 24.93 | 14,466.0 |

| Linked policy | Gross % | Sharpe | Seed SD | Max DD % | Turnover |
| --- | --- | --- | --- | --- | --- |
| F@native | 14.73 | 0.3570 | 0.2469 | 38.89 | 42,504.0 |
| F@p20 | 23.27 | 0.5489 | 0.3590 | 24.05 | 18,634.7 |
| F@value | 7.06 | 0.2350 | 0.2868 | 35.55 | 33,850.0 |
| F@matched | 32.18 | 0.5992 | 0.5084 | 27.88 | 25,827.3 |
| A@native | 12.74 | 0.3318 | 0.2184 | 36.00 | 42,462.7 |
| A@p20 | 21.27 | 0.5221 | 0.3083 | 23.25 | 18,600.7 |
| A@value | 13.07 | 0.3407 | 0.1865 | 33.88 | 33,790.0 |
| A@matched | 27.50 | 0.5640 | 0.3712 | 26.61 | 25,796.0 |
| N@native | 17.45 | 0.3939 | 0.2259 | 36.95 | 42,512.7 |
| N@p20 | 28.58 | 0.6507 | 0.3165 | 22.18 | 18,640.7 |
| N@value | 11.15 | 0.3099 | 0.2016 | 34.71 | 33,856.0 |
| N@matched | 34.64 | 0.6520 | 0.4379 | 27.49 | 25,834.0 |

## Paired inference

Differences use linked Sharpe within seed before averaging across seeds. The bootstrap draws nonwrapping blocks separately by year with the same indices for every seed and policy. Each block width uses 5,000 draws. Limits are pointwise linear 2.5% and 97.5% quantiles. If any required seed has undefined Sharpe, the draw is undefined. Finite-only intervals are conditional. The analysis does not refit within draws or adjust for multiple comparisons.

| Comparison | Days | Estimate | Lower | Upper | Valid | Undefined |
| --- | --- | --- | --- | --- | --- | --- |
| Decision | 7 | -0.3420 | -1.2989 | 0.4646 | 5000 | 0 |
| Decision | 3 | -0.3420 | -1.3391 | 0.5377 | 5000 | 0 |
| Decision | 14 | -0.3420 | -1.3038 | 0.3833 | 5000 | 0 |
| Gate | 7 | -0.0308 | -0.1476 | 0.0911 | 5000 | 0 |
| Gate | 3 | -0.0308 | -0.1479 | 0.0924 | 5000 | 0 |
| Gate | 14 | -0.0308 | -0.1353 | 0.0865 | 5000 | 0 |
| Interaction | 7 | -0.0929 | -0.2798 | 0.0700 | 5000 | 0 |
| Interaction | 3 | -0.0929 | -0.2664 | 0.0611 | 5000 | 0 |
| Interaction | 14 | -0.0929 | -0.2902 | 0.0738 | 5000 | 0 |

Decision compares N value with N matched. Gate compares N and A under the value rule. Interaction subtracts the native N minus A contrast from the corresponding value contrast.

Figure [intervals](figures/intervals.pdf). All 21 linked Sharpe contrasts with seven-day 95% intervals. Dashed limits are conditional on finite draws. NA indicates an undefined estimate.

## Interpretation and next test

Each year has a different forecast vintage. The second payoff fit also uses earlier 2024 outcomes. Uncertainty therefore conditions on the fitted policies. An advantage common to F and A cannot by itself establish incremental neural gating value. Differences in fill frequency and exposure may explain part of any observed performance gap. A confirmatory study should freeze the rule in advance, test on genuinely new observations and preserve the original comparison arms.

## Paired Sharpe comparisons by year and linked period

The table shows means of within-seed differences. Limits use seven-day blocks. A count below 5,000 makes finite-only intervals conditional. NA means undefined.

| Contrast | 2024 | 2025 | Linked | Lower | Upper | Valid |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| F@value-F@matched | -0.6549 | -0.1479 | -0.3643 | -1.3366 | 0.4465 | 5000 |
| F@value-F@native | -0.5719 | 0.4095 | -0.1220 | -0.7067 | 0.4107 | 5000 |
| F@value-F@p20 | -0.5595 | -0.0720 | -0.3139 | -1.5321 | 0.6723 | 5000 |
| A@value-A@matched | -0.3514 | -0.1856 | -0.2233 | -1.1987 | 0.5926 | 5000 |
| A@value-A@native | -0.3166 | 0.3764 | 0.0090 | -0.5776 | 0.5485 | 5000 |
| A@value-A@p20 | -0.2901 | -0.0956 | -0.1814 | -1.4098 | 0.8509 | 5000 |
| N@value-N@matched | -0.7693 | 0.0158 | -0.3420 | -1.2989 | 0.4646 | 5000 |
| N@value-N@native | -0.6130 | 0.5265 | -0.0840 | -0.6881 | 0.4508 | 5000 |
| N@value-N@p20 | -0.6886 | 0.0044 | -0.3408 | -1.5475 | 0.6459 | 5000 |
| N@native-A@native | 0.1742 | -0.0588 | 0.0621 | -0.0601 | 0.2229 | 5000 |
| N@native-F@native | 0.0599 | 0.0270 | 0.0369 | -0.0590 | 0.1403 | 5000 |
| N@p20-A@p20 | 0.2763 | -0.0087 | 0.1286 | -0.0330 | 0.3259 | 5000 |
| N@p20-F@p20 | 0.1478 | 0.0676 | 0.1018 | -0.0166 | 0.2234 | 5000 |
| N@value-A@value | -0.1222 | 0.0913 | -0.0308 | -0.1476 | 0.0911 | 5000 |
| N@value-F@value | 0.0187 | 0.1440 | 0.0750 | -0.0293 | 0.1799 | 5000 |
| N@matched-A@matched | 0.2956 | -0.1101 | 0.0879 | -0.0576 | 0.2633 | 5000 |
| N@matched-F@matched | 0.1331 | -0.0197 | 0.0527 | -0.0646 | 0.1699 | 5000 |
| (N@value-A@value)-(N@native-A@native) | -0.2964 | 0.1501 | -0.0929 | -0.2798 | 0.0700 | 5000 |
| (N@value-A@value)-(N@matched-A@matched) | -0.4179 | 0.2015 | -0.1188 | -0.3236 | 0.0715 | 5000 |
| (N@value-F@value)-(N@native-F@native) | -0.0411 | 0.1170 | 0.0381 | -0.0973 | 0.1600 | 5000 |
| (N@value-F@value)-(N@matched-F@matched) | -0.1144 | 0.1637 | 0.0222 | -0.1180 | 0.1548 | 5000 |

## Audit trail

The tables directory contains annual and linked economics, seed summaries, sensitivity by year and seed, and all 63 interval records. Cell diagnostics retain candidate support, side-specific errors, cancellations, gaps and episode contributions. The 26,316 daily observations cover 731 unique dates. Compact verification reproduces aggregate calculations and cannot recover individual quotes, checkpoints or trades.
