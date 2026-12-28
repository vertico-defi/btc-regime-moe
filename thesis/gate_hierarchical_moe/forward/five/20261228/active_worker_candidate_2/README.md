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
no production launcher for this candidate.
