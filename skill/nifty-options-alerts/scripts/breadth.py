#!/usr/bin/env python3
"""Heavyweight breadth check: are the stocks that move the index agreeing with the signal?

Bank Nifty is driven mostly by a handful of banks; Nifty by its top weights.
A CE alert is stronger when most heavyweights are above today's open and their
5m EMA20; a PE alert when most are below.

Usage:
    python breadth.py --symbol BANKNIFTY
    python breadth.py --symbol NIFTY
"""
import argparse
import warnings

warnings.filterwarnings("ignore")

HEAVY = {
    "BANKNIFTY": ["HDFCBANK.NS", "ICICIBANK.NS", "SBIN.NS", "KOTAKBANK.NS", "AXISBANK.NS", "INDUSINDBK.NS"],
    "NIFTY": ["HDFCBANK.NS", "RELIANCE.NS", "ICICIBANK.NS", "INFY.NS", "BHARTIARTL.NS", "TCS.NS", "LT.NS", "ITC.NS"],
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--symbol", default="BANKNIFTY")
    a = ap.parse_args()
    import yfinance as yf
    tick = HEAVY[a.symbol.upper()]
    data = yf.download(tick, period="2d", interval="5m", progress=False, group_by="ticker")
    bull = bear = 0
    for t in tick:
        try:
            d = data[t].dropna()
            d = d[d.index.date == d.index[-1].date()]
            c, o = d["Close"].iloc[-1], d["Open"].iloc[0]
            e = d["Close"].ewm(span=20, adjust=False).mean().iloc[-1]
            chg = (c / o - 1) * 100
            state = "bullish" if c > o and c > e else "bearish" if c < o and c < e else "mixed"
            bull += state == "bullish"; bear += state == "bearish"
            print(f"{t:<15} {c:>10.2f}  {chg:+.2f}% from open  vs EMA20 {'above' if c > e else 'below'}  -> {state}")
        except Exception as ex:
            print(f"{t:<15} n/a ({ex})")
    n = len(tick)
    verdict = "SUPPORTS CE" if bull >= 0.6 * n else "SUPPORTS PE" if bear >= 0.6 * n else "MIXED - lower conviction"
    print(f"\nBreadth: {bull} bullish / {bear} bearish of {n} -> {verdict}")


if __name__ == "__main__":
    main()
