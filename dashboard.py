"""A friendly cyberpunk dashboard for Deep-Risk's existing signal and risk engine."""
import contextlib
import io
import json
import os

import pandas as pd
import requests
import plotly.express as px
import streamlit as st

import config
import data_fetcher
import env_setup
import main as engine_main
import state_store

st.set_page_config(page_title="Deep-Risk | Signal City", page_icon="🛡️", layout="wide")
st.markdown("""
<style>
.stApp { background: radial-gradient(ellipse at 15% 0%, #182444 0, #0a0d18 48%, #080a12 100%); color:#eef2ff; }
[data-testid="stHeader"] { background: transparent; }
[data-testid="stSidebar"] { background:#101827; border-right:1px solid #273854; }
h1,h2,h3 { color:#f5f7ff !important; letter-spacing:.02em; }
p, label, [data-testid="stMetricLabel"] { color:#c5cde0 !important; }
[data-testid="stMetric"] { background:linear-gradient(145deg,#141e30,#101522); border:1px solid #293a55; border-radius:14px; padding:16px; }
[data-testid="stMetricValue"] { color:#55f2d3 !important; }
div.stButton > button, div.stFormSubmitButton > button { background:#112b34; border:1px solid #45e4cb; color:#dffcf6; border-radius:9px; min-height:42px; }
div.stButton > button:hover, div.stFormSubmitButton > button:hover { border-color:#ff5ab3; color:white; }
.small-note { color:#9ba9c2; font-size:.92rem; }
</style>
""", unsafe_allow_html=True)

DEFAULT_WATCHLIST = ["AAPL", "MSFT", "SPY", "QQQ", "NVDA"]

def load_watchlist():
    try:
        with open("watchlist.json", encoding="utf-8") as f:
            items = json.load(f)
        return [str(x).strip().upper() for x in items if str(x).strip()]
    except (OSError, ValueError, TypeError):
        return DEFAULT_WATCHLIST

def save_watchlist(items):
    with open("watchlist.json", "w", encoding="utf-8") as f:
        json.dump(items, f, indent=2)

def read_signals():
    path = config.SIGNAL_LOG_CSV
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        return pd.DataFrame()
    try:
        try:
            with open(path, "r", encoding="utf-8-sig", newline="") as source:
                csv_text = source.read()
        except UnicodeDecodeError:
            # Earlier Windows builds wrote with the local code page, usually cp1252.
            with open(path, "r", encoding="cp1252", newline="") as source:
                csv_text = source.read()
        df = pd.read_csv(io.StringIO(csv_text))
        for col in ("entry", "stop", "target", "suggested_qty", "adx", "bb_width_pct"):
            if col in df:
                df[col] = pd.to_numeric(df[col], errors="coerce")
        return df
    except (OSError, UnicodeDecodeError, pd.errors.ParserError, ValueError):
        st.warning("Signal history could not be read. Your saved data was left untouched.")
        return pd.DataFrame()

def money(value):
    return f"${float(value or 0):,.2f}"

st.title("🛡️ SIGNAL CITY")
st.caption("Your risk radar: clear signals, understandable reasons, and the controls that protect your plan.")
st.info("This dashboard is decision support. Fidelity trades are still placed by you. Alpaca paper trading, if enabled, uses simulated money.")

state = state_store.load()
equity = float(state.get("equity") or 0)
peak = float(state.get("peak_equity") or equity)
daily_pnl = float(state.get("daily_pnl") or 0)
day_trades = state_store.day_trade_count_last_5_sessions(state)
drawdown = (equity - peak) / peak * 100 if peak else 0
sources = ", ".join(data_fetcher.active_sources()) or "Not configured"

c1,c2,c3,c4 = st.columns(4)
c1.metric("Account value", money(equity), help="The balance you entered. Deep-Risk does not read Fidelity directly.")
c2.metric("Today's change", money(daily_pnl), help="Based on the fills and balance updates you have logged.")
c3.metric("From your high point", f"{drawdown:.1f}%", help="How far the entered balance is below its recorded peak.")
c4.metric("Day trades counted", f"{day_trades} / 3", help="Approximate rolling count from trades you logged; account rules vary.")
st.caption(f"Market data sources: {sources} · Local data folder: {os.getcwd()}")

