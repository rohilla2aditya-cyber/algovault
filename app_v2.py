import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import base64
import json
import os
from PIL import Image

# --- LOGO HELPER (BULL SHIELD DEFAULT + OPTIONAL LOCAL FILE) ---
LOGO_CANDIDATES = ["logo.png", "logo.svg", "logo.jpg", "logo.jpeg", "assets/logo.png", "assets/logo.svg"]

DEFAULT_BULL_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="52" height="52" role="img" aria-label="AlgoVault Bull Logo">
  <defs>
    <linearGradient id="shieldGold" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#D4AF37"/>
      <stop offset="100%" stop-color="#8C6A1F"/>
    </linearGradient>
  </defs>
  <path d="M32 4 L56 14 V32 C56 46 45 56 32 60 C19 56 8 46 8 32 V14 Z" fill="#08172B" stroke="url(#shieldGold)" stroke-width="3"/>
  <path d="M16 38 C20 26 30 21 40 23 L46 18 L44 26 C47 30 47 37 42 42 L38 48 L33 46 L30 37 L23 44 Z" fill="#A51D36"/>
  <path d="M39 22 C44 17 50 17 54 19 C49 22 45 24 41 25 Z" fill="#E2E8F0"/>
  <circle cx="40" cy="30" r="1.8" fill="#F8FAFC"/>
