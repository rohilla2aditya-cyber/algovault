import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import base64
import os

# --- LOGO HELPER (CUSTOM SVG + OPTIONAL FILE/UPLOAD OVERRIDE) ---
LOGO_CANDIDATES = ["logo.png", "logo.svg", "logo.jpg", "logo.jpeg", "assets/logo.png", "assets/logo.svg"]

DEFAULT_SVG_LOGO = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="52" height="52" role="img" aria-label="AlgoVault Logo">
  <defs>
    <linearGradient id="avGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#00CC96"/>
      <stop offset="100%" stop-color="#38BDF8"/>
    </linearGradient>
  </defs>
  <rect x="4" y="4" width="56" height="56" rx="14" fill="#0F172A" stroke="url(#avGrad)" stroke-width="3"/>
  <path d="M18 44 L30 18 L36 31 L46 20" fill="none" stroke="url(#avGrad)" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>
  <circle cx="46" cy="20" r="4" fill="#F59E0B"/>
</svg>
""".strip()

def find_local_logo():
    for candidate in LOGO_CANDIDATES:
        if os.path.exists(candidate):
            return candidate
    return None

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

def upload_to_data_uri(uploaded_file):
    mime = uploaded_file.type or "image/png"
    b64 = base64.b64encode(uploaded_file.getvalue()).decode()
    return f"data:{mime};base64,{b64}"

_local_favicon = find_local_logo()
st.set_page_config(
    page_title="AlgoVault — Backtester & Scanner",
    page_icon=_local_favicon if _local_favicon else "⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

if "scanner_df" not in st.session_state:
    st.session_state.scanner_df = None
if "scanner_errors" not in st.session_state:
    st.session_state.scanner_errors = []
if "scanner_meta" not in st.session_state:
    st.session_state.scanner_meta = ""

# --- THEME TOGGLE ---
st.sidebar.header("🎨 Appearance")
dark_mode = st.sidebar.toggle("🌙 Dark Mode", value=True)
uploaded_logo = st.sidebar.file_uploader("Custom Logo (PNG/JPG/SVG)", type=["png", "jpg", "jpeg", "svg"])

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
</style>
""", unsafe_allow_html=True)

# --- HERO BANNER WITH CUSTOM LOGO ---
if uploaded_logo is not None:
    logo_uri = upload_to_data_uri(uploaded_logo)
    logo_html = f'<img src="{logo_uri}" alt="AlgoVault Logo" style="height: 52px; width: auto; border-radius: 8px;" />'
else:
    if _local_favicon:
        logo_uri = file_to_data_uri(_local_favicon)
        logo_html = f'<img src="{logo_uri}" alt="AlgoVault Logo" style="height: 52px; width: auto; border-radius: 8px;" />'
    else:
        logo_html = DEFAULT_SVG_LOGO

st.markdown(f"""
<div style="display: flex; align-items: center; gap: 16px; padding: 14px 20px; border-radius: 10px; background: {banner_bg}; border-left: 5px solid {border_color}; margin-bottom: 18px;">
    {logo_html}
    <div>
        <h1 style="margin: 0; color: {text_color} !important; font-size: 2rem; line-height: 1.1;">AlgoVault</h1>
        <p style="margin: 4px 0 0 0; color: {subtext_color} !important; font-size: 0.95rem;">Dcode Markets. Test Strategies</p>
    </div>
</div>
""", unsafe_allow_html=True)

# --- 1. MARKET & DATA SETTINGS ---
st.sidebar.header("1. Market & Data Settings")
ticker = st.sidebar.text_input("Stock Ticker (for Single Backtest)", value="RELIANCE.NS").strip().upper()
interval = st.sidebar.selectbox("Timeframe", ["5m", "15m", "1d", "1wk", "1mo"], index=2)

if interval in ["5m", "15m"]:
    period_options = ["5d", "1mo", "60d"]
    default_idx = 2
elif interval == "1mo":
    period_options = ["2y", "5y", "10y", "max"]
    default_idx = 2
else:
    period_options = ["1y", "2y", "5y", "10y", "max"]
    default_idx = 2

period = st.sidebar.selectbox("Time Period", period_options, index=default_idx)

# --- 2. MASTER STRATEGY SELECTION ---
st.sidebar.header("2. Select Active Strategy")
active_strategy = st.sidebar.radio(
    "Choose Mode:",
    [
        "Only 3 Moving Averages",
        "Only RSI",
        "Both (3-MA + RSI Combined)"
    ]
)

