# Gate Phase 1B runbook

The supervisor `gate-phase1b-production` waits for the actual isolated pilot to release its lock, independently rechecks checkpoints, forecasts, event paths and account outputs, verifies the frozen Phase 1 inputs and then runs 50-epoch primary fits followed by 300-epoch sensitivity fits. Existing outputs are not overwritten across budgets. Training resumes from fingerprinted atomic epoch checkpoints; a replay resumes by restarting its clean per-arm boundary. A supervisor lock prevents concurrent copies. A failed stage is logged and bounded retries stop after three attempts.

Follow progress:

```bash
tail -n 40 -F ~/TradingUni/experiments/gate_hierarchical_moe_phase1b_20261219/logs/production.log
```

Inspect the session:

```bash
tmux attach -t gate-phase1b-production
```

Only after it stops, resume:

```bash
tmux new-session -d -s gate-phase1b-production 'exec ~/TradingUni/experiments/gate_hierarchical_moe_phase1b_20261219/supervise.sh'
```

The report writer attempts a checksum-verified `phase1b_review.zip` only after all 144 replays. Review its limitations and audit its completeness before thesis use; successful ZIP generation alone does not establish that every requested diagnostic was implemented.
