from __future__ import annotations
import csv, hashlib, json, math, os
from pathlib import Path
from datetime import datetime, timezone
import sys
import importlib.metadata as metadata
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"backtest"))
from quantkit.stochrsi_scaled_pools import ScaledPoolResult, run_compiled_pybroker, compiled_daily_state
DEFAULT_EXPERIMENT_PATH="backtest/experiments/TIM/TIM-v0.91__26-12-02__ams_daily_dca_score"
EXP_DIR=(ROOT/os.environ.get("AMS_EXPERIMENT_PATH",DEFAULT_EXPERIMENT_PATH)).resolve()
CONFIG=json.loads((EXP_DIR/"experiment.json").read_text())
PARAMS=CONFIG["parameters"]
SNAP=ROOT/CONFIG["data_policy"]["snapshot"]
SNAPSHOT_RUN_ID=CONFIG["data_policy"]["snapshot_run_id"]
EXPECTED_SOURCE_HASHES=CONFIG["data_policy"]["source_hashes"]
RUN_ID=os.environ.get("AMS_RUN_ID") or f"ams-model-comparison-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
OUT=EXP_DIR/"runs"/RUN_ID
OUT.mkdir(parents=True,exist_ok=True)
BASES={key:float(value) for key,value in PARAMS["base_daily_contribution"].items()}
COST=float(PARAMS["cost_bps_per_side"])/10000.0
SMA_WINDOW=int(PARAMS["trend_window"])
DRAWDOWN_WINDOW=int(PARAMS.get("drawdown_window",252))
VIX_THRESHOLDS=[float(x) for x in PARAMS["vix_thresholds"]]
DRAWDOWN_THRESHOLDS=[float(x) for x in PARAMS["drawdown_thresholds"]]
TREND_THRESHOLDS=[float(x) for x in PARAMS.get("trend_deviation_thresholds",[0.05,0.0,-0.05,-0.10])]
TREND_POINTS=[float(x) for x in PARAMS.get("trend_score_points",[0,5,12,18,25])]
MULTIPLIER_MAP=PARAMS["multiplier_map"]
VOL_LOOKBACK=int(PARAMS.get("volatility_percentile_lookback",252))
VOL_MIN_PERIODS=int(PARAMS.get("volatility_percentile_min_periods",252))
VOL_PERCENTILE_THRESHOLDS=[float(x)/100.0 for x in PARAMS.get("volatility_percentile_thresholds",[50,70,85,95])]
TREND_MISSING_SCORE=float(PARAMS.get("trend_missing_score",12))
MARKET_MISSING_SCORE=float(PARAMS.get("market_confirmation_missing_score",7.5))

def sha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""): h.update(b)
    return h.hexdigest()

def read(name):
    d=pd.read_csv(SNAP/f"{name}.csv",parse_dates=["date"])
    d=d.sort_values("date").drop_duplicates("date").set_index("date")
    return d

def trend_score(dev):
    if not np.isfinite(dev): return 0
    for index, threshold in enumerate(TREND_THRESHOLDS):
        if dev > threshold: return TREND_POINTS[index]
    return TREND_POINTS[-1]

def dd_score(dd):
    x=-dd*100
    for index, threshold in enumerate(DRAWDOWN_THRESHOLDS):
        if x < threshold: return index*5
    return len(DRAWDOWN_THRESHOLDS)*5

def vix_score(v):
    for index, threshold in enumerate(VIX_THRESHOLDS):
        if v < threshold: return index*5
    return len(VIX_THRESHOLDS)*5

def volatility_percentile_score(percentile):
    if not np.isfinite(percentile): return 0
    for index, threshold in enumerate(VOL_PERCENTILE_THRESHOLDS):
        if percentile < threshold: return index*5
    return len(VOL_PERCENTILE_THRESHOLDS)*5

def rolling_percentile(series):
    return series.rolling(VOL_LOOKBACK,min_periods=VOL_MIN_PERIODS).apply(
        lambda values: float(np.count_nonzero(values <= values[-1]))/len(values),
        raw=True
    )

