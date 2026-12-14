#!/usr/bin/env python3
"""Pattern-based CE/PE alert engine for NIFTY / BANK NIFTY.

Reads OHLC candles (from fetch_data.py or any broker/TradingView CSV), detects
the chart and candlestick patterns described in references/patterns.md, scores
them against trend / levels / confirmation, and prints an alert:

    BUY CE / BUY PE / WAIT (trigger pending) / NO TRADE
    with entry, stop loss, target 1, target 2, risk:reward and the reasons.

Usage:
    python analyze.py --csv nifty_5m.csv --symbol NIFTY
    python analyze.py --symbol BANKNIFTY --interval 5m          # fetch live, then analyse
    python analyze.py --csv bn.csv --symbol BANKNIFTY --premium 210 --chart bn.png --json bn.json

Index-level stops and targets are the primary output. If --premium is given,
an approximate option-premium SL/target is added using a delta (default 0.5
for ATM); theta and IV changes are not modelled.
"""
import argparse
import json
import math
import os
import sys
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

STRIKE_STEP = {"NIFTY": 50, "BANKNIFTY": 100, "FINNIFTY": 50}
IST = "Asia/Kolkata"

# ---------------------------------------------------------------- data ----

def load_csv(path):
    df = pd.read_csv(path)
    cols = {c: c.strip().lower() for c in df.columns}
    df = df.rename(columns=cols)
    tcol = next((c for c in df.columns if c in ("datetime", "date", "time", "timestamp", "date_time")), df.columns[0])
    if "date" in df.columns and "time" in df.columns and tcol == "date":
        df["datetime"] = df["date"].astype(str) + " " + df["time"].astype(str)
        tcol = "datetime"
    raw = df[tcol]
    if pd.api.types.is_numeric_dtype(raw):           # TradingView export: unix seconds (UTC)
        unit = "ms" if raw.max() > 1e11 else "s"
        ts = pd.to_datetime(raw, unit=unit, utc=True)
    else:
        ts = pd.to_datetime(raw, utc=False, errors="coerce")
        if ts.dt.tz is None and ts.isna().all():
            ts = pd.to_datetime(raw, utc=True, errors="coerce")
    if ts.dt.tz is None:
        ts = ts.dt.tz_localize(IST)
    else:
        ts = ts.dt.tz_convert(IST)
    out = pd.DataFrame({
        "Open": pd.to_numeric(df["open"], errors="coerce"),
        "High": pd.to_numeric(df["high"], errors="coerce"),
        "Low": pd.to_numeric(df["low"], errors="coerce"),
        "Close": pd.to_numeric(df["close"], errors="coerce"),
        "Volume": pd.to_numeric(df["volume"], errors="coerce") if "volume" in df.columns else 0.0,
    })
    out.index = ts
    out.index.name = "Datetime"
    return out.dropna(subset=["Open", "High", "Low", "Close"]).sort_index()


def infer_interval(df):
    d = pd.Series(df.index).diff().dropna()
    d = d[d < pd.Timedelta(hours=6)]
    return d.median() if len(d) else pd.Timedelta(minutes=5)


def drop_forming_bar(df, now=None):
    """Remove the last candle if it hasn't closed yet (live data)."""
    iv = infer_interval(df)
    now = now or pd.Timestamp.now(tz=IST)
    if len(df) and df.index[-1] + iv > now:
        return df.iloc[:-1], True
    return df, False

# ---------------------------------------------------------- indicators ----

def ema(s, n):
    return s.ewm(span=n, adjust=False).mean()


def rsi(close, n=14):
    d = close.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    rs = up / dn.replace(0, np.nan)
    return (100 - 100 / (1 + rs)).fillna(50)


