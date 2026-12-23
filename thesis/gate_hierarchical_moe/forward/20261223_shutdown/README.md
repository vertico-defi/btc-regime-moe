# Monitored Gate BTC/USDT experiment

**Milestone: implementation and public-feed restart verification. The local 18-account production launch is unverified.** This directory contains no trading-performance evidence. No model was trained, no exchange account was used, and no reserved historical market observation was required to diagnose this issue.

## Shutdown repair

The original worker printed its successful stop receipt before cancelling the reader and closing SQLite and its advisory lock. A process could therefore still be alive when the message appeared. The original host's process table was unavailable, so its exact reason for remaining visible is unknown.

The updated collector observes the stop event, ends receive operations with a deadline, avoids reconnects during shutdown and limits how long it waits before aborting its own stalled connection. The writer publishes its last stopped frame after reader cleanup and prints its final success message after closing its database and lock and returning from the event loop. Independent confirmation requires waiting for the child process to exit and testing both the lock and the database.

On 23 December 2026 the isolated verification environment ran 45 tests, including the two original private directional archives on synthetic inputs. The 90-second public Gate feed pilot recorded 820 consecutive usable 100 ms slots and 811 messages. Receive lag among sampled slots ranged from 177 to 245 ms. There were zero rejected messages or reconnects during the first run. A separate duplicate writer failed as required. The same directory then accepted a restarted process and new quotes. The restarted child exited with code zero 1.696 seconds after SIGTERM. Both exits were reaped, the writer lock was free and SQLite checks passed. These checks do not certify another machine's clock or network.

The original machine's prior checkpoint comparison was reported separately. The private breakout checkpoints, original transforms and historical data were unavailable to this verification environment. Production acceptance requires a fresh local parity check and replay of the first on-time decision. The independent verification code was exercised with synthetic fixtures only.

## Local continuation

The original private package remains the installation source. Preserve existing scientific adapters, prior experiments, unrelated services and local data. The command below builds a reproducible update for the existing verified forward directory.

```bash
python3 -B build_resume.py Gate_MoE_Resume.zip
python3 -B Gate_MoE_Resume.zip
```

Run the second command on the thesis computer with the original installation already present. The installer checks the original monitor hash and preserves a backup. It refuses to overwrite a locally edited monitor, replace existing production history or patch a locked writer. The planned update changes process handling, adds checks and supplies a local supervisor. It leaves the account rules, model files, thresholds, features and input adapter untouched. The generated ZIP contains no weights or data.

The supervisor checks the local clock, tests, historical parity and an isolated public pilot. With successful checks it starts the paper worker using a dedicated systemd user unit or detached tmux. It watches for a continuous lookback and independently replays the first eligible decision across the 18 accounts. Closing this foreground acceptance process prematurely can leave a started background worker running without a verification receipt. Re-run the zipapp to check an already active matching installation. If an earlier installation is intentionally stopped and has production history, use the same service and state directory to resume instead of starting a fresh series.

The viewer is separate. Run `./moe view`, `./moe view --focus Nj --seed 44` and `./moe report` in the installed directory. On systemd use `systemctl --user status gate-moe-paper.service` and `journalctl --user -fu gate-moe-paper.service`. Use `systemctl --user stop gate-moe-paper.service` and `systemctl --user start gate-moe-paper.service` for intentional stops and restarts. On tmux inspect `tail -F worker.log`, send `tmux send-keys -t gate-moe-paper C-c`, verify exit and lock release and restart from the installation directory with `tmux new-session -d -s gate-moe-paper -c "$PWD" 'exec ./moe paper >>worker.log 2>&1'`. Do not start a second worker. After restart run `python3 -B verify_live.py --wait 2400` in the same environment once the current heartbeat is live. A restart can lead to a recovery exit and a fresh warm-up.

This release intentionally omits private archives, checkpoints, data, per-account records, live observations, metadata inventories, local logs, receipts, private paths and unrelated download utilities. The original protocol's references to those items concern the private installation. See the included protocol for the frozen comparison and data boundaries. Publication here only records this milestone.
