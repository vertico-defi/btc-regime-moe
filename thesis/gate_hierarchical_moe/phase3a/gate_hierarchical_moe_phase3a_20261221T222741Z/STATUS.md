# Phase 3A status

The complete synthetic shared-driver fixture and 71 integration tests passed before the design freeze. The isolated seven-day real-data pilot passed for all ten arms, including the Phase 2 U prefix, expert and neural-gate checkpoint recovery, and interrupted-account recovery. All 63 selected model fits, nine constant-gate solutions and 90 scoring calibrations were completed before the production configuration was frozen.

The single-worker production supervisor is executing the annual replay matrix. Consult `status.json` and `run.log` for current verified progress, process identity, measured timings and any failure. The evaluation, thesis report, compact archive and final GitHub publication are downstream stages; do not treat them as complete without their verification receipts. This file is a status snapshot, not a completion receipt.

The implementation and pilot milestones were published at commits `8575e5a86e4f3953ae079b42debce64af0aa78ed` and `a3eae2ff8b4beee20f9ca820304fd1317348e25a`. Publication and scientific completion are tracked independently. Use `./run_phase3a.sh --status` or `tail -f run.log` from this directory. The established resume command is `./run_phase3a.sh --resume`; do not launch a duplicate while the current supervisor owns the lock.
