# AMS VIX + VXN integration decision — 2026-12-05

## Decision
AMS will retain VIX and VXN as separate, complementary volatility signals:
- VIX: broad US large-cap equity risk sentiment (S&P 500 options-implied volatility).
- VXN: Nasdaq-100 / technology-heavy equity risk sentiment.

The two series must not be collapsed into one raw average. Their levels, changes, percentiles, and divergence should remain separately observable. A high VXN relative to VIX is a technology-risk warning, not by itself proof of broad-market systemic stress.

## Existing data implementation verified
The current branch's `backtest/scripts/ams_market_data_shadow.py` already fetches both `VIX` and `VXN` from Cboe daily history CSV endpoints:
- `https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv`
- `https://cdn.cboe.com/api/global/us_indices/daily_prices/VXN_History.csv`

The latest pointer at review time references candidate run `20261202T080025Z`. Its prior report records VIX and VXN through 2026-12-01, both candidate-only. VXN is therefore already in the collection path; no duplicate VXN fetcher or canonical-data edit is needed.

## Quality and provenance requirements
- Keep Cboe raw payloads and normalized candidate files immutable, with source URL, retrieval timestamp, byte count, row count, date range, and SHA256.
- Validate trading-date coverage against XNYS sessions, duplicate/missing dates, non-positive or implausible values, parser schema, and source timestamps.
- Cross-check VXN independently against FRED series `VXNCLS` where coverage and publication timing permit. Treat differences in close conventions, revisions, and observation availability explicitly; do not force-match same-day values without checking timestamps.
- A missing FRED observation is not a zero and must not be forward-filled into a new trading session.
- Any mismatch remains review-only; never overwrite raw Cboe evidence or approved/canonical price data.

## Model integration boundary
Add VXN as a separate input to AMS's volatility-pulse / risk-state research alongside VIX. Before any parameter change, backtest at least:
1. VIX-only baseline;
2. VXN-only diagnostic;
3. dual-indicator rule with separately defined broad-market and Nasdaq-specific conditions.

Use chronological out-of-sample validation and compare contribution to drawdown, turnover, missed-recovery risk, and incremental deployment versus the existing VIX-only rule. Avoid optimizing thresholds on the full sample. Do not change live DCA multipliers or promote a model until the dual-signal candidate passes the existing research gates.

## Current limitation
This repository review can inspect and commit source/documentation through GitHub, but cannot execute the project Python environment or dispatch the live shadow workflow here. The existing candidate is stale through 2026-12-01; no new market data was generated in this note. FRED cross-check and strategy backtests remain pending execution in the repository runner.

## Safety
No raw source, canonical data, candidate pointer, or production model parameters were changed by this documentation update.
