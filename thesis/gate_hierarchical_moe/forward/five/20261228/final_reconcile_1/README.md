# Partial original-cohort snapshot reconciliation

This component compares an authenticated interim snapshot and a future final snapshot against a checkpoint identity receipt. It checks all 18 account identities, event-prefix and cutoff chronology, cumulative counters, checkpoint identity, source identity and per-account changes. The test suite uses synthetic accounts.

This is not final report generation or verification, retirement authentication, an active service change, or a handover authorization. A final snapshot producer, independent event and accounting checks, report generation and retirement evidence remain required. No final results are included.