def mult(score):
    for band, value in MULTIPLIER_MAP.items():
        lower, upper = [int(part) for part in band.split("-")]
        if score < upper+1: return float(value)
    return float(list(MULTIPLIER_MAP.values())[-1])

def xirr(flows,dates):
    days=np.array([(d-dates[0]).days for d in dates],dtype=float)/365.2425
    def f(r): return float(np.sum(flows/np.power(1+r,days)))
    lo,hi=-.999,10.
    if f(lo)*f(hi)>0:return None
    for _ in range(200):
        mid=(lo+hi)/2
        if f(lo)*f(mid)<=0:hi=mid
        else:lo=mid
    return (lo+hi)/2*100

def metrics(daily,base):
    nav=np.array([x["nav"] for x in daily],float)
    ret=pd.Series(nav).pct_change().dropna()
    yrs=max((daily[-1]["date"]-daily[0]["date"]).days/365.2425,1/365.2425)
    cagr=(nav[-1]/nav[0])**(1/yrs)-1 if nav[0]>0 else float("nan")
    dd=nav/np.maximum.accumulate(nav)-1
    flows=np.array([-base]*len(daily)+[daily[-1]["equity"]],float)
    dates=[x["date"] for x in daily]+[daily[-1]["date"]]
    return {
      "start":str(daily[0]["date"].date()),"end":str(daily[-1]["date"].date()),
      "sessions":len(daily),"daily_contribution_usd":base,
      "total_external_contributions_usd":round(base*len(daily),2),
      "ending_equity_usd":round(daily[-1]["equity"],2),
      "ending_cash_usd":round(daily[-1]["cash"],2),
      "ending_shares":daily[-1]["shares"],
      "time_weighted_cagr_pct":round(cagr*100,4),
      "max_drawdown_pct":round(float(dd.min())*100,4),
      "annual_volatility_pct":round(float(ret.std(ddof=1)*math.sqrt(252))*100,4) if len(ret)>1 else None,
      "sharpe_zero_rf":round(float(ret.mean()/ret.std(ddof=1)*math.sqrt(252)),4) if len(ret)>1 and ret.std(ddof=1)>0 else None,
      "xirr_pct":round(xirr(flows,dates),4) if xirr(flows,dates) is not None else None,
      "buy_days":sum(x["buy_amount"]>0 for x in daily),
      "mean_target_multiple":round(float(np.mean([x["multiple"] for x in daily if x["multiple"]>0])),4),
      "cash_days_pct":round(float(np.mean([x["cash"]>0 for x in daily]))*100,2)
    }

def simulate(sym,base,px,scoreframe,cash_returns,dynamic):
    cash=0.; shares=0.; units=0.; daily=[]; orders=[]; contributions=[]
    prev_score=0
    for i,(date,row) in enumerate(px.iterrows()):
        price=float(row["adj_close"])
        if not np.isfinite(price) or price<=0: continue
        if i>0:
            interest=cash*float(cash_returns.loc[date])
            cash+=interest
            if abs(interest)>1e-12:
                contributions.append({"date":date,"amount":interest,"reason":"cash_interest"})
        cash+=base
        contributions.append({"date":date,"amount":base,"reason":"external_contribution"})
        if i==0:
            units=base/price
            target=0.0  # no prior completed bar exists for a next-session fill
            spend=0.0
        else:
            prev_eq=shares*price+cash-base
            nav_pre=prev_eq/units if units>0 else 1.
            units+=base/max(nav_pre,1e-12)
            score=float(scoreframe.loc[date,"score"]) if date in scoreframe.index else 0.
            target=mult(prev_score) if dynamic else 1.0
            spend=min(cash,base*target)
        if spend>0:
            fill_price=price*(1+COST)
            qty=spend/fill_price
            shares+=qty
            cash-=spend
            orders.append({"date":str(date.date()),"signal_date":str(px.index[i-1].date()),"symbol":sym,
              "type":"buy","multiple":target,"score_used":prev_score,"price_adj_close":price,
              "fill_price":fill_price,"cash_spent":spend,"shares":qty,"shares_bought":qty,
              "fee_usd":spend* COST/(1+COST)})
        equity=shares*price+cash
        nav=equity/units if units>0 else 1.
        daily.append({"date":date,"symbol":sym,"close":price,"cash":cash,"shares":shares,
          "equity":equity,"units":units,"nav":nav,"score":float(scoreframe.loc[date,"score"]) if date in scoreframe.index else 0.,
          "multiple":target,"buy_amount":spend,"contribution":base})
        prev_score=float(scoreframe.loc[date,"score"]) if date in scoreframe.index else 0.
    return daily,orders,contributions