def atr(df, n=14):
    pc = df["Close"].shift()
    tr = pd.concat([df["High"] - df["Low"], (df["High"] - pc).abs(), (df["Low"] - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()


def session_vwap(df):
    if df["Volume"].fillna(0).sum() <= 0:
        return None
    tp = (df["High"] + df["Low"] + df["Close"]) / 3
    day = df.index.date
    pv = (tp * df["Volume"]).groupby(day).cumsum()
    vv = df["Volume"].groupby(day).cumsum().replace(0, np.nan)
    return pv / vv


def supertrend(df, n=10, mult=3.0):
    """Classic Supertrend; returns (line, direction +1/-1)."""
    a = atr(df, n)
    hl2 = (df["High"] + df["Low"]) / 2
    ub, lb = (hl2 + mult * a).values, (hl2 - mult * a).values
    c = df["Close"].values
    fu, fl = ub.copy(), lb.copy()
    d = np.ones(len(df)); line = np.zeros(len(df))
    for i in range(1, len(df)):
        fu[i] = ub[i] if (ub[i] < fu[i - 1] or c[i - 1] > fu[i - 1]) else fu[i - 1]
        fl[i] = lb[i] if (lb[i] > fl[i - 1] or c[i - 1] < fl[i - 1]) else fl[i - 1]
        if d[i - 1] == 1:
            d[i] = -1 if c[i] < fl[i] else 1
        else:
            d[i] = 1 if c[i] > fu[i] else -1
        line[i] = fl[i] if d[i] == 1 else fu[i]
    return pd.Series(line, index=df.index), pd.Series(d, index=df.index)


def add_indicators(df):
    df = df.copy()
    df["EMA20"] = ema(df["Close"], 20)
    df["EMA50"] = ema(df["Close"], 50)
    df["RSI"] = rsi(df["Close"])
    df["ATR"] = atr(df)
    v = session_vwap(df)
    df["VWAP"] = v if v is not None else np.nan
    df["ST"], df["ST_DIR"] = supertrend(df)
    return df


def htf_trend(df):
    iv = infer_interval(df)
    rule = "15min" if iv < pd.Timedelta(minutes=15) else "60min"
    h = df[["Open", "High", "Low", "Close"]].resample(rule, origin="start_day", offset="15min").agg(
        {"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
    if len(h) < 25:
        return 0, rule
    e = ema(h["Close"], 20)
    if h["Close"].iloc[-1] > e.iloc[-1] and e.iloc[-1] > e.iloc[-4]:
        return 1, rule
    if h["Close"].iloc[-1] < e.iloc[-1] and e.iloc[-1] < e.iloc[-4]:
        return -1, rule
    return 0, rule

# -------------------------------------------------------------- levels ----

def swings(df, k=3, end=None):
    end = len(df) if end is None else end
    H, L = df["High"].values, df["Low"].values
    sh, sl = [], []
    for i in range(k, end - k):
        if H[i] == H[i - k:i + k + 1].max():
            sh.append(i)
        if L[i] == L[i - k:i + k + 1].min():
            sl.append(i)
    return sh, sl


def key_levels(df):
    levels = {}
    days = sorted(set(df.index.date))
    if len(days) >= 2:
        prev = df[df.index.date == days[-2]]
        ph, pl, pc = prev["High"].max(), prev["Low"].min(), prev["Close"].iloc[-1]
        p = (ph + pl + pc) / 3
        bc = (ph + pl) / 2
        tc = 2 * p - bc
        levels.update({"PDH": ph, "PDL": pl, "PDC": pc, "Pivot": p,
                       "CPR TC": max(tc, bc), "CPR BC": min(tc, bc),
                       "R1": 2 * p - pl, "S1": 2 * p - ph,
                       "R2": p + (ph - pl), "S2": p - (ph - pl)})
    today = df[df.index.date == days[-1]]
    if len(today):
        levels["Day Open"] = today["Open"].iloc[0]
        t0 = today.index[0]
        orng = today[today.index < t0 + pd.Timedelta(minutes=15)]
        if len(orng) and today.index[-1] >= t0 + pd.Timedelta(minutes=15):
            levels["ORH"] = orng["High"].max()
            levels["ORL"] = orng["Low"].min()
        levels["Day High"] = today["High"].max()
        levels["Day Low"] = today["Low"].min()
    return levels


def cpr_day_type(levels):
    """Narrow CPR -> trending day, wide CPR -> range day (Central Pivot Range width)."""
    if "CPR TC" not in levels:
        return "unknown", None
    w = (levels["CPR TC"] - levels["CPR BC"]) / levels["Pivot"] * 100
    if w < 0.20:
        return "trend (narrow CPR)", w
    if w > 0.50:
        return "range (wide CPR)", w
    return "normal", w


def sr_levels(df, lookback=150):
    """Swing-high/low clusters plus pivot levels -> sorted list of (price, label)."""
    sub = df.iloc[-lookback:]
    off = len(df) - len(sub)
    sh, sl = swings(sub)
    a = df["ATR"].iloc[-1]
    pts = [(sub["High"].iloc[i], "swing high") for i in sh] + [(sub["Low"].iloc[i], "swing low") for i in sl]
    pts.sort()
    clusters = []
    for p, lab in pts:
        if clusters and abs(p - clusters[-1][0]) <= 0.3 * a:
            c = clusters[-1]
            c[0] = (c[0] * c[2] + p) / (c[2] + 1)
            c[2] += 1
        else:
            clusters.append([p, lab, 1])
    out = [(c[0], f"{c[1]} x{c[2]}") for c in clusters]
    out += [(v, k) for k, v in key_levels(df).items() if k not in ("Day High", "Day Low")]
    return sorted(out)


def nearest(levels, price, side):
    if side == "below":
        c = [l for l in levels if l[0] < price]
        return c[-1] if c else None
    c = [l for l in levels if l[0] > price]
    return c[0] if c else None

# ----------------------------------------------------- candle patterns ----

def _c(df, i):
    o, h, l, c = (df[x].iloc[i] for x in ("Open", "High", "Low", "Close"))
    body = abs(c - o)
    rng = max(h - l, 1e-9)
    return dict(o=o, h=h, l=l, c=c, body=body, rng=rng, up=h - max(o, c), lo=min(o, c) - l,
                green=c > o, red=c < o)


def prior_trend(df, i, n=6):
    """+1 up / -1 down / 0 flat for the bars leading into bar i."""
    if i - n < 0:
        return 0
    move = df["Close"].iloc[i - 1] - df["Close"].iloc[i - n]
    a = df["ATR"].iloc[i]
    if move > 0.8 * a:
        return 1
    if move < -0.8 * a:
        return -1
    return 0


def candle_patterns(df, i):
    """Return list of dicts for patterns completing at bar i."""
    out = []
    if i < 3:
        return out
    avg_body = (df["Close"] - df["Open"]).abs().iloc[max(0, i - 10):i].mean() or 1e-9
    c0, c1, c2 = _c(df, i), _c(df, i - 1), _c(df, i - 2)
    tr = prior_trend(df, i)

    def add(name, d, bars, strength):
        lo = min(df["Low"].iloc[i - bars + 1:i + 1])
        hi = max(df["High"].iloc[i - bars + 1:i + 1])
        out.append(dict(kind="candle", name=name, dir=d, bar=i, bars=bars, strength=strength,
                        trigger=hi if d > 0 else lo, stop_ref=lo if d > 0 else hi))

    # Engulfing
    if c1["red"] and c0["green"] and c0["o"] <= c1["c"] and c0["c"] >= c1["o"] and c0["body"] > 0.8 * avg_body and tr <= 0:
        add("Bullish Engulfing", 1, 2, 22)
    if c1["green"] and c0["red"] and c0["o"] >= c1["c"] and c0["c"] <= c1["o"] and c0["body"] > 0.8 * avg_body and tr >= 0:
        add("Bearish Engulfing", -1, 2, 22)
    # Hammer family / pin bars
    small_body = c0["body"] <= 0.35 * c0["rng"]
    if small_body and c0["lo"] >= 2 * max(c0["body"], 0.05 * c0["rng"]) and c0["up"] <= 0.25 * c0["rng"]:
        if tr < 0:
            add("Hammer / Bullish Pin Bar", 1, 1, 15)
        elif tr > 0:
            add("Hanging Man", -1, 1, 12)
    if small_body and c0["up"] >= 2 * max(c0["body"], 0.05 * c0["rng"]) and c0["lo"] <= 0.25 * c0["rng"]:
        if tr > 0:
            add("Shooting Star / Bearish Pin Bar", -1, 1, 15)
        elif tr < 0:
            add("Inverted Hammer", 1, 1, 12)
    # Doji variants
    if c0["body"] <= 0.1 * c0["rng"] and c0["rng"] > 0.5 * df["ATR"].iloc[i]:
        if c0["up"] <= 0.1 * c0["rng"] and tr < 0:
            add("Dragonfly Doji", 1, 1, 13)
        elif c0["lo"] <= 0.1 * c0["rng"] and tr > 0:
            add("Gravestone Doji", -1, 1, 13)
    # Marubozu
    if c0["body"] >= 0.9 * c0["rng"] and c0["body"] >= 1.8 * avg_body:
        add("Bullish Marubozu" if c0["green"] else "Bearish Marubozu", 1 if c0["green"] else -1, 1, 14)
    # Harami
    if c1["body"] > 1.2 * avg_body and c0["body"] < 0.5 * c1["body"] and \
            max(c0["o"], c0["c"]) <= max(c1["o"], c1["c"]) and min(c0["o"], c0["c"]) >= min(c1["o"], c1["c"]):
        if c1["red"] and tr <= 0:
            add("Bullish Harami", 1, 2, 12)
        elif c1["green"] and tr >= 0:
            add("Bearish Harami", -1, 2, 12)
    # Piercing / Dark cloud
    mid1 = (c1["o"] + c1["c"]) / 2
    if c1["red"] and c1["body"] > avg_body and c0["green"] and c0["o"] <= c1["c"] and mid1 < c0["c"] < c1["o"] and tr <= 0:
        add("Piercing Line", 1, 2, 18)
    if c1["green"] and c1["body"] > avg_body and c0["red"] and c0["o"] >= c1["c"] and c1["o"] < c0["c"] < mid1 and tr >= 0:
        add("Dark Cloud Cover", -1, 2, 18)
    # Morning / Evening star (doji star variant)
    mid2 = (c2["o"] + c2["c"]) / 2
    star_small = c1["body"] < 0.5 * avg_body
    tr3 = prior_trend(df, i - 2)
    if c2["red"] and c2["body"] > avg_body and star_small and c0["green"] and c0["c"] > mid2 and tr3 <= 0:
        add("Morning Doji Star" if c1["body"] <= 0.1 * c1["rng"] else "Morning Star", 1, 3, 25)
    if c2["green"] and c2["body"] > avg_body and star_small and c0["red"] and c0["c"] < mid2 and tr3 >= 0:
        add("Evening Doji Star" if c1["body"] <= 0.1 * c1["rng"] else "Evening Star", -1, 3, 25)
    # Three soldiers / crows
    cs = [c2, c1, c0]
    if all(x["green"] and x["body"] > 0.6 * avg_body and x["up"] < 0.4 * x["body"] for x in cs) and c2["c"] < c1["c"] < c0["c"]:
        add("Three White Soldiers", 1, 3, 22)
    if all(x["red"] and x["body"] > 0.6 * avg_body and x["lo"] < 0.4 * x["body"] for x in cs) and c2["c"] > c1["c"] > c0["c"]:
        add("Three Black Crows", -1, 3, 22)
    # Volatility contraction (direction set later by breakout)
    if c0["h"] < c1["h"] and c0["l"] > c1["l"]:
        out.append(dict(kind="volatility", name="Inside Bar", dir=0, bar=i, bars=2, strength=10,
                        trigger_up=c0["h"], trigger_dn=c0["l"]))
    rngs = (df["High"] - df["Low"]).iloc[i - 3:i + 1].values
    if len(rngs) == 4 and rngs[-1] < rngs[:-1].min():
        out.append(dict(kind="volatility", name="NR4", dir=0, bar=i, bars=4, strength=10,
                        trigger_up=c0["h"], trigger_dn=c0["l"]))
    return out

# ------------------------------------------------------ chart patterns ----

def _fresh_cross(df, j, level_fn, d, filt):
    """Close of bar j beyond level (by filt) while close of j-1 was not."""
    c, pc = df["Close"].iloc[j], df["Close"].iloc[j - 1]
    lv, plv = level_fn(j), level_fn(j - 1)
    if d > 0:
        return c > lv + filt and pc <= plv + filt
    return c < lv - filt and pc >= plv - filt


def chart_patterns(df, j, window=60):
    """Patterns formed before bar j that break out ON bar j."""
    out = []
    if j < 30:
        return out
    a = df["ATR"].iloc[j - 1]
    filt = 0.1 * a
    H, L, C = df["High"].values, df["Low"].values, df["Close"].values
    start = max(0, j - window)
    sh, sl = swings(df.iloc[:j], k=3)
    sh = [i for i in sh if i >= start]
    sl = [i for i in sl if i >= start]
    tol = max(0.4 * a, 0.0012 * C[j])

    def mk(name, d, level, target, strength, extra=""):
        out.append(dict(kind="chart", name=name, dir=d, bar=j, level=float(level),
                        target=float(target), strength=strength, note=extra))

    # Double / triple top & bottom (horizontal congestion)
    if len(sh) >= 2:
        p1, p2 = sh[-2], sh[-1]
        if abs(H[p1] - H[p2]) <= tol and p2 - p1 >= 5:
            neck = L[p1:p2 + 1].min()
            if _fresh_cross(df, j, lambda _: neck, -1, filt):
                top = max(H[p1], H[p2])
                if len(sh) >= 3 and abs(H[sh[-3]] - top) <= tol and p1 - sh[-3] >= 5:
                    low = L[sh[-3]:p2 + 1].min()
                    mk("Triple Top", -1, neck, low - (top - low), 40)
                else:
                    mk("Double Top (M)", -1, neck, neck - (top - neck), 40)
    if len(sl) >= 2:
        t1, t2 = sl[-2], sl[-1]
        if abs(L[t1] - L[t2]) <= tol and t2 - t1 >= 5:
            neck = H[t1:t2 + 1].max()
            if _fresh_cross(df, j, lambda _: neck, 1, filt):
                bot = min(L[t1], L[t2])
                if len(sl) >= 3 and abs(L[sl[-3]] - bot) <= tol and t1 - sl[-3] >= 5:
                    high = H[sl[-3]:t2 + 1].max()
                    mk("Triple Bottom", 1, neck, high + (high - bot), 40)
                else:
                    mk("Double Bottom (W)", 1, neck, neck + (neck - bot), 40)

    # Head & shoulders / inverse
    if len(sh) >= 3:
        a1, b1, c1 = sh[-3], sh[-2], sh[-1]
        head = H[b1]
        if head > H[a1] and head > H[c1] and abs(H[a1] - H[c1]) <= 0.35 * (head - min(H[a1], H[c1])) + tol:
            ta = a1 + int(np.argmin(L[a1:b1 + 1])); tb = b1 + int(np.argmin(L[b1:c1 + 1]))
            if tb != ta:
                slope = (L[tb] - L[ta]) / (tb - ta)
                neck = lambda x: L[ta] + slope * (x - ta)
                if _fresh_cross(df, j, neck, -1, filt):
                    hgt = head - neck(b1)
                    mk("Head & Shoulders", -1, neck(j), neck(j) - hgt, 45)
    if len(sl) >= 3:
        a1, b1, c1 = sl[-3], sl[-2], sl[-1]
        head = L[b1]
        if head < L[a1] and head < L[c1] and abs(L[a1] - L[c1]) <= 0.35 * (max(L[a1], L[c1]) - head) + tol:
            ta = a1 + int(np.argmax(H[a1:b1 + 1])); tb = b1 + int(np.argmax(H[b1:c1 + 1]))
            if tb != ta:
                slope = (H[tb] - H[ta]) / (tb - ta)
                neck = lambda x: H[ta] + slope * (x - ta)
                if _fresh_cross(df, j, neck, 1, filt):
                    hgt = neck(b1) - head
                    mk("Inverse Head & Shoulders", 1, neck(j), neck(j) + hgt, 45)

    # Triangles & wedges (trend lines through last 2-3 swing highs / lows)
    hs = [i for i in sh if i >= j - 45][-3:]
    ls = [i for i in sl if i >= j - 45][-3:]
    if len(hs) >= 2 and len(ls) >= 2:
        uh = np.polyfit(hs, H[hs], 1); ul = np.polyfit(ls, L[ls], 1)
        up = lambda x: np.polyval(uh, x); lo = lambda x: np.polyval(ul, x)
        x0 = min(hs[0], ls[0])
        w0, w1 = up(x0) - lo(x0), up(j - 1) - lo(j - 1)
        flat = 0.04 * a
        su, sd = uh[0], ul[0]
        span_ok = (j - x0) >= 12
        inside = all(lo(x) - 0.4 * a <= C[x] <= up(x) + 0.4 * a for x in range(x0, j))
        if span_ok and inside and w1 > 0 and w0 > 0:
            name = None
            converging = w1 < 0.85 * w0
            if abs(su) <= flat and sd > flat:
                name = "Ascending Triangle"
            elif su < -flat and abs(sd) <= flat:
                name = "Descending Triangle"
            elif su < -flat and sd > flat:
                name = "Symmetrical Triangle"
            elif su > flat and sd > flat and converging and len(hs) + len(ls) >= 5:
                name = "Rising Wedge"
            elif su < -flat and sd < -flat and converging and len(hs) + len(ls) >= 5:
                name = "Falling Wedge"
            elif w1 > 1.3 * w0 and su > flat and sd < -flat:
                name = "Broadening Formation"
            if name:
                height = w0
                for d, fn in ((1, up), (-1, lo)):
                    if _fresh_cross(df, j, fn, d, filt):
                        lvl = fn(j)
                        if name == "Rising Wedge" and d < 0:
                            tgt = L[x0:j].min()
                        else:
                            tgt = lvl + d * height
                        st = 30 if "Wedge" in name or "Broadening" in name else 40
                        mk(f"{name} breakout {'up' if d > 0 else 'down'}", d, lvl, tgt, st)

    # Rectangle / range breakout
    for W in (30, 24, 18):
        s = j - W
        if s < 0:
            continue
        res, sup = H[s:j].max(), L[s:j].min()
        hgt = res - sup
        if not (1.0 * a <= hgt <= 4.0 * a):
            continue
        t_res = sum(1 for i in range(s, j) if H[i] >= res - 0.25 * a)
        t_sup = sum(1 for i in range(s, j) if L[i] <= sup + 0.25 * a)
        if t_res >= 2 and t_sup >= 2:
            if _fresh_cross(df, j, lambda _: res, 1, filt):
                mk("Rectangle breakout up", 1, res, res + hgt, 40)
            elif _fresh_cross(df, j, lambda _: sup, -1, filt):
                mk("Rectangle breakout down", -1, sup, sup - hgt, 40)
            break

    # Flag / pennant: sharp pole then shallow counter-trend consolidation
    for pole_len in (5, 8):
        for cons_len in (4, 6, 9):
            pe = j - cons_len          # pole end index
            ps = pe - pole_len
            if ps < 0:
                continue
            move = C[pe] - C[ps]
            if abs(move) < 3.0 * a:
                continue
            d = 1 if move > 0 else -1
            ch, cl = H[pe + 1:j].max(), L[pe + 1:j].min()
            retr = (H[pe] - cl) / abs(move) if d > 0 else (ch - L[pe]) / abs(move)
            if retr > 0.5:
                continue
            lvl = max(ch, H[pe]) if d > 0 else min(cl, L[pe])
            if _fresh_cross(df, j, lambda _: lvl, d, filt):
                mk(f"{'Bull' if d > 0 else 'Bear'} Flag/Pennant", d, lvl, lvl + d * abs(move), 40)
                break
        else:
            continue
        break

    # Opening range (first 15 min) breakout
    kl = key_levels(df.iloc[:j + 1])
    if "ORH" in kl:
        orh, orl = kl["ORH"], kl["ORL"]
        h = orh - orl
        if h > 0.3 * a:
            if _fresh_cross(df, j, lambda _: orh, 1, filt):
                mk("Opening Range Breakout up", 1, orh, orh + max(h, 2 * a), 30)
            elif _fresh_cross(df, j, lambda _: orl, -1, filt):
                mk("Opening Range Breakdown", -1, orl, orl - max(h, 2 * a), 30)

    # Previous-day high / low breakout (support/resistance violation)
    if "PDH" in kl and _fresh_cross(df, j, lambda _: kl["PDH"], 1, filt):
        mk("Previous Day High breakout", 1, kl["PDH"], kl.get("R1", kl["PDH"] + 2 * a)
           if kl.get("R1", 0) > C[j] + a else kl["PDH"] + 3 * a, 30)
    if "PDL" in kl and _fresh_cross(df, j, lambda _: kl["PDL"], -1, filt):
        mk("Previous Day Low breakdown", -1, kl["PDL"], kl.get("S1", kl["PDL"] - 2 * a)
           if kl.get("S1", 1e12) < C[j] - a else kl["PDL"] - 3 * a, 30)
    return out

# -------------------------------------------------------------- engine ----

def build_signal(df, symbol, rr_min=1.5, buffer_atr=0.1, min_sl_atr=0.5, vix=None):
    n = len(df)
    last = n - 1
    a = df["ATR"].iloc[last]
    price = df["Close"].iloc[last]
    levels = sr_levels(df)
    kl_now = key_levels(df)
    day_type, cpr_w = cpr_day_type(kl_now)
    htf, htf_rule = htf_trend(df)
    vol_ok = df["Volume"].fillna(0).sum() > 0
    candidates = []

    # chart patterns: breakout on last bar (fresh) or on bar before and held (confirmed by 2 closes)
    for j, confirmed in ((last - 1, True), (last, False)):
        for p in chart_patterns(df, j):
            if confirmed and not ((df["Close"].iloc[last] - p["level"]) * p["dir"] > 0):
                continue
            p["confirmed"] = confirmed
            bj = p["bar"]
            p["stop"] = df["Low"].iloc[bj] - buffer_atr * a if p["dir"] > 0 else df["High"].iloc[bj] + buffer_atr * a
            p["actionable"] = True
            candidates.append(p)

    # candle patterns: completed on bar before and triggered by last bar, or completed on last bar (pending trigger)
    for j, confirmed in ((last - 1, True), (last, False)):
        for p in candle_patterns(df, j):
            if p["kind"] == "volatility":
                if confirmed:
                    up_t, dn_t = p["trigger_up"], p["trigger_dn"]
                    c = df["Close"].iloc[last]
                    if c > up_t:
                        p.update(dir=1, trigger=up_t, stop_ref=dn_t)
                    elif c < dn_t:
                        p.update(dir=-1, trigger=dn_t, stop_ref=up_t)
                    else:
                        continue
                    p["kind"] = "candle"
                    p["confirmed"] = True
                    p["actionable"] = True
                else:
                    continue
            else:
                if confirmed:
                    c = df["Close"].iloc[last]
                    p["confirmed"] = (c - p["trigger"]) * p["dir"] > 0
                    p["actionable"] = p["confirmed"]
                    if not p["confirmed"]:
                        continue
                else:
                    p["confirmed"] = False
                    p["actionable"] = False
            p["stop"] = p["stop_ref"] - p["dir"] * buffer_atr * a
            candidates.append(p)

    if not candidates:
        return dict(action="NO TRADE", reason="No completed pattern or breakout on the latest candles.",
                    price=price, levels=levels, htf=htf, htf_rule=htf_rule, candidates=[])

    e20, e50 = df["EMA20"].iloc[last], df["EMA50"].iloc[last]
    r = df["RSI"].iloc[last]
    vwap = df["VWAP"].iloc[last]
    avg_vol = df["Volume"].iloc[-21:-1].mean() if vol_ok else 0

    for p in candidates:
        d = p["dir"]
        score, why = p["strength"], [f"{p['name']} ({'confirmed' if p['confirmed'] else 'pending trigger'})"]
        trend = 1 if (price > e20 > e50) else -1 if (price < e20 < e50) else 0
        if trend == d:
            score += 15; why.append("trend aligned (price vs EMA20/EMA50)")
        elif trend == -d:
            score -= 15; why.append("AGAINST trend (EMA20/EMA50)")
        if htf == d:
            score += 10; why.append(f"higher timeframe ({htf_rule}) agrees")
        elif htf == -d:
            score -= 10; why.append(f"higher timeframe ({htf_rule}) disagrees")
        if vol_ok and not math.isnan(vwap):
            if (price - vwap) * d > 0:
                score += 5; why.append("on the right side of VWAP")
            else:
                score -= 5; why.append("wrong side of VWAP")
        if d > 0:
            if 50 <= r <= 70: score += 5
            elif r > 75: score -= 10; why.append(f"RSI {r:.0f} overbought")
        else:
            if 30 <= r <= 50: score += 5
            elif r < 25: score -= 10; why.append(f"RSI {r:.0f} oversold")
        if p["kind"] == "candle":
            lvl = nearest(levels, price + 0.3 * a, "below") if d > 0 else nearest(levels, price - 0.3 * a, "above")
            ref = df["Low"].iloc[p["bar"]] if d > 0 else df["High"].iloc[p["bar"]]
            if lvl and abs(ref - lvl[0]) <= 0.4 * a:
                score += 15; why.append(f"formed at {'support' if d > 0 else 'resistance'} {lvl[0]:.0f} ({lvl[1]})")
            else:
                score -= 10; why.append("not at a key level (open space)")
        st = df["ST_DIR"].iloc[last]
        if st == d:
            score += 5; why.append("Supertrend(10,3) agrees")
        else:
            score -= 5; why.append("Supertrend(10,3) disagrees")
        if p["kind"] == "chart":
            if day_type.startswith("trend"):
                score += 5; why.append("narrow CPR: trend-day odds favour breakouts")
            elif day_type.startswith("range"):
                score -= 5; why.append("wide CPR: range-day odds, breakouts fail more often")
            bb = p["bar"]
            if abs(df["Close"].iloc[bb] - df["Open"].iloc[bb]) > df["ATR"].iloc[bb - 1]:
                score += 5; why.append("breakout candle body > ATR (momentum spike)")
        if p["confirmed"]:
            score += 10
        if vol_ok and avg_vol > 0 and df["Volume"].iloc[p["bar"]] > 1.5 * avg_vol:
            score += 10; why.append("volume above 1.5x average")
        p["score"], p["why"] = score, why

    # confluence / conflict
    for p in candidates:
        same = [q for q in candidates if q is not p and q["dir"] == p["dir"]]
        opp = [q for q in candidates if q["dir"] == -p["dir"]]
        if same:
            p["score"] += min(20, 10 * len(same)); p["why"].append("confluence: " + ", ".join(q["name"] for q in same))
        if opp:
            p["score"] -= 15; p["why"].append("conflict: " + ", ".join(q["name"] for q in opp))

    best = max(candidates, key=lambda q: (q["actionable"], q["score"]))
    d = best["dir"]
    entry = price if best["actionable"] else best.get("trigger", price)
    stop = best["stop"]
    if abs(entry - stop) < min_sl_atr * a:
        stop = entry - d * min_sl_atr * a
    risk = abs(entry - stop)
    if best["kind"] == "chart":
        t2 = best["target"]
    else:
        opp_lvl = nearest(levels, entry + d * 0.5 * a, "above" if d > 0 else "below")
        t2 = opp_lvl[0] if opp_lvl and abs(opp_lvl[0] - entry) >= 1.5 * risk else entry + d * 2 * risk
    obstacle = nearest(levels, entry + d * 0.3 * a, "above" if d > 0 else "below")
    t1 = entry + d * risk
    if obstacle and (obstacle[0] - entry) * d >= risk and (t2 - obstacle[0]) * d > 0:
        t1 = obstacle[0]
    rr = abs(t2 - entry) / risk if risk else 0
    vix_band = None
    if vix and "PDC" in kl_now:
        em = kl_now["PDC"] * vix / 100 / math.sqrt(365)
        vix_band = (kl_now["PDC"] - em, kl_now["PDC"] + em, em)
        edge = vix_band[1] if d > 0 else vix_band[0]
        if (t2 - edge) * d > 0:
            best["score"] -= 5
            best["why"].append(f"T2 is beyond the India VIX 1-day expected range ({edge:.0f}); T1 is the realistic intraday exit")

    bar_time = df.index[last] + infer_interval(df)
    hhmm = bar_time.hour * 60 + bar_time.minute
    late, early = hhmm >= 15 * 60, hhmm < 9 * 60 + 30

    step = STRIKE_STEP.get(symbol.upper(), 50)
    atm = int(round(entry / step) * step)
    opt = "CE" if d > 0 else "PE"
    itm = atm - step if d > 0 else atm + step

    if (t2 - entry) * d <= 0:
        action, reason = "NO TRADE", "Price already beyond the pattern target."
    elif rr < rr_min:
        action, reason = "NO TRADE", f"Risk:reward {rr:.2f} below {rr_min}."
    elif late:
        action, reason = "NO TRADE", "After 15:00 IST: no fresh intraday entries."
    elif early:
        action, reason = "WAIT", "Before 09:30 IST: let the opening volatility settle."
    elif not best["actionable"]:
        action, reason = "WAIT", f"Pattern formed; enter only if a candle closes {'above' if d > 0 else 'below'} {entry:.2f}."
    elif best["score"] >= 60:
        action, reason = f"BUY {opt}", "Setup meets the score and risk:reward rules."
    elif best["score"] >= 45:
        action, reason = "WATCH", "Setup present but conviction is low (score < 60)."
    else:
        action, reason = "NO TRADE", "Score too low."

    return dict(action=action, reason=reason, symbol=symbol.upper(), direction="BULLISH" if d > 0 else "BEARISH",
                option=opt, atm_strike=atm, itm_strike=itm, pattern=best["name"], score=int(best["score"]),
                why=best["why"], price=float(price), entry=float(entry), stop=float(stop), t1=float(t1), t2=float(t2),
                risk_points=float(risk), rr=float(rr), atr=float(a), rsi=float(r), ema20=float(e20), ema50=float(e50),
                vwap=None if math.isnan(vwap) else float(vwap), htf=htf, htf_rule=htf_rule,
                bar_time=str(df.index[last]), levels=levels, key_levels=kl_now,
                day_type=day_type, cpr_width_pct=None if cpr_w is None else round(cpr_w, 3),
                supertrend=int(df["ST_DIR"].iloc[last]),
                vix=vix, vix_band=None if vix_band is None else [round(x, 1) for x in vix_band],
                candidates=[{k: (float(v) if isinstance(v, (np.floating,)) else v) for k, v in c.items()
                             if k in ("name", "dir", "score", "confirmed", "kind")} for c in candidates])


def premium_levels(sig, premium, delta):
    up_move = abs(sig["t1"] - sig["entry"]), abs(sig["t2"] - sig["entry"])
    return dict(premium=premium, delta=delta,
                sl=round(max(premium - delta * sig["risk_points"], 0.05), 2),
                t1=round(premium + delta * up_move[0], 2),
                t2=round(premium + delta * up_move[1], 2))


def format_alert(sig):
    if sig["action"] == "NO TRADE" and "entry" not in sig:
        return f"NO TRADE | {sig.get('reason')} | last price {sig['price']:.2f}"
    lines = [
        "=" * 60,
        f"{sig['symbol']}  |  {sig['action']}  |  candle closed {sig['bar_time']}",
        "=" * 60,
        f"Signal     : {sig['direction']} - {sig['pattern']}  (score {sig['score']}/100)",
        f"Option     : {sig['symbol']} {sig['atm_strike']} {sig['option']} (ATM)  or {sig['itm_strike']} {sig['option']} (1 ITM)",
        f"Spot now   : {sig['price']:.2f}",
        f"Entry      : {sig['entry']:.2f}",
        f"Stop loss  : {sig['stop']:.2f}   (risk {sig['risk_points']:.1f} pts)",
        f"Target 1   : {sig['t1']:.2f}   (book 50%, move SL to cost)",
        f"Target 2   : {sig['t2']:.2f}   (R:R {sig['rr']:.2f})",
    ]
    if sig.get("premium"):
        pm = sig["premium"]
        lines.append(f"Premium    : entry ~{pm['premium']}  SL ~{pm['sl']}  T1 ~{pm['t1']}  T2 ~{pm['t2']}  (delta {pm['delta']} approx)")
    lines.append(f"Context    : ATR {sig['atr']:.1f} | RSI {sig['rsi']:.0f} | EMA20 {sig['ema20']:.0f} | EMA50 {sig['ema50']:.0f}"
                 + (f" | VWAP {sig['vwap']:.0f}" if sig.get("vwap") else " | VWAP n/a (index has no volume)")
                 + f" | HTF {sig['htf_rule']}: {'up' if sig['htf'] > 0 else 'down' if sig['htf'] < 0 else 'flat'}")
    lines.append(f"Day type   : {sig['day_type']}" + (f" (CPR width {sig['cpr_width_pct']}%)" if sig.get('cpr_width_pct') is not None else "")
                 + f" | Supertrend {'up' if sig['supertrend'] > 0 else 'down'}"
                 + (f" | VIX {sig['vix']}: expected range {sig['vix_band'][0]:.0f}-{sig['vix_band'][1]:.0f}" if sig.get('vix_band') else ""))
    lines.append("Why        : " + "; ".join(sig["why"]))
    lines.append(f"Decision   : {sig['reason']}")
    lines.append("Not investment advice. Use your own judgement and position sizing.")
    return "\n".join(lines)


def plot(df, sig, path, bars=90):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    sub = df.iloc[-bars:]
    x = np.arange(len(sub))
    fig, ax = plt.subplots(figsize=(13, 6.5), dpi=110)
    for i, (o, h, l, c) in enumerate(sub[["Open", "High", "Low", "Close"]].values):
        col = "#16a34a" if c >= o else "#dc2626"
        ax.vlines(i, l, h, color=col, lw=0.8)
        ax.add_patch(plt.Rectangle((i - 0.35, min(o, c)), 0.7, max(abs(c - o), 1e-6), color=col))
    ax.plot(x, sub["EMA20"], lw=1, color="#2563eb", label="EMA20")
    ax.plot(x, sub["EMA50"], lw=1, color="#9333ea", label="EMA50")
    stc = np.where(sub["ST_DIR"] > 0, "#16a34a", "#dc2626")
    ax.scatter(x, sub["ST"], s=3, c=stc, label="Supertrend")
    if sub["VWAP"].notna().any():
        ax.plot(x, sub["VWAP"], lw=1, ls=":", color="#f59e0b", label="VWAP")
    lo, hi = sub["Low"].min(), sub["High"].max()
    for k, v in (sig.get("key_levels") or {}).items():
        if lo - (hi - lo) * 0.1 <= v <= hi + (hi - lo) * 0.1:
            ax.axhline(v, color="#9ca3af", lw=0.6, ls="--")
            ax.text(0, v, f" {k} {v:.0f}", fontsize=7, color="#6b7280", va="bottom")
    if "entry" in sig:
        for key, col in (("entry", "#111827"), ("stop", "#dc2626"), ("t1", "#16a34a"), ("t2", "#15803d")):
            ax.axhline(sig[key], color=col, lw=1.3)
            ax.text(len(sub) + 0.5, sig[key], f"{key.upper()} {sig[key]:.0f}", fontsize=8, color=col, va="center")
    ticks = np.linspace(0, len(sub) - 1, 8).astype(int)
    ax.set_xticks(ticks)
    ax.set_xticklabels([sub.index[t].strftime("%d %b %H:%M") for t in ticks], fontsize=8)
    ax.set_xlim(-1, len(sub) + 8)
    title = f"{sig.get('symbol', '')}  {sig['action']}"
    if "pattern" in sig:
        title += f"  |  {sig['pattern']}  |  score {sig['score']}"
    ax.set_title(title, fontsize=11)
    ax.legend(loc="upper left", fontsize=8)
    ax.grid(alpha=0.15)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def run(df, symbol, premium=None, delta=0.5, rr_min=1.5, drop_forming=True, now=None, vix=None):
    note = None
    if drop_forming:
        df, dropped = drop_forming_bar(df, now)
        if dropped:
            note = "Last (still forming) candle ignored."
    if len(df) < 60:
        sys.exit("Need at least 60 candles (e.g. 5 days of 5m data).")
    df = add_indicators(df)
    sig = build_signal(df, symbol, rr_min=rr_min, vix=vix)
    if note:
        sig["note"] = note
    if premium and "entry" in sig:
        sig["premium"] = premium_levels(sig, premium, delta)
    return df, sig


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--csv", help="OHLC CSV (Datetime,Open,High,Low,Close[,Volume]); omit to fetch live")
    ap.add_argument("--symbol", default="NIFTY")
    ap.add_argument("--interval", default="5m", help="used only when fetching")
    ap.add_argument("--days", type=int, default=5)
    ap.add_argument("--premium", type=float, help="current option premium, to estimate premium SL/targets")
    ap.add_argument("--delta", type=float, default=0.5)
    ap.add_argument("--rr-min", type=float, default=1.5)
    ap.add_argument("--keep-forming", action="store_true", help="don't drop the still-forming last candle")
    ap.add_argument("--vix", type=float, help="India VIX value (fetched automatically in live mode)")
    ap.add_argument("--chart", help="save annotated chart PNG here")
    ap.add_argument("--json", help="save signal JSON here")
    a = ap.parse_args()

    if a.csv:
        df = load_csv(a.csv)
    else:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from fetch_data import fetch, fetch_vix
        df = fetch(a.symbol, a.interval, a.days)
        if a.vix is None:
            a.vix = fetch_vix()
    df, sig = run(df, a.symbol, a.premium, a.delta, a.rr_min, not a.keep_forming, vix=a.vix)
    print(format_alert(sig))
    if sig.get("note"):
        print(sig["note"])
    if a.chart:
        plot(df, sig, a.chart)
        print(f"Chart saved: {a.chart}")
    if a.json:
        with open(a.json, "w") as f:
            json.dump(sig, f, indent=2, default=str)


if __name__ == "__main__":
    main()
