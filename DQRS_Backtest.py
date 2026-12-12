#!/usr/bin/env python3
"""
DQRS XAUUSD M1 backtest — recreated baseline, not recovered original source.

Implements the confirmed core rules from DQRS-Strategy-Specification.md:
- Build previous-day high/low from intraday candles.
- Breakout must close beyond PDH/PDL for one complete M1 candle (sustain).
- After a sustained PDH break, first bearish candle is the signal candle.
  Enter short when the immediately following candle trades below its low.
  Initial SL = signal candle high.
- Mirror for longs after sustained PDL break.
- Maximum one filled trade per trading day.
- No ATR or indicators.

Important:
- Day boundary follows timestamps in the CSV; set --timezone / --day-start if needed.
- Conservative OHLC-only fills: if SL and target are both touched in one bar,
  SL is assumed first. Entry trigger fills at the trigger price plus spread cost.
- Trailing stop is OFF by default because the user's exact trailing formula has
  not yet been confirmed. Optional R-based trailing is provided as an experiment.
- Results are in R, not account currency. Contract size, lot sizing, commission,
  swap and broker-specific execution must be configured separately.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys
import pandas as pd

ALIASES = {
    "time": ["time", "datetime", "date_time", "timestamp", "date"],
    "open": ["open", "o"],
    "high": ["high", "h"],
    "low": ["low", "l"],
    "close": ["close", "c"],
}

def load_data(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    norm = {str(c).strip().lower().replace(" ", "_"): c for c in df.columns}
    chosen = {}
    for key, aliases in ALIASES.items():
        for alias in aliases:
            if alias in norm:
                chosen[key] = norm[alias]
                break
    # Common MT5 export has separate <DATE> and <TIME> columns.
    if "time" not in chosen:
        date_col = next((v for k, v in norm.items() if k in ("<date>", "date")), None)
        time_col = next((v for k, v in norm.items() if k in ("<time>", "time")), None)
        if date_col and time_col:
            df["_combined_time"] = df[date_col].astype(str) + " " + df[time_col].astype(str)
            chosen["time"] = "_combined_time"
    missing = [k for k in ("time", "open", "high", "low", "close") if k not in chosen]
    if missing:
        raise ValueError(
            f"CSV columns not recognized: {missing}. Found: {list(df.columns)}. "
            "Expected Date/Time plus Open, High, Low, Close (or common aliases)."
        )
    out = pd.DataFrame()
    out["time"] = pd.to_datetime(df[chosen["time"]], errors="coerce")
    for k in ("open", "high", "low", "close"):
        out[k] = pd.to_numeric(df[chosen[k]], errors="coerce")
    out = out.dropna().sort_values("time").drop_duplicates("time").reset_index(drop=True)
    if out.empty:
        raise ValueError("No valid OHLC rows found after parsing.")
    return out

def run_backtest(df: pd.DataFrame, args) -> pd.DataFrame:
    # Optional timezone conversion. Naive timestamps are treated as already in
    # the requested market timezone; no DST localization is guessed.
    if args.timezone:
        if df.time.dt.tz is None:
            df["time"] = df.time.dt.tz_localize(args.timezone, ambiguous="NaT", nonexistent="NaT")
        else:
            df["time"] = df.time.dt.tz_convert(args.timezone)
        df = df.dropna(subset=["time"]).reset_index(drop=True)

    # Shift the timestamp by day-start minutes before assigning trading dates.
    shifted = df.time - pd.to_timedelta(args.day_start_minutes, unit="m")
    df["day"] = shifted.dt.date
    daily = df.groupby("day").agg(day_high=("high", "max"), day_low=("low", "min"))
    days = list(daily.index)
    prev_levels = {}
    for i in range(1, len(days)):
        prev_levels[days[i]] = (daily.loc[days[i-1], "day_high"],
                                daily.loc[days[i-1], "day_low"])

    trades = []
    for day in days[1:]:
        if day not in prev_levels:
            continue
        pdh, pdl = prev_levels[day]
        bars = df[df.day == day].reset_index(drop=True)
        mode = None
        signal = None
        trade = None
        for i in range(len(bars)):
            b = bars.iloc[i]
            # One full M1 candle sustained beyond level means that candle
            # closes beyond the level. Signal candle must occur after it.
            if mode is None:
                if b.close > pdh:
                    mode = "above_pdh"
                    continue
                if b.close < pdl:
                    mode = "below_pdl"
                    continue
            elif mode == "above_pdh":
                if signal is None:
                    if b.close < b.open:  # first bearish candle after sustain
                        signal = ("sell", float(b.high), float(b.low), i)
                else:
                    side, sl, trigger, sig_i = signal
                    if i == sig_i + 1 and b.low < trigger:
                        entry = trigger - args.spread_price / 2.0
                        risk = sl - entry
                        if risk > 0:
                            trade = {"day": str(day), "side": side,
                                     "entry_time": b.time, "entry": entry,
                                     "initial_sl": sl, "exit_time": None,
                                     "exit": None, "exit_reason": None,
                                     "risk": risk, "r": None}
                            break
                    elif i > sig_i + 1:
                        signal = None
            elif mode == "below_pdl":
                if signal is None:
                    if b.close > b.open:  # first bullish candle after sustain
                        signal = ("buy", float(b.low), float(b.high), i)
                else:
                    side, sl, trigger, sig_i = signal
                    if i == sig_i + 1 and b.high > trigger:
                        entry = trigger + args.spread_price / 2.0
                        risk = entry - sl
                        if risk > 0:
                            trade = {"day": str(day), "side": side,
                                     "entry_time": b.time, "entry": entry,
                                     "initial_sl": sl, "exit_time": None,
                                     "exit": None, "exit_reason": None,
                                     "risk": risk, "r": None}
                            break
                    elif i > sig_i + 1:
                        signal = None
        if trade is None:
            continue

        # Manage from the entry bar onward. Initial SL only unless experimental
        # R-trailing is enabled. No profit target is imposed.
        entry_idx = int(bars.index[bars.time == trade["entry_time"]][0])
        current_sl = trade["initial_sl"]
        best_price = trade["entry"]
        for j in range(entry_idx, len(bars)):
            b = bars.iloc[j]
            if trade["side"] == "buy":
                if b.low <= current_sl:
                    exit_price = current_sl - args.spread_price / 2.0
                    trade.update(exit_time=b.time, exit=exit_price, exit_reason="SL/trailing")
                    break
                best_price = max(best_price, float(b.high))
                if args.trail_start_r > 0 and args.trail_distance_r > 0:
                    candidate = best_price - args.trail_distance_r * trade["risk"]
                    if best_price >= trade["entry"] + args.trail_start_r * trade["risk"]:
                        current_sl = max(current_sl, candidate)
            else:
                if b.high >= current_sl:
                    exit_price = current_sl + args.spread_price / 2.0
                    trade.update(exit_time=b.time, exit=exit_price, exit_reason="SL/trailing")
                    break
                best_price = min(best_price, float(b.low))
                if args.trail_start_r > 0 and args.trail_distance_r > 0:
                    candidate = best_price + args.trail_distance_r * trade["risk"]
                    if best_price <= trade["entry"] - args.trail_start_r * trade["risk"]:
                        current_sl = min(current_sl, candidate)
        if trade["exit"] is None:
            last = bars.iloc[-1]
            trade.update(exit_time=last.time, exit=float(last.close),
                         exit_reason="end_of_day")
        gross = (trade["exit"] - trade["entry"]) if trade["side"] == "buy" else (trade["entry"] - trade["exit"])
        trade["r"] = gross / trade["risk"]
        trade["final_sl"] = current_sl
        trades.append(trade)
    return pd.DataFrame(trades)

def main():
    p = argparse.ArgumentParser(description="DQRS XAUUSD M1 backtest")
    p.add_argument("--csv", default="xauusd-M1-Data-2024-2026.csv")
    p.add_argument("--out", default="DQRS-trades.csv")
    p.add_argument("--timezone", default=None, help="e.g. Etc/GMT-2; only set when CSV timezone is known")
    p.add_argument("--day-start-minutes", type=int, default=0,
                   help="Trading-day boundary offset from midnight, in minutes")
    p.add_argument("--spread-price", type=float, default=0.0,
                   help="Full spread in XAUUSD price units, e.g. 0.20")
    p.add_argument("--trail-start-r", type=float, default=0.0,
                   help="Experimental trailing activation in R; 0 disables trailing")
    p.add_argument("--trail-distance-r", type=float, default=0.0,
                   help="Experimental trailing distance in R; 0 disables trailing")
    args = p.parse_args()
    data = load_data(Path(args.csv))
    trades = run_backtest(data, args)
    trades.to_csv(args.out, index=False)
    print(f"Bars: {len(data):,}")
    print(f"Trades: {len(trades):,}")
    if len(trades):
        wins = int((trades.r > 0).sum())
        losses = int((trades.r <= 0).sum())
        print(f"Wins: {wins} | Losses: {losses} | Win rate: {wins/len(trades)*100:.2f}%")
        print(f"Net R: {trades.r.sum():.2f} | Average R: {trades.r.mean():.3f}")
        print(f"Profit factor (R gains/losses): "
              f"{trades.loc[trades.r>0,'r'].sum()/abs(trades.loc[trades.r<0,'r'].sum()):.3f}"
              if (trades.r < 0).any() else "Profit factor: undefined (no losing trades)")
    else:
        print("No trades generated. Check CSV timestamp format and strategy assumptions.")
    print(f"Trade log saved: {args.out}")

if __name__ == "__main__":
    main()
