# Gate hierarchical MoE Phase 1 runbook

The active run is retrospective development, not confirmation. The detached tmux session is `gate-hier-phase1`; a single exclusive lock prevents concurrent workers. The supervisor performs the real-data pilot check, exact-barrier reconciliation and integrity tests, freezes or verifies the run manifest, then starts the nine fold/seed fits and 126 raw/calibrated replays. After the last replay it invokes the report generator. Review quality and all requirements must still be checked when it finishes.

Follow progress:

```bash
tail -n 40 -F ~/TradingUni/experiments/gate_hierarchical_moe/logs/phase1.log
```

Inspect processes:

```bash
pgrep -af 'gate_hierarchical_moe/run_phase1.sh|run_full.py'
```

View the session:

```bash
tmux attach -t gate-hier-phase1
```

Only after the session has stopped, resume from saved checkpoints:

```bash
tmux new-session -d -s gate-hier-phase1 'exec ~/TradingUni/experiments/gate_hierarchical_moe/run_phase1.sh'
```

A replay restarts at its clean per-arm boundary if interrupted before its output was committed. Training restores optimizer and RNG at the latest complete epoch. Input/source hash mismatches stop the run. The report generator attempts `review/methodology_and_results.pdf`; inspect report and archive integrity before citing outputs.
