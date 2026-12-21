# Phase 2 runbook

The Phase 2 end-to-end implementation and supervisor are incomplete. Input verification, feature and training-label preparation, directional and gate fits, scoring-only C calibrations, E forecast streams without outcomes, and a bounded original 1F adapter reference check have been completed. Full protocol freeze, real Phase 2 pilot, production replays, evaluation and compact archive are not complete.

`./run_gate_fits.sh` resumes only the already completed B-only gate-fitting component and never starts pilot or production. Monitor `status.json`, `events.jsonl` and the appropriate stage log. Do not start Phase 2 pilot or production until all required protocol code, configuration and prerequisite checks are in place.
