# Proposed 24-hour public-input forecast comparison

**Approval is pending for one isolated attempt and a separate 640 MiB allocation.** The proposed interval is 1 January 2027, 00:00:00 through 2 January 2027, 00:00:00 exclusive UTC. It contains 864,000 scheduled 100 ms observations, 1,440 decision origins and 1,410 origins after nominal warm-up. Initial subscription gaps can extend effective warm-up. Start the guard between 23:58:30 and 23:59:30 UTC on 31 December. Both identity checks must finish inside that window. If missed, issue a new proposal before scheduling any attempt.

## Scientific comparison

One public, unauthenticated Gate BTC_USDT spot order-book subscription provides the input to both branches. The qualified parser enforces venue and instrument identity, ordered update IDs, ordered book levels, positive prices and sizes, exchange time ≤ local receipt ≤ slot, freshness ≤ 2,000 ms and capture inside its original 100 ms slot. An invalid observation stays missing. The recorder enqueues each accepted or missing frame to the sole strict writer in an eight-frame FIFO. It separately offers genuine minute endpoints to the E worker through bounded nonblocking local IPC. Optional queue saturation produces an explicit drop record. The original source queue holds at most 128 messages.

**S** uses the frozen 18,001-slot clock and the complete 100 ms price path. The original five models, thresholds, entry deadline, risk veto, conservative gap treatment, first-hit exits and gross midpoint accounting remain in force. Only S can change the five disposable simulated portfolios. They start at 10,000 simulated USDT apiece. All input, decisions and accounting belong to a fresh shadow generation.

**E** requires 31 exact consecutive UTC minute midpoints in the same actual strict writer session. VOL, NET, FIX and GATE use the frozen price-only transforms. REG also requires complete L1 at the current and previous minute. An available price emission advances E's own filter, including when that minute's REG forecast lacks the necessary sizes. Missing emission minutes reset the next eligible filter update. A writer change fences the window and both state histories remain independent. Both branches share public input acceptance. A source update rejected by the parser cannot supply an artificial partial endpoint. Partial L1 dependency tests use isolated fixtures.

E can read one endpoint descriptor and append only its dedicated forecast evidence. After loading the frozen models, a kernel syscall filter denies path opens, sockets, process creation and acquisition of other write destinations. Its readiness announcement uses a separate pipe which then closes. The capture process forks before the strict SQLite writer opens. Ownership records bind the stream, writer session and independent scorer. The same-session proposal allows one writer session throughout the prospective interval. Worker loss closes the attempt.

## Evidence and budget

Each stream preserves exact records in ordered, length-limited, independently checksummed lossless chunks with an end-to-end SHA-256 close marker. The 96 MiB *uncompressed* input safeguard applies within each two-hour segment of the proposed interval. The full compressed input file is capped at 64 MiB. The optional scorer and the independent evidence sink perform their own I/O. Capture and strict execution never wait for the scorer. Broken evidence transport stops the attempt.

| Item | Proposed limit |
|---|---:|
| Compressed input, offers and execution timings | 64, 32 and 72 MiB |
| Feed events, strict compute timings, routes and E forecasts | 1, 1, 2 and 16 MiB |
| Strict SQLite main database and per-writer file limit including WAL | 192 MiB per file |
| Derived branch result database | 24 MiB |
| Entire separate public run, including its resource logs | **640 MiB** |

The fixed stream caps sum to 188 MiB. A conservative simultaneous 192 MiB each for main and WAL plus 24 MiB of derived results brings the total to 596 MiB, leaving 44 MiB for indexes, other sidecars, control records, health samples and filesystem allocation overhead. The cap applies throughout. The prior 256 MiB budget remains shared between the existing qualification artifacts and the new offline qualification. The proposed public budget is separate. At the measured operating floor, public execution requires at least **33,854,097,518 bytes free** throughout, comprising 32,914,573,422 operating bytes, 256 MiB of qualification allowance and 640 MiB proposed public allowance. A larger freshly measured operating minimum takes precedence.

## Preflight, stop and interpretation

Authenticate the plan, source bindings, original portfolio configuration, pinned interpreter and websocket dependency, prior release and model digests. Recheck production identities, journal advancement, receiver, eligibility of the disposable host, complete reserve and budgets before dispatch. Use one numerical thread, nice +19 and idle I/O. Continue independent checks for memory, PSI, I/O, swap-page changes, last production slot, updated risk status, writer identity, production missed-slot counter, clock discontinuity and capacity. A guard trip, lost strict frame, exhausted source buffer, failed evidence recording, ownership loss or bounded closure failure stops only the disposable run. A consumed attempt cannot be launched again under this plan. No production service or exchange account action forms part of the proposal.

Reconcile the raw source visible at every capture, frame digests, acknowledgements, all strict predictions, HMM transitions, account events and final checkpoint. Retain the timing of capture, strict FIFO enqueue, E dispatch, computation and per-account execution. Classify timely forecasts against the original [origin, origin + 100 ms) interval. Persist per-policy branch outcomes under stream, session and timestamp, with S risk permission kept separate. Report the full schedule and post-warm-up subset, both/S-only/E-only/neither, missing inputs, reset counts, longest unavailable run, natural REG disagreements and controlled identical-prior parity. Preserve all economics exclusively in S's journal. Additional E forecasts do not constitute trades or an estimate of profit.

On interruption, leave the durable journal and logs in place. The read-only prefix audit reports the common source/timing prefix, the independently verifiable durable model and fill states, and any suffix lacking complete independent provenance. A partial interval does not qualify as a 24-hour result. The public paper service carries on under its existing supervision. A subsequent production decision would require new evidence and approval.