def reconcile_ledger(px,cash_returns,base,daily,orders):
    by_date={pd.Timestamp(o["date"]):o for o in orders}
    cash=0.0; shares=0.0
    for i,(date,row) in enumerate(px.iterrows()):
        price=float(row["adj_close"])
        if i>0: cash*=1+float(cash_returns.loc[date])
        cash+=base
        order=by_date.get(date)
        if order:
            spend=float(order["cash_spent"])
            expected_qty=spend/(price*(1+COST))
            if abs(expected_qty-float(order["shares_bought"]))>1e-9:
                raise AssertionError(f"share fill mismatch on {date}")
            if order["signal_date"] is not None and pd.Timestamp(order["signal_date"])>=date:
                raise AssertionError(f"look-ahead timing violation on {date}")
            cash-=spend; shares+=expected_qty
        rec=daily[i]
        equity=shares*price+cash
        for key,actual,expected in [("cash",rec["cash"],cash),("shares",rec["shares"],shares),("equity",rec["equity"],equity)]:
            if abs(float(actual)-float(expected))>1e-6:
                raise AssertionError(f"independent ledger mismatch {key} on {date}: {actual} != {expected}")
    if len(daily)!=len(px):
        raise AssertionError("daily state length differs from source sessions")
    if any(float(o["multiple"])>5 or float(o["multiple"])<0.5 for o in orders):
        raise AssertionError("target multiplier outside 0.5x–5x")
    return {"status":"passed","daily_rows_reconciled":len(daily),"orders_reconciled":len(orders),"tolerance":1e-6}

