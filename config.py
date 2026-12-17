"""
Central config. Edit these to match YOUR actual Fidelity account —
none of this is fetched automatically since Fidelity has no public API.
"""
import os
from dotenv import load_dotenv


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, str(default)))
    except (TypeError, ValueError):
        return default


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except (TypeError, ValueError):
        return default

load_dotenv()

# --- Data source keys (Alpaca is primary; others are fallbacks in priority order) ---
ALPACA_API_KEY = os.getenv("ALPACA_API_KEY", "")
ALPACA_SECRET_KEY = os.getenv("ALPACA_SECRET_KEY", "")
ALPACA_PAPER = os.getenv("ALPACA_PAPER", "true").lower() == "true"
USE_ALPACA = bool(ALPACA_API_KEY and ALPACA_SECRET_KEY)

FINNHUB_API_KEY = os.getenv("FINNHUB_API_KEY", "")
USE_FINNHUB = bool(FINNHUB_API_KEY)

TWELVE_DATA_API_KEY = os.getenv("TWELVE_DATA_API_KEY", "")
USE_TWELVE_DATA = bool(TWELVE_DATA_API_KEY)

ALPHA_VANTAGE_API_KEY = os.getenv("ALPHA_VANTAGE_API_KEY", "")
USE_ALPHA_VANTAGE = bool(ALPHA_VANTAGE_API_KEY)

POLYGON_API_KEY = os.getenv("POLYGON_API_KEY", "")
USE_POLYGON = bool(POLYGON_API_KEY)

TIINGO_API_KEY = os.getenv("TIINGO_API_KEY", "")
USE_TIINGO = bool(TIINGO_API_KEY)

FMP_API_KEY = os.getenv("FMP_API_KEY", "")
USE_FMP = bool(FMP_API_KEY)

# --- Short selling ---
# Most self-directed Fidelity accounts (and this engine's default) do NOT
# support short selling. When False, the risk engine blocks any SELL signal
# that would open a brand-new short position. A SELL that closes a long
# position you already hold is always allowed regardless of this setting —
# that's a normal exit, not a short. Toggle via menu option 10.
ALLOW_SHORT_POSITIONS = os.getenv("ALLOW_SHORT_POSITIONS", "false").lower() == "true"

# --- Alpaca paper auto-execution ---
# When enabled, every APPROVED new signal is actually submitted as a market
# order to Alpaca's PAPER account (simulated fills, fake money) so you can
# observe what the risk engine's decisions would produce with real execution
# authority — entirely separate from Fidelity, which still requires manual
# execution no matter what this is set to.
#
# HARD SAFETY RULE: this only ever operates when ALPACA_PAPER is true.
# There is no code path in this project that submits a live order.
ALPACA_AUTO_EXECUTE = os.getenv("ALPACA_AUTO_EXECUTE", "false").lower() == "true"

# --- Optional email alerts on new signals ---
EMAIL_ADDRESS = os.getenv("EMAIL_ADDRESS", "")
EMAIL_APP_PASSWORD = os.getenv("EMAIL_APP_PASSWORD", "")
EMAIL_TO = os.getenv("EMAIL_TO", "")
SMS_GATEWAY_EMAIL = os.getenv("SMS_GATEWAY_EMAIL", "")
SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = _env_int("SMTP_PORT", 587)
EMAIL_SMTP_ENABLED = bool(EMAIL_ADDRESS and EMAIL_APP_PASSWORD)
EMAIL_ENABLED = bool(EMAIL_SMTP_ENABLED and EMAIL_TO)

# Data source fallback order — first one with a key configured (and that
# successfully returns data) wins for each fetch. yfinance is always last
# since it needs no key.
DATA_SOURCE_PRIORITY = ["alpaca", "finnhub", "twelve_data", "alpha_vantage", "polygon", "tiingo", "yfinance"]

