# AMS VIX/VXN percentile DCA comparison — ams-vix-vxn-percentile-46851636872-a1

- Experiment: ams_daily_dca_vix_vxn_percentile_v1
- Frozen snapshot: 20261202T080025Z (candidate_pending_review), data through 2026-12-01
- Contribution budget: VOO 200.0 USD/session; QQQ 100.0 USD/session; identical across models
- Cost: 5 bp per buy; cash reserve earns the documented SGOV/DTB3 proxy
- First session is a warm-up contribution only; subsequent signals execute on the next session's adjusted-close proxy
- Fractional shares, long-only, no leverage, no borrowing; unused contributions remain in cash

## Historical results

### VOO

| Model | TWR CAGR | Max drawdown | XIRR | Ending equity | Ending cash | PyBroker replay |
|---|---:|---:|---:|---:|---:|---|
| Fixed 1x | 14.29% | -33.99% | 14.16% | USD 2,879,402 | USD 256 | passed |
| Drawdown only | 11.25% | -25.69% | 11.68% | USD 2,281,887 | USD 281,054 | passed |
| Legacy composite | 12.72% | -27.71% | 12.54% | USD 2,471,550 | USD 200,917 | passed |
| Revised composite (neutral placeholders) | 13.40% | -30.33% | 13.31% | USD 2,657,757 | USD 83,586 | passed |
| VIX/VXN percentile normalized | 12.57% | -28.83% | 12.79% | USD 2,529,757 | USD 158,826 | passed |

### QQQ

| Model | TWR CAGR | Max drawdown | XIRR | Ending equity | Ending cash | PyBroker replay |
|---|---:|---:|---:|---:|---:|---|
| Fixed 1x | 10.38% | -82.89% | 14.55% | USD 7,833,824 | USD 174 | passed |
| Drawdown only | 9.65% | -81.62% | 14.18% | USD 7,307,308 | USD 74,005 | passed |
| Legacy composite | 10.25% | -82.55% | 14.32% | USD 7,497,546 | USD 77,145 | passed |
| Revised composite (neutral placeholders) | 10.33% | -82.98% | 14.45% | USD 7,677,396 | USD 27,226 | passed |
| VIX/VXN percentile normalized | 10.21% | -82.40% | 14.28% | USD 7,441,950 | USD 51,788 | passed |

## Reconciliation and limitations

- Each model/symbol combination is checked against an independent cash/share/equity ledger and a PyBroker replay of the reference-generated orders.
- PyBroker validates order execution and account-state reconciliation; it does not independently generate the AMS score signals.
- Yahoo adjusted close is a total-return price proxy, not a fully reconciled dividend cash ledger; adjusted-close fills are not executable raw-price fills.
- Cash yield uses SGOV adjusted-close returns after its launch and DTB3/252 before then; this is approximate.
- VOO uses VIX percentile; QQQ uses VXN percentile after a full 252-session VXN history is available and VIX percentile before then.
- Historical valuation/rates, earnings/cash-flow quality and full market breadth are not yet incorporated.
- Historical windows already viewed in earlier reports are not an untouched locked holdout. A predeclared retrospective walk-forward is diagnostic only; future data after 2026-12-01 are reserved for prospective paper testing.
- This is an exploratory candidate-data run, not a formal start_experiment_run/validate_run promotion. Do not treat the score weights as a live investment rule.
