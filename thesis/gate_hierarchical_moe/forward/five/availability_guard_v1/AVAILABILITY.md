# Five-portfolio paper availability

The half-open UTC window from 30 December 2026 at 07:28 through 31 December at 07:28 covered 1,440 decision boundaries. The enrolled writer committed 321 complete five-policy forecasts within 100 ms (22.29%). The entry risk gate permitted 297 and vetoed 24. A forecast includes abstentions. There were nine runs without a timely forecast, with a median of 97 minutes and a maximum of 467 minutes within the window.

| Exclusive outcome at the minute boundary | Minutes |
|---|---:|
| Complete joint forecast before the deadline | 321 |
| Between committed writer sessions | 398 |
| First 30 minutes from the session's first slot, without a forecast | 527 |
| Later missing forecast with an incomplete 18,001-slot window | 194 |
| Remaining unexplained | 0 |

Of the 194 later warm-up failures, 191 windows contained an omitted slot and three contained both an omitted slot and a recorded invalid quote. These are counts of affected minutes. A single missing slot can affect successive minutes. Warm-up takes precedence over overlapping within-session gaps in the first half hour. A session is bounded by its first slot and final checkpoint. This measures journal coverage and does not establish process uptime at sub-minute resolution.

Of the 398 boundaries between sessions, 305 fell within the one-hour systemd cooldown, 21 after the cooldown and before a recorded start, 57 after an explicit unmatched-evidence timer decision, and 15 outside the recorded start-limit intervals. For overlapping conditions, an observed unmatched-evidence response takes precedence. Recovery eligibility requires additional checks after the cooldown expires.

The read-only observer authenticated the production generation, queried bounded ranges behind a fixed committed cutoff and checked the identity again at the end. The five-minute reads release their SQLite read transactions between ranges. Finish timing uses the committed finish timestamp because the engine combines its deadline and risk permission in the saved on_time flag.

## Recovery classifier observation

An isolated synthetic same-invocation log contained a clean checkpoint, a swap stop, a later ownership failure and a manager denial. After cooldown the existing parser reported eligible. Replacing the later failure with an empty alert list gave the same result. A malformed literal raised ValueError. These fixtures did not call the recovery dispatcher. Production performs separate ownership, checkpoint and resource checks before dispatch. The fixture establishes ambiguity at the classifier stage only.

Raw journal rows, the private minute ledger, production identities and service logs are retained locally. These aggregates do not measure profitability or the additional availability a changed guard would achieve.
