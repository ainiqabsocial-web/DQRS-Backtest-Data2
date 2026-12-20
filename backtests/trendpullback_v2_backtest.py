#!/usr/bin/env python3
"""Python backtest port of TrendPullback_v2.mq5.

Run:
  pip install pandas numpy
  python trendpullback_v2_backtest.py xauusd-M1-Data-2024-2026.csv --max-spread 400

The CSV is expected to contain MT5 columns:
<DATE>, <TIME>, <OPEN>, <HIGH>, <LOW>, <CLOSE>, <TICKVOL>, <VOL>, <SPREAD>

Notes:
- Uses M1 OHLC bars and the CSV spread column (points).
- Uses conservative SL-first handling when SL and TP are both touched in one bar.
- XAUUSD contract assumption: 100 oz per 1.00 lot; point=0.001.
- MQL5 broker-specific tick value, stop level, margin and exact tick sequencing
  cannot be reconstructed from OHLC-only data. Treat results as an approximation.
"""
import argparse
import math
from pathlib import Path

import numpy as np
import pandas as pd


def wilder(series: pd.Series, period: int) -> pd.Series:
    return series.ewm(alpha=1.0 / period, adjust=False, min_periods=period).mean()


def indicators(df: pd.DataFrame) -> pd.DataFrame:
    close, high, low = df["close"], df["high"], df["low"]
    df["ema_fast"] = close.ewm(span=20, adjust=False).mean()
    df["ema_slow"] = close.ewm(span=200, adjust=False).mean()

    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = wilder(gain, 14)
    avg_loss = wilder(loss, 14)
    rs = avg_gain / avg_loss.replace(0, np.nan)
    df["rsi"] = 100 - (100 / (1 + rs))
    df.loc[(avg_loss == 0) & avg_gain.notna(), "rsi"] = 100

    prev_close = close.shift(1)
    tr = pd.concat(
        [(high - low), (high - prev_close).abs(), (low - prev_close).abs()],
        axis=1,
    ).max(axis=1)
    df["atr"] = wilder(tr, 14)

    up = high.diff()
    down = -low.diff()
    plus_dm = pd.Series(np.where((up > down) & (up > 0), up, 0.0), index=df.index)
    minus_dm = pd.Series(np.where((down > up) & (down > 0), down, 0.0), index=df.index)
    atr_w = wilder(tr, 14)
    plus_di = 100 * wilder(plus_dm, 14) / atr_w
    minus_di = 100 * wilder(minus_dm, 14) / atr_w
    dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan)
    df["adx"] = wilder(dx, 14)
    return df


def load_data(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, sep="\t")
    df.columns = [str(c).strip().lower().replace("<", "").replace(">", "") for c in df.columns]
    df["timestamp"] = pd.to_datetime(
        df["date"].astype(str) + " " + df["time"].astype(str),
        format="%Y.%m.%d %H:%M:%S",
    )
    rename = {"open": "open", "high": "high", "low": "low", "close": "close", "spread": "spread"}
    df = df.rename(columns=rename)
    for col in ["open", "high", "low", "close", "spread"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=["timestamp", "open", "high", "low", "close", "spread"])
    df = df.sort_values("timestamp").reset_index(drop=True)
    return indicators(df)


