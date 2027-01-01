import pandas as pd
import streamlit as st

st.set_page_config(page_title="Gold News Backtest", layout="wide")
st.title("Gold XAUUSD — News Backtest")
st.caption("Forex Factory USD news versus Gold M1 candles | Pakistan time")

NEWS_URL = "https://huggingface.co/datasets/Ehsanrs2/Forex_Factory_Calendar/resolve/main/forex_factory_cache.csv"

st.info("Rules: USD news only; ORANGE + YELLOW included; RED skipped. Direction is measured from the last pre-news close to the 15-minute close. Missing candle data is not guessed.")
with st.expander("CSV format", expanded=True):
    st.write("News CSV columns: DateTime, Currency, Impact, Event. DateTime must be UTC or include timezone.")
    st.write("Gold CSV columns: timestamp, open, high, low, close. Use XAUUSD M1 candles with UTC timestamps.")

a, b = st.columns(2)
with a:
    news_upload = st.file_uploader("Forex Factory news CSV", type="csv")
    if st.button("Load public calendar CSV"):
        try:
            st.session_state.news = pd.read_csv(NEWS_URL, dtype=str)
            st.success(f"Loaded {len(st.session_state.news)} calendar rows.")
        except Exception as e:
            st.error(f"Calendar load failed: {e}")
with b:
    gold_upload = st.file_uploader("XAUUSD Gold M1 CSV", type="csv")

news = pd.read_csv(news_upload, dtype=str) if news_upload else st.session_state.get("news")
gold = pd.read_csv(gold_upload) if gold_upload else None
c1, c2, c3 = st.columns(3)
start = c1.date_input("Start date", pd.Timestamp("2025-01-01").date())
end = c2.date_input("End date", pd.Timestamp("2025-12-31").date())
flat = c3.number_input("FLAT threshold ($)", min_value=0.0, value=0.05, step=0.01)

def utc(s):
    return pd.to_datetime(s, errors="coerce", utc=True)

if st.button("RUN GOLD NEWS BACKTEST", type="primary", use_container_width=True):
    if news is None or gold is None:
        st.error("News CSV aur Gold M1 CSV dono upload/load karein.")
    elif not {"DateTime","Currency","Impact","Event"}.issubset(news.columns):
        st.error("News columns required: DateTime, Currency, Impact, Event")
    elif not {"timestamp","open","high","low","close"}.issubset(gold.columns):
        st.error("Gold columns required: timestamp, open, high, low, close")
    elif start > end:
        st.error("Start date end date se pehle honi chahiye.")
    else:
        n = news.copy()
        n["dt"] = utc(n["DateTime"])
        n["Currency"] = n["Currency"].astype(str).str.upper().str.strip()
        imp = n["Impact"].fillna("").astype(str).str.lower().str.strip()
        n["impact_group"] = imp.map({"high impact expected":"RED","medium impact expected":"ORANGE","low impact expected":"YELLOW","red":"RED","orange":"ORANGE","yellow":"YELLOW"})
        n = n.dropna(subset=["dt"])
        n = n[(n.Currency == "USD") & n.impact_group.isin(["ORANGE","YELLOW"])]
        n = n[(n.dt.dt.date >= start) & (n.dt.dt.date <= end)].sort_values("dt")

        p = gold.copy()
        p["dt"] = utc(p["timestamp"])
        for col in ["open","high","low","close"]:
            p[col] = pd.to_numeric(p[col], errors="coerce")
        p = p.dropna(subset=["dt","open","high","low","close"]).drop_duplicates("dt").sort_values("dt").set_index("dt")
        rows = []
        for _, ev in n.iterrows():
            t = ev.dt
            def close_at(target):
                ix = p.index.get_indexer([target], method="nearest", tolerance=pd.Timedelta(seconds=90))[0]
                return None if ix < 0 else float(p.iloc[ix].close)
            base = close_at(t - pd.Timedelta(minutes=1))
            if base is None:
                base = close_at(t)
            if base is None:
                continue
            row = {"News PKT":t.tz_convert("Asia/Karachi").strftime("%Y-%m-%d %H:%M:%S"),"Event":ev.Event,"Impact":ev.impact_group,"Pre-news close":base}
            for m in [1,5,15,30]:
                val = close_at(t + pd.Timedelta(minutes=m))
                row[f"{m}m close"] = val
                row[f"{m}m change"] = None if val is None else round(val-base,3)
            fut = p[(p.index >= t) & (p.index <= t+pd.Timedelta(minutes=15))]
            row["15m max up"] = None if fut.empty else round(float(fut.high.max())-base,3)
            row["15m max down"] = None if fut.empty else round(base-float(fut.low.min()),3)
            ch = row["15m change"]
            row["15m direction"] = "NO DATA" if ch is None else ("BUY" if ch > flat else ("SELL" if ch < -flat else "FLAT"))
            rows.append(row)
        out = pd.DataFrame(rows)
        st.session_state.result = out

if "result" in st.session_state:
    out = st.session_state.result
    if out.empty:
        st.warning("Matching events/candles nahi mile. CSV dates aur UTC timezone check karein.")
    else:
        counts = out["15m direction"].value_counts()
        buy, sell, flat_count = (int(counts.get(x,0)) for x in ["BUY","SELL","FLAT"])
        x1,x2,x3,x4 = st.columns(4)
        x1.metric("Events",len(out)); x2.metric("BUY",buy); x3.metric("SELL",sell); x4.metric("FLAT",flat_count)
        st.dataframe(out, use_container_width=True, hide_index=True)
        st.download_button("Download results CSV",out.to_csv(index=False).encode("utf-8-sig"),"gold_news_backtest_results.csv","text/csv")
