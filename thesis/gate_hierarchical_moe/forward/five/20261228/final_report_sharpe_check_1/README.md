# Independent PDF Sharpe and coverage checks

The draft-report verifier independently compares displayed account Sharpe values and sample counts, account CSV Sharpe and coverage fields, and the group Sharpe label with the bound snapshot. A synthetic test alters the rendered Sharpe count and recomputes report manifest hashes; the independent check rejects the error.

This remains an incomplete milestone. No production service was retired, no publisher was migrated and no real final report was produced. Production authority and controller integration, publisher resolution, worker transition, fine-grid drawdown, real report coverage and operational acceptance remain required.
