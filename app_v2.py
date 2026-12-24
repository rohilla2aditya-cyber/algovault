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
    use_rsi_
