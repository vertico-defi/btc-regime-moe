# Connected standby transition fixture

This candidate loop joins the existing standby recorder to the active worker
without reopening its journal or creating a second feed reader. It stops the
standby monitor before ownership-gated arming and transfers the same session,
clock and reader to the active loop. The candidate is restricted to synthetic
workspaces and does not stop a service, authenticate a real transition request,
resolve the publisher dependency or enable production.

A connected isolated test restores a warmed synthetic journal, switches modes,
and checks three joint decisions, one active session and one reader. It uses
an accelerated synthetic clock, an accelerated monitor fixture and a
fixture-specific heartbeat time adapter; it is not real-time heartbeat or
production evidence. A separate actual-time temporary-systemd integration test
checks a worker-generated heartbeat and fixture lock. The source-bound host
suite passed 72 synthetic tests.

The fixture entry now classifies committed standby, pending-successor and
enrolled-successor checkpoints before choosing a restart path. A pending or
enrolled cohort requires verified successor lifecycle evidence before any new
journal session or reader can start. Isolated recovery tests cover an armed
cohort with a persisted non-admitting model decision, filter-state recovery,
single enrollment, missing lifecycle evidence and stale-panel rejection. The
updated source-bound host suite passed 85 synthetic tests. Recovery tests use an
accelerated clock and fixture-specific heartbeat timing; they are not live
recovery evidence.

The running standby and its source-bound supervisor are unchanged. A real
authenticated transition controller, parent supervisor, publisher resolution,
safe retirement and operational recovery still require implementation and
verification before a live handover can be attempted.
