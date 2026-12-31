# Registered forecast comparison dispatch

The single-date user timer was verified as enabled, active and waiting for 2026-12-31 23:58:35 UTC. Its manager has lingering enabled. The registered comparison runs from 2027-01-01 00:00 UTC until 2027-01-02 00:00 UTC exclusive. The approved manifest is `d24b05c832ecce126622468fdd5e1b42800ce220c0c4ad6dc6f0b328d6db0574`. Its separate 640 MiB public allocation preserves the existing 256 MiB budget and production reserve.

The service verifies the owner-only operator receipt and source bindings and exclusively creates a durable dispatch ticket before invoking the published driver. The driver reauthenticates, checks production and capacity, and consumes the scientific grant before capture. The launcher has zero retries. A host that boots after the authorization window misses the experiment. No catch-up subscription or replacement interval is allowed. The schedule still depends on host power, wall-clock accuracy, network, storage and production health.

The sealed driver owns capture, worker supervision, full verification and production postflight. A separate service reviews the closed result on success or failure. A bounded audit-only timer checks hourly at minute 15 UTC on January 1–3, including after a reboot. It can defer a prefix audit during unsafe conditions and retry publication separately. It cannot grant an approval or launch a stream. Private records include execution timing, ownership, the prefix audit and any unverified suffix. Only aggregate findings go to the documented scoped GitHub publisher. A verified full-day finding requires successful completion of the driver, including postflight.

The aggregate report counts all 1,440 scheduled origins and the 1,410 after nominal warm-up. The four paired categories measure timely simultaneous five-policy forecasts. Unverified minutes form a separate category on interruption. Intervals use zero-based minute indices from the registered UTC start. Conditional gains on a verified prefix use its verified denominator. Full-day gains require a complete experiment. Each probability or weight distribution uses the predictions actually available to its branch. Paired probability differences and posterior total variation use common origins. Economic evidence belongs to S only.

Monitor the timer and both services with the following commands.

```sh
TZ=UTC systemctl --user list-timers --all 'gate-eligibility24*'
TZ=UTC systemctl --user show gate-eligibility24-20270101.service -p ActiveState -p MainPID -p ExecMainPID -p Result
journalctl --user --utc -fu gate-eligibility24-20270101.service
journalctl --user --utc -fu gate-eligibility24-review.service
```

The trial writes private health samples to `eligibility24_20261231/private/public-health-*.jsonl`. Once the service closes, read `eligibility24_dispatch/private/report.json` for findings and `eligibility24_dispatch/private/publication.json` for remote readback. Source streams, individual forecast and accounting records, host identifiers and actual operator receipts stay private. The scheduling milestone contains no prospective results.

Run the seven dispatcher and report checks with the pinned Python interpreter, using `-IB test_dispatch.py -v` in the installed dispatcher directory. They read previously qualified closed fixtures and use temporary approval data. They open no market subscription and do not replay the experiment.
