# Proposed isolated public-input shadow

**Approval requested for one 120-minute, read-only public BTC/USDT shadow interval.** Start from a fresh shadow directory at the next UTC minute following successful preflight. Use the existing enrolled five-portfolio deployment solely as a passive comparator. Keep the shadow products and operating-period label separate. This proposal grants no authority by itself.

| Item | Proposed scope |
|---|---|
| Input | One Gate public spot order-book websocket subscription, BTC_USDT, five levels, 100 ms. Use the reviewed independent recorder and existing public parser. Each offered quote must satisfy exchange ≤ receive ≤ slot and a maximum age of 2,000 ms. Persist normalized input, invalidations, offers, receive and capture times privately. |
| Processes | One isolated recorder, one authoritative disposable paper-account writer and its independent host watcher. Enforce single-instance ownership, a fresh generation, separate paths and no production lock sharing. No production service, timer, source or credential changes. |
| Candidate | Eight-record nonblocking FIFO. Limit the normalized input queue to 128 messages and its audit file to 96 MiB. Preserve causal feature construction, HMM initialization/reset, trained parameters, original barriers and per-account execution deadlines. No backfill on missed capture. |
| Economics | Five disposable accounts with 10,000 simulated USDT each. The sole writer records simulated economics. Report timely forecasts separately from entry eligibility. The production accounts, live credentials, exchange account interfaces and order APIs are outside scope. |
| Limits | Cold start, 72,000 scheduled slots, 120 UTC minute boundaries, 90 after initial warm-up. No forced stall, failure injection, retries or automatic promotion. One numerical thread, nice +19 and idle I/O. Use the current complete operating requirement, at least 32,914,573,422 bytes, plus 256 MiB throughout. |
| Stop conditions | Stop the shadow on host guard alert, uncertainty about custody, stale watcher, suspected competition, insufficient headroom, source-audit failure, unexplained sequence loss, queue overflow or failed durability. Preserve the observed prefix and final durable shadow state. Existing production supervision remains authoritative. |
| Checks | Independently reconstruct every offered quote using the records visible by that origin. Reconcile capture IDs, explicit gaps, source timing, acknowledgements, all decisions and events, stale-slot vetoes and final account state. Require zero unauthorized fills, zero ownership or temporal violations and zero unexplained losses. Confirm the pre/post production identity and journal health. |
| Comparison | Report all 120 scheduled minutes and the 90 post-warm-up minutes, source completeness, joint timely counts, per-account execution lateness, p50/p99/max capture and commit latency, queue depth, PSI, host swap and growth. Compare production and shadow only where genuine observed data and effective HMM priors support the comparison. Disclose outages on both streams and unmatched origins. |
| Decision | A complete clean shadow may justify a subsequent longer shadow. Divergence at matched inputs and priors or any accounting/causality violation blocks progression. This short trial cannot establish sustained seven-day availability. |

Before dispatch, bind the reviewed sources to the proposal, revalidate the existing writer/receiver and operating allowance, allocate a new private run directory, and check the public adapter against the existing pinned websocket dependency. The approved interval would end after two hours or the first abort condition. A failed trial produces a report under the same plan and no restart. Real venue behavior, feed outages, long-tail scheduling and multi-day storage demand remain unmeasured by the deterministic qualification.

## Entry point and evidence

The single-instance guard is the entry point. The separate public-mode branch checks the exact proposal digest and each bound source, the predecessor and live release identities, frozen models, pinned websocket dependency, production custody and disk budget. It opens only the reviewed public subscription and writes only the new local shadow run. It refuses to reuse an existing public run directory. The receiver and production services require no action. The fixture branch uses an injected transport and exercises the same recorder, writer and post-run accounting audit.

For execution only after separate authorization, use the project root and set WORK to this reviewed qualification workspace and APPROVED_SHA to the explicitly authorized digest.

```sh
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
nice -n19 ionice -c3 experiments/macrohft_benchmark/.venv311/bin/python -I -B "$WORK/guarded.py" shadow-public "$APPROVED_SHA"
```

The proposed shadow stops if the production missed-slot counter increases, even when the cause may be independent of shadow activity. The guard checks host health throughout capture and replay. Capture sequence loss, input-buffer exhaustion and FIFO overflow end the trial. A genuine invalid book is recorded as such and breaks the shadow feature streak. Evidence review uses the private input, offer and timing logs, the final acknowledgement, SQLite integrity and the independent feature, model and account audit. The public report would contain aggregate measurements only.