# Gentle first-run progression; it rewards setup and learning, never trading activity.
watchlist_ready = os.path.exists("watchlist.json") and bool(load_watchlist())
signals_ready = os.path.exists(config.SIGNAL_LOG_CSV) and os.path.getsize(config.SIGNAL_LOG_CSV) > 0
mission_steps = [equity > 0, watchlist_ready, signals_ready]
complete = sum(mission_steps)
st.subheader("🗺️ First-run mission trail")
st.progress(complete / len(mission_steps), text=f"{complete} of 3 setup steps complete")
m1, m2, m3 = st.columns(3)
m1.write(("✅" if mission_steps[0] else "⬜") + " **Set account value**")
m2.write(("✅" if mission_steps[1] else "⬜") + " **Choose watchlist**")
m3.write(("✅" if mission_steps[2] else "⬜") + " **Run your first scan**")
st.caption("Progress tracks setup and learning only. It never rewards taking more trades.")

st.divider()
left, right = st.columns([1.4, 1])
with left:
    st.subheader("📡 Scan the watchlist")
    watchlist = load_watchlist()
    st.write("Watching: " + (", ".join(watchlist) if watchlist else "No symbols yet"))
    if st.button("Run a scan now", type="primary", use_container_width=True):
        if not watchlist:
            st.warning("Add at least one ticker to your watchlist first.")
        else:
            output = io.StringIO()
            try:
                with contextlib.redirect_stdout(output):
                    engine_main.run_once(watchlist)
                st.success(f"Scan complete for {len(watchlist)} symbols.")
                st.session_state["scan_output"] = output.getvalue()
            except Exception as exc:
                st.error(f"Scan could not finish: {exc}")
    if st.session_state.get("scan_output"):
        with st.expander("Scan details"):
            st.code(st.session_state["scan_output"], language="text")

with right:
    st.subheader("🧭 Signal guide")
    st.markdown("""
**APPROVED** means this signal passed the configured checks. It is not a promise or a command to trade.

**BLOCKED** means a risk rule stopped the idea. Open the row below to read why.

**HOLD** means the strategy did not find an entry right now.

Suggested shares are calculated using your entered account value and the stop distance. Keep your account details up to date.
""")
    with st.expander("🧠 Quick lessons: the dashboard in plain language"):
        st.markdown("""
**Market regime** is the market's current “weather”: trending, ranging, or choppy.

**Strategy** is the set of rules the engine selected for that weather.

**Stop level** is the price where the plan says to exit to limit a loss. A stop price cannot guarantee the final fill price.

**Position size** is the number of shares that fit the risk settings you chose.

**Drawdown** is how far the account value is below its recorded high point.
""")

st.divider()
st.subheader("📈 Signal history")
df = read_signals()
if not df.empty and "symbol" in df:
    if "timestamp" in df:
        df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    symbol = st.selectbox("Choose a symbol", ["All symbols"] + sorted(df["symbol"].dropna().astype(str).unique().tolist()))
    view = df if symbol == "All symbols" else df[df["symbol"] == symbol]
    if {"timestamp", "entry"}.issubset(view.columns):
        chart = view.dropna(subset=["timestamp", "entry"]).tail(300)
        if not chart.empty:
            fig = px.line(chart, x="timestamp", y="entry", color="symbol", markers=True,
                          title="Signal entry levels over time", labels={"entry":"Entry level", "timestamp":"Scan time"})
            fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(12,18,30,.8)",
                              font_color="#dce6f8", height=360)
            st.plotly_chart(fig, use_container_width=True)
    columns = [c for c in ["timestamp","symbol","regime","strategy","side","entry","stop","target","suggested_qty","risk_status","risk_reason"] if c in view.columns]
    st.dataframe(view[columns].tail(100).iloc[::-1], use_container_width=True, hide_index=True)
else:
    st.caption("No scans saved yet. Run a scan to populate your history chart and signal list.")

