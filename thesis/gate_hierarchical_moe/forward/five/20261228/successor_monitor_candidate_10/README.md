# Candidate active paper worker core

This unlaunched candidate connects the existing journal-backed five-account
processor to the public-feed reader, operational guard and aggregate dashboard
panel. It only resumes an already authenticated, armed production journal; it
cannot create or arm a cohort and has no handover or service-control authority.
It preserves the disk drain guard and stops admitting entries when draining.

Synthetic loop checks verify that a flat graceful stop disables admissions,
that a failed journal close is never recorded as a clean exit, and that an
armed synthetic journal is restored, updated and cleanly closed. The existing
processor tests exercise a persisted open position and recovery to flat. These
tests do not establish live deployment readiness, public-feed reliability,
publisher migration, authenticated enrollment or rollback. There is deliberately
no production launcher for this candidate. The worker currently rejects all
paths and lifecycle providers outside the isolated synthetic workspace.

The successor monitor candidate separates pre-retirement legacy health from
post-retirement ownership and successor-heartbeat checks. Synthetic cases cover
legacy failure, authorized retirement, a missing legacy panel, successor
heartbeat loss, an unexpected legacy restart and rollback. It retains all
non-legacy resource alerts. The candidate active worker refuses to open its
journal before a verified post-retirement ownership and resource preflight.
It requires the lifecycle provider to assert exclusive ownership before opening
the journal and before every clock tick; loss aborts without a clean-exit claim.
The provider's per-tick latency must be measured before live use.
Its lifecycle inputs are only policy inputs: no
source-authenticated live lifecycle observer or ownership controller is yet
implemented, so it cannot authorize a production transition.
The separate heartbeat helper checks the successor's PID birth identity,
process state and fresh, owned panel without reading the legacy panel. A
synthetic-only, hash-bound lifecycle and cooperative lease are now connected to
the actual worker in isolated tests. Bootstrap is an explicitly non-trading
state: it verifies the synthetic retirement evidence, worker identity and held
lease without claiming a panel exists. The worker must then create its own real
heartbeat; an existing stale panel is rejected. Tests launch fresh child
processes, preserve and archive a closed synthetic panel for restart, and
verify an ownership-loss abort. The same-path cooperative lock race is tested
in both acquisition orders. These fixtures do not authenticate the real service,
publisher or retirement, and no production lifecycle observer exists yet.

A separate adapter controls only uniquely named transient synthetic user-systemd
sleep units. Isolated tests exercise real systemd restart, stop and recreation,
and connect that fixture to the synthetic journal, lease and rollback rules.
Another isolated test uses real transient synthetic writer processes that
compete for the same synthetic lock inode: whichever acquires it first prevents
the other cooperative writer from acquiring it. These tests do not control or
validate the original service's retirement procedure, prevent non-cooperating
writers, or establish that a real retirement receipt and publisher cutover are
valid.

A connected fixture now stops a real transient synthetic writer, starts the
actual candidate worker in a fresh process with a synthetic retirement proof
and lease, and verifies that a competing synthetic writer is blocked while the
worker holds the same lock. It uses no real quotes or portfolio enrollment and
does not validate the live service adapter or production publisher. A second
case lets the synthetic legacy writer acquire the lock first and verifies that
the worker cannot open a journal session or create a heartbeat.
