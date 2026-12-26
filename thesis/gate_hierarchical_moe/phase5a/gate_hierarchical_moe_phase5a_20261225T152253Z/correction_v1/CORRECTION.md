# Phase 5A annual return correction

The published annual gross returns used the gate-seed axis as a condition index and mixed arms. All 12 published annual gross-return means are superseded by this table. Returns are compounded separately for each seed pair and then averaged over nine pairs. Sharpe, maximum drawdown and turnover are unchanged.

| Year | Model | Gate | Published | Corrected | Change (percentage points) | Sharpe | Max DD | Turnover |
|---:|---|---|---:|---:|---:|---:|---:|---:|
| 2023 | X1 | A | +1.1825% | +3.2043% | +2.0218 | 0.2398 | 16.17% | 7876.0 |
| 2023 | X1 | N | +0.6555% | +1.2708% | +0.6154 | 0.1547 | 18.36% | 7932.9 |
| 2023 | X1H | A | +1.9870% | +0.5277% | -1.4593 | 0.1028 | 17.09% | 7924.0 |
| 2023 | X1H | N | -0.1946% | +1.4478% | +1.6424 | 0.1619 | 16.99% | 7909.3 |
| 2024 | X1 | A | +52.4348% | +52.5994% | +0.1647 | 1.8289 | 15.39% | 9988.0 |
| 2024 | X1 | N | +50.8138% | +51.9447% | +1.1309 | 1.8122 | 16.13% | 9977.8 |
| 2024 | X1H | A | +50.7146% | +54.2400% | +3.5254 | 1.8638 | 14.68% | 9991.6 |
| 2024 | X1H | N | +52.9944% | +52.0499% | -0.9445 | 1.8165 | 16.94% | 9984.0 |
| 2025 | X1 | A | -14.1765% | -12.0268% | +2.1497 | -0.4511 | 23.36% | 9458.0 |
| 2025 | X1 | N | -13.9649% | -17.8465% | -3.8815 | -0.7378 | 27.04% | 9436.0 |
| 2025 | X1H | A | -14.6777% | -13.7176% | +0.9601 | -0.5319 | 24.17% | 9453.8 |
| 2025 | X1H | N | -16.4379% | -17.1674% | -0.7295 | -0.7089 | 26.55% | 9438.0 |

2023 X1H N changes from a negative to a positive gross annual return. Within X1H in 2024, A overtakes N; other within-condition ranking reversals are listed in `annual_corrected.json`. Annual rankings do not establish treatment effects.

The linked metrics and all 30 registered bootstrap intervals are unchanged: the primary DH_all is −0.0630900411 with seven-day 95% interval [−0.2139026190, +0.0696525112]. The interaction is +0.06992957 with interval [−0.04151824, +0.18754282]. These are retrospective, gross results conditional on fitted models.

Superseded fields: `review/tables/annual_metrics.json` gross_return for all 12 rows; the annual sensitivity table in `handoff/RESULTS.md`; the corresponding published `final_results/review/tables/annual_metrics.json` and `results_handoff/RESULTS.md`. The original reports and ZIPs remain historical evidence. The `annual_risk` figure uses drawdown and is unaffected. The synthesis main table uses linked metrics and is unaffected; its annual-table reference should use this correction.

The original `bash phase5a_runner/launch.sh inspect ...` remains unavailable. The supported amended command is `bash inspection/inspect.sh --fold 1 --bank-seed 42 --gate-seed 43 --condition X1H --arm N --event entry --last 10`. Individual decision traces remain private.
