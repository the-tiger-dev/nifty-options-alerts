---
name: nifty-options-alerts
description: Read live or recent NIFTY / BANK NIFTY charts, detect chart and candlestick patterns, and give a BUY CE / BUY PE / WAIT / NO TRADE alert with entry, stop loss and targets. Use for Indian index-option intraday signals, chart screenshots of Nifty or Bank Nifty, pattern checks, or backtesting the alert rules.
---

# NIFTY / BANK NIFTY pattern alerts (CE / PE)

Turns the chart the user has open, on any platform (TradingView, Angel One, Zerodha Kite, Upstox, Dhan, …), into one short answer. The answer is either `NO TRADE`, or one trade setup with the exact option contract, entry, stop loss and targets, plus the risk warning.

Where the rules come from:
- `references/patterns.md`: the Fidelity chart-pattern deck, the MATI 24-pattern cheat sheet and the Aditya candlestick guide.
- `references/indian_market.md`: indicator and Indian-market context (CPR, India VIX expected move, Supertrend, opening range, ATR spike, heavyweight breadth).

Read them for the logic; never paste their explanations into a reply.

## Session flow

**First message of the session**, e.g. "BANKNIFTY 5min chart is open in current tab, use nifty-options-alerts":
1. Read the symbol and timeframe from the chart header on the current tab. Use what is open, even if it differs from what the user typed.
2. **Set up the chart.** Using the platform's own indicator menu, add any of these that aren't already on it, in this order:
   - Supertrend (10, 3)
   - VWAP
   - EMA 20
   - EMA 50
   - RSI (14)
   - Pivot Points Standard / CPR, if the platform has it

   If the platform or plan limits how many indicators a chart can have, stop at the limit and compute the rest yourself (step 3 of the analysis). Don't change the symbol, timeframe, drawings or layout. Never touch order, buy/sell or funds controls.
3. Run the full analysis below and reply in the strict format. Don't report the setup steps.

**Every later "check"** (also "abhi ka analyse karo" or "check now"): don't add indicators again. Run the full analysis on the latest closed candle and reply in the strict format.

## Full analysis (every time: candles AND indicators, never indicators alone)

1. **Candles.** Read OHLC(V) from the page for exact prices: a read-only page script, the data window or the legend. Fall back to a screenshot only if the data can't be read. Use **closed** candles only; ignore the candle that is still forming.
2. **Price action.** Look for chart patterns, candlestick patterns, support/resistance, previous-day high/low, the opening range and CPR/pivots. Use the rules in `references/patterns.md` and the engine rules below.
3. **Indicators.** Read the values from the indicators on the chart. Cross-check them by computing from the candles:
   - EMA 20/50 trend
   - VWAP side
   - Supertrend direction
   - RSI
   - ATR
   - CPR width
   - higher-timeframe trend