def backtest(df: pd.DataFrame, max_spread: int, start_balance: float = 100.0,
             risk_pct: float = 1.0, rr: float = 2.0, point: float = 0.001,
             contract_size: float = 100.0, min_lot: float = 0.01,
             lot_step: float = 0.01):
    balance = start_balance
    peak = balance
    max_dd = 0.0
    position = None
    trades = []

    def close_position(bar, reason, exit_price):
        nonlocal balance, peak, max_dd, position
        p = position
        pnl = ((exit_price - p["entry"]) if p["side"] == "BUY"
               else (p["entry"] - exit_price)) * p["lots"] * contract_size
        balance += pnl
        trades.append({
            "time": p["time"], "side": p["side"], "reason": reason,
            "entry": p["entry"], "exit": exit_price, "lots": p["lots"],
            "pnl": pnl,
        })
        position = None
        peak = max(peak, balance)
        if peak > 0:
            max_dd = max(max_dd, (peak - balance) / peak * 100.0)

    def check_exit(bar):
        if position is None:
            return
        if position["side"] == "BUY":
            if bar["low"] <= position["sl"]:
                close_position(bar, "SL", position["sl"])
            elif bar["high"] >= position["tp"]:
                close_position(bar, "TP", position["tp"])
        else:
            ask_high = bar["high"] + bar["spread"] * point
            ask_low = bar["low"] + bar["spread"] * point
            if ask_high >= position["sl"]:
                close_position(bar, "SL", position["sl"])
            elif ask_low <= position["tp"]:
                close_position(bar, "TP", position["tp"])

    for i in range(210, len(df)):
        bar = df.iloc[i]
        prev = df.iloc[i - 1]
        prev2 = df.iloc[i - 2]

        check_exit(bar)
        if position is not None or bar["spread"] > max_spread:
            continue

        required = ["ema_fast", "ema_slow", "rsi", "atr", "adx"]
        if any(pd.isna(prev[k]) for k in required) or pd.isna(prev2["rsi"]):
            continue
        if prev["adx"] < 20:
            continue

        uptrend = prev["close"] > prev["ema_slow"]
        downtrend = prev["close"] < prev["ema_slow"]
        buy_cond1 = prev["low"] <= prev["ema_fast"] and prev["close"] > prev["ema_fast"]
        buy_cond2 = prev2["rsi"] < 40 and prev["rsi"] >= 40
        sell_cond1 = prev["high"] >= prev["ema_fast"] and prev["close"] < prev["ema_fast"]
        sell_cond2 = prev2["rsi"] > 60 and prev["rsi"] <= 60

        if uptrend and (buy_cond1 or buy_cond2):
            side = "BUY"
        elif downtrend and (sell_cond1 or sell_cond2):
            side = "SELL"
        else:
            continue

        sl_distance = max(prev["atr"] * 1.5, 0.005)
        entry = bar["open"] + (bar["spread"] * point if side == "BUY" else 0.0)
        raw_lots = (balance * risk_pct / 100.0) / (sl_distance * contract_size)
        lots = max(min_lot, math.floor(raw_lots / lot_step) * lot_step)
        sl = entry - sl_distance if side == "BUY" else entry + sl_distance
        tp = entry + sl_distance * rr if side == "BUY" else entry - sl_distance * rr
        position = {"side": side, "entry": entry, "sl": sl, "tp": tp,
                    "lots": lots, "time": bar["timestamp"]}
        check_exit(bar)

    t = pd.DataFrame(trades)
    wins = t[t["pnl"] > 0] if not t.empty else pd.DataFrame()
    losses = t[t["pnl"] < 0] if not t.empty else pd.DataFrame()
    gross_profit = float(wins["pnl"].sum()) if not wins.empty else 0.0
    gross_loss = float(-losses["pnl"].sum()) if not losses.empty else 0.0
    return {
        "spread_limit_points": max_spread,
        "trades": len(t),
        "wins": len(wins),
        "losses": len(losses),
        "win_rate_pct": round(len(wins) / len(t) * 100, 2) if len(t) else 0.0,
        "gross_profit": round(gross_profit, 2),
        "gross_loss": round(gross_loss, 2),
        "net_profit": round(balance - start_balance, 2),
        "ending_balance": round(balance, 2),
        "profit_factor": round(gross_profit / gross_loss, 3) if gross_loss else None,
        "max_drawdown_pct": round(max_dd, 2),
        "trade_log": t,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("csv", type=Path)
    parser.add_argument("--max-spread", type=int, default=50)
    args = parser.parse_args()
    df = load_data(args.csv)
    result = backtest(df, args.max_spread)
    print(f"Bars: {len(df):,}")
    print(f"Period: {df.timestamp.iloc[0]} -> {df.timestamp.iloc[-1]}")
    for key, value in result.items():
        if key != "trade_log":
            print(f"{key}: {value}")
    if not result["trade_log"].empty:
        out = args.csv.with_name(f"trendpullback_v2_trades_spread{args.max_spread}.csv")
        result["trade_log"].to_csv(out, index=False)
        print(f"Trade log: {out}")


if __name__ == "__main__":
    main()
