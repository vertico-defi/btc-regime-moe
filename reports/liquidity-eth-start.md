# Depth and ETH study: initial data checks

This is a development study; the registered confirmation candidate and its frozen checkpoints are separate. No model comparison has been completed.

The local inventory found no Gate ETH/USDT raw trade archive and no `add_book_walk_features.py`. The verified public Gate ETH archive download runs one file at a time with a 32 KiB/s limit so the 100-ms backfill has priority. The October 2024 archive is 49,507,043 bytes. The archive's side convention has not yet been checked against independent overlapping ETH executions, so no taker-direction interpretation is asserted.

A consequential limitation is that the top 20 levels rarely reach beyond five basis points from the best quote. On each fold's valid training books the percentages below show full-band coverage (bid/ask). Order sizes are the arithmetic mean of the two training medians of **observed top-20 USDT depth inside the band**. Since almost all books do not cover the whole band, those sizes are truncated-input estimates, not verified full-band medians. Insufficient depth to execute each fixed size is separately flagged in the derived data. No unobserved levels are imputed.

| Evaluation quarter starts | Gate size USDT | Gate band coverage bid / ask | OKX size USDT | OKX band coverage bid / ask |
|---|---:|---:|---:|---:|
| 2025-07-01 | 955,256.34 | 0.266% / 0.280% | 148,607.18 | 0.010% / 0.010% |
| 2025-10-01 | 1,135,484.66 | 0.198% / 0.207% | 156,384.60 | 0.007% / 0.007% |
| 2026-01-01 | 1,309,894.18 | 0.176% / 0.181% | 154,091.90 | 0.013% / 0.012% |
| 2026-04-01 | 1,233,987.50 | 0.187% / 0.196% | 148,669.03 | 0.011% / 0.011% |

A real Gate ask example uses the first fold's training-only size. At decision **2024-10-01 00:02:00 UTC**, the book timestamp was **00:01:59.900 UTC** and best ask was 63,404.9 USDT. Buying 955,256.3422055 USDT uses the first 19 levels for 888,530.254696 USDT and then **1.05220636485 BTC of the 2.77144 BTC available at level 20**, priced at 63,415.4. The volume-weighted price is 63,412.15611253, giving ask cost 1.144409 bps. This is a book-walk calculation, not a claim that an actual order executed.

Preliminary fold-level artifacts and per-book observations remain local under `runs/liquidity_eth`. The calendar, cutoff, side-convention and full-band limitations are fixed in the [development protocol](liquidity-eth-protocol.md).
