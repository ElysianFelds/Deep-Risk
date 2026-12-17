"""A friendly cyberpunk dashboard for Deep-Risk's existing signal and risk engine."""
import html
import io
import json
import os
import time
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd
import requests
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import config
import data_fetcher
import env_setup
import main as engine_main
import state_store

_SCAN_EXECUTOR = ThreadPoolExecutor(max_workers=1, thread_name_prefix="deeprisk-scan")
_SCAN_LOCK = threading.Lock()
_SCAN_FUTURE = None

def _scan_is_running():
    with _SCAN_LOCK:
        return _SCAN_FUTURE is not None and not _SCAN_FUTURE.done()

def _start_scan(watchlist):
    """Run market data and signal work off the Streamlit script thread."""
    global _SCAN_FUTURE
    with _SCAN_LOCK:
        if _SCAN_FUTURE is not None and not _SCAN_FUTURE.done():
            return None
        _SCAN_FUTURE = _SCAN_EXECUTOR.submit(engine_main.run_once, list(watchlist))
        return _SCAN_FUTURE

st.set_page_config(page_title="Deep-Risk | Signal City", page_icon="🛡️", layout="wide", initial_sidebar_state="collapsed")
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Orbitron:wght@500;700;900&display=swap');

:root{color-scheme:dark;--void:#050810;--panel:#091321;--panel2:#0d1b2a;--line:#1b3851;--cyan:#45f4e0;--blue:#47a9ff;--pink:#ff3bba;--amber:#ffbf4d;--red:#ff4668;--text:#edf5ff;--muted:#839ab2}
.stApp{background:radial-gradient(ellipse at 44% -12%,rgba(14,99,130,.28),transparent 44%),radial-gradient(ellipse at 100% 52%,rgba(98,19,88,.12),transparent 36%),linear-gradient(145deg,#08101b 0%,#050810 68%,#090916 100%);color:var(--text)}
.stApp:before{content:"";position:fixed;inset:0;pointer-events:none;z-index:0;opacity:.20;background-image:linear-gradient(rgba(58,129,167,.11) 1px,transparent 1px),linear-gradient(90deg,rgba(58,129,167,.11) 1px,transparent 1px),repeating-linear-gradient(0deg,transparent 0 4px,rgba(255,255,255,.025) 5px);background-size:42px 42px,42px 42px,100% 6px}
[data-testid="stSidebar"],[data-testid="stHeader"],[data-testid="stToolbar"],#MainMenu,footer{display:none!important}
[data-testid="stAppViewContainer"],[data-testid="stMain"]{background:transparent}
[data-testid="stMainBlockContainer"]{max-width:none;padding:12px 22px 38px}
h1,h2,h3{color:#f4f8ff!important;letter-spacing:.08em}
p,label{color:#c3d0e0!important}
[data-testid="stMetric"]{background:linear-gradient(145deg,rgba(12,29,45,.97),rgba(7,15,26,.97));border:1px solid #20405a;border-radius:2px 13px 2px 13px;padding:12px 15px;box-shadow:inset 0 1px 0 rgba(73,222,229,.08),0 8px 20px #0007}
[data-testid="stMetricLabel"]{color:#8fa8c0!important;font-size:.67rem!important;letter-spacing:.16em;text-transform:uppercase}
[data-testid="stMetricValue"]{color:var(--cyan)!important;font-weight:800;text-shadow:0 0 16px #45f4e044}
[data-testid="stMetricDelta"]{font-size:.78rem}
[data-testid="stVerticalBlockBorderWrapper"]{background:linear-gradient(145deg,rgba(11,26,40,.96),rgba(7,13,23,.94));border:1px solid #20415c!important;border-radius:3px 16px 3px 16px;box-shadow:0 8px 28px #0005}
[data-testid="stProgress"]>div>div{background:linear-gradient(90deg,var(--cyan),var(--blue),var(--pink))}
div.stButton>button,div.stFormSubmitButton>button{background:linear-gradient(100deg,#0b3a49,#142444);border:1px solid var(--cyan);border-radius:2px 12px 2px 12px;color:#edffff;min-height:46px;letter-spacing:.13em;font-weight:800;box-shadow:0 0 16px #45f4e019;transition:all .18s ease}
div.stButton>button:hover,div.stFormSubmitButton>button:hover{border-color:var(--pink);box-shadow:0 0 24px #ff3bba38;color:white;transform:translateY(-1px)}
[data-baseweb="tab-list"]{gap:6px;border-bottom:1px solid #1d3952}
button[data-baseweb="tab"]{color:#8299b1;letter-spacing:.12em;text-transform:uppercase;font-size:.75rem}
button[data-baseweb="tab"][aria-selected="true"]{color:var(--cyan);border-bottom:2px solid var(--cyan)}
[data-testid="stDataFrame"]{border:1px solid #1f3d57;border-radius:2px}
[data-testid="stExpander"]{border:1px solid #23435d;border-radius:3px 11px 3px 11px;background:rgba(8,19,31,.82)}
[data-testid="stAlert"]{border-radius:2px 10px 2px 10px}
.cockpit-topbar{display:flex;justify-content:space-between;align-items:center;gap:1rem;flex-wrap:wrap;padding:10px 16px;margin:0 0 8px;background:linear-gradient(90deg,rgba(9,24,39,.98),rgba(9,14,25,.96));border:1px solid #24506a;border-left:3px solid var(--cyan);box-shadow:0 0 26px #25dce010}
.brand-lockup{display:flex;align-items:center;gap:12px}.brand-mark{width:38px;height:38px;display:grid;place-items:center;background:linear-gradient(145deg,var(--cyan),var(--blue));color:#041018;font-weight:1000;font-size:1rem;clip-path:polygon(0 0,82% 0,100% 18%,100% 100%,18% 100%,0 82%)}
.brand-eyebrow{font-size:.62rem;color:var(--pink);letter-spacing:.22em;font-weight:800}.brand-title{font-size:.92rem;color:#f0f8ff;letter-spacing:.18em;font-weight:900}
.hud-readouts{display:flex;gap:19px;align-items:center;flex-wrap:wrap}.hud-readout{font-size:.62rem;letter-spacing:.14em;color:var(--muted);text-transform:uppercase}.hud-readout b{color:var(--cyan)}.hud-dot{display:inline-block;width:7px;height:7px;border-radius:50%;background:var(--cyan);margin-right:7px;box-shadow:0 0 12px var(--cyan);animation:pulse 2.4s infinite}
@keyframes pulse{50%{opacity:.35;box-shadow:0 0 3px var(--cyan)}}
.hero-row{display:flex;align-items:end;justify-content:space-between;gap:1rem;padding:13px 2px 11px}.hero-kicker{font-size:.64rem;letter-spacing:.24em;color:var(--cyan);font-weight:800}.hero-title{font-size:clamp(1.8rem,3vw,2.8rem);line-height:1;font-weight:950;letter-spacing:.14em;color:#f4f8ff;text-shadow:0 0 22px #3ce8ff24}.hero-subtitle{font-size:.78rem;letter-spacing:.07em;color:#94abc3;margin-top:5px}.hero-side{text-align:right;color:#91a8c2;font-size:.61rem;line-height:1.8;letter-spacing:.14em}.hero-side b{color:var(--pink)}
.ticker-rail{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;padding:7px 11px;margin:0 0 10px;background:#08111d;border:1px solid #183247;color:#87a0b8;font:700 .62rem/1.3 Consolas,monospace;letter-spacing:.12em}.ticker-rail b{color:var(--cyan)}.safety-strip{padding:7px 11px;margin:0 0 12px;background:rgba(68,43,13,.25);border:1px solid #8c652f;border-left:3px solid var(--amber);color:#d8c49e;font-size:.73rem;letter-spacing:.025em}
.panel-heading{display:flex;align-items:center;gap:9px;flex-wrap:wrap;margin:6px 0 9px;padding-bottom:7px;border-bottom:1px solid #1b374e}.panel-index{font:800 .62rem Consolas,monospace;letter-spacing:.14em;color:var(--pink)}.panel-title{font-size:.83rem;font-weight:900;letter-spacing:.15em;color:#eaf4ff;text-transform:uppercase}.panel-subtitle{margin-left:auto;font:700 .6rem Consolas,monospace;letter-spacing:.13em;color:#728ba5;text-transform:uppercase}
.mission-cell{min-height:38px;padding:7px 9px;background:#091725;border:1px solid #1b374e;border-left:2px solid #28435a;color:#a6bacd;font:700 .66rem Consolas,monospace;letter-spacing:.08em}.mission-cell.ready{border-left-color:var(--cyan);color:#dcfff9}.mission-cell.wait{border-left-color:#617288}
.calibration-label{color:#050810!important;background:#45f4e0;padding:7px 11px;margin:0 0 4px;font:900 .72rem Consolas,monospace;letter-spacing:.16em;border-left:4px solid #ff3bba}
@media(max-width:850px){[data-testid="stMainBlockContainer"]{padding:8px 10px 24px}.hero-side{display:none}.hud-readouts{gap:8px}}
[data-testid="stToggle"] [role="switch"][aria-checked="true"]{background:#45f4e0!important;box-shadow:0 0 12px #45f4e077}
[data-testid="stToggle"] [role="switch"][aria-checked="false"]{background:#304256!important}
[class*="st-key-enter_simulation"] button{width:154px!important;height:154px!important;min-height:154px!important;border-radius:50%!important;background:radial-gradient(circle at 35% 30%,#173d54,#07101b 68%)!important;border:2px solid #45f4e0!important;color:#dffffb!important;box-shadow:0 0 20px #45f4e044,inset 0 0 20px #45f4e01c!important;white-space:normal!important;line-height:1.4!important}
[class*="st-key-enter_simulation"] button:hover{border-color:#ff3bba!important;box-shadow:0 0 32px #ff3bba66!important}
@keyframes simulation-marquee{to{transform:translateX(-20%)}}
@keyframes simulation-code{to{transform:translateX(-25%)}}
[class*="st-key-enter_simulation"] button{position:relative!important;overflow:hidden!important;isolation:isolate!important;font-size:0!important;cursor:pointer}
[class*="st-key-enter_simulation"] button > *{visibility:hidden!important}
[class*="st-key-enter_simulation"] button::before{content:"ENTER THE SIMULATION  ◆  ENTER THE SIMULATION  ◆  ENTER THE SIMULATION  ◆  ENTER THE SIMULATION  ◆  ENTER THE SIMULATION  ◆";position:absolute;left:0;top:44%;white-space:nowrap;color:#edfffc;font:800 10px/1 Orbitron,"Eurostile","Bank Gothic",Consolas,monospace;letter-spacing:.1em;text-shadow:0 0 8px #45f4e0,0 0 18px #45f4e088;animation:simulation-marquee 8s linear infinite;z-index:1;pointer-events:none}
[class*="st-key-enter_simulation"] button::after{content:"01001011 10100101 // 00110110 01001101 // 11100010 01011001 // 01010110 11001001 // 01001011 10100101 // 00110110 01001101 // 11100010 01011001 // 01010110 11001001";position:absolute;left:0;top:28%;white-space:nowrap;color:rgba(153,255,177,.55);font:7px/1.2 Consolas,"Courier New",monospace;letter-spacing:.24em;text-shadow:0 0 7px #7dff9c;animation:simulation-code 11s linear infinite;z-index:0;pointer-events:none}
[class*="st-key-enter_simulation"] button:hover::before{color:#fff;text-shadow:0 0 12px #ff3bba,0 0 22px #ff3bba99}
@media(prefers-reduced-motion:reduce){[class*="st-key-enter_simulation"] button::before,[class*="st-key-enter_simulation"] button::after{animation-duration:24s}}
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
  <div class="brand-lockup"><div class="brand-mark">DR</div><div><div class="brand-eyebrow">DEEP-RISK // SIGNAL CITY</div><div class="brand-title">TACTICAL RISK INTERFACE</div></div></div>
  <div class="hud-readouts">
    <span class="hud-readout"><i class="hud-dot"></i>LOCAL CORE <b>ONLINE</b></span>
    <span class="hud-readout">SCAN MODE <b>{scan_mode}</b></span>
    <span class="hud-readout">ORDERS <b>FIDELITY / MANUAL</b></span>
  </div>
</div>
""", unsafe_allow_html=True)

state = state_store.load()
equity = float(state.get("equity") or 0)
peak = float(state.get("peak_equity") or equity)
daily_pnl = float(state.get("daily_pnl") or 0)
day_trades = state_store.day_trade_count_last_5_sessions(state)
drawdown = (equity - peak) / peak * 100 if peak else 0
sources = ", ".join(data_fetcher.active_sources()) or "Not configured"
watchlist = load_watchlist()
scan_mode = "CONTINUOUS" if st.session_state.get("continuous_scan", False) else "MANUAL"
cycle_mode = "ARMED" if st.session_state.get("continuous_scan", False) else "ON DEMAND"
feed_label = html.escape(sources.upper())
watchlist_display = html.escape(", ".join(watchlist) if watchlist else "NO TRACKS SET")

st.markdown(f"""
<div class="hero-row">
  <div><div class="hero-kicker">SYSTEM 01 / MARKET OPERATIONS</div><div class="hero-title">SIGNAL CITY</div><div class="hero-subtitle">Risk telemetry // signal watch // pilot controls</div></div>
  <div class="hero-side">RISK ENGINE &nbsp; <b>READY</b><br>EXECUTION &nbsp; <b>MANUAL ONLY</b></div>
</div>
<div class="ticker-rail"><span>WATCHLIST TRACKS &nbsp; <b>{watchlist_display}</b></span><span>DATA LINK &nbsp; <b>{feed_label}</b></span><span>SCAN CYCLE &nbsp; <b>{cycle_mode}</b></span></div>
<div class="safety-strip"><b>SAFETY INTERLOCK</b> &nbsp; Signals are decision support, not instructions. Fidelity orders are placed manually. Alpaca paper orders use simulated funds.</div>
""", unsafe_allow_html=True)

enter_col, enter_copy = st.columns([1, 4])
with enter_col:
    if st.button("ENTER THE SIMULATION", key="enter_simulation", help="Compare your manually logged Fidelity activity with Alpaca paper trading."):
        st.session_state["show_simulation"] = not st.session_state.get("show_simulation", False)
with enter_copy:
    st.caption("SIMULATION BAY // Compare manually logged Fidelity data with isolated Alpaca paper results.")

if st.session_state.get("show_simulation"):
    st.markdown('<div class="panel-heading"><span class="panel-index">SIMULATION / 00</span><span class="panel-title">Parallel Run // Manual vs Automated</span><span class="panel-subtitle">Separate accounts // never combined</span></div>', unsafe_allow_html=True)
    paper_data = {}
    if config.USE_ALPACA and config.ALPACA_PAPER:
        try:
            import alpaca_executor
            with st.spinner("Reading Alpaca paper account…"):
                paper_data = alpaca_executor.get_paper_account_summary()
        except Exception as exc:
            paper_data = {"error": str(exc)}
    fidelity_col, paper_col = st.columns(2)
    with fidelity_col:
        st.subheader("FIDELITY // MANUAL LEDGER")
        st.metric("ACCOUNT VALUE (ENTERED)", money(equity))
        st.metric("SESSION P&L (LOGGED)", money(daily_pnl))
        st.caption("Deep-Risk does not connect to Fidelity. Update the balance and log each fill.")
        manual_positions = state.get("open_positions", {})
        if manual_positions:
            st.dataframe(pd.DataFrame([{"Symbol": sym, "Shares": p.get("qty", 0), "Avg entry": p.get("avg_price", 0), "Opened": p.get("opened", "")} for sym,p in manual_positions.items()]), use_container_width=True, hide_index=True)
        else:
            st.info("No manual positions logged yet.")
    with paper_col:
        st.subheader("ALPACA // PAPER SIMULATION")
        if paper_data.get("error"):
            st.warning("Paper account unavailable: " + str(paper_data["error"]))
            st.caption("Save Alpaca paper keys in Data setup. This view cannot connect to a live account.")
        else:
            st.metric("PAPER ACCOUNT VALUE", money(paper_data.get("equity", 0)))
            st.metric("EQUITY CHANGE SINCE PRIOR CLOSE", money(paper_data.get("daily_equity_change", 0)), help="May include account transfers; this is not realized trading P&L.")
            p1,p2=st.columns(2)
            p1.metric("CASH", money(paper_data.get("cash", 0)))
            p2.metric("BUYING POWER", money(paper_data.get("buying_power", 0)))
            paper_positions=paper_data.get("positions", [])
            if paper_positions:
                st.dataframe(pd.DataFrame([{"Symbol": p.get("symbol"), "Shares": p.get("qty"), "Avg entry": p.get("avg_entry_price"), "Unrealized P&L": p.get("unrealized_pl")} for p in paper_positions]), use_container_width=True, hide_index=True)
            else:
                st.info("No open paper positions.")
    if not paper_data.get("error"):
        st.markdown("**POSITION SIDE-BY-SIDE**")
        manual=state.get("open_positions", {})
        paper={p.get("symbol"):p for p in paper_data.get("positions", [])}
        symbols=sorted(set(manual)|set(paper))
        if symbols:
            st.dataframe(pd.DataFrame([{"Symbol": sym, "Fidelity logged shares": manual.get(sym,{}).get("qty",0), "Alpaca paper shares": paper.get(sym,{}).get("qty",0)} for sym in symbols]), use_container_width=True, hide_index=True)
        st.markdown("**RECENT PAPER ORDERS & FILLS**")
        orders=paper_data.get("orders", [])
        if orders:
            st.dataframe(pd.DataFrame([{"Origin": "DEEP-RISK AUTO" if str(o.get("client_order_id", "")).startswith("deeprisk-") else "OTHER / LEGACY", "Symbol":o.get("symbol"), "Side":o.get("side"), "Qty":o.get("qty"), "Filled":o.get("filled_qty"), "Avg fill":o.get("filled_avg_price"), "Status":o.get("status"), "Submitted":o.get("submitted_at")} for o in orders]), use_container_width=True, hide_index=True)
        else:
            st.info("No paper orders found.")
        if paper_data.get("orders_error"):
            st.caption("Order history unavailable: " + str(paper_data["orders_error"]))
    history=state.get("trade_history", [])
    with st.expander("FIDELITY MANUAL FILL HISTORY"):
        if history:
            st.dataframe(pd.DataFrame(history[::-1]), use_container_width=True, hide_index=True)
        else:
            st.caption("No manual fills logged yet.")
    st.info("Fidelity is a manual ledger; Alpaca is an isolated paper account. Their balances and positions are never combined.")
    if st.button("← RETURN TO FLIGHT DECK", key="exit_simulation"):
        st.session_state["show_simulation"] = False
        st.rerun()
    st.stop()

# Cockpit telemetry strip: account values and configured risk state.
c1,c2,c3,c4 = st.columns([1,1,1,1])
c1.metric("ACCOUNT VALUE", money(equity), help="The balance you entered. Deep-Risk does not read Fidelity directly.")
c2.metric("SESSION P&L", money(daily_pnl), help="Based on the fills and balance updates you logged.")
c3.metric("PEAK DRAWDOWN", f"{drawdown:.1f}%", help="How far your entered balance sits below its recorded high.")
if config.ACCOUNT_TYPE == "margin" and config.DAY_TRADE_GUARD_ENABLED:
    c4.metric("COUNT GUARD", f"{day_trades} / {config.PDT_MAX_DAY_TRADES_PER_5_DAYS}", help="Approximate same-day round-trip count from your logs; the custom count guard is enabled for this profile.")
else:
    c4.metric("SAME-DAY ROUND TRIPS", str(day_trades), help="Approximate count from your logs for reference. The default margin profile does not enforce the old day-trade counter.")

# Setup progression is intentionally about calibration, never trade volume.
watchlist_ready = os.path.exists("watchlist.json") and bool(watchlist)
signals_ready = os.path.exists(config.SIGNAL_LOG_CSV) and os.path.getsize(config.SIGNAL_LOG_CSV) > 0
mission_steps = [equity > 0, watchlist_ready, signals_ready]
complete = sum(mission_steps)
st.markdown('<div class="panel-heading"><span class="panel-index">CALIBRATION / 00</span><span class="panel-title">Flight Deck Setup</span><span class="panel-subtitle">Progress tracks setup, not trading</span></div>', unsafe_allow_html=True)
st.markdown(f'<div class="calibration-label">SYSTEM CALIBRATION // {complete} OF 3 CHECKS</div>', unsafe_allow_html=True)
st.progress(complete / len(mission_steps))
m1,m2,m3 = st.columns(3)
for cell, ready, label in zip((m1,m2,m3), mission_steps, ("01 / BALANCE SYNC","02 / WATCHLIST LOCK","03 / FIRST SIGNAL SWEEP")):
    cell.markdown(f'<div class="mission-cell {"ready" if ready else "wait"}">{"● READY" if ready else "○ WAITING"} &nbsp; {label}</div>', unsafe_allow_html=True)

st.markdown('<div class="panel-heading"><span class="panel-index">LIVE SYSTEMS / 01</span><span class="panel-title">Scan Deck</span><span class="panel-subtitle">Market Sweep</span></div>', unsafe_allow_html=True)
scan_col, monitor_col = st.columns([1.2,1])
with scan_col:
    with st.container(border=True):
        st.markdown('<div class="panel-heading"><span class="panel-index">TARGET ARRAY</span><span class="panel-title">Watchlist Scan</span></div>', unsafe_allow_html=True)
        st.markdown(f'<div class="ticker-rail">TRACKS &nbsp; <b>{watchlist_display}</b></div>', unsafe_allow_html=True)
        paper_ready = bool(config.USE_ALPACA and config.ALPACA_PAPER)
        control_sweep, control_continuous, control_paper = st.columns([1.35,1,1])
        with control_sweep:
            manual_scan = st.button("▶  INITIATE WATCHLIST SWEEP", type="primary", use_container_width=True)
        with control_continuous:
            continuous = st.toggle("CONTINUOUS SCAN", key="continuous_scan", help="Automatically sweep during regular US market hours.")
        with control_paper:
            paper_auto = st.toggle("PAPER AUTO-TRADING", value=bool(config.ALPACA_AUTO_EXECUTE), key="paper_auto_toggle", disabled=not paper_ready, help="Submit approved new signals to Alpaca PAPER only. Requires paper API keys.")
        cadence = st.selectbox("SCAN INTERVAL", [1, 5, 15], index=1, format_func=lambda n: f"Every {n} minute" if n == 1 else f"Every {n} minutes", disabled=not continuous)
        if not paper_ready:
            st.caption("Paper auto-trading unlocks after Alpaca paper keys are saved.")
        if paper_auto != bool(config.ALPACA_AUTO_EXECUTE):
            env_setup.write_env({"ALPACA_AUTO_EXECUTE": "true" if paper_auto else "false", "ALPACA_PAPER": "true"})
            env_setup.reload_config()
            st.rerun()
        if manual_scan:
            if not watchlist:
                st.warning("Add at least one ticker to the watchlist first.")
            elif _scan_is_running():
                st.info("A sweep is already running. The cockpit will stay available while it finishes.")
            else:
                future = _start_scan(watchlist)
                if future is not None:
                    st.session_state["scan_future"] = future
                    st.session_state["scan_kind"] = "MANUAL"
                    st.session_state["last_auto_scan_at"] = time.time()
                    st.rerun()

        scan_notice = st.session_state.pop("scan_notice", None)
        if scan_notice:
            if scan_notice.startswith("ERROR //"):
                st.error(scan_notice)
            else:
                st.success(scan_notice)
        if continuous and paper_auto:
            st.warning("Continuous scanning and paper auto-trading are both ON. Approved new signals may place simulated Alpaca orders during market hours.")
        st.caption("Continuous scans run only on weekdays during regular US market hours. Fidelity orders remain manual.")
        session_future = st.session_state.get("scan_future")
        scan_active = (session_future is not None and not session_future.done()) or _scan_is_running()
        fragment_interval = 1 if scan_active else (cadence * 60 if continuous else None)

        @st.fragment(run_every=fragment_interval)
        def continuous_scan_runner():
            future = st.session_state.get("scan_future")
            if future is not None:
                if not future.done():
                    st.info("SCAN IN PROGRESS // Dashboard controls remain responsive.")
                    return
                kind = st.session_state.get("scan_kind", "MANUAL")
                try:
                    future.result()
                    if kind == "AUTO":
                        now_done = datetime.now(ZoneInfo("America/New_York"))
                        notice = f"AUTO SWEEP COMPLETE // {len(watchlist)} TRACKS // {now_done.strftime('%H:%M:%S ET')}"
                    else:
                        notice = f"SWEEP COMPLETE // {len(watchlist)} TRACKS PROCESSED"
                except Exception as exc:
                    notice = f"ERROR // SCAN INTERRUPTED // {exc}"
                st.session_state["scan_future"] = None
                st.session_state["scan_kind"] = None
                st.session_state["scan_notice"] = notice
                st.rerun()

            if _scan_is_running():
                st.info("ANOTHER SWEEP IS ACTIVE // This cockpit is read-only until it finishes.")
                return
            if not continuous or not watchlist:
                return

            now = datetime.now(ZoneInfo("America/New_York"))
            market_open = now.weekday() < 5 and (now.hour > 9 or (now.hour == 9 and now.minute >= 30)) and (now.hour < 16)
            last = st.session_state.get("last_auto_scan_at", 0)
            if market_open and time.time() - last >= cadence * 60:
                future = _start_scan(watchlist)
                if future is not None:
                    st.session_state["scan_future"] = future
                    st.session_state["scan_kind"] = "AUTO"
                    st.session_state["last_auto_scan_at"] = time.time()
                    st.rerun()
                st.info("ANOTHER SWEEP IS ACTIVE // Waiting for it to finish.")
            elif continuous:
                st.caption("CONTINUOUS SCAN ARMED // Waiting for the next market-hours interval.")
        continuous_scan_runner()

def risk_gauge(title, value, threshold, ceiling, suffix="%"):
    value = min(max(float(value), 0.0), float(ceiling))
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=value,
        number={"suffix":suffix,"font":{"color":"#eaf7ff","size":27}},
        title={"text":title,"font":{"color":"#8fa8c0","size":11}},
        gauge={
            "shape":"angular","axis":{"range":[0,ceiling],"tickfont":{"color":"#7188a1","size":9},"tickcolor":"#425870"},
            "bar":{"color":"#45f4e0","thickness":.23},"bgcolor":"#07111d","bordercolor":"#203a52",
            "steps":[{"range":[0,threshold*.65],"color":"#102d39"},{"range":[threshold*.65,threshold],"color":"#40321c"},{"range":[threshold,ceiling],"color":"#351a31"}],
            "threshold":{"line":{"color":"#ffbf4d","width":3},"thickness":.78,"value":threshold}
        }))
    fig.update_layout(height=185,margin={"l":15,"r":15,"t":35,"b":4},paper_bgcolor="rgba(0,0,0,0)",font_color="#dce8f6")
    return fig

with monitor_col:
    with st.container(border=True):
        st.markdown('<div class="panel-heading"><span class="panel-index">PROTECTION ARRAY</span><span class="panel-title">Risk Shield</span><span class="panel-subtitle">Configured Guardrails</span></div>', unsafe_allow_html=True)
        max_dd = max(config.MAX_DRAWDOWN_FROM_PEAK_PCT * 100, 1.0)
        dd_ceiling = max(max_dd * 1.35, 10.0)
        dd_used = max(0.0, -drawdown)
        daily_limit = max(config.MAX_DAILY_LOSS_PCT * 100, 1.0)
        daily_ceiling = max(daily_limit * 1.35, 5.0)
        daily_used = max(0.0, -(daily_pnl / equity * 100)) if equity else 0.0
        g1,g2 = st.columns(2)
        g1.plotly_chart(risk_gauge("PEAK DRAWDOWN",dd_used,max_dd,dd_ceiling),use_container_width=True,config={"displayModeBar":False})
        g2.plotly_chart(risk_gauge("DAILY LOSS",daily_used,daily_limit,daily_ceiling),use_container_width=True,config={"displayModeBar":False})
        shield = "GUARDRAILS ACTIVE" if equity > 0 else "CALIBRATION REQUIRED"
        st.markdown(f'<div class="mission-cell {"ready" if equity > 0 else "wait"}">SHIELD STATUS &nbsp; // &nbsp; {shield}</div>',unsafe_allow_html=True)
        st.caption("Amber markers show your configured pause limits. Gauges use the account value and fill data you entered.")

st.divider()
st.markdown('<div class="panel-heading"><span class="panel-index">TELEMETRY / 02</span><span class="panel-title">Signal Archive</span><span class="panel-subtitle">Historical Readings // Local Log</span></div>', unsafe_allow_html=True)
df = read_signals()
if not df.empty and "symbol" in df:
    if "timestamp" in df:
        df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
    symbols = sorted(df["symbol"].dropna().astype(str).unique().tolist())
    symbol = st.selectbox("SELECT TRACK", ["ALL TRACKS"] + symbols)
    view = df if symbol == "ALL TRACKS" else df[df["symbol"] == symbol]
    if {"side","risk_status"}.issubset(view.columns):
        actionable = ((view["side"] != "HOLD") & (view["risk_status"] == "APPROVED")).sum()
        blocked = (view["risk_status"] == "BLOCKED").sum()
        holds = (view["side"] == "HOLD").sum()
        s1,s2,s3 = st.columns(3)
        s1.metric("APPROVED / ACTIONABLE",int(actionable))
        s2.metric("RISK INTERLOCKS",int(blocked))
        s3.metric("HOLD / NO ENTRY",int(holds))
    if {"timestamp", "entry"}.issubset(view.columns):
        chart = view.dropna(subset=["timestamp", "entry"]).tail(500)
        if not chart.empty:
            fig = px.line(chart, x="timestamp", y="entry", color="symbol", markers=True,
                          color_discrete_sequence=["#45f4e0","#ff3bba","#ffbf4d","#8b7cff","#47a9ff"],
                          title="PRICE / SIGNAL TELEMETRY",
                          labels={"entry":"Entry level", "timestamp":"Scan time"})
            fig.update_traces(line={"width":2.7}, marker={"size":6})
            fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(5,12,21,.96)",
                              font_color="#dce8f6", height=410, margin={"l":22,"r":22,"t":48,"b":18},
                              title_font_color="#45f4e0", title_font_size=13,
                              legend_title_text="TRACK",
                              hoverlabel={"bgcolor":"#0b1a29","font_color":"#edf7ff","bordercolor":"#45f4e0"})
            fig.update_xaxes(showgrid=True,gridcolor="rgba(69,145,177,.18)",zeroline=False,linecolor="#203a52")
            fig.update_yaxes(showgrid=True,gridcolor="rgba(69,145,177,.18)",zeroline=False,linecolor="#203a52")
            st.plotly_chart(fig,use_container_width=True,config={"displayModeBar":False})
    columns=[c for c in ["timestamp","symbol","regime","strategy","side","entry","stop","target","suggested_qty","risk_status","risk_reason"] if c in view.columns]
    st.dataframe(view[columns].tail(100).iloc[::-1],use_container_width=True,hide_index=True)
    with st.expander("FLIGHT MANUAL / SIGNAL TERMINOLOGY"):
        st.markdown("""
**Regime** is market weather: trending, ranging, or choppy. **Strategy** is the rule set selected for that weather.

**Stop level** is the price where a plan says to exit to limit a loss; it cannot guarantee the final fill price. **Position size** is the number of shares that fit the risk settings you entered.

**APPROVED** means a signal passed the configured checks. **BLOCKED** means a risk rule stopped it. **HOLD** means the strategy did not find an entry.
""")
else:
    st.caption("NO TELEMETRY STORED // Run a sweep to populate the signal archive.")
st.markdown('<div class="panel-heading"><span class="panel-index">04 / PILOT CONSOLE</span><span class="panel-title">Account Controls</span><span class="panel-subtitle">Local Configuration</span></div>', unsafe_allow_html=True)
tab_account, tab_risk, tab_trades, tab_watch, tab_setup = st.tabs(["Account value", "Risk profile", "Log a Fidelity fill", "Watchlist", "Data setup & updates"])
with tab_account:
    st.write("Enter your latest total account value. It drives position sizing and risk checks.")
    with st.form("equity_form"):
        new_equity = st.number_input("Total account value ($)", min_value=0.0, value=equity, step=100.0)
        submitted = st.form_submit_button("Save account value")
    if submitted:
        state_store.set_equity(new_equity)
        st.success("Account value saved.")
        st.rerun()
with tab_risk:
    st.write("Choose the rule set that matches your account. The default profiles use the risk limits already built into Deep-Risk; Custom lets you match your own account rules.")
    profile_labels = {"default_margin": "Default — margin account", "default_cash": "Default — cash account", "custom": "Custom risk profile"}
    stored_profile = config.RISK_PROFILE if config.RISK_PROFILE in profile_labels else ("default_cash" if config.ACCOUNT_TYPE == "cash" else "default_margin")
    profile_key = st.selectbox("ACTIVE PROFILE", list(profile_labels), index=list(profile_labels).index(stored_profile), format_func=lambda key: profile_labels[key], key="risk_profile_selector")
    if profile_key in ("default_margin", "default_cash"):
        selected_account = "margin" if profile_key == "default_margin" else "cash"
        st.info(f"{profile_labels[profile_key]} // {selected_account.title()} account rules; 1% risk per trade, 3% daily loss pause, 10% peak drawdown pause, 25% position concentration, up to 5 open positions. Short selling stays off.")
        st.caption("Margin preset: no legacy day-trade counter; the app cannot read Fidelity's live intraday margin. Cash preset: skips the margin counter and displays a settlement reminder. Use Custom only for additional limits your broker confirms.")
        if st.button("APPLY SELECTED DEFAULT PROFILE", key="apply_default_risk_profile"):
            updates = {
                "RISK_PROFILE": profile_key,
                "ACCOUNT_TYPE": selected_account,
                "PDT_THRESHOLD": "25000",
                "PDT_MAX_DAY_TRADES_PER_5_DAYS": "3",
                "DAY_TRADE_GUARD_ENABLED": "false",
                "RISK_PER_TRADE_PCT": "0.01",
                "MAX_DAILY_LOSS_PCT": "0.03",
                "MAX_DRAWDOWN_FROM_PEAK_PCT": "0.10",
                "MAX_POSITION_CONCENTRATION_PCT": "0.25",
                "MAX_OPEN_POSITIONS": "5",
                "ALLOW_SHORT_POSITIONS": "false",
            }
            env_setup.write_env(updates)
            env_setup.reload_config()
            st.success("Default risk profile saved to this computer.")
            st.rerun()
    else:
        with st.form("custom_risk_profile_form"):
            account_type = st.selectbox("ACCOUNT RULES", ["margin", "cash"], index=0 if config.ACCOUNT_TYPE == "margin" else 1, format_func=lambda value: value.title() + " account")
            risk_per_trade = st.number_input("Risk per new position (%)", min_value=0.1, max_value=10.0, value=float(config.RISK_PER_TRADE_PCT * 100), step=0.1)
            max_daily_loss = st.number_input("Daily loss pause (%)", min_value=0.1, max_value=100.0, value=float(config.MAX_DAILY_LOSS_PCT * 100), step=0.1)
            max_drawdown = st.number_input("Peak drawdown pause (%)", min_value=0.1, max_value=100.0, value=float(config.MAX_DRAWDOWN_FROM_PEAK_PCT * 100), step=0.1)
            concentration = st.number_input("Maximum position concentration (%)", min_value=1.0, max_value=100.0, value=float(config.MAX_POSITION_CONCENTRATION_PCT * 100), step=1.0)
            open_limit = st.number_input("Maximum open positions", min_value=1, max_value=100, value=int(config.MAX_OPEN_POSITIONS), step=1)
            day_trade_guard = st.checkbox("Enable a custom margin day-trade count guard", value=bool(config.DAY_TRADE_GUARD_ENABLED), disabled=account_type != "margin", help="Optional extra local check; Fidelity uses intraday margin and this app cannot read its live margin calculations.")
            pdt_threshold = st.number_input("Equity threshold for the custom count guard ($)", min_value=0.0, max_value=1000000.0, value=float(config.PDT_THRESHOLD), step=1000.0, disabled=account_type != "margin" or not day_trade_guard)
            pdt_limit = st.number_input("Custom round-trip limit in rolling window", min_value=0, max_value=100, value=int(config.PDT_MAX_DAY_TRADES_PER_5_DAYS), step=1, disabled=account_type != "margin" or not day_trade_guard)
            short_allowed = st.checkbox("My margin account is approved for short selling", value=bool(config.ALLOW_SHORT_POSITIONS), disabled=account_type != "margin")
            save_custom = st.form_submit_button("SAVE CUSTOM PROFILE")
        if save_custom:
            updates = {
                "RISK_PROFILE": "custom",
                "ACCOUNT_TYPE": account_type,
                "PDT_THRESHOLD": str(pdt_threshold),
                "PDT_MAX_DAY_TRADES_PER_5_DAYS": str(pdt_limit),
                "DAY_TRADE_GUARD_ENABLED": "true" if day_trade_guard and account_type == "margin" else "false",
                "RISK_PER_TRADE_PCT": str(risk_per_trade / 100),
                "MAX_DAILY_LOSS_PCT": str(max_daily_loss / 100),
                "MAX_DRAWDOWN_FROM_PEAK_PCT": str(max_drawdown / 100),
                "MAX_POSITION_CONCENTRATION_PCT": str(concentration / 100),
                "MAX_OPEN_POSITIONS": str(open_limit),
                "ALLOW_SHORT_POSITIONS": "true" if short_allowed and account_type == "margin" else "false",
            }
            env_setup.write_env(updates)
            env_setup.reload_config()
            st.success("Custom account risk profile saved.")
            st.rerun()
        st.caption("Changing these values changes position sizes and signal approvals. This is not a live Fidelity margin monitor; verify account rules with Fidelity before scanning.")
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

    st.divider()
    st.subheader("GMAIL // SIGNAL ALERTS")
    st.caption("Gmail sends an alert when a new approved signal appears. Use a Google App Password; your normal Gmail password will not work.")
    st.link_button("GENERATE GMAIL APP PASSWORD", "https://myaccount.google.com/apppasswords", help="Google requires 2-Step Verification for App Passwords.")
    with st.form("email_alert_form"):
        email_sender = st.text_input("Gmail address", value=current.get("EMAIL_ADDRESS", ""), placeholder="you@gmail.com")
        email_app_password = st.text_input("Gmail App Password", value=current.get("EMAIL_APP_PASSWORD", ""), type="password", help="Create this in your Google Account after enabling 2-Step Verification.")
        email_recipient = st.text_input("Full signal email recipient", value=current.get("EMAIL_TO", ""), placeholder="you@example.com", help="The destination for complete signal emails.")
        smtp_server = st.text_input("SMTP server", value=current.get("SMTP_SERVER", "smtp.gmail.com"), help="Gmail uses smtp.gmail.com.")
        smtp_port = st.number_input("SMTP port", min_value=1, max_value=65535, value=int(current.get("SMTP_PORT", "587") or 587), step=1)
        save_email = st.form_submit_button("SAVE EMAIL ALERT SETTINGS")
    if save_email:
        env_setup.write_env({
            "EMAIL_ADDRESS": email_sender.strip(),
            "EMAIL_APP_PASSWORD": email_app_password.strip(),
            "EMAIL_TO": email_recipient.strip(),
            "SMTP_SERVER": smtp_server.strip() or "smtp.gmail.com",
            "SMTP_PORT": str(int(smtp_port)),
        })
        env_setup.reload_config()
        st.success("Email alert settings saved locally.")
        st.rerun()
    if config.EMAIL_ENABLED and st.button("SEND TEST EMAIL", key="test_email_alert"):
        try:
            import notifier
            if notifier.send_test_email():
                st.success("Test email sent. Check your inbox and spam folder.")
            else:
                st.error("Test email could not be sent. Check the SMTP settings.")
        except Exception as exc:
            st.error("Email test failed: " + str(exc))

    st.subheader("PHONE // NOT READY FOR SETUP")
    st.warning("Phone text alerts are not ready to set up in this build. Gmail signal emails are available now; carrier delivery still needs validation.")

    st.write("**Updates & maintenance**")
    st.write("Updates and uninstall are managed from the Deep-Risk Control Center. Close the dashboard and choose **Check for Updates** there to apply the newest release automatically.")
    st.link_button("View release notes", "https://github.com/ElysianFelds/Deep-Risk/releases")
    st.caption("Uninstall from Windows Settings → Apps → Deep-Risk. Your local settings, API keys, and logs are preserved.")
