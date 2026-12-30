# VQR Five terminal dashboard

The integrated `vqr_five.py` retains the supplied terminal layout, keyboard navigation, read-only journal reader and explicit synthetic demos. Launch it from the integration workspace.

```sh
dashboard/vqr-five
dashboard/vqr-five --once --plain --page desk --policy REG
dashboard/vqr-five --once --plain --page inputs
dashboard/vqr-five --once --plain --page health
dashboard/vqr-five --check
```

Select a portfolio with **1–5** or **Tab**. Use **d** for the desk, **i** for inputs, **h** for health, and **q** to quit. The full view fits a 124-column, 32-row terminal. Python 3.11 or newer is required. The source export can also be run directly with `python3 -I -B vqr_five.py`. Use `--base` to select the production directory containing the generation marker. The host status check uses the default production location.

## Reading the screens

The desk uses committed midpoint marks for all five accounts. Gross return and maximum drawdown are fractions rendered as percentages. Turn counts one unit per open or close, and Closed counts completed round trips. Prepared is the stored entry intent at the displayed decision. Pending and Last action describe the account at the displayed checkpoint.

Breakout probability, threshold, conditional direction, joint probabilities, reason, experts and weights come from the selected decision's prediction record. The inputs page uses the eight named original fields, the eight L1 fields in the frozen book order, six economic signals, and the final five entries of X0. The comparison column uses the preceding stored decision and displays its UTC time. REG applies its Phase 6A H gains using the six filtered posterior probabilities.

The health page shows the timestamp of the last committed grid slot, the Gate exchange timestamp, the local receipt and the decision and enrollment clocks. Ages use the observation machine's current UTC time. The three-second stale threshold only changes the display. A prior-session decision retains its historical label even when a restart occurred recently. Session first slot and end come from the latest journal session record. An empty end timestamp means no end has been committed.

The 30-point sparkline uses exact UTC-minute endpoints. Missing endpoints appear as gaps. The continuity gauge counts adjacent committed 100 ms slots with valid quotes and saturates at 18,001. It can describe a historical window while the writer is stopped. The health page's two-poll check combines service metadata and advancement of both the committed clock and exchange clock. Confirm writer lock ownership and current-session decision records separately for production acceptance.

## Verification

The verifier opens the frozen production reader and the VQR reader independently, pins a common committed checkpoint, and compares all five accounting snapshots to the frozen accounting engine. It independently selects the book, both decision payloads, the session, minute closes and the contiguous quote streak. It checks the rendered data, percentages, clocks, changes, charts and bars on five selected desks, inputs and health.

```sh
FIVE_EXPERIMENT="$FIVE_EXPERIMENT" python3 -I -B test_vqr_five.py
python3 -I -B verify_vqr.py --experiment "$FIVE_EXPERIMENT"
```

Set `FIVE_EXPERIMENT` to the trusted five-portfolio experiment directory. Tests use synthetic SQLite WAL files and the existing accounting class. The production verifier prints a pass message and stores no records. Live reading requires the original private directory permissions and the writer's existing WAL sidecars. It will report an unavailable journal if these checks fail.

When the writer has exited and its WAL sidecars are absent, the live viewer reports that it cannot open a live snapshot. Use `dashboard/vqr-five --check` to see the user service, timer schedule and latest recovery decision for the current failed invocation. The message reports the remaining cooldown at the time of that timer poll. This check can run while the journal is closed.
