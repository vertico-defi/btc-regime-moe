# Isolated pilot dashboard reopen check

This read-only audit opens the real isolated-pilot terminal viewer, closes a
detached viewer that it started, and reopens the viewer while checking that
the same writer process, persisted clock and public-message count advance.
It records no dashboard output or individual account records in its receipt.
The audit does not stop or signal the pilot and does not establish production
service, reboot, accounting or handover readiness.