st.divider()
st.subheader("🎛️ Your controls")
tab_account, tab_trades, tab_watch, tab_setup = st.tabs(["Account value", "Log a Fidelity fill", "Watchlist", "Data setup & updates"])
with tab_account:
    st.write("Enter your latest total account value. It drives position sizing and risk checks.")
    with st.form("equity_form"):
        new_equity = st.number_input("Total account value ($)", min_value=0.0, value=equity, step=100.0)
        submitted = st.form_submit_button("Save account value")
    if submitted:
        state_store.set_equity(new_equity)
        st.success("Account value saved.")
        st.rerun()
with tab_trades:
    st.write("After placing a trade at Fidelity, log the fill so your position and day-trade counts stay current.")
    with st.form("trade_form"):
        sym = st.text_input("Ticker", placeholder="AAPL").strip().upper()
        side = st.selectbox("Action", ["BUY", "SELL"])
        qty = st.number_input("Shares", min_value=0.0, value=1.0, step=1.0)
        price = st.number_input("Fill price ($)", min_value=0.0, value=0.0, step=0.01)
        logged = st.form_submit_button("Save fill")
    if logged:
        if not sym or qty <= 0 or price <= 0:
            st.error("Enter a ticker, positive share count, and fill price.")
        else:
            state_store.log_trade(sym, side, qty, price)
            st.success(f"Logged {side} {qty:g} {sym} at {money(price)}.")
            st.rerun()
with tab_watch:
    st.write("Choose the symbols the scanner checks.")
    with st.form("watchlist_form"):
        watch_text = st.text_input("Tickers, separated by commas", value=", ".join(load_watchlist()))
        saved = st.form_submit_button("Save watchlist")
    if saved:
        symbols = list(dict.fromkeys(x.strip().upper() for x in watch_text.split(",") if x.strip()))
        save_watchlist(symbols)
        st.success(f"Saved {len(symbols)} ticker(s).")
        st.rerun()
with tab_setup:
    st.write("Connect a free Alpaca paper account to use its market data. Your API keys are stored locally on this computer.")
    current = env_setup.read_env()
    with st.form("alpaca_form"):
        alpaca_key = st.text_input("Alpaca API key", value=current.get("ALPACA_API_KEY", ""), type="password")
        alpaca_secret = st.text_input("Alpaca secret key", value=current.get("ALPACA_SECRET_KEY", ""), type="password")
        save_keys = st.form_submit_button("Save Alpaca keys")
    if save_keys:
        updates = {"ALPACA_API_KEY": alpaca_key.strip(), "ALPACA_SECRET_KEY": alpaca_secret.strip(), "ALPACA_PAPER": "true"}
        env_setup.write_env(updates)
        env_setup.reload_config()
        st.success("Keys saved locally. Paper mode remains enabled.")
        st.rerun()
    st.link_button("Create a free Alpaca paper account", "https://alpaca.markets")
    st.write("**Updates**")
    st.write("Check GitHub for the newest installer, then run it over your current version. Your settings and account history are preserved.")
    if st.button("Check for updates"):
        try:
            response = requests.get("https://api.github.com/repos/ElysianFelds/Deep-Risk/releases/latest", timeout=8)
            if response.status_code == 404:
                st.info("No published installer release yet. Check back after the first version is released.")
            else:
                response.raise_for_status()
                release = response.json()
                installer_asset = next((asset for asset in release.get("assets", []) if asset.get("name", "").lower().endswith(".exe")), None)
                st.success(f"Latest release: {release.get('tag_name', 'new version')}")
                if installer_asset:
                    st.link_button("Download Windows installer", installer_asset["browser_download_url"])
                else:
                    st.link_button("Open release page", release.get("html_url", "https://github.com/ElysianFelds/Deep-Risk/releases"))
        except requests.RequestException as exc:
            st.error(f"Could not check GitHub right now: {exc}")
    st.link_button("Browse all releases", "https://github.com/ElysianFelds/Deep-Risk/releases")
    st.caption("Uninstall from Windows Settings → Apps → Deep-Risk. Your local settings, API keys, and logs are preserved.")
