# Gold XAUUSD News Backtest

Separate module in the Gold Backtest Lab repository. It does not modify the ICT Baba scanner or execute trades.

- USD news only for XAUUSD.
- ORANGE and YELLOW included; RED skipped.
- Measures price at +1, +5, +15 and +30 minutes from the last pre-event close.
- Reports BUY / SELL / FLAT based on the +15-minute close and a configurable flat threshold.
- Shows news time in Pakistan Standard Time (PKT), plus 15-minute maximum up/down excursion.

## Run
```bash
pip install -r requirements.txt
streamlit run app.py
```

News CSV: `DateTime,Currency,Impact,Event` (UTC timestamps).
Gold CSV: `timestamp,open,high,low,close` (UTC timestamps; XAUUSD M1 recommended).

The app can load the public historical calendar CSV, but that source may not contain the full requested year. Use complete calendar and matching Gold candle files for a full-year result. Missing prices are not invented. Research only; not a trading guarantee.
