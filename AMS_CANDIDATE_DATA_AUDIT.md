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

## 2026-12-02 follow-up: cash proxy and exploratory DCA

A later candidate snapshot `20261202T080025Z` added:

| Series | Rows | Date range | Use |
|---|---:|---|---|
| SGOV | 1,635 | 2020-06-01–2026-12-01 | Candidate daily cash total-return proxy after launch |
| DTB3 | 18,218 | 1954-01-04–2026-11-30 | FRED 3-month Treasury bill discount-rate proxy before SGOV launch |

The frozen exploratory AMS run is `TIM-v0.91`, run `ams-exploratory-20261202-sgov-dtb3-v3`. It compares fixed 1x daily contributions against a reserve-funded score schedule under identical external contributions and 5 bps buy costs. VOO: fixed $2,880,930 ending equity, 14.42% TWR CAGR, -33.99% max drawdown; score/reserve $2,474,637, 12.53%, -27.72%. QQQ: fixed $7,835,208, 10.40%, -82.98%; score/reserve $7,475,083, 9.70%, -81.13%. Both strategy ledgers reconciled daily within 1e-6; no look-ahead dates were detected.

Cash proxy limitations: SGOV adjusted-close returns are used from June 2020; before that, DTB3's annualized discount yield divided by 252 approximates daily reserve interest. This is not an exact investable SGOV history nor an exact cash yield ledger. Candidate source hashes are frozen in the run provenance. The results remain exploratory; no approval or parameter promotion is implied.
