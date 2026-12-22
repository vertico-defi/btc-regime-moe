# Phase 3A status

Preflight and historical source checks passed. The Phase 3A integration remains incomplete: no design freeze, real model fit, real-data pilot, or production replay has been started, and no Phase 3A supervisor is running.

The isolated driver component fixture exercised synthetic replay, scoring, matching, report generation, archive extraction, CRC and independent daily recomputation. It runs the complete evaluator, report and archive chain with synthetic injected data and mocked market/account adapters, but does not exercise the fitting and replay stages through the complete driver graph. Scoped local mock publication passed against a disposable repository. It deliberately reports incomplete and cannot authorize training. The complete same-driver integration fixture and bound integration test receipts must pass before any real fit. See `review/component_fixture.json`.

The implementation milestone was published and verified at commit `d3091b5166a264d6ac8f8e9fc0e3974238233917`; subsequent local edits remain unpublished. Scientific execution and publication are tracked independently. Once missing checks are implemented and verified, use `./run_phase3a.sh --start` for a detached run or `./run_phase3a.sh --resume` in the foreground. The launcher refuses an unverified start.
