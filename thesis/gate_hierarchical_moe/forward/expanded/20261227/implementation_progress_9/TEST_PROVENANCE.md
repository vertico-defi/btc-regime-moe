# Offline test provenance

`src/account.py` was copied read-only from the existing forward installation;
both copies have SHA-256
`60d339622e8e73ed50338f02234ecea3db851601668cd648e4c0b5b975830cc4`.
It supplies the isolated synthetic and pilot account state machine.

`tests/test_legacy_account.py` preserves the original forward account test body
byte-for-byte after a three-line trusted import-path bootstrap needed by Python
isolated mode. The original test file and the copied body both have SHA-256
`8b03281643c6dcc85d51550297bde1b08f9e285def86b68ce8722994373633b0`.

The other tests exercise isolated synthetic fixtures. An offline test pass is
not a public-feed pilot, an approved production roster, or a live-service
acceptance. Source-bound test receipts and their logs remain local.
