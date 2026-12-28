# Synthetic handover and rollback rehearsal

This fixture drives the candidate hash-linked handover journal and decision
rules against an in-memory synthetic backend. It has no real service, account,
wallet, publisher or network operations and refuses a non-synthetic backend.

Tests reopen the journal at each transition, exercise a successful synthetic
retirement and enrollment, roll back after a failed final checkpoint, and
confirm that an unresolved publisher blocks the stop. This does not verify a
real service-control adapter, authenticated lifecycle observer, exclusive
cross-service ownership or operational rollback. Those remain prerequisites
for deployment.
