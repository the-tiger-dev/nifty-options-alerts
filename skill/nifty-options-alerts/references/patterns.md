# Pattern rulebook

Built from three sources:
- Fidelity, "Identifying Chart Patterns with Technical Analysis" (Kirkpatrick), for breakouts, filters, stops and measured-move targets
- MATI Trader, "24 Chart Patterns & Candlesticks Cheat Sheet", for the pattern set, entry at the breakout, stop on the other side and target = pattern height
- Aditya Trading Solutions, "How to Read Candlestick Patterns", for the 5-step confirmation workflow

Use it to explain a signal from `analyze.py`, or to read a chart screenshot by eye.

## Core rules (apply to every pattern)

1. **A pattern isn't active until it breaks out.** Never act on a pattern that is still forming. A candle pattern needs the next candle to close past its trigger: above the pattern high for bullish, below the pattern low for bearish.
2. **Confirmation filters:** close beyond the level (not just a wick), 2 closes beyond it, a minimum point move past it (engine uses 0.1 x ATR), or a time filter.
3. **Entry:** on the breakout close, or on the **throwback/pullback** retest of the broken level. Retests don't always happen.
4. **Protective stop:** just beyond the breakout candle on the opposite side, or beyond the pattern's last swing, plus a small buffer. Know the risk before entering.
5. **Target:** measured move, meaning pattern height projected from the breakout. Book part at T1 (1R or the first opposing level) and trail the rest to T2.
6. **False breakout:** price breaks and quickly comes back through the level. **Failed breakout (trap):** it then breaks the other way. Treat it as a stop-and-reverse candidate only after the opposite level breaks.
7. **Don't overfit.** Don't see patterns where there aren't any, and drop the original target once conditions change.
8. **Context beats the pattern** (5-step workflow): (1) identify the trend, (2) mark support/resistance, (3) the pattern must form AT a level, not in open space, (4) confirm with volume or the next candle, (5) set the stop before entering.

## Chart patterns: direction, breakout, target

| Pattern | Bias | Breakout level | Target (measured move) |
|---|---|---|---|
| Double Top (M) | Bearish | Close below the trough between the two peaks (neckline) | Neckline - (peak - neckline) |
| Double Bottom (W) | Bullish | Close above the peak between the troughs | Neckline + (neckline - trough) |
| Triple Top | Bearish | Below the lowest intermediate trough | Lowest trough - (highest peak - lowest trough) |
| Triple Bottom | Bullish | Above the highest intermediate peak | Highest peak + (highest peak - lowest trough) |
| Head & Shoulders | Bearish | Close below the neckline (line through the two troughs) | Neckline - (head - neckline). Among the lowest failure rates |
| Inverse H&S | Bullish | Close above the neckline | Neckline + (neckline - head) |
| Rectangle (range) | Either | Close beyond resistance / support | Resistance + height, or support - height. Many false breaks, so confirm |
| Ascending Triangle | Usually bullish | Above the flat top (or below the rising line) | Breakout +/- widest height |
| Descending Triangle | Usually bearish | Below the flat base (or above the falling line) | Breakout +/- widest height |
| Symmetrical Triangle | Either | Beyond either converging line (>= 2 touches each) | Breakout +/- widest height |
| Rising Wedge | Bearish | Below the lower line (>= 5 touches total) | Lowest trough in the pattern |
| Falling Wedge | Bullish | Above the upper line | Breakout + widest height |
| Bull / Bear Flag, Pennant | Continuation | Beyond the consolidation after a sharp pole | Pole length projected from the breakout |
| Cup & Handle / Rounding Bottom | Bullish | Above the cup lips after the handle | Breakout + (lip - cup bottom) |
| Inverse Cup & Handle / Rounding Top | Bearish | Below the lips | Breakout - (lip - top) |
| Broadening (Vuvuzela) | Either | Beyond the last swing of the expanding range | Breakout +/- last swing height |
| Gap ("explosion gap pivot") | With the gap | After the gap, wait for a throwback that does NOT fill the gap; buy above the gap-bar high | Stop at the gap low, then below the pivot low |
| Pipe bottom / two-bar reversal | Reversal | Break of the second bar | Taller bar + its range |
| Inside Bar / NR4 (volatility squeeze) | Either | Buy above the bar high / sell below the bar low | Opposite end = stop. New trends start from low volatility |

Fidelity's best multi-bar patterns: upward signals come from Descending Triangle (upside break), Rectangle and Pipe Bottom; downward signals from Flag, H&S Top and Island Reversal.

## Candlestick patterns (reversal unless noted)

| Pattern | Candles | Bias | Must appear after |
|---|---|---|---|
| Bullish / Bearish Engulfing | 2 | Reversal (strong) | Down / up move, at a level |
| Hammer / Bullish Pin Bar | 1 | Bullish | Downtrend, at support |
| Hanging Man | 1 | Bearish (weak, random bias) | Uptrend |
| Shooting Star / Bearish Pin Bar | 1 | Bearish | Uptrend, at resistance |
| Inverted Hammer | 1 | Bullish (weak) | Downtrend |
| Doji / Dragonfly / Gravestone | 1 | Indecision / bull / bear | At an extreme. Plain doji alone = no trade |
| Bullish / Bearish Marubozu | 1 | Momentum continuation | Breakout |
| Bullish / Bearish Harami | 2 | Weak; can break either way | Large prior candle |
| Piercing Line / Dark Cloud Cover | 2 | Bullish / bearish | Down / up move |
| Morning / Evening Star (Doji Star) | 3 | High-reliability reversal | Clear trend |
| Three White Soldiers / Three Black Crows | 3 | Strong continuation / reversal | — |
| Spinning Top | 1 | Indecision | — |

Reliability: 1-candle patterns produce the most false alarms, 2-candle patterns (Engulfing) are the workhorses, and 3-candle patterns (Stars) are rarer but cleaner. Reversal candles work best as **pullback-ends inside a bigger trend**, e.g. a bullish reversal after a dip in an uptrend.

## Reading a screenshot by eye (no data feed)

Go through the checklist in order and write down each answer:
1. Timeframe, symbol, and time of the last **closed** candle. Ignore the live candle.
2. Trend: higher highs/lows or lower highs/lows; price vs any EMAs, VWAP or Supertrend shown.
3. Key levels: previous-day high/low, round numbers (Nifty every 100, Bank Nifty every 500), CPR/pivots if drawn, recent swing highs/lows.
4. Which pattern from the tables above, and has it **broken out on a closed candle?** If not, it is WAIT with a trigger price.
5. Entry, stop and target using the rules above. Read prices off the axis and state that they are approximate.
6. Require R:R >= 1.5. Otherwise NO TRADE.