def pybroker_replay_check(sym,px,daily,orders,contributions):
    prepared=px.reset_index().copy()
    prepared["symbol"]=sym
    prepared["date"]=pd.to_datetime(prepared["date"])
    prepared["close"]=prepared["adj_close"].astype(float)
    prepared["open"]=prepared["close"]
    prepared["high"]=prepared["close"]
    prepared["low"]=prepared["close"]
    reference=ScaledPoolResult(
        daily=pd.DataFrame(daily),
        orders=pd.DataFrame(orders),
        trades=pd.DataFrame(),
        contributions=pd.DataFrame(contributions),
        events=pd.DataFrame(),
    )
    start=pd.Timestamp(prepared.iloc[1]["date"])
    end=pd.Timestamp(prepared.iloc[-1]["date"])
    broker,engine=run_compiled_pybroker(
        prepared,reference,analysis_start=start,analysis_end=end,initial_cash=0.0
    )
    actual=compiled_daily_state(broker,engine,prepared,reference.contributions)
    actual=actual[actual["date"].between(pd.Timestamp(prepared.iloc[0]["date"]),end)].reset_index(drop=True)
    expected=pd.DataFrame(daily).copy()
    expected["date"]=pd.to_datetime(expected["date"]).dt.normalize()
    if len(actual)!=len(expected):
        raise AssertionError(f"PyBroker/reference daily row count mismatch: {len(actual)} != {len(expected)}")
    if not pd.to_datetime(actual["date"]).reset_index(drop=True).equals(expected["date"].reset_index(drop=True)):
        raise AssertionError("PyBroker/reference daily dates differ")
    diffs={}
    for col in ("cash","shares","equity"):
        delta=np.abs(actual[col].to_numpy(float)-expected[col].to_numpy(float))
        diffs[f"max_abs_{col}_difference"]=float(delta.max()) if len(delta) else 0.0
        if diffs[f"max_abs_{col}_difference"]>1e-6:
            raise AssertionError(f"PyBroker/reference {col} mismatch: {diffs[f'max_abs_{col}_difference']}")
    broker_orders=broker.orders.reset_index()
    expected_orders=reference.orders.reset_index(drop=True)
    if len(broker_orders)!=len(expected_orders):
        raise AssertionError(f"PyBroker/reference order count mismatch: {len(broker_orders)} != {len(expected_orders)}")
    if len(broker_orders):
        if broker_orders["type"].tolist()!=expected_orders["type"].tolist():
            raise AssertionError("PyBroker/reference order sides differ")
        if pd.to_datetime(broker_orders["date"]).tolist()!=pd.to_datetime(expected_orders["date"]).tolist():
            raise AssertionError("PyBroker/reference order dates differ")
        for col in ("shares","fill_price"):
            delta=np.abs(broker_orders[col].to_numpy(float)-expected_orders[col].to_numpy(float))
            diffs[f"max_abs_order_{col}_difference"]=float(delta.max())
            if diffs[f"max_abs_order_{col}_difference"]>1e-6:
                raise AssertionError(f"PyBroker/reference order {col} mismatch")
    return {"status":"passed","daily_rows_reconciled":len(actual),"orders_reconciled":len(broker_orders),
      "tolerance":1e-6,**diffs}


