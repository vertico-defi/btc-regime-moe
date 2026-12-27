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
