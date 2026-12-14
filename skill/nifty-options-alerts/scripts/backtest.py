#!/usr/bin/env python3
"""Replay the alert engine candle-by-candle over historical data and score the outcomes.

For every BUY CE / BUY PE alert it checks which was hit first afterwards:
stop loss, target 1 or target 2 (same day only; open trades are closed at 15:20).

Usage:
    python backtest.py --csv nifty_5m.csv --symbol NIFTY
    python backtest.py --symbol BANKNIFTY --interval 5m --days 59 --out trades.csv
"""
import argparse
import os
import sys
import warnings

import pandas as pd

warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyze import add_indicators, build_signal, load_csv  # noqa: E402


def outcome(df, i, sig):
    d = 1 if sig["option"] == "CE" else -1
    day = df.index[i].date()
    for k in range(i + 1, len(df)):
        ts = df.index[k]
        if ts.date() != day or (ts.hour, ts.minute) >= (15, 20):
            exit_px = df["Close"].iloc[k - 1]
            return "time exit", (exit_px - sig["entry"]) * d
        hi, lo = df["High"].iloc[k], df["Low"].iloc[k]
        hit_sl = lo <= sig["stop"] if d > 0 else hi >= sig["stop"]
        hit_t2 = hi >= sig["t2"] if d > 0 else lo <= sig["t2"]
        hit_t1 = hi >= sig["t1"] if d > 0 else lo <= sig["t1"]
        if hit_sl:          # conservative: SL assumed first if same candle
            return "stop", -sig["risk_points"]
        if hit_t2:
            return "target 2", abs(sig["t2"] - sig["entry"])
        if hit_t1:
            # after T1, half booked and SL moved to cost: count T1 on half, rest at cost or T2
            for m in range(k + 1, len(df)):
                if df.index[m].date() != day:
                    break
                h2, l2 = df["High"].iloc[m], df["Low"].iloc[m]
                if (l2 <= sig["entry"]) if d > 0 else (h2 >= sig["entry"]):
                    return "target 1 then cost", 0.5 * abs(sig["t1"] - sig["entry"])
                if (h2 >= sig["t2"]) if d > 0 else (l2 <= sig["t2"]):
                    return "target 1 + target 2", 0.5 * abs(sig["t1"] - sig["entry"]) + 0.5 * abs(sig["t2"] - sig["entry"])
            return "target 1 then time", 0.5 * abs(sig["t1"] - sig["entry"])
    return "open", 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv")
    ap.add_argument("--symbol", default="NIFTY")
    ap.add_argument("--interval", default="5m")
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--rr-min", type=float, default=1.5)
    ap.add_argument("--out")
    a = ap.parse_args()
    if a.csv:
        raw = load_csv(a.csv)
    else:
        from fetch_data import fetch
        raw = fetch(a.symbol, a.interval, a.days)
    df = add_indicators(raw)
    trades, last_bar = [], -99
    for i in range(80, len(df) - 1):
        sig = build_signal(df.iloc[:i + 1], a.symbol, rr_min=a.rr_min)
        if not sig["action"].startswith("BUY") or i - last_bar < 3:
            continue
        res, pts = outcome(df, i, sig)
        last_bar = i
        trades.append(dict(time=df.index[i], action=sig["action"], pattern=sig["pattern"], score=sig["score"],
                           entry=round(sig["entry"], 2), stop=round(sig["stop"], 2), t1=round(sig["t1"], 2),
                           t2=round(sig["t2"], 2), result=res, points=round(pts, 2),
                           r_multiple=round(pts / sig["risk_points"], 2) if sig["risk_points"] else 0))
    if not trades:
        print("No alerts generated in this data.")
        return
    t = pd.DataFrame(trades)
    print(t.to_string(index=False))
    wins = (t["points"] > 0).mean() * 100
    print(f"\nAlerts: {len(t)} | win rate {wins:.0f}% | total points {t['points'].sum():.1f} | "
          f"avg R {t['r_multiple'].mean():.2f}")
    print(t.groupby("pattern")["r_multiple"].agg(["count", "mean"]).round(2).to_string())
    print("Index points only: ignores option premium decay, slippage and charges.")
    if a.out:
        t.to_csv(a.out, index=False)


if __name__ == "__main__":
    main()
