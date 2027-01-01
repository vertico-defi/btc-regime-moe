# Five-portfolio paper trading continuity

This release separates the bounded public top-of-book recorder from the enrolled paper-account writer. An independent process owns each ledger. The original model inputs, parameters, probability transformations, admission deadline and paper accounting conventions are preserved.

Each 100 ms slot distinguishes a sampled genuine quote, a feature-only causal carry within the original two-second freshness limit, and missing input. The writer retains source timestamps and skips an isolated missing interior observation only when its adjacent observations share a capture epoch and the frozen model needs no intermediate price. A missing required endpoint still prevents inference. A carried price cannot create a fill or a barrier crossing. The original strict eligibility diagnostic is retained.

With sufficient disk, low pressure and no new swap activity, the recorder can continue publishing under a bounded minor memory dip while vetoing paper entries. Below the 3.75 GiB publication floor, a brief low-pressure excursion can retain the public connection with zero durable publication for up to ten seconds. Critical memory, sustained shortage and pressure or ownership failures still terminate safely. Rejoining requires a new epoch and a fresh post-resumption quote. Entry restrictions last through at least three healthy readings spanning six seconds. Existing positions retain conservative gap handling.

The connected disposable rehearsal used the production service adapters and authenticated parent/child channel. It verified two publication holds, causal resumption, admission hold and release, clean hard drain, and reopening the same disposable five-account ledger under the previous version. The tests directory includes regression coverage for pressure, continuity, admission, recovery classification and duplicate dispatch. Scientific module imports in the admission tests require the verified project checkout.

The private host keeps the original journals, positions, individual decisions, market data and authorization receipts. EXPORT.json records the source and export hashes for the published code.
