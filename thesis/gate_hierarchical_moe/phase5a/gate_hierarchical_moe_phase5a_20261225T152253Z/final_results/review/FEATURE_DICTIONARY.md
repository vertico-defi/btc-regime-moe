# Compact review dictionary

`numeric/canonical.npz`: daily float64 returns indexed [UTC day,e,g,condition,arm], seeds 42/43/44, conditions X1/X1H, arms A/N; extrema indexed [year,e,g,condition,arm,(low,high,terminal,worst intraday drawdown,turnover)]. State identifiers are local to each fold. `routing_room.json` contains aggregated counts; no minute-level forecasts are included.
