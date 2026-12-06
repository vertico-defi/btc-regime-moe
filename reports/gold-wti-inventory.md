# Candidate gold and WTI data for a later study

No gold or WTI data were found in the local `data/` inventory. University subscriptions have not been verified.

| Instrument | Candidate source | Available resolution and span | Sessions and limitations |
|---|---|---|---|
| XAU/USD spot gold, broker quotes | [Dukascopy history via dukascopy-tools](https://github.com/knusul/dukascopy-tools) | Provider-tool inventory lists tick and minute data from May 2003; end-date and completeness must be verified for the study. | Weekday market with closures, not a 24/7 BTC instrument. Require source timestamps, source-age features, exchange-local DST handling, and session-matched BTC origins. |
| WTI light crude broker CFD | [Dukascopy WTI data inventory](https://www.tickdatasuite.com/tick-data-suite/data-sources/symbol/wti-crude-oil) | Lists Dukascopy WTICMDUSD ticks beginning 2011; availability, end date and continuity need direct verification. | Broker CFD, not front-month exchange futures. Dukascopy lists light sweet crude's session as 18:00–17:00 America/New_York; weekend/holiday and DST handling must be checked in the actual feed. [Session table](https://wiki.dukascopy.com/en/page/preview/?url=/development/data-export/trading-sessions). |

[EV Trading Labs](https://evtradinglabs.com/data) additionally advertises WTI OHLCV from 2013–2026 in one-minute and coarser bars; the one-minute data and current year require a free account. These are candidate sources, not verified downloads or proof of university access. For 30-second decisions, one-minute bar close times must not be used before publication, and asynchronous quotes need an explicit freshness rule and a same-origin comparison. Historical feed timestamps do not establish local receipt latency.
