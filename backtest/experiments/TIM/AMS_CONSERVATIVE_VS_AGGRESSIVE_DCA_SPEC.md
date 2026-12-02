# AMS conservative vs moderately aggressive DCA model comparison

Status: proposed experiment specification; not a live rule and not yet backtested.
Branch: `ams-backtest-research`
Baseline snapshot: `20261202T080025Z` (candidate data, through 2026-12-01).

## Objective

Compare the current conservative candidate (A) with a moderately aggressive candidate (B) for VOO and QQQ independently. Preserve the existing fixed-1x, drawdown-only, legacy-composite, and revised VIX/VXN-percentile models as controls. Do not promote either candidate based on full-history performance alone.

## Shared execution and budget rules

- VOO contribution: USD 200 per US trading session; QQQ: USD 100.
- Same contribution schedule and cumulative external budget for every model.
- Fractional shares, long-only, no borrowing, no leverage, no sales.
- Unspent contribution remains in cash; target purchase is capped by available reserve.
- Signal calculated after a completed close and applied no earlier than the next session.
- Maximum target spend: 5x daily base. Transaction-cost and cash-yield assumptions must match the frozen control run.
- Separate VOO and QQQ signal calibration; do not transfer thresholds between them.

## Candidate A — conservative control

Use the existing `revised_volatility_percentile_proxy` definition and its current multiplier map from experiment v0.92. This is a control candidate only; its unavailable valuation, earnings/cash-flow and full breadth inputs must not be represented as observed historical data.

## Candidate B — moderately aggressive hypothesis

The intent is to let drawdown initiate staged buying earlier, without requiring a close below SMA200 before any multiplier increase.

Predeclared drawdown ladder, measured from rolling 252-session adjusted-close high:

| Target floor | VOO drawdown | QQQ drawdown |
|---|---:|---:|
| 1.0x | less than 5% | less than 8% |
| 1.5x | 5% to less than 10% | 8% to less than 12% |
| 2.0x | 10% to less than 15% | 12% to less than 18% |
| 3.0x | 15% to less than 20% | 18% to less than 25% |
| 4.0x | 20% to less than 25% | 25% to less than 35% |
| 5.0x | 25% or more | 35% or more |

Trend and volatility modifiers:

- SMA200 is a confirmation/modifier, not a hard gate. A drawdown-ladder floor remains eligible while price is above SMA200.
- If price is below SMA200, do not automatically add another full multiplier tier; use it only as confirmation that the drawdown floor may be retained.
- If price is above SMA200 and drawdown is in the 1.5x–3x bands, cap B at 2x until the drawdown reaches the next band. This prevents a shallow pullback in an uptrend from causing aggressive spending.
- VOO uses VIX rolling 252-session percentile; QQQ uses VXN when a full 252-session history is available, otherwise VIX percentile. High volatility alone must not trigger a higher tier.
- Volatility risk cap: at percentile >=95, cap target at 3x unless drawdown is >=20% for VOO or >=25% for QQQ; in those deeper drawdowns cap at 4x. The 5x tier remains reserved for the deepest drawdown band and requires volatility percentile below 95. This is an explicit risk-control hypothesis, not a macro risk assessment.
- Missing indicator values use documented neutral handling; no look-ahead or forward-filled future observations.

## Required comparisons and reporting

For each ticker compare fixed 1x, drawdown-only, legacy composite, revised volatility-percentile conservative A, and moderately aggressive B. Report:

- TWR CAGR, XIRR, ending equity, ending cash, total external contributions.
- Maximum drawdown, annualized volatility, Sharpe/Sortino where available.
- Mean and median target multiple; frequency of 0.5x/1x/1.5x/2x/3x/4x/5x; cash-reserve days and cash balance.
- Buy count, fees, and performance by predeclared market regimes/windows.
- Same-budget results as primary comparison; clearly separate any test with differing actual purchase amounts.
- Independent cash/share/equity ledger reconciliation and PyBroker replay for every model.
- Retrospective walk-forward diagnostics labelled as such. They are not an untouched locked holdout.

## Acceptance and interpretation

B is not preferred merely because it buys more or has higher ending equity. It should improve risk-adjusted outcomes and/or capture drawdowns more effectively without materially worsening account drawdown, cash exhaustion, or robustness across windows. If it fails those checks, retain A or fixed 1x as benchmark. Do not call either version optimal until data QA, dividend/cash-yield reconciliation, and prospective paper validation are complete.

## Data and research limitations carried forward

The 20261202 snapshot is marked `candidate_pending_review`. Yahoo adjusted close is a total-return proxy, not an independently reconciled dividend cash ledger; next-session adjusted close is not an executable raw-price fill; SGOV/DTB3 cash yield is approximate; cross-source adjustment differences remain; historical valuation/rates, earnings/cash-flow quality and full market breadth are unavailable. These limitations must remain visible in every report. Future observations after 2026-12-01 are reserved for prospective paper validation and must not be used to tune this experiment.
