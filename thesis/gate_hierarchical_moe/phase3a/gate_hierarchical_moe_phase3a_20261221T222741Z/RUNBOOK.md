# Phase 3A runbook

The single-instance launcher owns a file lock and runs one low-priority worker using the established Phase 2 interpreter, one numerical thread and no CUDA. Execution is blocked until the genuine isolated integration fixture and integration test receipts pass. Do not write or forge those receipts manually. No production launch is implied by the existence of the launcher.

From this directory:

```bash
./run_phase3a.sh --status
./run_phase3a.sh --start
./run_phase3a.sh --resume
tail -n 40 -F run.log
./run_phase3a.sh --publish-only
```

`--start` detaches the same locked graph; `--resume` runs it in the foreground. Successful verified fit and replay commits are reused. Publication failures are recorded independently from science. Run publication-only when scientific work is idle; it never schedules a fit or replay. `status.json` and `events.jsonl` record actual stages, counts, per-account timings and measured estimates. A PID or an existing script is not evidence that production advanced.

Before fits, the pilot, production, evaluation and archive creation the driver requires at least 20 GiB free disk and 2 GiB available memory. It checks up to four times with 30-second backoff, then stops with a clear resource blocker; it never adjusts unrelated processes. The reserve is an operational bound and actual space needs should be monitored.
