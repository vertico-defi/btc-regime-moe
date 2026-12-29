# Five-portfolio journal dashboard

This independent terminal reader opens the current Gate BTC/USDT paper generation using the experiment's existing generation, signature, scope, and roster checks. It takes one read-only SQLite transaction per frame, closes it before waiting, and reads committed records through SQLite's WAL. It uses the frozen account class to restore each checkpoint and mark it at the committed decimal bid/ask midpoint.

In the local integration workspace, run `dashboard/five-dashboard` in a terminal to refresh every two seconds. Use `--once` for one frame or `--trace GATE` for one recorded policy trace. The other trace choices are VOL, NET, FIX and REG. Press Ctrl-C to exit. With piped output the dashboard prints one frame.

To run from this source export with a trusted local production experiment, set `FIVE_EXPERIMENT` to its root. The root must contain the matching frozen `src/account.py`, `src/production_views.py`, and the existing production generation.

```sh
python3 -I -B journal_dashboard.py --experiment "$FIVE_EXPERIMENT" --once
python3 -I -B journal_dashboard.py --experiment "$FIVE_EXPERIMENT" --trace GATE
FIVE_EXPERIMENT="$FIVE_EXPERIMENT" python3 -I -B test_journal_dashboard.py
python3 -I -B verify_frame.py --experiment "$FIVE_EXPERIMENT"
```

| Terminal field | Committed source or calculation |
| --- | --- |
| Observed | Local UTC clock sampled while reading the frame |
| Grid, exchange, received | Latest tick's grid slot, exchange event time, and local receipt time. Each age uses the displayed observation clock. |
| Bid and ask | Decimal text of the latest committed book |
| Missed slots, fault, enrollment | Checkpoint counters, fault flag and the five-portfolio cohort's original T0 |
| First slot and end | Latest session row. An empty end means no committed end record. Process identity requires a separate ownership check. |
| Cash, equity, unrealized, position, trades, pending | Accounting engine snapshot at this tick. Cash is realized simulated wealth. Equity includes midpoint P&L. Trades counts completed round trips. An exposed account without a midpoint has no equity or P&L mark. |
| Latest inference | Latest stored decision timestamp, age, finish latency, timeliness, and risk flag. The first slot of the latest session determines whether the inference came from that session. |
| Breakout, threshold, direction, raw call, reason | Unmodified per-policy prediction fields from that one decision. Probabilities and thresholds use the 0–1 scale. A raw call precedes any accounting action. |
| Policy trace | Full recorded features, fitted-head outputs, economic-head outputs, state vector and selected policy prediction from one decision. Feature groups retain their original names, order and units. |

The tests use disposable synthetic books and real accounting code. They exercise long, short, flat and pending positions, missing quotes, warm-up, an earlier-session decision, concurrent WAL commits, read-only access and inconsistent rows. The live verifier independently selects the committed records, calculates account P&L from signed quantity, compares every terminal field at display precision and compares every trace field before rounding. It prints only the verification result.
