# Read-only data-only standby clock audit

This utility checks a committed standby minute and its preceding 18,001
100 ms slots using a short read-only transaction. It rejects missing slots,
noncausal timestamps, incomplete books and invalid or nonfinite-sized numeric
fields. It verifies worker identity and readiness before and after the query
and requires the existing resource guard to remain healthy. Synthetic tests
exercise a complete clock, a gap, a noncausal timestamp and an invalid size.

The audit produces only local aggregate evidence. It does not publish market
observations, reconstruct predictions, establish production readiness or
authorize a handover. Readiness can be lost after the audit and must be checked
again immediately before any transition.
