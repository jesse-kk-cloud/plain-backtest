# AMS candidate market-data audit

- Snapshot: `20261202T073503Z`
- State: `candidate_pending_review`
- Source files: Yahoo Finance via yfinance for QQQ/SPY/VOO; Cboe official daily CSV for VIX/VXN.
- All five files are retained under `data/processed/updates/ams_market_data_shadow/20261202T073503Z/`; source hashes and byte counts are in `report.json`.
- Approved data were not modified.

## Structural checks performed

| Series | Rows | Date range | Duplicate dates | Missing/nonpositive OHLC | Invalid OHLC |
|---|---:|---|---:|---:|---:|
| QQQ | 6,976 | 1999-03-10–2026-12-01 | 0 | 0 | 0 |
| SPY | 8,518 | 1993-01-29–2026-12-01 | 0 | 0 | 0 |
| VOO | 4,082 | 2010-09-09–2026-12-01 | 0 | 0 | 0 |
| VIX | 9,328 | 1990-01-02–2026-12-01 | n/a | n/a | n/a |
| VXN | 4,333 | 2009-09-14–2026-12-01 | n/a | n/a | n/a |

The candidate VOO row on 2018-11-15 is internally valid (O/H/L/C 247.0200/251.3900/245.4300/250.8500). This independently conflicts with the approved VOO row's invalid open/low ordering (218.706/222.575/218.918/222.097); no approved field or row was changed.

## Cross-source return reconciliation

Yahoo candidate Adj Close daily returns were compared with approved daily close returns over overlapping dates. This is a diagnostic only: the vendors' adjustment methodologies are not yet proven identical.

| Series | Paired returns | Median absolute difference | 95th percentile | Maximum difference | Days >10 bp |
|---|---:|---:|---:|---:|---:|
| QQQ | 6,892 | 0.0017 bp | 1.2769 bp | 531.98 bp (2000-09-22) | 198 |
| SPY | 8,434 | 0.0021 bp | 9.0799 bp | 298.29 bp (2000-04-05) | 380 |
| VOO | 3,997 | 0.0118 bp | 0.0623 bp | 61.40 bp (2016-06-28) | 10 |

Large early-history differences in QQQ/SPY and several VOO dates are material and must not be silently blended or repaired. The candidate series can be evaluated independently for exploratory research with its own frozen hashes; cross-source differences remain disclosed. Exact dividend cash-ledger reconciliation is not present.

## Decision

1. Keep the snapshot `candidate_pending_review`; do not promote or overwrite approved data.
2. Do not splice Yahoo data into approved histories.
3. If exploratory AMS testing proceeds, use one internally consistent candidate source per instrument and freeze the snapshot/hash and adjustment choice in run provenance.
4. VOO's independent 2018-11-15 OHLC supports isolating the approved anomaly at field level, but does not by itself establish the full vendor adjustment methodology.
5. This audit is not a strategy backtest and does not validate any scoring weights or investment multipliers.
