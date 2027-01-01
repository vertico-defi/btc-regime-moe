# Five-portfolio paper trading continuity

A single public Gate BTC/USDT recorder timestamps and persists bounded 100 ms book samples. The enrolled accounting worker consumes committed frames. Its existing unit, account checkpoint, first-hit and gap-exit rules, five frozen inference policies and 100 ms admission deadline remain in force. The recorder and accounting database have separate writer locks.

## Operational policy

`bounded-causal-l1-v1` took effect on January 1, 2027 at 14:03:32.124 UTC. The first amended accounting slot was 14:03:36.700 UTC. A verified, closed database copy preserves the preceding strict period. The session identifier, version, original exchange time, receive time and book identifier establish provenance locally.

* A skipped processor slot can use the contemporaneous recorder sample for features. Within a bounded catch-up interval it can also use its last causally available valid quote while the exchange timestamp is at most two seconds old. A known-invalid book clears the cache. An unfillable interval resets feature warm-up. Skipped minute origins cannot create retrospective decisions.
* A feature-only sample or carry has a separate provenance row. Only a current, timely observed book reaches paper accounting. Missing execution quotes cancel pending entries and start conservative gap handling for exposed positions.
* An isolated swap-in of at most 32 KiB can leave capture and inference running when at least 4 GiB is available and the other original checks pass. An authenticated, expiring event-specific veto blocks new and pending entries. The parent requires at least three healthy observations spanning six seconds from the first healthy observation before release. Missing acknowledgments, repeated pulses, swap-out, ownership uncertainty and hard pressure retain their fail-closed paths.
* A single-boot recovery chain binds a classified clean drain to the checkpoint, receiver and subsequent failed invocations. Two starts per rolling hour and four per day are the outer bounds for timer-driven paper recovery. The existing timer checks resources for 120 seconds and revalidates the stopped cohort before reserving one attempt. A separate path in that timer can resume a rate-limited collector after a recognized resource exit, the native cooldown, restored headroom and an integrity check. Each recorder incident can consume one durable dispatch reservation. Unknown faults require inspection.

## Interpreting the measurements

Coverage uses every scheduled 100 ms slot through the last committed checkpoint. A separate counter shows elapsed slots after that checkpoint. The observed category includes samples of a previously received public book that was still fresh at the scheduled slot. The report splits those samples from books received within the slot. A feature-only carry denotes an absent sample whose earlier valid book maintained feature history. The missing category has no eligible feature price.

Timely inference means all five model outputs finished within the same minute origin's 100 ms deadline. The report includes all elapsed minute deadlines and a second denominator after the nominal first 30 minutes. Strict eligibility is tracked separately at committed decision origins. Operating time, entry permission and inference availability are different measurements.

## Verification

The source directory contains the deployed recorder, feature provenance, admission fence, worker loop and recovery logic. The service file is a template. The host enrollment, release credentials, systemd launch bindings, private journals and account records stay on the research host. The exported tests use synthetic prices and temporary SQLite files. The two systemd fixtures use uniquely named disposable units.

From the publication directory, set `PYTHONPATH` to the verified five-policy and expanded forward source directories, in that order. Use the existing scientific Python environment with NumPy and one numerical thread. Run the synthetic tests with:

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -B -m unittest discover -s tests -p 'test_*.py'
```

With a local user service manager, `tests/systemd_paper_recovery.py` and `tests/systemd_capture_recovery.py` exercise bounded restarts on disposable units. The production acceptance check also requires the authenticated writer and locks, original enrollment, exact cash reconciliation, an advancing dashboard and three consecutive timely five-policy batches. The read-only origin audit compares the resulting feature vectors with frozen transformations applied to committed, causally available recorder evidence.
