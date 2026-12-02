# AMS daily DCA model comparison — exploratory v4

- Run: `ams-model-comparison-20261202-v4`
- Snapshot: `20261202T080025Z` (`candidate_pending_review`)
- Evaluation end: 2026-12-01
- Symbols: VOO and QQQ, evaluated separately
- External contribution schedule: VOO $200/session; QQQ $100/session; identical across all four models
- Cost: 5 bp per purchase
- Cash yield: SGOV adjusted-close return proxy after launch; DTB3 discount yield / 252 before SGOV launch
- Execution: signal at prior completed close, next-session adjusted close proxy
- Accounting: independent cash/share/equity ledger passed for every daily row and order (tolerance $1e-6)

## Overall results

### VOO

| Model | TWR CAGR | Max drawdown | XIRR | Ending equity | Ending cash |
|---|---:|---:|---:|---:|---:|
| Fixed 1x | 14.42% | -33.99% | 14.16% | $2,880,930 | $0 |
| Drawdown only | 11.37% | -25.71% | 11.69% | $2,283,414 | $280,798 |
| Legacy composite | 12.53% | -27.72% | 12.55% | $2,474,637 | $200,917 |
| Revised composite proxy | 13.59% | -30.34% | 13.34% | $2,664,991 | $83,586 |

All models received $816,400 of external contributions.

### QQQ

| Model | TWR CAGR | Max drawdown | XIRR | Ending equity | Ending cash |
|---|---:|---:|---:|---:|---:|
| Fixed 1x | 10.40% | -82.98% | 14.56% | $7,835,208 | $0 |
| Drawdown only | 9.68% | -81.65% | 14.18% | $7,307,779 | $74,005 |
| Legacy composite | 9.70% | -81.13% | 14.30% | $7,475,083 | $77,145 |
| Revised composite proxy | 10.33% | -82.98% | 14.45% | $7,677,393 | $27,226 |

All models received $697,600 of external contributions.

## Fixed 1x versus revised proxy by period

CAGR is calculated from the unitized NAV within each calendar block. Segment drawdown is measured from the first NAV observation in that block.

| Symbol | Period | Fixed 1x CAGR / MDD | Revised proxy CAGR / MDD |
|---|---|---:|---:|
| VOO | 2010–2014 | 17.75% / -18.78% | 16.75% / -16.13% |
| VOO | 2015–2019 | 11.68% / -19.48% | 10.44% / -17.01% |
| VOO | 2020–2024 | 14.31% / -33.99% | 13.88% / -30.34% |
| VOO | 2025–2026 | 14.28% / -18.69% | 14.00% / -18.09% |
| QQQ | 1999–2004 | -4.04% / -82.98% | -4.02% / -82.98% |
| QQQ | 2005–2009 | 3.36% / -53.41% | 3.50% / -53.05% |
| QQQ | 2010–2014 | 18.75% / -16.10% | 18.63% / -15.96% |
| QQQ | 2015–2019 | 16.72% / -22.80% | 16.37% / -22.25% |
| QQQ | 2020–2024 | 19.53% / -35.12% | 19.41% / -34.82% |
| QQQ | 2025–2026 | 15.83% / -22.77% | 15.81% / -22.69% |

## Interpretation — not a parameter recommendation

1. In this full-history comparison, fixed 1x has the highest ending equity and TWR CAGR for both symbols.
2. VOO dynamic models reduce drawdown but leave substantial cash uninvested; the lower risk came with a meaningful return/ending-equity trade-off.
3. QQQ dynamic models do not materially reduce the extreme 1999–2002 drawdown; the revised proxy's full-history MDD equals fixed 1x.
4. The revised proxy is not the complete 35/15/15/15/20 model: historical valuation/rate and earnings/cash-flow inputs are unavailable and were replaced with fixed neutral values. That makes the score's effective maximum only 82.5, so the 85–100 score band (5x) is unreachable. This is a scoring-design defect to fix before further calibration.
5. VXN is present in the frozen snapshot but was not used; QQQ currently uses VIX. The market confirmation input is only SPY/QQQ versus SMA200, not market breadth.
6. The score thresholds and multiplier map were not optimized in this run. This is a diagnostic comparison, not a walk-forward or locked holdout test.

## Validation boundary

This output is an exploratory custom cash/share ledger run, not a formal PyBroker run created by `scripts.start_experiment_run`. The independent ledger reconciliation passed, but the repository's formal `validate_run`, PyBroker/reference cross-check, full engineering tests, walk-forward validation, and locked test have not been completed. The candidate data remain unapproved, adjusted-close cash-dividend accounting is not independently reconciled, and adjusted-close execution is only a proxy.

Do not promote these metrics or parameters to a live-investment rule. Keep the run and data labelled exploratory.
