# Synthetic ownership-check improvement

The candidate lifecycle fixture now verifies its already-held Linux advisory
flock using the kernel's record for the exact open file descriptor. It checks
the descriptor and path inode, device, ownership, link count, locking process,
lock kind and byte range. It never acquires or changes a lock during a check.
Missing or malformed kernel evidence, a released lock and mismatched identities
fail closed. The change is in isolated fixture infrastructure and does not
authorize any live transition.

A source-bound host test run passed 48 synthetic checks, including an inherited
descriptor that must not claim its parent's lock, a real
temporary user-systemd writer, lock arbitration, worker restart and rejected
publisher-stage recovery. A process-namespace-restricted test run timed out on
the heartbeat integration tests; the host process view is required for this
fixture. A guarded 300-sample paced fixture benchmark measured 51.98 ms p99
for the prior system-wide lock-table scan and 0.52 ms p99 for the descriptor
check. Neither benchmark measures the combined production trading path or
establishes a future deadline guarantee. The production lifecycle provider,
actual service handover and publisher dependency remain unresolved.
