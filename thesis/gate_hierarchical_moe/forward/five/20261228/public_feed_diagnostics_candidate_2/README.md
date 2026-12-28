# Candidate public-feed diagnostics

This unlaunched candidate records received and sent WebSocket close codes and
sanitized reasons, exception type and phase, underlying exception type and
errno, time since the last message and accepted update, reported protocol
ping latency and event-loop delay. A candidate wrapper records protocol ping
and pong timestamps without adding application-level pings. It retains the existing public subscription,
six-second receive timeout and quote-validation calls. It adds no account,
order or authenticated endpoint and does not change the running pilot.

Synthetic tests cover close metadata, reason sanitization, ping/pong events
and a validation failure. These tests do not establish WebSocket-library
compatibility, live-feed equivalence, timing overhead,
cause of earlier disconnects or deployment readiness. A future source-bound
integration, guarded pilot and independent verification are required.
