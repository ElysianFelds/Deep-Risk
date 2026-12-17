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
:root {
  color-scheme: dark;
  --void:#070b13; --panel:#0e1725; --panel-hi:#111f30; --line:#24364d;
  --cyan:#50f5d2; --magenta:#ff4fb3; --amber:#ffc15c; --text:#e9f1ff; --muted:#94a7c2;
}
.stApp {
  background:
    radial-gradient(ellipse at 12% -8%, rgba(36,92,131,.36), transparent 38%),
    radial-gradient(ellipse at 98% 14%, rgba(125,37,103,.16), transparent 34%),
    linear-gradient(150deg,#0b1220 0%,var(--void) 68%);
  color:var(--text);
}
.stApp::before {
  content:""; position:fixed; inset:0; pointer-events:none; z-index:0; opacity:.16;
  background-image:
    linear-gradient(rgba(71,130,173,.10) 1px, transparent 1px),
    linear-gradient(90deg,rgba(71,130,173,.10) 1px, transparent 1px),
    repeating-linear-gradient(0deg,transparent 0 5px,rgba(255,255,255,.018) 6px);
  background-size:48px 48px,48px 48px,100% 7px;
}
[data-testid="stAppViewContainer"],[data-testid="stMain"] {background:transparent;}
[data-testid="stMainBlockContainer"] {max-width:1600px;padding-top:1.25rem;padding-bottom:4rem;}
[data-testid="stHeader"] {background:rgba(7,11,19,.45);}
[data-testid="stSidebar"] {background:linear-gradient(180deg,#0b1422,#080d16);border-right:1px solid #1d3047;}
[data-testid="stSidebar"] * {color:var(--text);}
h1,h2,h3 {color:#f1f6ff!important;letter-spacing:.04em;}
p,label,[data-testid="stMetricLabel"] {color:#c1cde0!important;}
[data-testid="stMetric"] {
  background:linear-gradient(145deg,rgba(18,32,49,.97),rgba(11,18,30,.97));
  border:1px solid #263a53;border-radius:4px 14px 4px 14px;padding:17px 18px;
  box-shadow:inset 0 1px 0 rgba(99,192,219,.08),0 8px 28px rgba(0,0,0,.18);
}
[data-testid="stMetricLabel"] {font-size:.72rem!important;letter-spacing:.13em;text-transform:uppercase;}
[data-testid="stMetricValue"] {color:var(--cyan)!important;text-shadow:0 0 16px rgba(80,245,210,.25);font-weight:700;}
[data-testid="stMetricDelta"] {font-size:.83rem;}
[data-testid="stVerticalBlockBorderWrapper"] {border-color:var(--line)!important;background:rgba(12,20,32,.54);}
[data-testid="stProgress"] > div > div {background:linear-gradient(90deg,var(--cyan),#62a8ff,var(--magenta));}
div.stButton > button,div.stFormSubmitButton > button {
  background:linear-gradient(110deg,#112c3c,#182039);border:1px solid #397c8a;color:#e9fbff;
  border-radius:3px 12px 3px 12px;min-height:44px;letter-spacing:.09em;font-weight:700;
  box-shadow:0 0 16px rgba(54,220,211,.08);transition:all .18s ease;
}
div.stButton > button:hover,div.stFormSubmitButton > button:hover {
  border-color:var(--magenta);color:#fff;box-shadow:0 0 20px rgba(255,79,179,.20);transform:translateY(-1px);
}
div.stButton > button[kind="primary"] {background:linear-gradient(100deg,#0e4c50,#17365c);border-color:var(--cyan);}
[data-baseweb="tab-list"] {gap:8px;border-bottom:1px solid var(--line);}
button[data-baseweb="tab"] {color:var(--muted);letter-spacing:.06em;}
button[data-baseweb="tab"][aria-selected="true"] {color:var(--cyan);border-bottom-color:var(--cyan);}
[data-testid="stDataFrame"] {border:1px solid var(--line);border-radius:8px;}
[data-testid="stExpander"] {border:1px solid var(--line);border-radius:6px;background:rgba(12,20,32,.60);}
[data-testid="stAlert"] {border-radius:4px 12px 4px 12px;}
.cockpit-topbar {
  display:flex;align-items:center;justify-content:space-between;gap:1rem;flex-wrap:wrap;
  padding:14px 18px;margin:0 0 18px;background:linear-gradient(100deg,rgba(17,33,51,.95),rgba(12,18,31,.88));
  border:1px solid #29405b;border-left:3px solid var(--cyan);box-shadow:0 0 28px rgba(30,161,184,.09);
}
.brand-lockup {display:flex;align-items:center;gap:13px;}
.brand-mark {
  width:40px;height:40px;display:grid;place-items:center;color:#061116;font-weight:900;letter-spacing:.04em;
  background:linear-gradient(135deg,var(--cyan),#71a7ff);clip-path:polygon(0 0,82% 0,100% 18%,100% 100%,18% 100%,0 82%);
}
.brand-eyebrow {font-size:.68rem;color:var(--magenta);letter-spacing:.18em;font-weight:700;}
.brand-title {font-size:1.05rem;font-weight:800;letter-spacing:.10em;color:#f3f7ff;}
.hud-readouts {display:flex;align-items:center;gap:18px;flex-wrap:wrap;}
.hud-readout {font-size:.68rem;letter-spacing:.12em;color:var(--muted);text-transform:uppercase;}
.hud-readout b {color:var(--cyan);font-weight:700;}
.hud-dot {display:inline-block;width:7px;height:7px;border-radius:50%;background:var(--cyan);margin-right:7px;box-shadow:0 0 12px var(--cyan);}
.cockpit-hero {padding:8px 2px 16px;}
.cockpit-hero h1 {font-size:clamp(2rem,4vw,3.25rem);margin:0;line-height:1.05;letter-spacing:.1em;}
.cockpit-hero .subtitle {color:#9fb0c9;font-size:.98rem;margin-top:9px;max-width:850px;}
.hero-kicker {font-size:.7rem;letter-spacing:.22em;color:var(--cyan);text-transform:uppercase;margin-bottom:7px;}
.safety-strip {
  padding:11px 15px;margin:8px 0 18px;background:rgba(74,50,22,.23);
  border:1px solid rgba(255,193,92,.40);border-left:3px solid var(--amber);
  color:#e8d7b6;font-size:.88rem;letter-spacing:.015em;
}
.panel-heading {
  display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin:8px 0 12px;padding-bottom:8px;
  border-bottom:1px solid #263950;
}
.panel-index {font:700 .72rem/1 "Segoe UI",sans-serif;letter-spacing:.13em;color:var(--magenta);}
.panel-title {font-size:1.02rem;font-weight:800;letter-spacing:.11em;color:#edf4ff;text-transform:uppercase;}
.panel-subtitle {margin-left:auto;font-size:.68rem;letter-spacing:.12em;color:#8296b1;text-transform:uppercase;}
.mission-card {padding:8px 10px;background:rgba(14,25,39,.7);border-left:2px solid #29435b;}
.small-note {color:var(--muted);font-size:.9rem;}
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

st.markdown("""
<div class="cockpit-topbar">
  <div class="brand-lockup">
    <div class="brand-mark">DR</div>
    <div><div class="brand-eyebrow">DEEP-RISK / SIGNAL CITY</div><div class="brand-title">RISK COMMAND COCKPIT</div></div>
  </div>
  <div class="hud-readouts">
    <span class="hud-readout"><i class="hud-dot"></i>LOCAL CORE <b>ONLINE</b></span>
    <span class="hud-readout">MODE <b>DECISION SUPPORT</b></span>
    <span class="hud-readout">FIDELITY <b>MANUAL</b></span>
  </div>
</div>
<div class="cockpit-hero">
  <div class="hero-kicker">01 / MARKET OPERATIONS</div>
  <h1>SIGNAL CITY</h1>
  <div class="subtitle">Your risk radar. Read the market, inspect the signal, understand the guardrails, and choose your next move.</div>
</div>
<div class="safety-strip"><b>SAFETY PROTOCOL</b> &nbsp; Signals are decision support, not trade instructions. Fidelity orders are always placed by you. Alpaca paper orders use simulated funds.</div>
""", unsafe_allow_html=True)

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
st.caption(f"ACTIVE DATA FEED  /  {sources.upper()}     •     LOCAL DATA VAULT  /  {os.getcwd()}")

# Gentle first-run progression; it rewards setup and learning, never trading activity.
watchlist_ready = os.path.exists("watchlist.json") and bool(load_watchlist())
signals_ready = os.path.exists(config.SIGNAL_LOG_CSV) and os.path.getsize(config.SIGNAL_LOG_CSV) > 0
mission_steps = [equity > 0, watchlist_ready, signals_ready]
complete = sum(mission_steps)
st.markdown('<div class="panel-heading"><span class="panel-index">00 / CALIBRATION</span><span class="panel-title">Flight Deck Setup</span><span class="panel-subtitle">Mission Progress</span></div>', unsafe_allow_html=True)
st.progress(complete / len(mission_steps), text=f"{complete} of 3 setup steps complete")
m1, m2, m3 = st.columns(3)
m1.write(("✅" if mission_steps[0] else "⬜") + " **Set account value**")
m2.write(("✅" if mission_steps[1] else "⬜") + " **Choose watchlist**")
m3.write(("✅" if mission_steps[2] else "⬜") + " **Run your first scan**")
st.caption("Progress tracks setup and learning only. It never rewards taking more trades.")

st.divider()
left, right = st.columns([1.4, 1])
with left:
    st.markdown('<div class="panel-heading"><span class="panel-index">01 / SCAN DECK</span><span class="panel-title">Watchlist Scan</span><span class="panel-subtitle">Market Sweep</span></div>', unsafe_allow_html=True)
    watchlist = load_watchlist()
    st.write("Watching: " + (", ".join(watchlist) if watchlist else "No symbols yet"))
    if st.button("INITIATE WATCHLIST SCAN", type="primary", use_container_width=True):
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
    st.markdown('<div class="panel-heading"><span class="panel-index">02 / FLIGHT RULES</span><span class="panel-title">Signal Decoder</span><span class="panel-subtitle">Plain Language</span></div>', unsafe_allow_html=True)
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
st.markdown('<div class="panel-heading"><span class="panel-index">03 / TELEMETRY</span><span class="panel-title">Signal History</span><span class="panel-subtitle">Recorded Readings</span></div>', unsafe_allow_html=True)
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
                          color_discrete_sequence=["#50f5d2","#ff4fb3","#ffc15c","#8f83ff","#5fa9ff"],
                          title="SIGNAL ENTRY / PRICE TELEMETRY",
                          labels={"entry":"Entry level", "timestamp":"Scan time"})
            fig.update_traces(line={"width":2.5}, marker={"size":6})
            fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(8,15,25,.92)",
                              font_color="#dce6f8", height=390, margin={"l":18,"r":18,"t":58,"b":20},
                              title_font_color="#50f5d2", title_font_size=14,
                              legend_title_text="TRACKED ASSET",
                              hoverlabel={"bgcolor":"#101d2b","font_color":"#ecf7ff","bordercolor":"#50f5d2"})
            fig.update_xaxes(showgrid=True, gridcolor="rgba(72,119,147,.18)", zeroline=False, linecolor="#263950")
            fig.update_yaxes(showgrid=True, gridcolor="rgba(72,119,147,.18)", zeroline=False, linecolor="#263950")
            st.plotly_chart(fig, use_container_width=True)
    columns = [c for c in ["timestamp","symbol","regime","strategy","side","entry","stop","target","suggested_qty","risk_status","risk_reason"] if c in view.columns]
    st.dataframe(view[columns].tail(100).iloc[::-1], use_container_width=True, hide_index=True)
else:
    st.caption("No scans saved yet. Run a scan to populate your history chart and signal list.")

st.divider()
st.markdown('<div class="panel-heading"><span class="panel-index">04 / PILOT CONSOLE</span><span class="panel-title">Account Controls</span><span class="panel-subtitle">Local Configuration</span></div>', unsafe_allow_html=True)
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
    st.write("**Updates & maintenance**")
    st.write("Updates and uninstall are managed from the Deep-Risk Control Center. Close the dashboard and choose **Check for Updates** there to apply the newest release automatically.")
    st.link_button("View release notes", "https://github.com/ElysianFelds/Deep-Risk/releases")
    st.caption("Uninstall from Windows Settings → Apps → Deep-Risk. Your local settings, API keys, and logs are preserved.")
