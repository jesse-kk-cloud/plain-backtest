# AMS candidate data audit — snapshot 20261202T080025Z

## Frozen snapshot

- Snapshot ID: `20261202T080025Z`
- Status: `candidate_pending_review`
- Generated: `2026-12-02T08:00:27.910863+00:00`
- Candidate only; `approved_data_mutated=false`.
- Hashes, byte counts, row counts, source URLs, and date ranges are recorded in the snapshot's `report.json`.
- Yahoo Finance via yfinance: QQQ, SPY, VOO, SGOV. Cboe official CSV: VIX, VXN. FRED: DTB3.

## Structural audit

| Series | Rows | Date range | Duplicate dates | Missing/nonpositive OHLC | Invalid OHLC |
|---|---:|---|---:|---:|---:|
| QQQ | 6,976 | 1999-03-10–2026-12-01 | 0 | 0 | 0 |
| SPY | 8,518 | 1993-01-29–2026-12-01 | 0 | 0 | 0 |
| VOO | 4,082 | 2010-09-09–2026-12-01 | 0 | 0 | 0 |
| VIX | 9,328 | 1990-01-02–2026-12-01 | n/a | n/a | n/a |
| VXN | 4,333 | 2009-09-14–2026-12-01 | n/a | n/a | n/a |
| SGOV | 1,635 | 2020-06-01–2026-12-01 | 0 | 0 | 0 |
| DTB3 | 18,218 | 1954-01-04–2026-11-30 | n/a | n/a | n/a |

All three equity candidate files pass basic duplicate-date, positive finite OHLC, and OHLC ordering checks.

VOO candidate 2018-11-15 is internally consistent: O/H/L/C = 247.0200/251.3900/245.4300/250.8500. It does not match the previously flagged approved VOO row. This supports a field-level review of the approved anomaly; it does not authorize replacing or repairing the approved row.

## Cross-source daily-return reconciliation

Candidate Yahoo `adj_close` returns were compared with the repository's approved `close` returns over overlapping sessions. This is a diagnostic, not proof that either vendor's adjustment basis is a perfect cash-dividend total-return ledger.

| Series | Paired returns | Median absolute difference | 95th percentile | Maximum difference | Days >10 bp |
|---|---:|---:|---:|---:|---:|
| QQQ | 6,892 | 0.0017 bp | 1.2754 bp | 531.98 bp (2000-09-22) | 198 |
| SPY | 8,434 | 0.0021 bp | 9.0846 bp | 298.29 bp (2000-04-05) | 379 |
| VOO | 3,996 | 0.0119 bp | 0.0625 bp | 61.40 bp (2016-06-28) | 10 |

The large QQQ/SPY early-history differences and isolated VOO differences are material. Do not splice the two suppliers, overwrite approved files, or silently adjust observations. The candidate source can only support separately labelled exploratory analysis with frozen hashes and disclosed adjustment ambiguity.

## Use in the existing exploratory model comparison

The run `ams-model-comparison-20261202-v4` references this exact snapshot ID and all seven matching file hashes. It used:
- `adj_close` as a total-return price proxy, without an independently reconciled dividend cash ledger;
- next-session adjusted close as an execution proxy, not an executable raw-price fill;
- SGOV adjusted-close returns after launch and DTB3 discount-yield/252 as a pre-launch cash-yield approximation;
- 5 bp buy cost;
- SPY/QQQ SMA200 as a market-confirmation proxy, not full breadth;
- neutral fixed scores for unavailable historical valuation/rates and earnings/cash-flow quality.

Therefore its accounting reconciliation is useful exploratory evidence, but it is not an approved-data formal run, a fully specified five-factor historical test, or a sample-out-of-sample validation.

## Decision

1. Keep this snapshot `candidate_pending_review`.
2. Do not promote it to approved or splice it into approved history.
3. Keep the existing AMS v4 comparison labelled exploratory.
4. Before parameter calibration, resolve/quantify adjustment-source differences, verify cash-yield assumptions, and add missing valuation, earnings/cash-flow and breadth inputs or explicitly freeze a proxy-only model definition.
5. Run rolling walk-forward and a locked holdout only after the data/score definitions and execution convention are frozen.