</svg>
""".strip()

PRESETS_FILE = "algovault_presets.json"

DEFAULT_PRESETS = {
    "NSE Trend 3-MA (9/21/50)": {
        "ticker": "RELIANCE.NS",
        "interval": "1d",
        "period": "5y",
        "active_strategy": "Only 3 Moving Averages",
        "ma_type": "EMA",
        "fast_len": 9,
        "mid_len": 21,
        "slow_len": 50,
        "entry_mode": "Fast crosses above Medium (while Medium > Slow)",
        "pb_away_pct": 3.0,
        "pb_near_pct": 1.0,
        "pb_lookback": 15,
        "rsi_rule": "Oversold Cross Up (RSI crosses above Min)",
        "rsi_period": 14,
        "rsi_lower": 30,
        "rsi_upper": 70,
        "use_rsi_exit": False,
        "sl_pct": 2.5,
        "tp_pct": 5.0,
        "initial_capital": 100000,
        "commission": 0.1,
        "watchlist": "RELIANCE.NS, HDFCBANK.NS, TCS.NS, INFY.NS, ICICIBANK.NS, SBIN.NS, ADANIPORTS.NS, TATAMOTORS.NS",
    },
    "200 EMA Pullback Swing": {
        "ticker": "HDFCBANK.NS",
        "interval": "1d",
        "period": "5y",
        "active_strategy": "Only 3 Moving Averages",
        "ma_type": "EMA",
        "fast_len": 9,
        "mid_len": 21,
        "slow_len": 50,
        "entry_mode": "200 EMA Pullback (Away -> Bounce)",
        "pb_away_pct": 3.0,
        "pb_near_pct": 1.0,
        "pb_lookback": 15,
        "rsi_rule": "Oversold Cross Up (RSI crosses above Min)",
        "rsi_period": 14,
        "rsi_lower": 30,
        "rsi_upper": 70,
        "use_rsi_exit": False,
        "sl_pct": 2.0,
        "tp_pct": 6.0,
        "initial_capital": 100000,
        "commission": 0.1,
        "watchlist": "HDFCBANK.NS, ICICIBANK.NS, KOTAKBANK.NS, AXISBANK.NS, SBIN.NS",
    },
    "3-MA + RSI Filtered": {
        "ticker": "TCS.NS",
        "interval": "1d",
        "period": "5y",
        "active_strategy": "Both (3-MA + RSI Combined)",
        "ma_type": "EMA",
        "fast_len": 9,
        "mid_len": 21,
        "slow_len": 50,
        "entry_mode": "Fast crosses above Medium (while Medium > Slow)",
        "pb_away_pct": 3.0,
        "pb_near_pct": 1.0,
        "pb_lookback": 15,
        "rsi_rule": "Filter Range (RSI between Min & Max)",
        "rsi_period": 14,
        "rsi_lower": 40,
        "rsi_upper": 72,
        "use_rsi_exit": True,
        "sl_pct": 2.5,
        "tp_pct": 5.5,
        "initial_capital": 100000,
        "commission": 0.1,
        "watchlist": "TCS.NS, INFY.NS, WIPRO.NS, HCLTECH.NS, TECHM.NS",
    },
}

def find_local_logo():
    for candidate in LOGO_CANDIDATES:
        if os.path.exists(candidate):
            return candidate
    return None

def load_favicon(path: str | None):
    if not path:
        return "🐂"
    if path.lower().endswith(".svg"):
        return path
    try:
        return Image.open(path)
    except Exception:
        return "🐂"

def file_to_data_uri(path: str):
    ext = os.path.splitext(path)[1].lower()
    mime_map = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".svg": "image/svg+xml",
    }
    mime = mime_map.get(ext, "image/png")
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    return f"data:{mime};base64,{b64}"

def load_presets_from_disk():
    if os.path.exists(PRESETS_FILE):
        try:
            with open(PRESETS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict) and data:
                return data
        except Exception:
            pass
    return {k: dict(v) for k, v in DEFAULT_PRESETS.items()}

def save_presets_to_disk(presets: dict):
    try:
        with open(PRESETS_FILE, "w", encoding="utf-8") as f:
            json.dump(presets, f, indent=2, ensure_ascii=False)
    except Exception:
        pass

_local_logo = find_local_logo()
st.set_page_config(
    page_title="AlgoVault — Backtester & Scanner",
    page_icon=load_favicon(_local_logo),
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- SESSION STATE INIT ---
if "scanner_df" not in st.session_state:
    st.session_state.scanner_df = None
if "scanner_errors" not in st.session_state:
    st.session_state.scanner_errors = []
if "scanner_meta" not in st.session_state:
    st.session_state.scanner_meta = ""
if "strategy_presets" not in st.session_state:
    st.session_state.strategy_presets = load_presets_from_disk()
if "active_preset_name" not in st.session_state:
    st.session_state.active_preset_name = next(iter(st.session_state.strategy_presets))

_base = st.session_state.strategy_presets.get(
    st.session_state.active_preset_name,
    next(iter(DEFAULT_PRESETS.values())),
)
for k, v in _base.items():
    st.session_state.setdefault(k, v)

def apply_preset(name: str):
    preset = st.session_state.strategy_presets.get(name)
    if not preset:
        return
    for k, v in preset.items():
        st.session_state[k] = v
    st.session_state.active_preset_name = name
    st.session_state.quick_preset_selector = name

# --- SIDEBAR: QUICK SWITCH + APPEARANCE ---
preset_names = list(st.session_state.strategy_presets.keys())
if st.session_state.get("quick_preset_selector") not in preset_names:
    st.session_state.quick_preset_selector = st.session_state.active_preset_name

st.sidebar.header("⚡ Quick Strategy Switch")
selected_quick = st.sidebar.selectbox(
    "Saved Preset",
    preset_names,
    key="quick_preset_selector",
    label_visibility="collapsed",
)
if selected_quick != st.session_state.active_preset_name:
    apply_preset(selected_quick)
    st.rerun()

st.sidebar.header("🎨 Appearance")
dark_mode = st.sidebar.toggle("🌙 Dark Mode", value=True)

if dark_mode:
    bg_color = "#0e1117"
    sidebar_bg = "#161b22"
    text_color = "#f1f5f9"
    subtext_color = "#94a3b8"
    banner_bg = "linear-gradient(90deg, #0f172a, #1e293b)"
    border_color = "#00CC96"
    card_bg = "#1e293b"
    plotly_template = "plotly_dark"
else:
    bg_color = "#ffffff"
    sidebar_bg = "#f8fafc"
    text_color = "#0f172a"
    subtext_color = "#475569"
    banner_bg = "linear-gradient(90deg, #e2e8f0, #f1f5f9)"
    border_color = "#059669"
    card_bg = "#f1f5f9"
    plotly_template = "plotly_white"

st.markdown(f"""
<style>
.stApp {{background-color: {bg_color}; color: {text_color}; }}
[data-testid="stSidebar"] {{background-color: {sidebar_bg}; }}
[data-testid="stSidebar"] * {{color: {text_color}; }}
.stMarkdown, .stText, h1, h2, h3, h4, p, label {{color: {text_color} !important; }}
[data-testid="stMetric"] {{background-color: {card_bg}; padding: 12px 14px; border-radius: 10px; border: 1px solid rgba(148, 163, 184, 0.2); }}
input, select, textarea, [data-baseweb="select"] > div, [data-baseweb="input"] > div {{background-color: {card_bg} !important; color: {text_color} !important; }}
[data-testid="stNumberInput"] button, [data-testid="stNumberInputStepDown"], [data-testid="stNumberInputStepUp"] {{background-color: {card_bg} !important; color: {text_color} !important; border: 1px solid rgba(148, 163, 184, 0.25) !important; }}
[data-testid="stNumberInput"] button svg {{fill: {text_color} !important; color: {text_color} !important; }}
.preset-card {{background-color: {card_bg}; border: 1px solid rgba(148, 163, 184, 0.22); border-radius: 12px; padding: 14px 16px; margin-bottom: 10px;}}
</style>
""", unsafe_allow_html=True)

# --- HERO BANNER WITH BULL LOGO ---
if _local_logo:
    logo_uri = file_to_data_uri(_local_logo)
    logo_html = f'<img src="{logo_uri}" alt="AlgoVault Bull Logo" style="height: 52px; width: auto; border-radius: 8px;" />'
else:
    logo_html = DEFAULT_BULL_SVG

st.markdown(f"""
<div style="display: flex; align-items: center; gap: 16px; padding: 14px 20px; border-radius: 10px; background: {banner_bg}; border-left: 5px solid {border_color}; margin-bottom: 18px;">
    {logo_html}
    <div>
        <h1 style="margin: 0; color: {text_color} !important; font-size: 2rem; line-height: 1.1;">AlgoVault</h1>
        <p style="margin: 4px 0 0 0; color: {subtext_color} !important; font-size: 0.95rem;">Dcode Markets. Test Strategies · Active: {st.session_state.active_preset_name}</p>
    </div>
