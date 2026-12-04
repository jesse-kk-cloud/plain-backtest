# AMS data monitoring log — 2026-12-04

## Scope
Read-only review of `jesse-kk-cloud/plain-backtest`, branch `ams-backtest-research`, at head `283b33739b186606416b74b788130c7a0ebc36cc`. Read the repository `.agents/skills/data-update/SKILL.md`, README, AGENTS, data-update registry, AMS shadow workflow and fetch script, latest candidate pointer/report, XNYS calendar, and canonical quality report. No daily report was sent.

## Session determination
- Monitoring timestamp: 2026-12-04 08:47 Asia/Shanghai.
- Latest completed XNYS regular session: 2026-12-03 (Thursday), 14:30–21:00 UTC in the repository calendar. The calendar also lists 2026-12-04 as a future session; it had not yet opened at monitoring time.
- NYSE 2026 holiday calendar does not list Dec 3 as a holiday. Public historical pages showed Dec 3 observations for VOO/QQQ and VIX, but several pages were captured intraday and are not accepted as final close evidence. No candidate values were copied from those pages.

## Snapshot and source evidence
- Latest AMS shadow pointer remains `20261202T080025Z`, status `candidate_pending_review`.
- Candidate report SHA256: `671c13eb493b261584864a5d115533c68c7f17e6a866c04dc6db67b642091691`.
- Candidate data end dates: QQQ/SPY/VOO/SGOV 2026-12-01; VIX/VXN 2026-12-01; DTB3 2026-11-30.
- Existing SHA256 evidence: QQQ `825c927e08027c7ccec022559e84cf1dd0869ce069c51c0780211cac574a6553`; VOO `f39dbe108c7b3ed4dc3c09c091ec80f64ab03087049823c9921d02eaa82c118a`; SPY `c96c5ff2a068c53b346ee332daec8aad20bbb8890149d765e07b1cdca1b8a7e8`; VIX `58a1de3165dbb4a581f6922352d48fc9afbf885de20929acd4bc4bf1efd6c2bb`; VXN `6624a480a3b664750121fb552bc2882df15b7df97942edd59afa85fba32d6318`.
- Sources recorded by the candidate: Yahoo Finance chart via yfinance for QQQ/SPY/VOO/SGOV; Cboe daily CSV for VIX/VXN; FRED DTB3. DTB3 is a 3-month bill series, not DGS10.

## Workflow and capability review
- `.github/workflows/ams-market-data-shadow.yml` is active and supports manual `workflow_dispatch` plus path-filtered push. It has no `schedule` trigger.
- The workflow executes `backtest/scripts/ams_market_data_shadow.py`, which writes isolated candidate files and a latest pointer; it does not write approved/canonical prices.
- That script currently fetches only QQQ, SPY, VOO, SGOV, VIX, VXN and DTB3. It does not fetch SMH, S&P 500/Nasdaq Composite/SOX index series, or DGS10. It retains Yahoo Adj Close and actions but does not independently reconcile cash dividends.
- Registry `data/data_update_registry.json`: `production_writes_enabled=false`, scheduler `installed=false`, benchmark ETF shadow update `not_implemented`, shadow update disabled. These controls remain unchanged.
- The Skill's CLI route (`data_update.py status`, `check`, and its SP500-current-member `shadow-update`) is not interchangeable with the dedicated AMS ETF/index script. The GitHub connector available in this run can inspect and commit files but cannot execute the repository Python CLI or dispatch a workflow. Therefore no CLI check or live candidate intake is claimed.

## Quality and blockers
- The frozen candidate's structural audit had zero duplicate dates, missing/nonpositive OHLC, and invalid OHLC for QQQ/SPY/VOO/SGOV through 2026-12-01 only. It does not cover the newly completed 2026-12-03 session.
- Existing cross-source adjusted-return tails remain material: QQQ 531.98 bp, SPY 298.29 bp, VOO 61.40 bp; do not splice sources.
- Canonical VOO remains `quality_failed` due to invalid OHLC on 2018-11-15 (open 218.706 below low 218.918); no repair or promotion.
- Canonical report is dated 2026-08-16 and is not a fresh run-time check.
- No new candidate was generated. Corporate-action adjustments, timestamp alignment, gaps/duplicates/outliers and independent source differences for 2026-12-03 remain unverified.

## Decision and safety
A new completed trading session exists, so this is not a no-trading-day skip. However, no isolated update was run because the available connector cannot execute the project's prescribed CLI or dispatch the repository workflow. No external ad-hoc prices were injected; no candidate or canonical file was modified; no data were used for backtests or model upgrades. Next step is to run the dedicated AMS shadow workflow in GitHub Actions (or execute its exact script in the repository environment), then extend source coverage to SMH, benchmark indices and DGS10 and independently pass all quality gates before research use.
