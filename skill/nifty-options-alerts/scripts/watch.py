#!/usr/bin/env python3
"""Live watcher: re-checks NIFTY / BANKNIFTY every N seconds during market hours
and prints (and optionally sends to Telegram) each new BUY CE / BUY PE alert.

Usage:
    python watch.py --symbols NIFTY BANKNIFTY --interval 5m --every 60
    TELEGRAM_BOT_TOKEN=... TELEGRAM_CHAT_ID=... python watch.py --symbols BANKNIFTY

Runs 09:15-15:30 IST on weekdays; stops itself after the close.
Needs network access to Yahoo Finance (pip install yfinance pandas matplotlib).
"""
import argparse
import json
import os
import sys
import time
import urllib.parse
import urllib.request
import warnings

import pandas as pd

warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyze import format_alert, plot, run  # noqa: E402
from fetch_data import fetch, fetch_vix  # noqa: E402


def telegram(text, photo=None):
    tok, chat = os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not tok or not chat:
        return
    try:
        data = urllib.parse.urlencode({"chat_id": chat, "text": text[:4000]}).encode()
        urllib.request.urlopen(f"https://api.telegram.org/bot{tok}/sendMessage", data=data, timeout=10)
    except Exception as e:  # never let a notification failure stop the watcher
        print("telegram send failed:", e)


def market_open(now):
    if now.weekday() >= 5:
        return False
    m = now.hour * 60 + now.minute
    return 9 * 60 + 15 <= m <= 15 * 60 + 30


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--symbols", nargs="+", default=["NIFTY", "BANKNIFTY"])
    ap.add_argument("--interval", default="5m")
    ap.add_argument("--every", type=int, default=60, help="seconds between checks")
    ap.add_argument("--include-watch", action="store_true", help="also alert WATCH / WAIT setups")
    ap.add_argument("--outdir", default="alerts")
    a = ap.parse_args()
    os.makedirs(a.outdir, exist_ok=True)
    seen = {}
    vix, vix_t = None, 0
    while True:
        now = pd.Timestamp.now(tz="Asia/Kolkata")
        if not market_open(now):
            if now.hour * 60 + now.minute > 15 * 60 + 30:
                print("Market closed. Exiting.")
                return
            print(f"{now:%H:%M:%S} waiting for market open...")
            time.sleep(60)
            continue
        if time.time() - vix_t > 900:
            vix, vix_t = fetch_vix(), time.time()
        for sym in a.symbols:
            try:
                df, sig = run(fetch(sym, a.interval, 5), sym, vix=vix)
            except SystemExit as e:
                print(f"{sym}: {e}")
                continue
            except Exception as e:
                print(f"{sym}: error {e}")
                continue
            act = sig["action"]
            wanted = act.startswith("BUY") or (a.include_watch and act in ("WATCH", "WAIT"))
            key = (sym, sig.get("bar_time"), act)
            if wanted and seen.get(sym) != key:
                seen[sym] = key
                msg = format_alert(sig)
                print(msg)
                stamp = now.strftime("%Y%m%d_%H%M")
                png = os.path.join(a.outdir, f"{sym}_{stamp}.png")
                plot(df, sig, png)
                with open(os.path.join(a.outdir, f"{sym}_{stamp}.json"), "w") as f:
                    json.dump(sig, f, indent=2, default=str)
                telegram(msg)
            else:
                print(f"{now:%H:%M:%S} {sym} {act} @ {sig['price']:.2f}")
        time.sleep(a.every)


if __name__ == "__main__":
    main()
