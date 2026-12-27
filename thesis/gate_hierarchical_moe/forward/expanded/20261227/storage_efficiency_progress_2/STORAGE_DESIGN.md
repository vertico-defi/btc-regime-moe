# Storage design work in progress

The expansion includes isolated synthetic prototypes for lossless market blocks,
integer model and account identifiers, exact-value prediction sharing,
append-only compressed log segments, and periodic checkpoint recovery from
committed ticks and decisions. The prototypes do not alter the live journal or
permit account-ledger aliasing. A separate non-authorizing estimator models
durable own-file growth, temporary peaks, unexplained net filesystem depletion,
bursts and a drain buffer; it does not replace the existing reserve or guard.

These components require connected production, interruption recovery, latency,
public-feed and storage-runway verification before any deployment. The
experimental measurements and all datasets, checkpoints, journals, account
records and archives remain local.

For future multi-market use, stream identity should include venue, instrument
and clock; quote and feature data should be shared only within matching stream
and recipe identities. Prediction sharing requires exact lineage and byte-level
equality. Account ledgers remain independent by policy and cohort. Capacity
and latency must be measured per stream rather than assuming a single-market
rate applies to every additional instrument.
