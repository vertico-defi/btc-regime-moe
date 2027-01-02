# Five-portfolio recording and accounting recovery

The adjudicated production shutdown ended at a clean accounting checkpoint. An independent reconciliation of eighteen economic event records found all five original accounts flat, with their original balances and enrollment. The native worker reported a generic guard-channel failure. The deployed worker maps several distinct exceptions to the same drain. The independent receiver confirmed the clean close, but retained no evidence that distinguishes those exceptions. The existing recovery classifier correctly declined to infer a specific cause from that record.

One separately authorized operator start reopened the existing journal. That worker closed cleanly again after 53.5 seconds of accounting-slot progress. The service manager then started its successor. At the second stop the last two accounting slots had no current quote. Three swap-in pages accumulated between surrounding resource checks. Those observations cannot establish which predicate fired or when the pages moved. The independent recorder continued throughout the accounting recovery.

## Why the recorder returned fresh books in 51.76% of slots

| Mutually exclusive outcome | 100 ms slots |
| --- | ---: |
| Fresh authenticated book available | 5,944 |
| Frame persisted after last book's two-second freshness expired | 5,028 |
| Frame persisted before the first valid book in a recorder stream | 52 |
| Absent across recorder restart | 457 |
| Absent before first durable capture | 2 |
| Total | 11,483 |

All 11,024 committed frames had a capture timestamp within their 100 ms slot. The maximum offset was 5.41 ms. Two recorder generations account for all rows, with no internal frame gap or counted websocket reconnect. Eighty-six fresh slots were recorded with entry restrictions. The accepted counter advanced by 1,785 and 1,778 distinct accepted book IDs were visible in the persisted frames. The remaining seven are not an estimate of rejections. An unseen duplicate or non-book message leaves no durable per-message counter. Malformed or stale books raise and trigger a reconnect in this implementation.

Among 1,769 adjacent persisted books whose accepted counter advanced exactly once, 230 exchange timestamp gaps exceeded two seconds. In 229 of these the corresponding local receipt gap also exceeded two seconds. The longest exchange gap was 5,382 ms. Median exchange-to-receipt delay was 124 ms, with a maximum of 1,225 ms. The available evidence identifies missing fresh *accepted book updates*. It cannot distinguish exchange publication silence from every possible upstream delivery cause.

A separate one-minute read-only measurement observed all 600 scheduled frames, including 314 fresh frames. Capture-to-reader visibility was 13.23 ms median, 25.49 ms p99 and 37.82 ms maximum. This upper bound includes database persistence and observer polling. Direct historical fsync durations were not recorded. In another one-minute sample of the same recorder socket, 116 of 121 intervals with two stale endpoints had no new TCP bytes delivered, and five had some bytes. This sample supports an upstream contribution without establishing exchange-wide silence. No second feed was opened.

## Qualification

Thirty-one targeted tests passed. The previous 35-test recorder qualification applies to its unchanged recording implementation. New checks cover authenticated durable veto during quote loss, deferred release, first-failure evidence, conservative classification, native budget, accounting races, scientific scope, snapshot freshness and reversible deployment. The parent guard returned the same decisions as its predecessor for 384 parameter combinations observed over seven samples each. Source changes are confined to operational code and custody bindings.

Independent disposable native tests used a recorder plus an actual supervised worker with five enrolled fixture accounts. Under swap pressure and expired quotes the child could acknowledge a durable block or hold, and could defer release. Separate pending-entry race tests verified durable cancellation. After a fresh synthetic book returned the release completed. Hard pressure drained accounting while capture advanced. A separate native denial, backed by independent receiver evidence, passed through the real five-minute backoff and 120-second quiet check and resumed the fixture on the same checkpoint. A duplicate request was refused. Two closely spaced swap pulses produced an exact pre-step predicate with corresponding early and terminal receiver records. The release controller also completed forward/reverse database-boundary tests with simulated unit adapters, including a failed backup check and a failed candidate start.

In a disposable ledger, three previously committed eligible feature vectors produced exact parity for all fifteen policy predictions, the expert heads, economic heads and HMM state. Entries remained prohibited. Local computation took 1.88–6.86 ms. These are replay timings and cannot establish prospective availability.

## Reproducing the qualification

Use the existing pinned interpreter, one BLAS thread and the established private fixture layout. The five source models, synthetic enrolled seed journal, host service bindings and approved recovery grants remain private. The service templates in this export require local binding. The production switch requires a separately approved private proposal digest. The public source alone cannot authorize production changes.

    "$PY" -I -B -m unittest discover -s tests
    "$PY" -I -B connected.py
    "$PY" -I -B native_recovery.py
    "$PY" -I -B native_recovery.py repeat
    "$PY" -I -B frozen_veto.py

The vetted repair can remove quote-dependent veto failures and recover identified transient failures. The dominant observed impediment to warm-up is quote expiry. Defer the live switch until the authenticated source can support the unchanged causal warm-up and three timely verification decisions. The present evidence does not establish a path to 99% inference availability under this feed and eligibility rule.

## Production follow-up

At 2027-01-02 12:48:10 UTC, the unchanged recorder and re-opened accounting journal were advancing. Across the two post-recovery accounting sessions, 34 scheduled minute origins had elapsed and zero decisions were committed. The automatic successor's longest usable feature run was 86 slots. At each of the first three minute origins after nominal warm-up, the trailing 18,001-slot windows contained respectively 8,952, 8,925 and 8,898 usable slots. None satisfied causal feature eligibility. The preceding verified production decision still dated to 00:52 UTC. The first operator start and the native successor preserved the cohort. There were zero new accounting events across these sessions. The independent capture and accounting repair remains staged.
