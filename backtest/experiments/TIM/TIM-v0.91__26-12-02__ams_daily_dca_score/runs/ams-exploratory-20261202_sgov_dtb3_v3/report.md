# AMS daily DCA exploratory run

- Run ID: `ams-exploratory-20261202-sgov-dtb3-v3`
- Stage: exploratory; source data remain `candidate_pending_review`
- Data snapshot: `data/processed/updates/ams_market_data_shadow/20261202T080025Z`
- Period: VOO 2010-09-09–2026-12-01; QQQ 1999-03-10–2026-12-01
- Contribution budgets: VOO $200/session; QQQ $100/session; identical between strategies
- Buy cost: 5 bps; cash return: SGOV adjusted-close daily total-return proxy from 2020-06, and DTB3 annualized discount yield / 252 before SGOV launch
- Signal: previous completed close; execution proxy: next session adjusted close
- No borrowing, no leverage, no sales; unspent contributions remain in reserve

## Results

| Symbol | Strategy | External contributions | Ending equity | TWR CAGR | Max drawdown | XIRR |
|---|---|---:|---:|---:|---:|---:|
| VOO | Fixed 1x | $816,400 | $2,880,930 | 14.42% | -33.99% | 14.16% |
| VOO | AMS score/reserve | $816,400 | $2,474,637 | 12.53% | -27.72% | 12.55% |
| QQQ | Fixed 1x | $697,600 | $7,835,208 | 10.40% | -82.98% | 14.56% |
| QQQ | AMS score/reserve | $697,600 | $7,475,083 | 9.70% | -81.13% | 14.30% |

## Accounting and timing checks

- VOO: 4,082 daily rows and 4,082 orders reconciled for both strategies.
- QQQ: 6,976 daily rows and 6,976 orders reconciled for both strategies.
- Cash, shares and equity matched an independent second ledger within 1e-6.
- Every order's signal date precedes its execution date; no look-ahead violations.
- Target multiplier range observed: 0.5x–5x.

## Interpretation

The dynamic reserve rule reduced historical maximum drawdown by about 6.27 percentage points for VOO and 1.85 points for QQQ, but reduced ending equity and CAGR versus fixed 1x under the same external contribution budget. This is a trade-off, not evidence that the current scoring matrix is superior. VOO spent about $650.5k of $816.4k contributions; QQQ spent about $638.9k of $697.6k, with the remaining reserve retained as cash.

## Limitations

1. Yahoo adjusted close is a total-return price proxy, not a separately reconciled cash-dividend ledger.
2. Adjusted close is an execution proxy, not a tradable next-session fill price; actual open/close execution, spreads and slippage are not modeled.
3. The historical score omits valuation/rates, earnings/cash-flow quality and full market breadth. The macro/fundamental score is fixed at neutral 7.5/15; market confirmation uses SPY and QQQ SMA200 proxies.
4. VOO/QQQ cross-source adjustment differences remain material on selected historical dates. No supplier splicing was performed.
5. The candidate snapshot has not been promoted to approved data. This custom DCA ledger run is exploratory and has not passed the repository's formal PyBroker run-validation/promotion gate.
6. This run is not a walk-forward or locked holdout test and does not calibrate final scoring weights.

## Decision

Keep the existing production/automation multipliers unchanged. Continue with drawdown-only, legacy-score and revised-score comparisons under equal external contributions, followed by walk-forward and locked holdout validation.
