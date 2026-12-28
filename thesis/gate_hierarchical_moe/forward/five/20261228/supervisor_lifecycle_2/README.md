# Candidate parent-side transition guard

The existing data-only standby supervisor remains unchanged. Its current
pre-retirement guard would treat the intentional loss of the original service
as unhealthy and could drain its child; it must not be used for a real
handover without a verified replacement or transition mechanism.

The candidate parent-side guard independently verifies the stopped service,
the successor process identity and its already-held legacy lock, and the
hash-bound final checkpoint evidence. It does not acquire the legacy lock. It
preserves resource alerts and permits only a bounded non-trading bootstrap
until a genuine successor heartbeat appears. Stale heartbeat, ownership loss,
unexpected service restart, malformed telemetry and phase reversal fail closed. Guard health alone
does not authorize admissions or resolve the publisher dependency.

An owned-child monitor can request a graceful drain only from its own
identity-checked child after the unchanged sustained unhealthy interval; it
never signals the legacy service. Isolated tests used a real temporary systemd
fixture and an actual child-held synthetic lock and heartbeat, including an
unexpected fixture restart. The source-bound suite passed 71 tests. A guarded
synthetic timing run measured 0.42 ms p99 for fast lifecycle checks and a
48.3 ms maximum for 15 background checks; live timing remains unverified.

These modules are not installed as the running supervisor and do not implement
a complete production launcher or handover controller. Publisher resolution,
retirement, rollback and production acceptance remain separately gated.
