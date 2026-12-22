# Phase 3B runbook

Run commands from this experiment directory. The active supervisor holds `phase3b.lock`; never start a second worker.

```bash
./run_phase3b.sh --status
tail -f run.log
```

If the worker stops, inspect `status.json` and `run.log`, resolve the reported problem without bypassing checks, and use `./run_phase3b.sh --resume`. `./run_phase3b.sh --start` starts the same supervisor detached. Verification and publication without training or replay use `./run_phase3b.sh --verify-only` and `./run_phase3b.sh --publish-only` after their prerequisites exist. Do not invoke the copied Phase 3A launcher or its driver.

Historical evidence is in `review/preflight.json`, `review/phase3a_authentication.json`, `review/label_audit.json` and `review/start_predictions.json`. Test and end-to-end fixture receipts are `review/integration_tests.json` and `review/integration_fixture.json`; the real-data pilot is `review/pilot_check.json`. The design was frozen before real fitting; a documented implementation repair and its validation are in `review/code_repair.json` and `AMENDMENTS.md`. The production configuration and artifact hashes are in `CONFIG_FROZEN.json`.

The compact review archive is independently verified by the supplied offline verifier and the archive receipt. Private quotes, individual records, checkpoints and credentials must remain local.