use_ma = active_strategy in ["Only 3 Moving Averages", "Both (3-MA + RSI Combined)"]
use_rsi = active_strategy in ["Only RSI", "Both (3-MA + RSI Combined)"]

# --- MOVING AVERAGES SETTINGS ---
if use_ma:
    st.sidebar.subheader("📈 3 Moving Averages Settings")
    ma_type = st.sidebar.radio("Moving Average Type", ["EMA", "SMA"], horizontal=True)
    fast_len = st.sidebar.number_input("Fast MA Period", min_value=2, max_value=100, value=9)
    mid_len = st.sidebar.number_input("3rd / Medium MA Period", min_value=5, max_value=200, value=21)
    slow_len = st.sidebar.number_input("Slow MA Period", min_value=10, max_value=400, value=50)
    entry_mode = st.sidebar.selectbox(
        "MA Entry Rule",
        [
            "Fast crosses above Medium (while Medium > Slow)",
            "Fast crosses above Slow (3rd MA as Trend Filter: Price/Fast > Mid)",
            "200 EMA Pullback (Away -> Bounce)"
        ]
    )
    if entry_mode.startswith("200 EMA Pullback"):
        default_away = 3.0 if interval in ["1d", "1wk", "1mo"] else 0.5
        default_near = 1.0 if interval in ["1d", "1wk", "1mo"] else 0.2
        pb_c1, pb_c2 = st.sidebar.columns(2)
        pb_away_pct = pb_c1.number_input("Away %", min_value=0.1, max_value=25.0, value=default_away, step=0.1) / 100
        pb_near_pct = pb_c2.number_input("Near %", min_value=0.05, max_value=10.0, value=default_near, step=0.05) / 100
        pb_lookback = st.sidebar.number_input("Lookback Candles", min_value=3, max_value=50, value=15 if interval == "1d" else 12)
    else:
        pb_away_pct, pb_near_pct, pb_lookback = 0.005, 0.002, 12
else:
    ma_type, fast_len, mid_len, slow_len, entry_mode = "EMA", 9, 21, 50, ""
    pb_away_pct, pb_near_pct, pb_lookback = 0.005, 0.002, 12

# --- RSI STRATEGY SETTINGS ---
if use_rsi:
    st.sidebar.subheader("📊 RSI Strategy Settings")
    if active_strategy == "Only RSI":
        rsi_rule = st.sidebar.selectbox(
            "RSI Entry Rule",
            [
                "Oversold Cross Up (RSI crosses above Min)",
                "Centerline Momentum Cross (RSI crosses above 50)"
            ]
        )
    else:
        rsi_rule = "Filter Range (RSI between Min & Max)"
        st.sidebar.caption("Filter: MA Crossover will only trigger when RSI is between Min and Max.")

    rsi_period = st.sidebar.number_input("RSI Period", min_value=2, max_value=100, value=14)
    col_r1, col_r2 = st.sidebar.columns(2)
    with col_r1:
        rsi_lower = st.number_input("Min / Oversold", min_value=1, max_value=99, value=30)
    with col_r2:
        rsi_upper = st.number_input("Max / Overbought", min_value=1, max_value=99, value=70)
    use_rsi_exit = st.sidebar.checkbox("Exit trade when RSI hits Overbought?", value=(active_strategy == "Only RSI"))
else:
    rsi_rule, rsi_period, rsi_lower, rsi_upper, use_rsi_exit = "", 14, 30, 70, False

# --- 3. RISK MANAGEMENT ---
st.sidebar.header("3. Risk Management (SL & TP)")
sl_pct = st.sidebar.number_input("Stop-Loss (%)", min_value=0.1, max_value=50.0, value=2.5, step=0.1) / 100
tp_pct = st.sidebar.number_input("Take-Profit (%)", min_value=0.2, max_value=100.0, value=5.0, step=0.2) / 100

# --- 4. CAPITAL & COSTS ---
st.sidebar.header("4. Capital & Costs")
initial_capital = st.sidebar.number_input("Initial Capital (₹)", min_value=10000, value=100000, step=10000)
commission = st.sidebar.number_input("Brokerage + Taxes per Trade (%)", min_value=0.0, max_value=2.0, value=0.1, step=0.05) / 100


# --- HELPER FUNCTIONS ---
def calc_ma(series, length, kind):
    if kind == "EMA":
        return series.ewm(span=length, adjust=False).mean()
    return series.rolling(window=length).mean()


def calc_rsi(series, period=14):
    delta = series.diff()
