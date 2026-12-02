#!/usr/bin/env python3
"""Fetch isolated AMS market-data candidates including SGOV; never writes approved price data."""
from __future__ import annotations
import hashlib, json, os
from datetime import datetime, timezone
from pathlib import Path
import pandas as pd
import yfinance as yf
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
STAMP = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
OUT = ROOT / "data/processed/updates/ams_market_data_shadow" / STAMP
OUT.mkdir(parents=True, exist_ok=False)

def save_bytes(name: str, raw: bytes, source: str, rows: int, start: str, end: str):
    path = OUT / name
    path.write_bytes(raw)
    return {"path": str(path.relative_to(ROOT)), "sha256": hashlib.sha256(raw).hexdigest(),
            "bytes": len(raw), "rows": rows, "start": start, "end": end, "source": source}

def fetch_url(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0 AMS research data validation"})
    with urllib.request.urlopen(req, timeout=45) as response:
        return response.read()

assets = {}
for ticker in ["QQQ", "SPY", "VOO", "SGOV"]:
    frame = yf.download(ticker, period="max", auto_adjust=False, actions=True, progress=False, threads=False)
    if frame.empty:
        raise RuntimeError(f"Yahoo Finance returned no rows for {ticker}")
    if isinstance(frame.columns, pd.MultiIndex):
        frame.columns = frame.columns.get_level_values(0)
    frame = frame.reset_index()
    frame.columns = [str(c).lower().replace(" ", "_") for c in frame.columns]
    frame["date"] = pd.to_datetime(frame["date"]).dt.strftime("%Y-%m-%d")
    required = ["date", "open", "high", "low", "close", "adj_close", "volume"]
    missing = [c for c in required if c not in frame.columns]
    if missing:
        raise RuntimeError(f"{ticker} missing columns: {missing}")
    frame = frame[required].dropna(subset=["date","close","adj_close"])
    if frame["date"].duplicated().any():
        raise RuntimeError(f"{ticker} duplicate dates")
    raw = frame.to_csv(index=False, float_format="%.10g").encode()
    assets[ticker] = save_bytes(f"{ticker}.csv", raw, "Yahoo Finance chart via yfinance; candidate only",
                                len(frame), frame.date.min(), frame.date.max())

indices = {}
for ticker in ["VIX", "VXN"]:
    url = f"https://cdn.cboe.com/api/global/us_indices/daily_prices/{ticker}_History.csv"
    raw = fetch_url(url)
    frame = pd.read_csv(pd.io.common.BytesIO(raw))
    frame.columns = [str(c).strip().lower().replace(" ", "_") for c in frame.columns]
    date_col = next((c for c in frame.columns if c in ("date","trade_date")), None)
    close_col = next((c for c in frame.columns if c in ("close","close_price") or c.endswith("_close")), None)
    if not date_col or not close_col:
        raise RuntimeError(f"{ticker} unexpected Cboe schema: {list(frame.columns)}")
    frame[date_col] = pd.to_datetime(frame[date_col], errors="coerce")
    frame[close_col] = pd.to_numeric(frame[close_col], errors="coerce")
    frame = frame.dropna(subset=[date_col, close_col]).sort_values(date_col)
    if frame[date_col].duplicated().any() or (frame[close_col] <= 0).any():
        raise RuntimeError(f"{ticker} duplicate dates or nonpositive close")
    normalized = pd.DataFrame({"date": frame[date_col].dt.strftime("%Y-%m-%d"), "close": frame[close_col]})
    data = normalized.to_csv(index=False, float_format="%.10g").encode()
    indices[ticker] = save_bytes(f"{ticker}.csv", data, url, len(normalized),
                                 normalized.date.min(), normalized.date.max())

report = {
    "schema_version": 1, "status": "candidate_pending_review",
    "generated_at_utc": datetime.now(timezone.utc).isoformat(),
    "approved_data_mutated": False,
    "assets": assets, "volatility_indices": indices,
    "limitations": [
        "Yahoo Finance data are independent candidate observations, not promoted or substituted into approved history.",
        "Adjusted Close is retained separately; exact cash-dividend ledger and adjustment methodology require reconciliation.",
        "Cboe index CSVs are raw archived and normalized with source hashes; no automatic approval.",
        "VOO anomalies must be compared field-by-field; no rows or values are silently repaired."
    ]
}
content = (json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True)+"\n").encode()
(OUT/"report.json").write_bytes(content)
latest = {"run_id": STAMP, "report": str((OUT/"report.json").relative_to(ROOT)),
          "sha256": hashlib.sha256(content).hexdigest(), "status": report["status"]}
pointer = ROOT/"data/processed/updates/ams_market_data_shadow/latest.json"
pointer.parent.mkdir(parents=True, exist_ok=True)
pointer.write_text(json.dumps(latest, indent=2)+"\n", encoding="utf-8")
print(json.dumps({"run_id":STAMP,"assets":{k:(v["rows"],v["start"],v["end"]) for k,v in assets.items()},
                  "indices":{k:(v["rows"],v["start"],v["end"]) for k,v in indices.items()},
                  "approved_data_mutated":False}, indent=2))

# Trigger isolated shadow intake after workflow registration.
