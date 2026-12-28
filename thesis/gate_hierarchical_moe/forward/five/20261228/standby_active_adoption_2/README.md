# Standby-to-active worker adoption

The candidate active worker can now adopt the existing armed standby journal,
session, clock and feed reader without opening another journal or starting a
second reader. The preparation step checks lifecycle ownership and resource
telemetry before arming, requires the old monitor to have stopped cleanly, and
checks ownership again afterward. The active loop separately rechecks ownership
and takes over monitoring. An ownership loss after the arm leaves a persisted
pending cohort with no enrolled accounts for recovery review.

A connected isolated test warms a real synthetic journal while a uniquely
named temporary systemd writer holds its lock, stops that fixture, acquires the
fixture lease, and uses the actual candidate worker to produce its own active
heartbeat in the same journal session and reader. Other tests cover pre-arm
rejection, one-shot adoption, duplicate-reader prevention and post-arm ownership
loss. A separate accelerated synthetic-clock test drives the adopted worker
through three on-time joint decisions, then reopens the same journal and
verifies checkpoint and filter continuity on a subsequent decision. It uses
synthetic quotes, a fixture lifecycle and an accelerated monitor fixture; it is
not a public-feed or production test. The source-bound host suite passed 59
synthetic tests.

The new path remains explicitly restricted to synthetic workspaces and a
synthetic lifecycle provider. It does not stop or change the original service,
resolve the publisher dependency, implement a real handover controller or
establish production readiness. Real source authentication, recovery,
operational guarding and a safe retirement remain mandatory.
