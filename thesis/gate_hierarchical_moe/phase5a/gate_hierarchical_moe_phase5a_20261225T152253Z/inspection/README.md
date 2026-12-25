# Phase 5A historical inspector addendum

This separate, read-only inspector was added after the scientific design was frozen. It reads only authenticated 2023–2025 historical artifacts, keeps individual output local, and runs its worker under the existing Phase 5A resource guard. It does not change model fits, decisions, or prior receipts.

From the run directory:

```bash
bash inspection/inspect.sh --fold 1 --bank-seed 42 --gate-seed 43 --condition X1H --arm N --event entry --last 10
```

Other `--event` values are `abstention`, `blocked`, and `all`. To select one exact decision use `--timestamp 2025-01-01T00:00:00Z`, replacing the example with a timestamp on the authenticated fold clock. The inspector rejects 2026 timestamps. Each returned row includes the two raw HMM emissions, reset flag, six posterior probabilities, four expert probabilities, X1 and X1H matched weights and probabilities, breakout and joint probabilities, accessible actions, state, submitted action and any corresponding fill and exit.

The protocol's original `bash phase5a_runner/launch.sh inspect ...` command cannot run because the frozen runner did not contain its referenced `inspect5a.py`. This addendum does not modify that frozen runner or alter its design identity. Consequently the original command remains unavailable; use the tested addendum command above.

Guard metadata and logs are updated by the guard; scientific artifacts are read only. Full decision rows are private and are not included in GitHub exports or the compact review archive.
