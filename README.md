<p align="center">
  <img src="assets/banner.svg" alt="nifty-options-alerts banner" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Claude-Skill-a78bfa?style=for-the-badge&logo=anthropic&logoColor=white" alt="Claude Skill">
  <img src="https://img.shields.io/badge/Market-NSE%20India-22d3ee?style=for-the-badge" alt="NSE India">
  <img src="https://img.shields.io/badge/NIFTY%20%7C%20BANKNIFTY-Options-34d399?style=for-the-badge" alt="Nifty Banknifty">
  <img src="https://img.shields.io/badge/Python-3.9%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge" alt="MIT">
</p>

<p align="center">
  <b>Open the chart. Type <code>check</code>. Get <code>NO TRADE</code> or one clear CE / PE setup with entry, stop loss and targets.</b>
</p>

> [!CAUTION]
> **Educational open-source tool, not investment advice.** The author is not a SEBI-registered investment adviser or research analyst. This project does not give tips or recommendations, and nothing here is a guarantee of profit. Options trading can lose most of your money quickly. **You alone decide and trade at your own risk.** Read [DISCLAIMER.md](DISCLAIMER.md) before using.

---

## 📌 What is this?

`nifty-options-alerts` is a **skill for [Claude](https://claude.ai)**, a packaged set of instructions and Python scripts. With it, Claude:

1. **Reads the chart** you have open (TradingView, Angel One, Zerodha Kite, Upstox, Dhan…): symbol, timeframe and candles.
2. **Sets up the chart** on the first message: Supertrend (10,3), VWAP, EMA 20, EMA 50, RSI (14) and Pivots/CPR.
3. **Analyses candles and indicators together:**
   - 20+ chart patterns (double top/bottom, head & shoulders, triangles, wedges, flags, range and opening-range breakouts…)
   - 20+ candlestick patterns (engulfing, hammer, morning/evening star, …)
   - trend, VWAP, Supertrend, RSI, ATR, CPR day type, India VIX range
4. **Replies in a strict, short format:**
   - `NO TRADE`, or
   - one option contract with entry, stop loss and targets in premium, plus the warning.
5. **Tracks the trade you took:** `HOLD`, `TARGET 1 HIT`, `TARGET 2 HIT, SOLD` or `SL HIT, SOLD`.

The rules come from classic technical-analysis material: Fidelity's *Identifying Chart Patterns* (Kirkpatrick), the *24 Chart Patterns & Candlesticks* cheat sheet and *How to Read Candlestick Patterns*. Common ideas from popular TradingView India scripts are added on top (CPR, India VIX expected move, Supertrend, opening range, ATR spike, Bank Nifty breadth).

## 💬 What the replies look like

**No setup:**
```
NO TRADE
```

**Setup found** (score ≥ 60, R:R ≥ 1.5, confirmed by a candle close):
```
TRADE SETUP (score 72/100)
BUY BANKNIFTY 29 Dec 2026 64200 PE
Entry ₹815 | SL ₹770 | T1 ₹860 | T2 ₹895
Index: entry 64,195 | SL 64,285 | T1 64,105 | T2 64,040
⚠️ Disclaimer: For information and educational purposes only. This is not investment advice or a recommendation, and it does not come from a SEBI-registered adviser. Options trading carries a high risk of loss. Invest your money at your own risk.
```

**Next check after a setup.** It asks once whether you took the trade:
```
NO TRADE
Pichhla trade liya? BANKNIFTY 29 Dec 2026 64200 PE (Yes / No)
```

**If you answered Yes,** the trade's status comes first on every later check:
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
NO TRADE
```

> The numbers above are examples, not real calls. The **score is a rule-based quality score, not a win probability.**

---

## 🚀 Setup (5 minutes)

### 1. Download the skill
Download **[`nifty-options-alerts.skill`](nifty-options-alerts.skill)** from this repo (click the file, then **Download raw file**). It is a ZIP of the `skill/nifty-options-alerts` folder.

> Prefer to build it yourself? `cd skill && zip -r ../nifty-options-alerts.zip nifty-options-alerts`

### 2. Add it to Claude
1. Open [claude.ai](https://claude.ai) (or the Claude desktop app).
2. Make sure **Code execution and file creation** is turned on in Settings. Skills need it.
3. Go to **Customize → Skills**, click **+**, then **Upload a skill**, and choose the file you downloaded. If you only see `.zip`, rename it to `nifty-options-alerts.zip`.
4. Make sure the skill is switched **on**.

The menu names can change; see Anthropic's guide [Use skills in Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude) for the current steps.

### 3. Install Claude in Chrome (to read your live chart)
1. Install the **Claude in Chrome** extension from [claude.com/claude-in-chrome](https://claude.com/claude-in-chrome) and sign in.
2. Your saved skills work in the extension's side panel automatically.

---

## 🧭 Daily use: exactly what to type

### Step 1: open your chart
Open the NIFTY or BANK NIFTY chart on any platform, on the timeframe you trade (5 min is a good default). Optionally open your broker's option list in another tab of the same Chrome window. Claude can then read the exact contract name, expiry and live premium.

### Step 2: the first prompt (once per session)
Open the Claude side panel on the chart tab and send:

```
In current tab BANKNIFTY 5 min chart is open. Use the nifty-options-alerts skill to set up the chart, analyse it and tell me the trade.
```

Change `BANKNIFTY 5 min` to whatever you have open, e.g. `NIFTY 50 3 min`. Claude adds the indicators, analyses the chart and replies with `NO TRADE` or a `TRADE SETUP`.

### Step 3: after every candle closes, send
```
check
```
On every check you get the current result. After a setup, it asks **once** whether you took it (Yes / No). It also tracks your trade's target or stop loss if you said Yes.

### Handy extra messages

| You type | What happens |
|---|---|
| `check` | Fresh analysis of the latest closed candle |
| `Yes` / `No` | Answer to "did you take the previous trade?" |
| `SL hit ho gaya` / `sold` | Marks your trade as closed |
| `why` | Short explanation of the last setup (pattern, level, indicators) |
| `LTP 815` | Gives Claude the premium you bought at, for exact premium levels |

### Tips
- **Use closed candles.** Send `check` right after a candle closes (e.g. 10:05, 10:10 on the 5-min chart).
- **Watch for delayed data.** Free TradingView data for NSE can be **15 minutes delayed**. The reply will say so; check your broker's live price before acting.
- **Keep the side panel open.** Claude can read your browser only while it is replying to you. It can't watch the chart by itself in the background.
- **Indicator limits:** the free TradingView plan limits indicators per chart. Claude then computes the rest from candle data.
- **Claude never places orders.** You place every trade yourself.

---

## 🖥️ Optional: run the scripts on your PC

The `skill/nifty-options-alerts/scripts` folder also works on its own, without Claude.

```bash
pip install -r requirements.txt
cd skill/nifty-options-alerts/scripts

# One analysis with a chart image (live data from Yahoo Finance)
python analyze.py --symbol BANKNIFTY --interval 5m --chart bn.png

# From your broker / TradingView CSV export
python analyze.py --csv banknifty_5m.csv --symbol BANKNIFTY --premium 815

# All-day watcher with Telegram alerts
TELEGRAM_BOT_TOKEN=xxx TELEGRAM_CHAT_ID=yyy python watch.py --symbols NIFTY BANKNIFTY --every 60

# Do the heavyweight banks agree?
python breadth.py --symbol BANKNIFTY

# Backtest the rules on history BEFORE trusting them
python backtest.py --csv banknifty_5m.csv --symbol BANKNIFTY
```

<p align="center"><img src="assets/sample_chart.png" alt="Sample annotated chart (simulated data)" width="90%"><br><sub>Sample chart output from <code>analyze.py</code>. Made from <b>simulated</b> prices, so it is not a real signal.</sub></p>

> **Backtest first.** Run `backtest.py` on a few weeks of real data. It shows, per pattern, how often the stop or targets were hit first. Drop the patterns that don't work for you.

---

## 🧠 How a setup is decided

| Step | Rule |
|---|---|
| Candles | Closed candles only. A wick through a level is **not** a breakout. |
| Patterns | Chart-pattern breakouts and candlestick patterns, confirmed by a close. |
| Score | Pattern strength ± trend (EMA20/50), higher timeframe, Supertrend, VWAP, RSI, key levels, CPR day type, ATR spike, confluence/conflict. |
| Stop loss | Beyond the breakout/pattern candle + 0.1 ATR (min 0.5 ATR). |
| Targets | T1 = first level ≥ 1R (book 50%, SL to cost). T2 = measured move. |
| Filters | `NO TRADE` if score < 60, R:R < 1.5, unconfirmed, before 09:30 or after 15:00 IST, or the move is already done. |
| Option | Bullish = CE, bearish = PE. ATM strike, nearest expiry. Premium levels ≈ 0.5 × index move. |

Full rulebook: [`references/patterns.md`](skill/nifty-options-alerts/references/patterns.md). Indian-market notes: [`references/indian_market.md`](skill/nifty-options-alerts/references/indian_market.md).

## 📁 Repo structure
```
nifty-options-alerts/
├── nifty-options-alerts.skill      ← upload this to Claude
├── skill/nifty-options-alerts/
│   ├── SKILL.md                    ← instructions Claude follows
│   ├── references/                 ← pattern rulebook + Indian market notes
│   └── scripts/                    ← analyze, fetch, watch, breadth, backtest
├── docs/GUIDE_HINDI.md             ← Hindi/Hinglish guide
├── DISCLAIMER.md
└── LICENSE
```

## ⚠️ Limitations
- Signals are rule-based pattern reading. Patterns fail often; no rule set wins every time.
- Premium SL/targets are **estimates** (delta ≈ 0.5). Time decay and volatility change premiums too.
- Free data feeds can be delayed. Always confirm the live price.
- Check expiry dates and lot sizes on NSE or your broker; they change.

## 🤝 Contributing
Issues and pull requests are welcome: new patterns, broker CSV formats, backtest results and better docs. Please **don't** post live "calls", return claims or paid-tip links in issues or PRs.

## 📜 License
[MIT](LICENSE) © Tiger developer ([@the-tiger-dev](https://github.com/the-tiger-dev))
