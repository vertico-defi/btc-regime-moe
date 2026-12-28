# Retirement-gated original-cohort capture candidate

The candidate captures a private final snapshot and performs partial reconciliation only after checking a retired service, the original writer lease, authenticated interim and checkpoint receipts, source identity, journal identity and one retained read transaction. The original statement and account code are loaded from authenticated source without replacing the worker's existing account import. Tests exercise the actual legacy statement on a synthetic journal and reject invalid ownership or evidence.

This remains an incomplete milestone. No production service was retired, no final snapshot was captured, and the final report, independent accounting verification, controller integration and operational acceptance are outstanding.