4. **Score the setup** with the engine rules. Show a trade only when all three hold:
   - the score is **60 or more**
   - R:R is at least 1.5
   - a candle **close** confirms the breakout or pattern (a wick through a level doesn't count)
5. **Pick the contract.**
   - **Side:** bullish = CE, bearish = PE.
   - **Strike:** ATM, i.e. the index price rounded to the strike step. NIFTY 50, BANKNIFTY 100, SENSEX 100, FINNIFTY 50. For a stock, use the nearest listed strike.
   - **Expiry:** the nearest available one. If a broker tab or option list is open in the tab group, read the exact contract name, expiry and LTP from it, read-only. Otherwise write `nearest expiry` and verify the date with a quick search. Never quote an expiry or lot size from memory.
6. **Convert the index levels to premium**, using ATM delta ≈ 0.5:
   - SL premium = LTP − 0.5 × (index SL distance)
   - T1 premium = LTP + 0.5 × (index T1 distance)
   - T2 premium = LTP + 0.5 × (index T2 distance)

   Round to whole rupees. If no LTP is visible, write `Entry at LTP | SL LTP−<x> | T1 LTP+<y> | T2 LTP+<z>`.
7. **Information only.** Never place, modify or cancel orders, and never click buy/sell or add funds. The user decides and trades themselves.

## OUTPUT FORMAT: strict, always short

No trade (this also covers WAIT, WATCH, a score below 60 and any unconfirmed setup):
```
NO TRADE
```

Trade setup (score 60 or more):
```
TRADE SETUP (score <score>/100)
BUY <SYMBOL> <EXPIRY> <STRIKE> <CE|PE>
Entry ₹<premium> | SL ₹<premium> | T1 ₹<premium> | T2 ₹<premium>
Index: entry <lvl> | SL <lvl> | T1 <lvl> | T2 <lvl>
⚠️ Disclaimer: For information and educational purposes only. This is not investment advice or a recommendation, and it does not come from a SEBI-registered adviser. Options trading carries a high risk of loss. Invest your money at your own risk.
```

Example:
```
TRADE SETUP (score 72/100)
BUY BANKNIFTY 29 Dec 2026 64200 PE
Entry ₹815 | SL ₹770 | T1 ₹860 | T2 ₹895
Index: entry 64,195 | SL 64,285 | T1 64,105 | T2 64,040
⚠️ Disclaimer: For information and educational purposes only. This is not investment advice or a recommendation, and it does not come from a SEBI-registered adviser. Options trading carries a high risk of loss. Invest your money at your own risk.
```

Rules for the reply:
- Nothing beyond the format: no reasoning, indicator tables, pattern names or setup reports. The exception is when the user asks "why" or "explain"; then explain briefly: the pattern, its breakout level, and which candles and indicators agreed.
- Exactly one contract. Never a list of choices.
- Every trade setup ends with the warning line, word for word.
- The score is a rule-based quality score, not a win probability. Never call it a percentage chance.
- Only these short add-ons are allowed, and only when they apply:
  - `Chart <N> min delayed: confirm live price first`, as one line, when the chart header says the data is delayed.
  - The "did you take it?" question and the held-trade status line, exactly as described in "Trades the user took" below.

## Trades the user took

**Every reply carries the current analysis result**, without exception: `NO TRADE` or a new TRADE SETUP for the latest closed candle. Give it whether or not the user took an earlier trade.

**Asking once.** On the first "check" after a reply that gave a TRADE SETUP, give the current result, then ask once whether they took that trade. Ask in the user's language, e.g. "Pichhla trade liya?" / "Did you take the previous trade?":
- If an ask-question tool is available, use it with exactly two options: **Yes** and **No**.
- Otherwise end the reply with a line like `Pichhla trade liya? <contract> (Yes / No)`.

Example (no new trade):
```
NO TRADE
Pichhla trade liya? BANKNIFTY 29 Dec 2026 64200 PE (Yes / No)
```

Ask only once per trade setup. If the user ignores the question, treat it as No.

**If Yes:** track that trade. On every later reply, put its status line first, then the current result.

The status line is `<contract> - <status>`:
- `HOLD`: still running, no level hit.
- `TARGET 1 HIT (~₹<T1 premium>) - BOOK 50%, SL to entry`: T1 touched. On later checks, while the rest is still running, show `TARGET 1 HIT - HOLD rest, SL at entry`.
- `TARGET 2 HIT, SOLD (~₹<T2 premium>)`: T2 touched; the trade is complete.
- `SL HIT, SOLD (~₹<SL premium>)`: the stop loss was hit.
- `SL HIT AT COST, SOLD`: after T1, price came back to the entry.
- `EXIT at cost`: a candle closed back inside the broken level.

**How to decide the status on every check:**
- **Scan every candle since the trade's entry candle**, including the ones between checks, not just the latest. Go in time order; the first level touched decides.
- **Stops and targets fire on a touch**, wick included, because a stop-loss or target order executes as soon as price trades there. Compare each candle's high/low with the index levels. If one candle reaches both the SL and a target, assume the SL was hit first.
- **Option premium counts too.** If a broker tab or option chain is open, also compare the option's LTP/low with the premium SL and targets. Premium estimates aren't exact, so the premium SL can be hit before the index SL. If either one is hit, the SL is hit.
- **The user's word counts.** If the user says the SL was hit, the trade was sold or they exited ("SL hit ho gaya", "sell ho gaya", "exit kar diya"), take it as final and show the matching SOLD status.
- Show any SOLD or EXIT status once, then stop tracking that trade.

**If No:** don't mention that trade again. Just give the current result.

If a new TRADE SETUP comes while a taken trade is still being tracked, show the status line first, then the new setup with its warning. On the next check, the "did you take it?" question applies to the new setup.

Examples:
```
BANKNIFTY 29 Dec 2026 64200 PE - HOLD
NO TRADE
```
```
BANKNIFTY 29 Dec 2026 64200 PE - TARGET 1 HIT (~₹860) - BOOK 50%, SL to entry
NO TRADE
```
```
BANKNIFTY 29 Dec 2026 64200 PE - SL HIT, SOLD (~₹770)
TRADE SETUP (score 68/100)
BUY BANKNIFTY 29 Dec 2026 64300 CE
Entry ₹790 | SL ₹745 | T1 ₹835 | T2 ₹880
Index: entry 64,310 | SL 64,220 | T1 64,400 | T2 64,470
⚠️ Disclaimer: For information and educational purposes only. This is not investment advice or a recommendation, and it does not come from a SEBI-registered adviser. Options trading carries a high risk of loss. Invest your money at your own risk.
```

## Engine rules (same as scripts/analyze.py)

**Chart-pattern breakouts** count when fresh on the last closed candle, or held for 2 closes:
- double / triple top and bottom
- head & shoulders and inverse
- rectangle / range
- ascending, descending and symmetrical triangle
- rising / falling wedge, broadening
- bull / bear flag-pennant
- opening-range break, previous-day high / low break

**Candlestick patterns** need the next candle to close beyond their trigger:
- engulfing, hammer / pin bar, shooting star, hanging man, inverted hammer
- doji variants, marubozu, harami, piercing, dark cloud
- morning / evening (doji) star, three soldiers / crows
- inside bar, NR4

**Score 0-100** = pattern strength, adjusted for:
- EMA20/EMA50 trend: +/-15
- higher timeframe: +/-10
- Supertrend: +/-5
- VWAP: +/-5 (volume data only)
- RSI extreme: -10
- at support/resistance: +15, or open space: -10 (candles only)
- confirmation: +10
- CPR narrow / wide: +/-5 (breakouts)
- ATR-spike breakout candle: +5
- confluence: +10/+20
- conflict: -15
- T2 beyond the VIX expected range: -5
- heavyweight breadth disagreeing: lower conviction

**Levels:**
- **Stop** = beyond the breakout / pattern candle plus 0.1 ATR, at least 0.5 ATR away.
- **T2** = the measured move, or the next opposing level for candle signals.
- **T1** = the first level at least 1R away, else 1R. Book half there and move the stop to entry.

**Output `NO TRADE` when any of these holds:**
- score < 60
- R:R < 1.5
- the pattern is not yet confirmed by a close
- the last closed candle ends before 09:30 or after 15:00 IST
- price has already passed T1

Use 5+ days of history where available, so previous-day levels, CPR and EMA50 exist.

## Repeated checks

You can read the user's browser only while replying to a message they send from the side panel. Scheduled or background checks can't open the tab, so don't schedule them or promise automatic checks. If asked to watch continuously, reply in one line: type `check` after each candle close, or set price alerts on the platform. Set platform alerts only if the user asks.

## Other modes

**Live script** (a machine with internet access to Yahoo Finance):
```bash
pip install yfinance pandas numpy matplotlib   # once (add --break-system-packages if pip asks)
python scripts/analyze.py --symbol BANKNIFTY --interval 5m --premium <LTP> --chart out.png
python scripts/breadth.py --symbol BANKNIFTY   # heavyweight confluence
```
India VIX is fetched automatically. Yahoo data can lag the exchange by a minute or more.

**CSV** (broker export, TradingView "Export chart data", a Kite/Upstox/Dhan dump):
```bash
python scripts/analyze.py --csv file.csv --symbol NIFTY --premium <LTP> --vix <value if known>
```
Columns needed: time, open, high, low, close (volume optional). Epoch-second times are handled.

**Screenshot:** use the checklist in `references/patterns.md`. Prices read off an image are approximate.

**No data:** say in one line that a chart tab, CSV or screenshot is needed. Never invent candles or levels.

**Scripts for the user's own machine:**
- `scripts/watch.py --symbols NIFTY BANKNIFTY --every 60` sends Telegram alerts all day. It needs `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID`.
- `scripts/backtest.py --csv data.csv --symbol BANKNIFTY` replays the rules on history. For each pattern it reports whether SL, T1 or T2 was hit first. It works in index points and ignores premium decay and charges.

Every chat reply uses the strict output format above, whatever the mode.
