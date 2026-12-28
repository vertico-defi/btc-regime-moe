# Candidate production lifecycle evidence

The candidate production lifecycle authenticates a final-checkpoint identity
against the verified interim signature, original source hashes, journal inode,
closed checkpoint and a held original writer lease. It checks the inactive,
disabled service and absence of matching writers without reading the legacy
dashboard. Periodic checks revalidate the checkpoint, source, service and lease;
per-tick ownership checks use the held descriptor and hash-bound receipt.

A cold start may enter a bounded non-trading bootstrap without claiming a
heartbeat. A fresh data-only standby panel may also support bootstrap, but is
never counted as an active heartbeat. Stale active panels, expired bootstrap,
lost ownership, changed evidence, service restart and observation timeouts fail
closed. The shared lifecycle and actual candidate worker were connected in a
temporary systemd, synthetic-journal fixture. The source-bound host suite passed
68 tests. A guarded fixture timing run measured 0.54 ms p99 for 300 fast checks
and a 47.5 ms maximum across 15 background evidence checks; this does not prove
the timing of a live production loop.

The actual-source lifecycle refused while the original service was active in a
separate local read-only check. Its production scope remains explicitly
disabled in the active worker. The real controller, publisher resolution,
retirement, final report and operational deployment have not been verified.
No live service was stopped, no legacy lock was acquired and no live portfolio
records are included in this export.
