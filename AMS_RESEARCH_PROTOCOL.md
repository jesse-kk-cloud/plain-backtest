# AMS DCA Model — Research Protocol (Exploratory)

Status: exploratory / not validated. This file defines the study; it does not claim any backtest has run.

## Research question
Does a rules-based, bounded 0.5x–5.0x daily contribution schedule improve risk-adjusted outcomes versus fixed 1.0x contributions, under equal cumulative external-contribution budgets?

## Instruments and data eligibility
- QQQ: approved daily adjusted-price history; use as QQQ proxy only.
- SPY: approved daily adjusted-price history; use as S&P 500 market-confirmation proxy only. Never relabel SPY results as VOO.
- VOO: historical file is quality_failed/provisional because at least one OHLC field anomaly is quarantined and adjusted-close total-return basis requires independent verification. Do not use for locked validation until resolved.
- VIX: acquire official Cboe daily history into isolated candidate/shadow storage; preserve source URL, retrieval timestamp, raw bytes and SHA-256.
- VXN: acquire and independently verify an authoritative daily series before using it in QQQ signals.
- Do not combine price-return, split-adjusted and dividend-adjusted series without an explicit basis reconciliation.

## Strategies to compare
A. Fixed 1.0x daily contribution.
B. Price-drawdown-only ladder.
C. Existing composite score (legacy weights): trend 25, peak drawdown 25, VIX 20, market confirmation 15, macro/fundamental quality 15.
D. Candidate composite: trend plus drawdown 35, volatility/panic 15, breadth confirmation 15, valuation/rates 15, earnings/fundamental quality 20.

For each ticker, score and size independently. VOO and QQQ base daily contributions are respectively USD 200 and USD 100, with a hard 5.0x cap. No SMH auto-allocation. A single final blended recommendation is required; do not add two strategy allocations together.

## Execution and accounting
- Signals use information available at the close of session t; trades/contributions execute no earlier than session t+1.
- Use adjusted prices appropriate to a documented total-return basis; account for distributions, cash yield, fees and slippage where data permits.
- Compare on equal cumulative external-contribution budgets. Report any residual cash and contribution timing explicitly.
- No look-ahead, survivorship leakage, or use of current index constituents as historical constituents.
- Preserve original rows and field-level anomaly quarantine; do not silently delete dates or repair values.

## Required strategy metrics
XIRR/CAGR, terminal account value, maximum drawdown, volatility, Sharpe and Sortino, cumulative external contributions, idle cash and cash yield, turnover/trade count, contribution-multiplier distribution, transaction costs and drawdown duration.

## Validation design
- Minimum 10 years of daily history where eligible; otherwise disclose the shorter period and its limitations.
- Rolling walk-forward: 5–7 years training, 1–2 years validation, followed by a fully untouched locked test segment.
- Sensitivity tests: start-date shifts, transaction-cost assumptions, cash-yield assumptions, parameter-neighbourhood stability and market-regime splits.
- Pre-register bounded grids: SMA 150/180/200/220/250; peak drawdown thresholds 5/10/15/20/25/30%; VIX thresholds 18/20/22/25/30/35; limited weight variants. Avoid unbounded optimisation.
- Select for out-of-sample risk-adjusted robustness, controlled drawdown, smooth neighbouring-parameter behaviour and low unnecessary switching—not in-sample maximum return.
- Promote no parameter set unless all repository validation gates pass. Otherwise retain status as exploratory / parameter calibration pending.

## Known blockers
1. VOO series needs field-level anomaly review and independent adjusted-close basis verification.
2. Official VIX and verified VXN histories must be imported and quality checked.
3. The repository's formal experiment/run interfaces and independent ledger must be used; the standalone quickstart example is not this study.
4. No performance result or optimal parameter is asserted until immutable runs, independent-ledger cross-checks, walk-forward and locked-test evidence exist.

## Architecture decision — 2026-12-02 (approved research direction; not a validated result)

The production-facing research baseline is the simpler original signal family, with explicit separation of signal roles:

1. **Core sizing signals:** instrument-specific drawdown from its trailing 52-week high and price position relative to its 200-trading-day simple moving average. These determine the primary contribution opportunity.
2. **Volatility modifier:** VIX is a market-wide fear/stress modifier for VOO; VXN is the Nasdaq-100 volatility counterpart for QQQ once its history and basis are independently verified. Volatility must not independently force a high multiplier.
3. **Market confirmation:** breadth/participation evidence is a confirmation layer, not a standalone trigger. Where full historical breadth is unavailable, any proxy (for example SPY/QQQ trend confirmation) must be explicitly labelled as a proxy and tested separately.
4. **Risk gates:** macro/financial-condition and issuer/index-fundamental deterioration can cap or pause multiplier increases. Missing historical fundamentals must not be filled with invented neutral scores.
5. **Five-dimensional 100-point matrix:** retain as a challenger/candidate only. It does not replace the baseline until it passes data-quality gates, equal-budget comparison, rolling walk-forward, locked holdout, and parameter-neighbourhood robustness checks.

The comparison set must therefore include, at minimum: fixed 1.0x; the original drawdown + SMA200 + volatility-modifier model; a drawdown-only ladder; and the five-dimensional challenger. VOO and QQQ are calibrated independently. Every recommendation is a single blended multiplier from 0.5x to 5.0x; no parallel strategy allocations are added together. Existing historical runs remain labelled according to the model and data definition actually used; this decision must not be retroactively applied to or used to relabel prior results.

This decision changes the research hierarchy only. It does not establish that the original model is statistically superior, does not approve candidate market data, and does not promote any parameter set to production.
