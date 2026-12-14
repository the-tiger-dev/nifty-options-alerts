# Indian index-options context (NIFTY / BANK NIFTY)

## Session and timing
- NSE cash/F&O hours: 09:15 to 15:30 IST, Mon to Fri, excluding NSE holidays.
- The engine refuses fresh entries before 09:30 (opening noise) and after 15:00 (theta and square-off risk).
- First 15-minute range (ORH/ORL) is a key intraday level. A break of it with a trend-aligned close is the Opening Range Breakout.

## Contract facts that CHANGE: verify every session
Expiry weekdays, which indices have weekly expiries, lot sizes and strike intervals have all been revised by SEBI/NSE in recent years. Never state them from memory. Look them up (NSE website or a current news search) and quote the source.
- Strike step used by the engine for ATM rounding: NIFTY 50, BANKNIFTY 100, FINNIFTY 50. Check the live option chain if strikes look off.
- Prefer the nearest liquid expiry. On expiry day, ATM premiums decay very fast after midday, so prefer 1-ITM or the next expiry.

## Converting an index signal into an option trade
- Bullish -> BUY CE; bearish -> BUY PE. ATM (delta ~0.5) is the default; 1-ITM (delta ~0.6) decays less and follows the index more closely.
- Approximate premium move = delta x index move. `--premium` uses this to translate the index SL/targets into premium levels. It ignores theta (time decay) and IV changes, so treat these premium levels as rough guides.
- High India VIX means expensive premiums and wider swings, so use smaller size. A falling VIX after an event (IV crush) can shrink premiums even when the index moves your way.
- Costs: brokerage, STT, exchange fees, GST and stamp duty. On small scalps they can exceed the edge, so check the round-trip breakeven before trading tiny targets.

## Ideas adopted from popular TradingView India scripts
Source: in.tradingview.com/scripts/banknifty and /scripts/bankniftytrading. The listing pages only show short previews, so these are the common ideas, not any author's exact code.

| Idea | How the skill uses it |
|---|---|
| **CPR (Central Pivot Range)** day type: narrow CPR means trend day, wide means range day | `Pivot=(H+L+C)/3`, `BC=(H+L)/2`, `TC=2*Pivot-BC` from the previous day. Width < 0.20% of price = trend day (breakouts +5), > 0.50% = range day (breakouts -5). TC/BC are also S/R levels |
| **India VIX expected move** | 1-day 1-sigma move = previous close x VIX/100 / sqrt(365). If T2 lies beyond that band, the alert warns that T1 is the realistic intraday exit (score -5) |
| **EMA + VWAP + Supertrend alignment** | Supertrend(10, 3) agreeing +5, disagreeing -5. VWAP side +/-5 only when volume exists; Yahoo index data has none, so VWAP is n/a for indices |
| **Opening range (first 5/15 min) high/low** | ORH/ORL added as levels; Opening Range Breakout detector (after 09:30) |
| **ATR spike** (bar body > ATR = momentum) | Breakout candle body > ATR adds +5 |
| **Inside bar setup** | Already in the rulebook (Fidelity volatility patterns) |
| **Bank Nifty puller/dragger, component tables, breadth** | `breadth.py`: heavyweights above/below today's open and EMA20; >= 60% agreeing supports the alert |
| **9/22 MA crossover with ATR filter, VWAP-8EMA scalping** | Not separate signals; the EMA20/50 + HTF + Supertrend filters cover the trend role. Mention them if the user asks for a crossover variant |
| **Expiry-date calculators, option-chain tables, straddle charts, OI** | Not automated (no free reliable OI feed). Check expiry/OI on NSE manually or by web search when needed |
| **Seasonal bank-stock strategy** | Positional idea, out of scope for intraday CE/PE alerts |

## Data sources
- `fetch_data.py` uses Yahoo Finance (`^NSEI`, `^NSEBANK`, `^INDIAVIX`). Free data may lag the exchange by a minute or more and carries no index volume.
- Exact real-time data needs a broker API (Zerodha Kite Connect, Upstox, Angel SmartAPI, Dhan, Fyers). Export or stream OHLC into a CSV with columns `Datetime,Open,High,Low,Close,Volume` and run `analyze.py --csv`.
- TradingView: chart -> "Export chart data" gives a compatible CSV (time column in UTC/epoch is handled if ISO-formatted).
