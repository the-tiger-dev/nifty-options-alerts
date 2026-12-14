# 📘 Guide (Hindi / Hinglish)

> ⚠️ **Ye sirf seekhne ke liye ek open-source tool hai, investment advice nahi.** Banane wala SEBI-registered adviser nahi hai. Options trading mein paisa jaldi doob sakta hai. Har faisla aapka hai, apne risk pe trade karein.

## 1. Skill Claude mein kaise add karein
1. Is repo se **`nifty-options-alerts.skill`** file download karein: file pe click karein, phir **Download raw file**.
2. [claude.ai](https://claude.ai) kholein. Settings mein **Code execution and file creation** ON hona chahiye.
3. **Customize → Skills → + → Upload a skill** mein file chunein. Sirf `.zip` maange to file ka naam `nifty-options-alerts.zip` kar dein.
4. Chrome mein **Claude in Chrome** extension install karke sign in karein. Skill side panel mein apne aap mil jayega.

## 2. Roz kaise use karein

**Chart kholein:** kisi bhi platform pe NIFTY ya BANK NIFTY ka chart kholein (TradingView, Angel One, Zerodha…), jis timeframe pe aap trade karte hain (jaise 5 min). Broker ki option list doosre tab mein khuli ho to Claude contract ka exact naam aur premium wahin se padh lega.

**Pehla message (din mein ek baar):** chart wale tab pe Claude side panel kholein aur ye bhejein:
```
In current tab BANKNIFTY 5 min chart is open. Use the nifty-options-alerts skill to set up the chart, analyse it and tell me the trade.
```
Claude chart pe indicators lagayega (Supertrend, VWAP, EMA 20/50, RSI, Pivots) aur jawab dega.

**Har candle close hone ke baad bas ye likhein:**
```
check
```

## 3. Jawab kaise aayega

| Situation | Jawab |
|---|---|
| Koi setup nahi | `NO TRADE` |
| Setup bana (score 60+) | `TRADE SETUP` + contract + Entry / SL / T1 / T2 (premium mein) + disclaimer |
| Agla check | Ek baar poochega: `Pichhla trade liya? (Yes / No)` |
| Aapne Yes kaha | Har baar upar: `<contract> - HOLD` |
| Target 1 laga | `<contract> - TARGET 1 HIT - BOOK 50%, SL to entry` |
| Target 2 laga | `<contract> - TARGET 2 HIT, SOLD` |
| SL laga | `<contract> - SL HIT, SOLD` |

## 4. Kaam ke messages
- `check`: abhi ka analysis
- `Yes` / `No`: pichhla trade liya ya nahi
- `SL hit ho gaya` / `sell ho gaya`: trade band maana jayega
- `why`: setup kyon bana, chhota explanation
- `LTP 815`: aapka premium, taaki premium levels exact hon

## 5. Dhyan rakhein
- **Closed candle:** candle close hone ke turant baad `check` likhein.
- **Delay:** free TradingView data 15 min late ho sakta hai, isliye broker app mein live price zaroor dekhein.
- **Side panel:** Claude tabhi chart padh sakta hai jab side panel khula ho aur aap message bhejein. Wo apne aap background mein nahi dekhta.
- **Order:** Claude kabhi order nahi lagata. Order aap khud lagayenge.
- **Score:** score 60 ka matlab 60% jeetne ka chance **nahi** hai. Ye sirf setup ki quality ka number hai.
- **Backtest pehle:** asli paise lagane se pehle `backtest.py` se purane data pe rules zaroor check karein.
