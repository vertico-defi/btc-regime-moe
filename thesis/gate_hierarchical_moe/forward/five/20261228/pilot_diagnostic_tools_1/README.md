# Local pilot diagnostic tools

These read-only tools calculate aggregate reconnect and clock-availability
statistics from an authorized isolated pilot and independently check a sealed
duration amendment's source hashes, initial assessment and pre-retry event-log
prefix. They do not publish observations, place orders, control services or
authorize production. The source is shared without pilot data or receipts.

The reconnect analysis cannot infer close reasons, rejected-message counts,
CPU history or exchange failures that were not recorded. The provenance check
does not replace the required post-close pilot and recovery audit.
