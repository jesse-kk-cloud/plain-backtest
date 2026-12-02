# AMS daily DCA four-model comparison — PyBroker replay v1

- Run ID: `ams-model-comparison-46846704952-a1`
- Runtime dependencies pinned: pandas 3.0.5, NumPy 2.4.6, lib-pybroker 1.2.12
- Frozen candidate snapshot: `20261202T080025Z` (`candidate_pending_review`)
- Data end: 2026-12-01
- VOO: $200 per trading session; QQQ: $100 per trading session
- Same external contribution schedule and budget across all models
- Cost: 5 bp per purchase, embedded in the fill price
- Cash reserve: SGOV adjusted-close total-return proxy after SGOV launch; DTB3 discount-yield/252 approximation before launch
- Execution: first available session is a warm-up contribution only; signals use completed closes and purchases occur at the next session's adjusted close proxy
- Portfolio: fractional shares, long-only, no leverage, no borrowing, no sales

## Overall results

Maximum drawdown and TWR CAGR are computed from a unitized NAV that removes external contribution effects. XIRR uses the daily external contribution schedule and terminal equity.

### VOO — 2010-09-09 to 2026-12-01

| Model | TWR CAGR | Max drawdown | XIRR | Ending equity | Ending cash |
|---|---:|---:|---:|---:|---:|
| Fixed 1x | 14.29% | -33.99% | 14.16% | $2,879,402 | $256 |
| Drawdown only | 11.25% | -25.69% | 11.68% | $2,281,887 | $281,054 |
| Legacy composite | 12.42% | -27.72% | 12.55% | $2,474,383 | $200,917 |
| Revised composite proxy | 13.48% | -30.34% | 13.34% | $2,664,869 | $83,586 |

External contributions: $816,400 per model.

### QQQ — 1999-03-10 to 2026-12-01

| Model | TWR CAGR | Max drawdown | XIRR | Ending equity | Ending cash |
|---|---:|---:|---:|---:|---:|
| Fixed 1x | 10.38% | -82.89% | 14.55% | $7,833,824 | $174 |
| Drawdown only | 9.65% | -81.62% | 14.18% | $7,307,308 | $74,005 |
| Legacy composite | 9.67% | -81.10% | 14.30% | $7,474,582 | $77,145 |
| Revised composite proxy | 10.30% | -82.98% | 14.44% | $7,677,190 | $27,226 |

External contributions: $697,600 per model.

## Accounting and execution checks

All eight symbol/model combinations passed both:
- independent reference cash/share/equity ledger reconciliation; and
- PyBroker compiled execution replay against the predeclared reference orders.

Across all daily rows, maximum absolute differences were below:
- cash: (5.6 × 10^{-10}) USD;
- shares: (9 × 10^{-11});
- equity: (6.8 × 10^{-8}) USD.

Order-side and execution-date sequences matched; order share quantities and fill prices matched exactly at the recorded precision. This validates the replay/accounting path for the supplied schedule. PyBroker replays the reference-generated orders; it does not independently generate the AMS score signals.

## Findings

1. Fixed 1x had the highest TWR CAGR and ending equity for both VOO and QQQ.
2. For VOO, the dynamic schedules reduced maximum drawdown by roughly 6–8 percentage points, but the trade-off was materially lower ending equity and substantial uninvested cash.
3. For QQQ, the dynamic schedules did not materially mitigate the 1999–2002 collapse; the revised proxy's maximum drawdown was slightly worse than fixed 1x.
4. The revised proxy still uses neutral placeholders for unavailable valuation/rates and earnings/cash-flow inputs. Its effective maximum score is 82.5, so the 5x score tier is unreachable. A separate normalization sensitivity also reduced returns without beating fixed 1x.
5. QQQ uses VIX rather than VXN; market confirmation is a SPY/QQQ SMA200 proxy, not full market breadth.

## Limitations and validation status

- Yahoo `adj_close` is a total-return price proxy, not an independently reconciled cash-dividend ledger.
- Adjusted close is an execution proxy, not an executable raw-price fill.
- SGOV/DTB3 cash yield is approximate; the DTB3 discount yield divided by 252 is not a precise investable cash return.
- Candidate source history differs materially from approved-source returns on selected dates. No supplier splicing or approved-data mutation was performed.
- Historical valuation/rates, earnings/cash-flow quality and full market breadth are not yet incorporated.
- This is an exploratory run. It has not been created through the full `start_experiment_run` lifecycle, has not passed `validate_run`, and is not a walk-forward or locked holdout validation.

**Decision:** do not promote the score weights or multipliers. Keep fixed 1x as the historical benchmark until the missing inputs, data adjustment reconciliation, formal run lifecycle and out-of-sample tests are completed.