</div>
""", unsafe_allow_html=True)

# --- 1. MARKET & DATA SETTINGS ---
st.sidebar.header("1. Market & Data Settings")
ticker = st.sidebar.text_input("Stock Ticker (for Single Backtest)", key="ticker").strip().upper()
interval_options = ["5m", "15m", "1d", "1wk", "1mo"]
if st.session_state.get("interval") not in interval_options:
    st.session_state.interval = "1d"
interval = st.sidebar.selectbox("Timeframe", interval_options, key="interval")

if interval in ["5m", "15m"]:
    period_options = ["5d", "1mo", "60d"]
elif interval == "1mo":
    period_options = ["2y", "5y", "10y", "max"]
else:
    period_options = ["1y", "2y", "5y", "10y", "max"]
if st.session_state.get("period") not in period_options:
    st.session_state.period = period_options[-1] if interval != "1d" else "5y"
period = st.sidebar.selectbox("Time Period", period_options, key="period")

# --- 2. MASTER STRATEGY SELECTION ---
st.sidebar.header("2. Select Active Strategy")
active_strategy = st.sidebar.radio(
    "Choose Mode:",
    ["Only 3 Moving Averages", "Only RSI", "Both (3-MA + RSI Combined)"],
    key="active_strategy",
)

use_ma = active_strategy in ["Only 3 Moving Averages", "Both (3-MA + RSI Combined)"]
use_rsi = active_strategy in ["Only RSI", "Both (3-MA + RSI Combined)"]

# --- MOVING AVERAGES SETTINGS ---
if use_ma:
    st.sidebar.subheader("📈 3 Moving Averages Settings")
    ma_type = st.sidebar.radio("Moving Average Type", ["EMA", "SMA"], horizontal=True, key="ma_type")
    fast_len = st.sidebar.number_input("Fast MA Period", min_value=2, max_value=100, key="fast_len")
    mid_len = st.sidebar.number_input("3rd / Medium MA Period", min_value=5, max_value=200, key="mid_len")
    slow_len = st.sidebar.number_input("Slow MA Period", min_value=10, max_value=400, key="slow_len")
    entry_mode = st.sidebar.selectbox(
        "MA Entry Rule",
        [
            "Fast crosses above Medium (while Medium > Slow)",
            "Fast crosses above Slow (3rd MA as Trend Filter: Price/Fast > Mid)",
            "200 EMA Pullback (Away -> Bounce)",
        ],
        key="entry_mode",
    )
    if entry_mode.startswith("200 EMA Pullback"):
        pb_c1, pb_c2 = st.sidebar.columns(2)
        pb_away_pct = pb_c1.number_input("Away %", min_value=0.1, max_value=25.0, step=0.1, key="pb_away_pct") / 100
        pb_near_pct = pb_c2.number_input("Near %", min_value=0.05, max_value=10.0, step=0.05, key="pb_near_pct") / 100
        pb_lookback = st.sidebar.number_input("Lookback Candles", min_value=3, max_value=50, key="pb_lookback")
    else:
        pb_away_pct = float(st.session_state.get("pb_away_pct", 3.0)) / 100
        pb_near_pct = float(st.session_state.get("pb_near_pct", 1.0)) / 100
        pb_lookback = int(st.session_state.get("pb_lookback", 15))
else:
    ma_type = st.session_state.get("ma_type", "EMA")
    fast_len = int(st.session_state.get("fast_len", 9))
    mid_len = int(st.session_state.get("mid_len", 21))
    slow_len = int(st.session_state.get("slow_len", 50))
    entry_mode = st.session_state.get("entry_mode", "")
    pb_away_pct, pb_near_pct, pb_lookback = 0.005, 0.002, 12

# --- RSI STRATEGY SETTINGS ---
if use_rsi:
    st.sidebar.subheader("📊 RSI Strategy Settings")
    if active_strategy == "Only RSI":
        rsi_rule = st.sidebar.selectbox(
            "RSI Entry Rule",
            [
                "Oversold Cross Up (RSI crosses above Min)",
                "Centerline Momentum Cross (RSI crosses above 50)",
            ],
            key="rsi_rule",
        )
    else:
        rsi_rule = "Filter Range (RSI between Min & Max)"
        st.sidebar.caption("Filter: MA Crossover will only trigger when RSI is between Min and Max.")

    rsi_period = st.sidebar.number_input("RSI Period", min_value=2, max_value=100, key="rsi_period")
    col_r1, col_r2 = st.sidebar.columns(2)
    with col_r1:
        rsi_lower = st.number_input("Min / Oversold", min_value=1, max_value=99, key="rsi_lower")
    with col_r2:
        rsi_upper = st.number_input("Max / Overbought", min_value=1, max_value=99, key="rsi_upper")
    use_rsi_exit = st.sidebar.checkbox("Exit trade when RSI hits Overbought?", key="use_rsi_exit")
else:
    rsi_rule = st.session_state.get("rsi_rule", "")
    rsi_period = int(st.session_state.get("rsi_period", 14))
    rsi_lower = int(st.session_state.get("rsi_lower", 30))
    rsi_upper = int(st.session_state.get("rsi_upper", 70))
    use_rsi_exit = False

# --- 3. RISK MANAGEMENT ---
st.sidebar.header("3. Risk Management (SL & TP)")
sl_pct = st.sidebar.number_input("Stop-Loss (%)", min_value=0.1, max_value=50.0, step=0.1, key="sl_pct") / 100
tp_pct = st.sidebar.number_input("Take-Profit (%)", min_value=0.2, max_value=100.0, step=0.2, key="tp_pct") / 100

# --- 4. CAPITAL & COSTS ---
st.sidebar.header("4. Capital & Costs")
initial_capital = st.sidebar.number_input("Initial Capital (₹)", min_value=10000, step=10000, key="initial_capital")
commission = st.sidebar.number_input("Brokerage + Taxes per Trade (%)", min_value=0.0, max_value=2.0, step=0.05, key="commission") / 100


# --- HELPER FUNCTIONS ---
def build_current_preset(watchlist_text: str) -> dict:
    return {
        "ticker": ticker or "RELIANCE.NS",
        "interval": interval,
        "period": period,
        "active_strategy": active_strategy,
        "ma_type": ma_type,
        "fast_len": int(fast_len),
        "mid_len": int(mid_len),
        "slow_len": int(slow_len),
        "entry_mode": entry_mode or "Fast crosses above Medium (while Medium > Slow)",
        "pb_away_pct": float(st.session_state.get("pb_away_pct", 3.0)),
        "pb_near_pct": float(st.session_state.get("pb_near_pct", 1.0)),
        "pb_lookback": int(st.session_state.get("pb_lookback", 15)),
        "rsi_rule": rsi_rule or "Oversold Cross Up (RSI crosses above Min)",
        "rsi_period": int(rsi_period),
        "rsi_lower": int(rsi_lower),
        "rsi_upper": int(rsi_upper),
        "use_rsi_exit": bool(st.session_state.get("use_rsi_exit", False)),
        "sl_pct": float(st.session_state.get("sl_pct", 2.5)),
        "tp_pct": float(st.session_state.get("tp_pct", 5.0)),
        "initial_capital": int(initial_capital),
        "commission": float(st.session_state.get("commission", 0.1)),
        "watchlist": watchlist_text,
    }

def calc_ma(series, length, kind):
    if kind == "EMA":
        return series.ewm(span=length, adjust=False).mean()
    return series.rolling(window=length).mean()

def calc_rsi(series, period=14):
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -1 * delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, min_periods=period, adjust=False).mean()
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))

@st.cache_data(ttl=300, show_spinner=False)
def fetch_hist_data(sym, per, inter):
    df = yf.download(sym, period=per, interval=inter, progress=False, threads=False)
    if df is None or df.empty:
        return pd.DataFrame()
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df[["Open", "High", "Low", "Close"]].dropna().copy()

def run_strategy_engine(sym):
    df = fetch_hist_data(sym, period, interval)
    if df.empty:
        return None, "No data found"

    if use_ma:
        df["Fast_MA"] = calc_ma(df["Close"], fast_len, ma_type)
        df["Mid_MA"] = calc_ma(df["Close"], mid_len, ma_type)
        df["Slow_MA"] = calc_ma(df["Close"], slow_len, ma_type)
        df["EMA_200"] = df["Close"].ewm(span=200, adjust=False).mean()

    if use_rsi:
        df["RSI"] = calc_rsi(df["Close"], rsi_period)

    df.dropna(inplace=True)
    if len(df) < 5:
        return None, "Not enough candles"

    if use_ma:
        if entry_mode.startswith("200 EMA Pullback"):
            was_far_above = ((df["High"] - df["EMA_200"]) / df["EMA_200"]).rolling(int(pb_lookback)).max().shift(1) > pb_away_pct
            near_200 = (df["Close"] - df["EMA_200"]).abs() / df["EMA_200"] <= pb_near_pct
            bounce_candle = (df["Close"] >= df["EMA_200"]) & (df["Close"] > df["Open"])
            ma_entry = (was_far_above & near_200 & bounce_candle).fillna(False)
            df["MA_Exit_Sig"] = (df["Close"] < df["EMA_200"]).shift(1).fillna(False) & (df["Close"] < df["EMA_200"])
        elif entry_mode.startswith("Fast crosses above Medium"):
            df["Bull_Cond"] = (df["Fast_MA"] > df["Mid_MA"]) & (df["Mid_MA"] > df["Slow_MA"])
            df["Bear_Exit"] = df["Fast_MA"] < df["Mid_MA"]
            df["Prev_Bull"] = df["Bull_Cond"].shift(1).fillna(False)
            df["Prev_Bear_Exit"] = df["Bear_Exit"].shift(1).fillna(False)
            ma_entry = df["Bull_Cond"] & (~df["Prev_Bull"])
            df["MA_Exit_Sig"] = df["Bear_Exit"] & (~df["Prev_Bear_Exit"])
        else:
            df["Bull_Cond"] = (df["Fast_MA"] > df["Slow_MA"]) & (df["Fast_MA"] > df["Mid_MA"])
            df["Bear_Exit"] = df["Fast_MA"] < df["Slow_MA"]
            df["Prev_Bull"] = df["Bull_Cond"].shift(1).fillna(False)
            df["Prev_Bear_Exit"] = df["Bear_Exit"].shift(1).fillna(False)
            ma_entry = df["Bull_Cond"] & (~df["Prev_Bull"])
            df["MA_Exit_Sig"] = df["Bear_Exit"] & (~df["Prev_Bear_Exit"])
    else:
        ma_entry = pd.Series(True, index=df.index)
        df["MA_Exit_Sig"] = False

    if use_rsi:
        df["Prev_RSI"] = df["RSI"].shift(1)
        if active_strategy == "Only RSI":
            if rsi_rule.startswith("Oversold Cross Up"):
                rsi_entry = (df["Prev_RSI"] < rsi_lower) & (df["RSI"] >= rsi_lower)
            else:
                rsi_entry = (df["Prev_RSI"] <= 50) & (df["RSI"] > 50)
        else:
            rsi_entry = (df["RSI"] >= rsi_lower) & (df["RSI"] <= rsi_upper)
    else:
        rsi_entry = pd.Series(True, index=df.index)

    df["Final_Entry"] = ma_entry & rsi_entry

    capital = float(initial_capital)
    shares = 0.0
    in_position = False
    entry_price = 0.0
    entry_date = None
    sl_price = 0.0
    tp_price = 0.0
    equity_curve = []
    trades_log = []

    for i in range(len(df)):
        row = df.iloc[i]
        dt = df.index[i]
        open_p = float(row["Open"])
        high_p = float(row["High"])
        low_p = float(row["Low"])
        close_p = float(row["Close"])
        rsi_val = float(row["RSI"]) if use_rsi else 50.0
        final_entry = bool(row["Final_Entry"])
        ma_exit_sig = bool(row["MA_Exit_Sig"])

        if in_position:
            exit_price = None
            exit_reason = ""
            if low_p <= sl_price:
                exit_price = min(open_p, sl_price)
                exit_reason = "Stop-Loss Hit"
            elif high_p >= tp_price:
                exit_price = max(open_p, tp_price)
                exit_reason = "Take-Profit Hit"
            elif use_rsi and use_rsi_exit and rsi_val >= rsi_upper:
                exit_price = close_p
                exit_reason = f"RSI Overbought ({rsi_upper}+)"
            elif use_ma and ma_exit_sig:
                exit_price = close_p
                exit_reason = "200 EMA Breakdown Exit" if entry_mode.startswith("200 EMA Pullback") else "MA Crossover Exit"

            if exit_price is not None:
                gross_val = shares * exit_price
                exit_fee = gross_val * commission
                capital = gross_val - exit_fee
                pnl_rs = (exit_price - entry_price) * shares - exit_fee
                pnl_pct = ((exit_price - entry_price) / entry_price) * 100
                trades_log.append({
                    "Entry Time": str(entry_date),
                    "Entry Price (₹)": round(entry_price, 2),
                    "Exit Time": str(dt),
                    "Exit Price (₹)": round(exit_price, 2),
                    "Exit Reason": exit_reason,
                    "Net PnL (₹)": round(pnl_rs, 2),
                    "Return (%)": round(pnl_pct, 2),
                })
                shares = 0.0
                in_position = False

        if (not in_position) and final_entry:
            entry_price = close_p
            entry_date = dt
            entry_fee = capital * commission
            investable = max(capital - entry_fee, 0.0)
            shares = investable / entry_price if entry_price > 0 else 0.0
            capital = 0.0
            sl_price = entry_price * (1 - sl_pct)
            tp_price = entry_price * (1 + tp_pct)
            in_position = True

        curr_eq = (shares * close_p) if in_position else capital
        equity_curve.append(curr_eq)

    df["Strategy_Equity"] = equity_curve
    first_close = float(df["Close"].iloc[0])
    df["Market_Equity"] = initial_capital * (df["Close"] / first_close)

    final_strat = float(df["Strategy_Equity"].iloc[-1])
    final_mkt = float(df["Market_Equity"].iloc[-1])
    strat_ret = ((final_strat - initial_capital) / initial_capital) * 100
    mkt_ret = ((final_mkt - initial_capital) / initial_capital) * 100

    rolling_max = df["Strategy_Equity"].cummax()
    drawdown = (df["Strategy_Equity"] - rolling_max) / rolling_max
    max_dd = float(drawdown.min()) * 100

    strat_step_ret = df["Strategy_Equity"].pct_change().dropna()
    ann_factor = {"5m": np.sqrt(252 * 75), "15m": np.sqrt(252 * 25), "1d": np.sqrt(252), "1wk": np.sqrt(52), "1mo": np.sqrt(12)}[interval]
    sharpe = (
        float((strat_step_ret.mean() / strat_step_ret.std()) * ann_factor)
        if len(strat_step_ret) > 1 and strat_step_ret.std() > 0 else 0.0
    )

    trades_df = pd.DataFrame(trades_log)
    total_trades = len(trades_df)
    if total_trades > 0:
        win_rate = float((trades_df["Net PnL (₹)"] > 0).mean() * 100)
        gross_wins = float(trades_df.loc[trades_df["Net PnL (₹)"] > 0, "Net PnL (₹)"].sum())
        gross_losses = float(abs(trades_df.loc[trades_df["Net PnL (₹)"] < 0, "Net PnL (₹)"].sum()))
        profit_factor = (gross_wins / gross_losses) if gross_losses > 0 else np.inf
    else:
        win_rate = 0.0
        profit_factor = 0.0

    return {
        "df": df,
        "trades_df": trades_df,
        "final_strat": final_strat,
        "final_mkt": final_mkt,
        "strat_ret": strat_ret,
        "mkt_ret": mkt_ret,
        "max_dd": max_dd,
        "win_rate": win_rate,
        "profit_factor": profit_factor,
        "sharpe": sharpe,
        "total_trades": total_trades,
    }, None


# =========================================================
# WORKSPACE TABS
# =========================================================
tab_single, tab_scanner, tab_presets = st.tabs([
    "📈 Single Stock Backtest (Detailed)",
    "🔍 Multi-Stock Scanner & Comparison",
    "💾 Strategy Presets & Manager",
])

# --- TAB 1: SINGLE STOCK BACKTEST ---
with tab_single:
    run_btn = st.button(f"🚀 Run Single Backtest ({ticker})", type="primary")

    if run_btn:
        is_pullback = use_ma and entry_mode.startswith("200 EMA Pullback")
        if use_ma and (not is_pullback) and not (fast_len < mid_len < slow_len):
            st.error("❌ Invalid MA order: Fast MA must be less than Medium MA, and Medium MA must be less than Slow MA.")
        else:
            with st.spinner(f"Backtesting {ticker} ({interval}, {period})..."):
                res, err = run_strategy_engine(ticker)

            if err:
                st.error(f"❌ {err}! Please check ticker symbol, timeframe, or period.")
            else:
                df = res["df"]
                trades_df = res["trades_df"]

                st.subheader(f"📊 Performance Summary: {ticker} ({interval}
