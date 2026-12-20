#!/usr/bin/env python3
"""DQRS validation backtest v2. Recreated from the documented user rules.

This is a bar-based research simulator, not an MT5 execution emulator.
CSV is expected to be MT5 tab-separated export with <DATE>, <TIME>,
<OPEN>, <HIGH>, <LOW>, <CLOSE>, and optional <SPREAD>.
"""
import argparse, json
from pathlib import Path
import pandas as pd

def load_csv(path):
    df = pd.read_csv(path, sep=None, engine="python")
    cols = {str(c).strip().lower().replace("<","").replace(">",""): c for c in df.columns}
    def find(*names):
        for n in names:
            if n in cols: return cols[n]
        raise ValueError(f"Missing column: {names}; found {list(df.columns)}")
    dt = pd.to_datetime(df[find("datetime","timestamp")], errors="coerce") if ("datetime" in cols or "timestamp" in cols) else pd.to_datetime(
        df[find("date")].astype(str) + " " + df[find("time")].astype(str), errors="coerce")
    out = pd.DataFrame({"time":dt})
    for k in ("open","high","low","close"):
        out[k] = pd.to_numeric(df[find(k)], errors="coerce")
    out["spread_points"] = pd.to_numeric(df[cols["spread"]], errors="coerce") if "spread" in cols else 0.0
    out = out.dropna(subset=["time","open","high","low","close"]).sort_values("time")
    out = out.drop_duplicates("time").reset_index(drop=True)
    if (out.high < out.low).any() or (out.high < out[["open","close"]].max(axis=1)).any() or (out.low > out[["open","close"]].min(axis=1)).any():
        raise ValueError("Invalid OHLC row(s)")
    return out

def simulate(df, spread_points=240, point_size=0.001, trail_start_r=0.0, trail_distance_r=0.0):
    df = df.copy()
    df["day"] = df.time.dt.date
    days = list(df.day.drop_duplicates())
    daily = df.groupby("day").agg(high=("high","max"), low=("low","min"))
    trades = []
    for di in range(1, len(days)):
        day = days[di]
        pdh, pdl = daily.loc[days[di-1], ["high","low"]]
        bars = df[df.day == day].reset_index(drop=True)
        state = None
        signal = None
        trade = None
        for i, b in bars.iterrows():
            if state is None:
                if b.close > pdh:
                    state = "sell"
                    continue
                if b.close < pdl:
                    state = "buy"
                    continue
            elif signal is None:
                if state == "sell" and b.close < b.open:
                    signal = (i, float(b.high), float(b.low))
                elif state == "buy" and b.close > b.open:
                    signal = (i, float(b.high), float(b.low))
            else:
                si, sh, sl = signal
                # Only the immediately following M1 candle can confirm.
                if i != si + 1:
                    break
                if state == "sell" and b.low < sl:
                    entry = min(float(b.open), sl)
                    risk = sh - entry
                    side = "sell"
                elif state == "buy" and b.high > sh:
                    entry = max(float(b.open), sh)
                    risk = entry - sl
                    side = "buy"
                else:
                    break
                if risk <= 0:
                    break
                trade = {"day":str(day),"side":side,"pdh":float(pdh),"pdl":float(pdl),
                         "signal_time":bars.loc[si,"time"],"entry_time":b.time,
                         "entry":entry,"initial_sl":sh if side=="sell" else sl,
                         "risk_price":risk,"exit_time":None,"exit":None,"exit_reason":None}
                entry_idx = i
                break
        if trade is None:
            continue
        cur_sl = trade["initial_sl"]
        best = trade["entry"]
        for j in range(entry_idx, len(bars)):
            b = bars.iloc[j]
            if trade["side"] == "buy":
                if b.low <= cur_sl:
                    trade.update(exit_time=b.time, exit=cur_sl, exit_reason="SL/trailing")
                    break
                best = max(best, float(b.high))
                if trail_start_r > 0 and best >= trade["entry"] + trail_start_r * trade["risk_price"]:
                    cur_sl = max(cur_sl, best - trail_distance_r * trade["risk_price"])
            else:
                if b.high >= cur_sl:
                    trade.update(exit_time=b.time, exit=cur_sl, exit_reason="SL/trailing")
                    break
                best = min(best, float(b.low))
                if trail_start_r > 0 and best <= trade["entry"] - trail_start_r * trade["risk_price"]:
                    cur_sl = min(cur_sl, best + trail_distance_r * trade["risk_price"])
        if trade["exit"] is None:
            last = bars.iloc[-1]
            trade.update(exit_time=last.time, exit=float(last.close), exit_reason="day_end")
        gross = (trade["exit"]-trade["entry"]) if trade["side"]=="buy" else (trade["entry"]-trade["exit"])
        # Spread is treated as a single round-trip price cost; point size is explicit.
        entry_sp = float(bars.loc[entry_idx,"spread_points"]) * point_size
        exit_idx = int(bars.index[bars.time == trade["exit_time"]][0])
        exit_sp = float(bars.loc[exit_idx,"spread_points"]) * point_size
        cost = ((entry_sp + exit_sp)/2) if (entry_sp > 0 or exit_sp > 0) else spread_points * point_size
        trade["spread_cost_price"] = cost
        trade["gross_r"] = gross / trade["risk_price"]
        trade["net_r"] = (gross - cost) / trade["risk_price"]
        trade["final_sl"] = cur_sl
        trades.append(trade)
    return pd.DataFrame(trades)

def metrics(t):
    if t.empty: return {"trades":0,"wins":0,"losses":0,"win_rate_pct":0,"net_r":0,"profit_factor":0,"max_drawdown_r":0}
    wins = t.loc[t.net_r > 0,"net_r"].sum()
    losses = -t.loc[t.net_r < 0,"net_r"].sum()
    eq = t.net_r.cumsum()
    dd = eq - eq.cummax().clip(lower=0)
    return {"trades":len(t),"wins":int((t.net_r>0).sum()),"losses":int((t.net_r<=0).sum()),
            "win_rate_pct":round((t.net_r>0).mean()*100,2),"net_r":round(t.net_r.sum(),2),
            "profit_factor":round(wins/losses,3) if losses else None,
            "max_drawdown_r":round(-dd.min(),2)}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--csv",default="xauusd-M1-Data-2024-2026.csv")
    p.add_argument("--spread-points",type=float,default=240)
    p.add_argument("--point-size",type=float,default=0.001)
    p.add_argument("--out-dir",default="dqrs_v2_results")
    a=p.parse_args()
    df=load_csv(a.csv)
    out=Path(a.out_dir); out.mkdir(parents=True,exist_ok=True)
    variants=[("no_trailing",0,0),("experimental_trail_1R_0.5R",1,0.5)]
    summary={"rows":len(df),"first_timestamp":str(df.time.min()),"last_timestamp":str(df.time.max()),
             "unique_dates":int(df.time.dt.date.nunique()),"spread_points_argument":a.spread_points,
             "point_size_argument":a.point_size,"variants":{}}
    for name,act,dist in variants:
        t=simulate(df,a.spread_points,a.point_size,act,dist)
        t.to_csv(out/f"{name}_trades.csv",index=False)
        summary["variants"][name]=metrics(t)
    (out/"summary.json").write_text(json.dumps(summary,indent=2))
    print(json.dumps(summary,indent=2))
if __name__=="__main__": main()
