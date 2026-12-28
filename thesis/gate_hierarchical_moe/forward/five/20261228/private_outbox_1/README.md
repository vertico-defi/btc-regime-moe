# Private export outbox fixture

This isolated SQLite fixture tests crash/reopen behavior, digest-matched acknowledgements, duplicate rejection and explicit sequence gaps when a synthetic payload budget is exhausted. It neither reads a trading journal nor has a network client, credentials, endpoint, or production switch. It is not a production exporter.

The budget limits retained payload bytes only; SQLite pages, WAL and gap metadata are not bounded. Physical disk accounting, a durable production cursor, approved retention and recovery, contract compatibility, complete minute extraction, authentication, rate limiting, outage behavior and lifecycle isolation all remain unverified. No real data may be transmitted by this fixture.

The source-side transition remains disabled until a separately authenticated controller, real-service stop/rollback tests and explicit live transition approval exist. The website contract is awaited independently and does not gate local paper trading.