def main():
    if not SNAP.is_dir():
        raise FileNotFoundError(f"Pinned candidate snapshot is missing: {SNAP}")
    required_files={"VOO.csv","QQQ.csv","SPY.csv","VIX.csv","VXN.csv","SGOV.csv","DTB3.csv"}
    if set(EXPECTED_SOURCE_HASHES)!=required_files:
        raise ValueError("Pinned source hash manifest does not contain the exact seven required files")
    for filename,expected_hash in EXPECTED_SOURCE_HASHES.items():
        source_path=SNAP/filename
        if not source_path.is_file() or sha(source_path)!=expected_hash:
            raise RuntimeError(f"Pinned candidate source hash mismatch: {filename}")
    (OUT/"experiment_snapshot.json").write_text(json.dumps(CONFIG,ensure_ascii=False,indent=2)+"\n")
    spy=read("SPY"); qqq=read("QQQ"); vix=read("VIX"); vxn=read("VXN"); sgov=read("SGOV"); dtb3=read("DTB3")
    market=pd.DataFrame(index=spy.index.union(qqq.index).sort_values())
    market["spy"]=spy["adj_close"].reindex(market.index).ffill()
    market["qqq"]=qqq["adj_close"].reindex(market.index).ffill()
    market["spy_sma"]=market["spy"].rolling(SMA_WINDOW,min_periods=SMA_WINDOW).mean()
    market["qqq_sma"]=market["qqq"].rolling(SMA_WINDOW,min_periods=SMA_WINDOW).mean()
    market["vix"]=vix["close"].reindex(market.index).ffill()
    results={}
    daily_out=[]
    walk_forward_results={}
    for sym in ("VOO","QQQ"):
        base=BASES[sym]
        px=read(sym)
        ix=px.index
        close=px["adj_close"].astype(float)
        sma=close.rolling(SMA_WINDOW,min_periods=SMA_WINDOW).mean()
        peak=close.rolling(DRAWDOWN_WINDOW,min_periods=1).max()
        dd=close/peak-1
        m=market.reindex(ix).ffill()
        ms=((m["spy"]<m["spy_sma"]).fillna(False).astype(int)+(m["qqq"]<m["qqq_sma"]).fillna(False).astype(int))
        breadth=pd.Series(np.select([ms==2,ms==1],[15,7.5],default=0),index=ix,dtype=float)
        both_sma_available=m["spy_sma"].notna() & m["qqq_sma"].notna()
        breadth.loc[~both_sma_available]=MARKET_MISSING_SCORE
        v=m["vix"].fillna(15)
        vix_percentile=rolling_percentile(m["vix"])
        vxn_series=vxn["close"].reindex(ix).ffill()
        vxn_percentile=rolling_percentile(vxn_series)
        if sym=="QQQ":
            vol_percentile=vix_percentile.copy()
            vol_percentile.loc[vxn_percentile.notna()]=vxn_percentile.loc[vxn_percentile.notna()]
        else:
            vol_percentile=vix_percentile
        score=pd.DataFrame(index=ix)
        score["trend"]=((close/sma)-1).apply(lambda x:trend_score(x) if np.isfinite(x) else TREND_MISSING_SCORE)
        score["drawdown"]=dd.apply(dd_score)
        score["vix"]=v.apply(vix_score)
        score["volatility_percentile"]=vol_percentile
        score["volatility_percentile_score"]=vol_percentile.apply(volatility_percentile_score)
        score["market_confirmation"]=breadth
        score["macro_neutral"]=7.5
        score["legacy_score"]=score[["trend","drawdown","vix","market_confirmation","macro_neutral"]].sum(axis=1)
        score["drawdown_only_score"]=score["drawdown"]*4.0
        # Historical proxy with neutral placeholders retained for comparison.
        score["revised_score"]=score["trend"]*0.7+score["drawdown"]*0.7+score["vix"]*0.75+score["market_confirmation"]+7.5+10.0
        # Candidate with no fabricated fundamentals: normalize the available 65 points to 100.
        score["revised_vol_percentile_score"]=(score["trend"]*0.7+score["drawdown"]*0.7+
            score["volatility_percentile_score"]*0.75+score["market_confirmation"])*100.0/65.0
        sgov_returns=sgov["adj_close"].pct_change().reindex(ix)
        tbill_returns=(dtb3["rate_pct"].reindex(ix).ffill().fillna(0.0)/100.0/252.0)
        cash_returns=tbill_returns.copy()
        use_sgov=sgov_returns.notna()
        cash_returns.loc[use_sgov]=sgov_returns.loc[use_sgov]
        cash_returns=cash_returns.fillna(0.0).clip(lower=-0.05)
        models={
          "fixed_1x":(pd.DataFrame({"score":np.zeros(len(ix))},index=ix),False),
          "drawdown_only":(pd.DataFrame({"score":score["drawdown_only_score"]},index=ix),True),
          "legacy_composite":(pd.DataFrame({"score":score["legacy_score"]},index=ix),True),
          "revised_composite_proxy":(pd.DataFrame({"score":score["revised_score"]},index=ix),True),
          "revised_volatility_percentile_proxy":(pd.DataFrame({"score":score["revised_vol_percentile_score"]},index=ix),True)
        }
        results[sym]={}
        for label,(model_score,dynamic) in models.items():
            series,orders,contributions=simulate(sym,base,px,model_score,cash_returns,dynamic)
            check=reconcile_ledger(px,cash_returns,base,series,orders)
            broker_check=pybroker_replay_check(sym,px,series,orders,contributions)
            results[sym][label]={"metrics":metrics(series,base),"ledger_check":check,"pybroker_ledger_check":broker_check}
            for row in series:
                daily_out.append({"strategy":label,**{k:(str(v.date()) if k=="date" else v) for k,v in row.items()}})
            pd.DataFrame(orders).to_csv(OUT/f"{sym}_{label}_orders.csv",index=False)
        score.assign(date=score.index.strftime("%Y-%m-%d")).to_csv(OUT/f"{sym}_daily_score.csv",index=False)

        # Predeclared retrospective walk-forward diagnostic. All indicators are
        # computed causally from rolling history; each train/test account is reset.
        wf_plan=CONFIG.get("research",{}).get("walk_forward_plan",{}).get(sym,[])
        wf_rows=[]
        model_priority=["drawdown_only","legacy_composite","revised_composite_proxy","revised_volatility_percentile_proxy"]
        for window_no,window in enumerate(wf_plan,1):
            train_start,train_end=window["train"].split("/")
            test_start,test_end=window["test"].split("/")
            train_px=px.loc[train_start:train_end]
            train_cash=cash_returns.reindex(train_px.index).fillna(0.0)
            train_stats={}
            for label,(model_score,dynamic) in models.items():
                d,_,_=simulate(sym,base,train_px,model_score.reindex(train_px.index).fillna(0.0),train_cash,dynamic)
                train_stats[label]=metrics(d,base)
            fixed=train_stats["fixed_1x"]
            eligible=[]
            for label in model_priority:
                candidate=train_stats[label]
                cagr_ok=candidate["time_weighted_cagr_pct"] >= fixed["time_weighted_cagr_pct"]-2.0
                drawdown_ok=candidate["max_drawdown_pct"] >= fixed["max_drawdown_pct"]-3.0
                if cagr_ok and drawdown_ok:
                    eligible.append(label)
            if not eligible:
                selected="fixed_1x"
                selection_reason="No dynamic model met the predeclared training CAGR/drawdown guardrails; selected fixed 1x."
            else:
                best_sharpe=max(train_stats[label]["sharpe_zero_rf"] for label in eligible)
                near_best=[label for label in eligible if train_stats[label]["sharpe_zero_rf"] >= best_sharpe-0.02]
                selected=next(label for label in model_priority if label in near_best)
                selection_reason="Highest eligible training Sharpe; within 0.02, simpler model preferred."
            test_px=px.loc[test_start:test_end]
            test_cash=cash_returns.reindex(test_px.index).fillna(0.0)
            test_score,dynamic=models[selected]
            test_daily,_,_=simulate(sym,base,test_px,test_score.reindex(test_px.index).fillna(0.0),test_cash,dynamic)
            fixed_score,fixed_dynamic=models["fixed_1x"]
            fixed_daily,_,_=simulate(sym,base,test_px,fixed_score.reindex(test_px.index).fillna(0.0),test_cash,fixed_dynamic)
            wf_rows.append({
                "window":window_no,"train":window["train"],"test":window["test"],
                "selected_model":selected,"selection_reason":selection_reason,
                "training_metrics":train_stats,
                "test_selected_metrics":metrics(test_daily,base),
                "test_fixed_1x_metrics":metrics(fixed_daily,base),
                "dynamic_eligible_on_training":eligible
            })
        walk_forward_results[sym]=wf_rows
    (OUT/"walk_forward_diagnostic.json").write_text(json.dumps({"status":"retrospective_diagnostic_not_locked_holdout","results":walk_forward_results,"v2_status":"not_tested: historical valuation, earnings/cash-flow and complete breadth inputs are unavailable; four-layer weights alone do not define a score mapping"},ensure_ascii=False,indent=2)+"\n")
    pd.DataFrame(daily_out).to_csv(OUT/"daily_account_state.csv",index=False)
    provenance={
      "experiment_id":CONFIG["experiment_id"],
      "run_id":RUN_ID,"stage":"exploratory","status":"candidate_pending_review",
      "experiment_config_sha256":sha(EXP_DIR/"experiment.json"),
      "snapshot":str(SNAP.relative_to(ROOT)),"snapshot_run_id":SNAPSHOT_RUN_ID,
      "source_hashes":{f"{name}.csv":sha(SNAP/f"{name}.csv") for name in ["VOO","QQQ","SPY","VIX","VXN","SGOV","DTB3"]},
      "code_hashes":{
        "backtest/scripts/run_ams_dca_exploratory.py":sha(Path(__file__).resolve()),
        "backtest/quantkit/stochrsi_scaled_pools.py":sha(ROOT/"backtest/quantkit/stochrsi_scaled_pools.py")
      },
      "environment":{
        "python":sys.version.split()[0],"numpy":np.__version__,"pandas":pd.__version__,
        "lib_pybroker":metadata.version("lib-pybroker")
      },
      "adjustment":"Yahoo adj_close used as a total-return price proxy; exact cash dividend ledger not independently reconciled",
      "execution":"next-session adjusted close proxy after the first-session warmup; not exchange-executable raw-price fill",
      "cost":f"{PARAMS['cost_bps_per_side']} bps per buy notional, embedded in fill price",
      "cash_interest":"SGOV adjusted-close daily total-return proxy from 2020-06 onward; before SGOV launch, DTB3 annualized discount yield divided by 252; exact cash yield ledger not reconciled",
      "external_contributions":f"VOO {BASES['VOO']} USD and QQQ {BASES['QQQ']} USD per trading session, identical between fixed and dynamic strategies",
      "unavailable_score_inputs":["historical valuation/rates","earnings/cash-flow quality","market breadth"],
      "legacy_score_definition":"trend 25 + drawdown 25 + VIX 20 + market proxy 15 + macro neutral 7.5/15",
      "drawdown_only_definition":"drawdown score (0-25) scaled to 0-100 before the frozen multiplier map",
      "revised_score_definition":"trend+drawdown 35 + VIX 15 + market proxy 15 + valuation/rates neutral 7.5/15 + earnings/cash-flow neutral 10/20; effective maximum 82.5",
      "volatility_percentile_definition":f"rolling {VOL_LOOKBACK}-session percentile; VOO uses VIX; QQQ uses VXN when a full window is available and VIX percentile before then; score bands 50/70/85/95 percentiles",
      "revised_volatility_percentile_score_definition":"trend 17.5 + drawdown 17.5 + volatility percentile 15 + market proxy 15, normalized from available 65 points to 100; no neutral placeholders",
      "missing_data_policy":PARAMS.get("missing_data_policy",""),
      "macro_fundamentals_score":"fixed neutral scores for unavailable valuation/rates and earnings/cash-flow inputs; not historical fundamental evidence",
      "market_confirmation":f"proxy using SPY and QQQ below their {SMA_WINDOW}-session moving averages; neutral score when either SMA warmup is unavailable; not full market breadth",
      "created_at_utc":datetime.now(timezone.utc).isoformat()
    }
    (OUT/"provenance.json").write_text(json.dumps(provenance,ensure_ascii=False,indent=2)+"\n")
    (OUT/"metrics.json").write_text(json.dumps(results,ensure_ascii=False,indent=2)+"\n")
    summary={"run_id":RUN_ID,"results":results,"provenance":provenance}
    (OUT/"report.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n")
    model_names={
      "fixed_1x":"Fixed 1x","drawdown_only":"Drawdown only",
      "legacy_composite":"Legacy composite","revised_composite_proxy":"Revised composite (neutral placeholders)",
      "revised_volatility_percentile_proxy":"VIX/VXN percentile normalized"
    }
    report_lines=[
      f"# AMS VIX/VXN percentile DCA comparison — {RUN_ID}","",
      f"- Experiment: {CONFIG['experiment_id']}",
      f"- Frozen snapshot: {SNAPSHOT_RUN_ID} (candidate_pending_review), data through 2026-12-01",
      f"- Contribution budget: VOO {BASES['VOO']} USD/session; QQQ {BASES['QQQ']} USD/session; identical across models",
      f"- Cost: {PARAMS['cost_bps_per_side']} bp per buy; cash reserve earns the documented SGOV/DTB3 proxy",
      "- First session is a warm-up contribution only; subsequent signals execute on the next session's adjusted-close proxy",
      "- Fractional shares, long-only, no leverage, no borrowing; unused contributions remain in cash",
      "",
      "## Historical results",""
    ]
    for symbol in ("VOO","QQQ"):
      report_lines += [f"### {symbol}","",
        "| Model | TWR CAGR | Max drawdown | XIRR | Ending equity | Ending cash | PyBroker replay |",
        "|---|---:|---:|---:|---:|---:|---|"]
      for label,entry in results[symbol].items():
        m=entry["metrics"]
        report_lines.append(
          f"| {model_names[label]} | {m['time_weighted_cagr_pct']:.2f}% | {m['max_drawdown_pct']:.2f}% | "
          f"{m['xirr_pct']:.2f}% | USD {m['ending_equity_usd']:,.0f} | USD {m['ending_cash_usd']:,.0f} | "
          f"{entry['pybroker_ledger_check']['status']} |"
        )
      report_lines.append("")
    report_lines += [
      "## Reconciliation and limitations","",
      "- Each model/symbol combination is checked against an independent cash/share/equity ledger and a PyBroker replay of the reference-generated orders.",
      "- PyBroker validates order execution and account-state reconciliation; it does not independently generate the AMS score signals.",
      "- Yahoo adjusted close is a total-return price proxy, not a fully reconciled dividend cash ledger; adjusted-close fills are not executable raw-price fills.",
      "- Cash yield uses SGOV adjusted-close returns after its launch and DTB3/252 before then; this is approximate.",
      "- VOO uses VIX percentile; QQQ uses VXN percentile after a full 252-session VXN history is available and VIX percentile before then.",
      "- Historical valuation/rates, earnings/cash-flow quality and full market breadth are not yet incorporated.",
      "- Historical windows already viewed in earlier reports are not an untouched locked holdout. A predeclared retrospective walk-forward is diagnostic only; future data after 2026-12-01 are reserved for prospective paper testing.",
      "- This is an exploratory candidate-data run, not a formal start_experiment_run/validate_run promotion. Do not treat the score weights as a live investment rule."
    ]
    report_lines += ["","## Predeclared retrospective walk-forward diagnostic","",
      "Training-only model selection uses the frozen CAGR/drawdown guardrails and Sharpe tie-breaker in experiment.json. Each test window resets its cash/share account; test observations are not used to choose that window's model.",
      "These historical windows have already appeared in full-history exploratory reports, so they are retrospective diagnostics, not an untouched locked holdout.","",
      "| Symbol | Test window | Training-selected model | Test CAGR | Test MDD | Fixed 1x CAGR | Fixed 1x MDD |",
      "|---|---|---|---:|---:|---:|---:|"]
    for symbol,rows in walk_forward_results.items():
      for row in rows:
        sm=row["test_selected_metrics"]; fm=row["test_fixed_1x_metrics"]
        report_lines.append(f"| {symbol} | {row['test']} | {model_names[row['selected_model']]} | {sm['time_weighted_cagr_pct']:.2f}% | {sm['max_drawdown_pct']:.2f}% | {fm['time_weighted_cagr_pct']:.2f}% | {fm['max_drawdown_pct']:.2f}% |")
    report_lines += ["","## V2 four-layer model status","",
      "The proposed 30/45/15/10 four-layer V2 is not tested in this run. Historical valuation, earnings/cash-flow quality and full market breadth are unavailable; layer weights without fully specified historical inputs and scoring rules are not a backtestable model.",
      "The retrospective walk-forward is diagnostic only; future observations after 2026-12-01 remain reserved for prospective paper validation."]
    (OUT/"report.md").write_text("\\n".join(report_lines)+"\\n",encoding="utf-8")
    artifacts={}
    for artifact in sorted(OUT.rglob("*")):
      if artifact.is_file() and artifact.name!="artifact_manifest.json":
        relative=artifact.relative_to(OUT).as_posix()
        artifacts[relative]={"bytes":artifact.stat().st_size,"sha256":sha(artifact)}
    (OUT/"artifact_manifest.json").write_text(json.dumps({"run_id":RUN_ID,"artifacts":artifacts},ensure_ascii=False,indent=2)+"\n")
    print(json.dumps(summary,indent=2))

if __name__=="__main__": main()
