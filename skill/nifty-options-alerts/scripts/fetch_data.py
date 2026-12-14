#!/usr/bin/env python3
"""Fetch intraday OHLC candles for NIFTY 50 / BANK NIFTY and save them as CSV.

Usage:
    python fetch_data.py --symbol NIFTY --interval 5m --out nifty_5m.csv
    python fetch_data.py --symbol BANKNIFTY --interval 15m --days 10 --out bn.csv

Source: Yahoo Finance via yfinance (^NSEI, ^NSEBANK). Free data can lag the
exchange by a minute or more and index volume is reported as 0, so treat it as
near-live, not tick-live. If this host can't reach Yahoo, export candles from
your broker / TradingView as CSV and pass that CSV to analyze.py instead.
"""
import argparse
import sys

SYMBOLS = {"NIFTY": "^NSEI", "BANKNIFTY": "^NSEBANK", "FINNIFTY": "NIFTY_FIN_SERVICE.NS"}
# yfinance limits: 1m -> 7 days, 2m/5m/15m/30m -> 60 days
MAX_DAYS = {"1m": 7, "2m": 59, "5m": 59, "15m": 59, "30m": 59, "60m": 59, "1h": 59, "1d": 3650}


def fetch(symbol: str, interval: str = "5m", days: int = 5):
    try:
        import yfinance as yf
    except ImportError:
        sys.exit("yfinance missing: pip install yfinance pandas")
    ticker = SYMBOLS.get(symbol.upper(), symbol)
    days = min(days, MAX_DAYS.get(interval, 59))
    df = yf.download(ticker, period=f"{days}d", interval=interval,
                     progress=False, auto_adjust=False)
    if df is None or df.empty:
        sys.exit(f"No data returned for {ticker}. Network blocked or market data unavailable. "
                 "Fallback: export a CSV from your broker/TradingView and run analyze.py --csv.")
    if hasattr(df.columns, "levels") and df.columns.nlevels > 1:
        df.columns = df.columns.get_level_values(0)
    df = df[["Open", "High", "Low", "Close", "Volume"]].dropna()
    idx = df.index
    if idx.tz is None:
        idx = idx.tz_localize("UTC")
    df.index = idx.tz_convert("Asia/Kolkata")
    df.index.name = "Datetime"
    return df


def fetch_vix():
    """Latest India VIX close, or None if unavailable."""
    try:
        import yfinance as yf
        v = yf.download("^INDIAVIX", period="5d", interval="1d", progress=False)
        if v is None or v.empty:
            return None
        c = v["Close"]
        c = c.iloc[:, 0] if hasattr(c, "columns") else c
        return round(float(c.dropna().iloc[-1]), 2)
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--symbol", default="NIFTY", help="NIFTY | BANKNIFTY | FINNIFTY | raw Yahoo ticker")
    ap.add_argument("--interval", default="5m")
    ap.add_argument("--days", type=int, default=5)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    df = fetch(a.symbol, a.interval, a.days)
    out = a.out or f"{a.symbol.lower()}_{a.interval}.csv"
    df.to_csv(out)
    last = df.iloc[-1]
    print(f"Saved {len(df)} candles to {out}. Last candle {df.index[-1]} close {last['Close']:.2f}")


if __name__ == "__main__":
    main()
