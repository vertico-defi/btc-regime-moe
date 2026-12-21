# Phase 2 runbook

The single remaining-stage supervisor holds `phase2_remaining.lock` and runs at low CPU and I/O priority with one thread and no GPU reservation. It checks the immutable configuration, runs or verifies the real pilot, resumes verified annual keys, and proceeds to evaluation, reporting, archive verification and a separate best-effort GitHub publication. It does not rerun healthy directional or gate fits.

From this directory, launch or resume with `./run_phase2_remaining.sh`. An interrupted annual account restarts from flat; incomplete writes are preserved in quarantine, while committed accounts are hash-checked and independently verified before reuse. An incompatible frozen configuration or committed-account discrepancy stops the affected run.

Watch `tail -n 40 -F run_remaining.log`; read `cat status.json` for the latest stage and `tail -n 10 events.jsonl` for recent progress. Check `ARCHIVE_VERIFIED.json` for the verified final archive and `github_final_status.json` for Git delivery. A local Git failure does not invalidate the scientific archive. `run_gate_fits.sh` is a separate earlier stage and is not the continuation launcher.