# Human-readable registry used by the "Set up API keys" menu — env var name,
# signup URL, and one-line note shown to the user.
API_KEY_REGISTRY = {
    "alpaca": {
        "label": "Alpaca (primary data + paper trading)",
        "env_vars": ["ALPACA_API_KEY", "ALPACA_SECRET_KEY"],
        "signup_url": "https://alpaca.markets",
        "note": "Free real-time IEX feed + free paper trading. No funding required.",
    },
    "finnhub": {
        "label": "Finnhub",
        "env_vars": ["FINNHUB_API_KEY"],
        "signup_url": "https://finnhub.io/register",
        "note": "Free tier: real-time US stock quotes, ~60 calls/min.",
    },
    "twelve_data": {
        "label": "Twelve Data",
        "env_vars": ["TWELVE_DATA_API_KEY"],
        "signup_url": "https://twelvedata.com/pricing",
        "note": "Free tier: ~8 requests/min, 800/day, broad global coverage.",
    },
    "alpha_vantage": {
        "label": "Alpha Vantage",
        "env_vars": ["ALPHA_VANTAGE_API_KEY"],
        "signup_url": "https://www.alphavantage.co/support/#api-key",
        "note": "Free tier: low daily cap — verify current limits before relying on it.",
    },
    "polygon": {
        "label": "Polygon.io",
        "env_vars": ["POLYGON_API_KEY"],
        "signup_url": "https://polygon.io/dashboard/signup",
        "note": "Free tier: delayed data only, ~5 requests/min.",
    },
    "tiingo": {
        "label": "Tiingo",
        "env_vars": ["TIINGO_API_KEY"],
        "signup_url": "https://www.tiingo.com/account/api/token",
        "note": "Free tier: strong for EOD data, limited intraday.",
    },
    "fmp": {
        "label": "Financial Modeling Prep",
        "env_vars": ["FMP_API_KEY"],
        "signup_url": "https://site.financialmodelingprep.com/developer/docs",
        "note": "Free tier: limited daily calls; good for fundamentals alongside price data.",
    },
    "email_alerts": {
        "label": "Email alerts (optional — get emailed when a new signal fires)",
        "env_vars": ["EMAIL_ADDRESS", "EMAIL_APP_PASSWORD", "EMAIL_TO", "SMTP_SERVER", "SMTP_PORT"],
        "signup_url": "https://myaccount.google.com/apppasswords",
        "note": ("Uses SMTP. For Gmail: turn on 2-Step Verification, then generate an "
                  "App Password at the link above — your normal Gmail password will NOT "
                  "work here. SMTP_SERVER/SMTP_PORT can be left blank to default to Gmail; "
                  "set them explicitly if using Outlook/Yahoo/another provider."),
    },
}

# --- Account type (drives which risk rules apply) ---
# "margin" -> optional custom day-trade count guard; current broker rules are not queried
# "cash"   -> no margin count guard, but settlement / good-faith-violation risk applies
ACCOUNT_TYPE = os.getenv("ACCOUNT_TYPE", "margin").strip().lower()
if ACCOUNT_TYPE not in ("margin", "cash"):
    ACCOUNT_TYPE = "margin"
RISK_PROFILE = os.getenv("RISK_PROFILE", f"default_{ACCOUNT_TYPE}")
if RISK_PROFILE not in ("default_margin", "default_cash", "custom"):
    RISK_PROFILE = "custom"
PDT_THRESHOLD = _env_float("PDT_THRESHOLD", 25_000.00)
PDT_MAX_DAY_TRADES_PER_5_DAYS = _env_int("PDT_MAX_DAY_TRADES_PER_5_DAYS", 3)
DAY_TRADE_GUARD_ENABLED = os.getenv("DAY_TRADE_GUARD_ENABLED", "false").strip().lower() == "true"

# --- Risk engine parameters (retail Fidelity account, NOT a prop-firm rule set) ---
RISK_PER_TRADE_PCT = _env_float("RISK_PER_TRADE_PCT", 0.01)
MAX_DAILY_LOSS_PCT = _env_float("MAX_DAILY_LOSS_PCT", 0.03)
MAX_DRAWDOWN_FROM_PEAK_PCT = _env_float("MAX_DRAWDOWN_FROM_PEAK_PCT", 0.10)
MAX_POSITION_CONCENTRATION_PCT = _env_float("MAX_POSITION_CONCENTRATION_PCT", 0.25)
MAX_OPEN_POSITIONS = _env_int("MAX_OPEN_POSITIONS", 5)

# --- Strategy / regime parameters ---
ADX_TREND_THRESHOLD = 20      # ADX above this => trending regime
CHOP_WIDTH_PERCENTILE = 0.15  # today's BB width in the bottom 15% of ITS OWN recent range => choppy
RSI_OVERSOLD = 30
RSI_OVERBOUGHT = 70
ATR_STOP_MULTIPLIER = 1.5     # stop-loss = entry -/+ ATR * this
ATR_TARGET_MULTIPLIER = 2.5   # take-profit = entry -/+ ATR * this (>1.5 for positive R:R)

# --- Engine mechanics ---
BAR_TIMEFRAME_MINUTES = 15
LOOKBACK_BARS = 200
STATE_FILE = "state.json"
SIGNAL_LOG_CSV = "signals_log.csv"

# Market hours (US Eastern) — engine only actively pulls/generates inside this window
MARKET_OPEN = "09:30"
MARKET_CLOSE = "16:00"
MARKET_TZ = "America/New_York"
