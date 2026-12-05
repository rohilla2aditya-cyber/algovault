import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go

st.set_page_config(page_title="AlgoVault", page_icon="⚡", layout="wide")

# --- THEME TOGGLE ---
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
    .stApp {{
        background-color: {bg_color};
        color: {text_color};
    }}
    [data-testid="stSidebar"] {{
        background-color: {sidebar_bg};
    }}
    [data-testid="stSidebar"] * {{
        color: {text_color};
    }}
    .stMarkdown, .stText, h1, h2, h3, h4, p, label {{
        color: {text_color} !important;
    }}
    [data-testid="stMetric"] {{
        background-color: {card_bg};
        padding: 12px 14px;
        border-radius: 10px;
        border: 1px solid rgba(148, 163, 184, 0.2);
    }}
    input, select, textarea, [data-baseweb="select"] > div, [data-baseweb="input"] > div {{
        background-color: {card_bg} !important;
        color: {text_color} !important;
    }}
    [data-testid="stNumberInput"] button,
    [data-testid="stNumberInputStepDown"],
    [data-testid="stNumberInputStepUp"] {{
        background-color: {card_bg} !important;
        color: {text_color} !important;
        border: 1px solid rgba(148, 163, 184, 0.25) !important;
    }}
    [data-testid="stNumberInput"] button svg {{
        fill: {text_color} !important;
        color: {text_color} !important;
    }}
</style>
""", unsafe_allow_html=True)

st.markdown(f"""
<div style="padding: 14px 20px; border-radius: 10px; background: {banner_bg}; border-left: 5px solid {border_color}; margin-bottom: 18px;">
    <h1 style="margin: 0; color: {text_color} !important; font-size: 2rem;">⚡ AlgoVault</h1>
    <p style="margin: 4px 0 0 0; color: {subtext_color} !important; font-size: 0.95rem;">Dcode Markets. Test Strategies</p>
</div>
""", unsafe_allow_html=True)

st.sidebar.header("1. Market & Data Settings")
ticker = st.sidebar.text_input("Stock Ticker (add .NS for NSE stocks)", value="RELIANCE.NS").strip().upper()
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

st.sidebar.header("2. 3 Moving Averages Settings")
ma_type = st.sidebar.radio("Moving Average Type", ["EMA", "SMA"], horizontal=True)
fast_len = st.sidebar.number_input("Fast MA Period", min_value=2, max_value=100, value=9)
mid_len = st.sidebar.number_input("3rd / Medium MA Period", min_value=5, max_value=200, value=21)
slow_len = st.sidebar.number_input("Slow MA Period", min_value=10, max_value=400, value=50)

entry_mode = st.sidebar.selectbox(
    "Entry Signal Rule",
    [
        "Fast crosses above Medium (while Medium > Slow)",
        "Fast crosses above Slow (3rd MA as Trend Filter: Price/Fast > Mid)"
    ]
)

st.sidebar.header("3. Risk Management (SL & TP)")
sl_pct = st.sidebar.number_input("Stop-Loss (%)", min_value=0.1, max_value=50.0, value=2.5, step=0.1) / 100
tp_pct = st.sidebar.number_input("Take-Profit (%)", min_value=0.2, max_value=100.0, value=5.0, step=0.2) / 100

st.sidebar.header("4. Capital & Costs")
initial_capital = st.sidebar.number_input("Initial Capital (₹)", min_value=10000, value=100000, step=10000)
commission = st.sidebar.number_input("Brokerage + Taxes per Trade (%)", min_value=0.0, max_value=2.0, value=0.1, step=0.05) / 100

run_btn = st.sidebar.button("🚀 Run Backtest", type="primary")


def calc_ma(series, length, kind):
    if kind == "EMA":
        return series.ewm(span=length, adjust=False).mean()
    return series.rolling(window=length).mean()


if run_btn:
    if not (fast_len < mid_len < slow_len):
        st.error("❌ Invalid MA order: Fast MA must be less than Medium MA, and Medium MA must be less than Slow MA.")
    else:
        with st.spinner(f"Fetching market data for {ticker} ({interval}, {period})..."):
            df = yf.download(ticker, period=period, interval=interval, progress=False)

        if df is None or df.empty:
            st.error("❌ No data found! Please check the ticker symbol, timeframe, or period.")
        else:
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)

            df = df[["Open", "High", "Low", "Close"]].dropna().copy()
            df["Fast_MA"] = calc_ma(df["Close"], fast_len, ma_type)
            df["Mid_MA"] = calc_ma(df["Close"], mid_len, ma_type)
            df["Slow_MA"] = calc_ma(df["Close"], slow_len, ma_type)
            df.dropna(inplace=True)

            if len(df) < 5:
                st.error("❌ Not enough candles remaining after MA calculation. Try increasing the Time Period.")
            else:
                if entry_mode.startswith("Fast crosses above Medium"):
                    df["Bull_Cond"] = (df["Fast_MA"] > df["Mid_MA"]) & (df["Mid_MA"] > df["Slow_MA"])
                    df["Bear_Exit"] = df["Fast_MA"] < df["Mid_MA"]
                else:
                    df["Bull_Cond"] = (df["Fast_MA"] > df["Slow_MA"]) & (df["Fast_MA"] > df["Mid_MA"])
                    df["Bear_Exit"] = df["Fast_MA"] < df["Slow_MA"]

                df["Prev_Bull"] = df["Bull_Cond"].shift(1).fillna(False)
                df["Prev_Bear_Exit"] = df["Bear_Exit"].shift(1).fillna(False)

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
                    bull_cond = bool(row["Bull_Cond"])
                    prev_bull = bool(row["Prev_Bull"])
                    bear_exit = bool(row["Bear_Exit"])
                    prev_bear_exit = bool(row["Prev_Bear_Exit"])

                    if in_position:
                        exit_price = None
                        exit_reason = ""

                        if low_p <= sl_price:
                            exit_price = min(open_p, sl_price)
                            exit_reason = "Stop-Loss Hit"
                        elif high_p >= tp_price:
                            exit_price = max(open_p, tp_price)
                            exit_reason = "Take-Profit Hit"
                        elif bear_exit and (not prev_bear_exit):
                            exit_price = close_p
                            exit_reason = "MA Crossover Exit"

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
                                "Return (%)": round(pnl_pct, 2)
                            })

                            shares = 0.0
                            in_position = False

                    if (not in_position) and bull_cond and (not prev_bull):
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
                df["Market_Equity"] = initial_capital * (df["Close" ] / first_close)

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

                st.subheader(f"📊 Performance Summary: {ticker} ({interval} | 3-{ma_type})")
                c1, c2, c3, c4, c5, c6 = st.columns(6)
                c1.metric("Final Capital", f"₹{final_strat:,.0f}", f"{strat_ret:.2f}%")
                c2.metric("Buy & Hold", f"₹{final_mkt:,.0f}", f"{mkt_ret:.2f}%")
                c3.metric("Max Drawdown", f"{max_dd:.2f}%")
                c4.metric("Win Rate", f"{win_rate:.1f}%")
                c5.metric("Profit Factor", "∞" if np.isinf(profit_factor) else f"{profit_factor:.2f}")
                c6.metric("Sharpe Ratio", f"{sharpe:.2f}")

                # --- EQUITY CURVE ---
                st.subheader("💰 Equity Curve: Strategy vs Buy & Hold")
                fig_eq = go.Figure()
                fig_eq.add_trace(go.Scatter(
                    x=df.index, y=df["Strategy_Equity"],
                    mode="lines", name=f"3-{ma_type} Strategy",
                    line=dict(color="#00CC96", width=2.5)
                ))
                fig_eq.add_trace(go.Scatter(
                    x=df.index, y=df["Market_Equity"],
                    mode="lines", name="Buy & Hold",
                    line=dict(color="#636EFA", width=1.5, dash="dash")
                ))
                fig_eq.update_layout(template=plotly_template, xaxis_title="Date / Time", yaxis_title="Portfolio (₹)", hovermode="x unified", height=380)
                st.plotly_chart(fig_eq, use_container_width=True)

                # --- PRICE + 3 MAs CHART ---
                st.subheader(f"🕯️ Price & 3 {ma_type}s ({fast_len}, {mid_len}, {slow_len})")
                entries_df = df[df["Bull_Cond"] & (~df["Prev_Bull"])]
                exits_df = df[df["Bear_Exit"] & (~df["Prev_Bear_Exit"])]

                fig_p = go.Figure()
                fig_p.add_trace(go.Scatter(x=df.index, y=df["Close"], mode="lines", name="Close", line=dict(color="gray", width=1.2)))
                fig_p.add_trace(go.Scatter(x=df.index, y=df["Fast_MA"], mode="lines", name=f"Fast {fast_len} {ma_type}", line=dict(color="#FF9900", width=1.6)))
                fig_p.add_trace(go.Scatter(x=df.index, y=df["Mid_MA"], mode="lines", name=f"3rd {mid_len} {ma_type}", line=dict(color="#AB63FA", width=1.6)))
                fig_p.add_trace(go.Scatter(x=df.index, y=df["Slow_MA"], mode="lines", name=f"Slow {slow_len} {ma_type}", line=dict(color="#19D3F3", width=1.6)))
                fig_p.add_trace(go.Scatter(x=entries_df.index, y=entries_df["Close"], mode="markers", name="Entry Signal", marker=dict(symbol="triangle-up", size=10, color="#00CC96")))
                fig_p.add_trace(go.Scatter(x=exits_df.index, y=exits_df["Close"], mode="markers", name="MA Exit Signal", marker=dict(symbol="triangle-down", size=10, color="#EF553B")))
                fig_p.update_layout(template=plotly_template, xaxis_title="Date / Time", yaxis_title="Price (₹)", hovermode="x unified", height=440)
                st.plotly_chart(fig_p, use_container_width=True)

                # --- TRADE LOG ---
                with st.expander("📋 Completed Trades Log & CSV Download"):
                    if not trades_df.empty:
                        st.dataframe(trades_df.tail(30), use_container_width=True)
                        st.download_button(
                            label="⬇️ Download Full Trade Log (CSV)",
                            data=trades_df.to_csv(index=False).encode("utf-8"),
                            file_name=f"{ticker}_{interval}_backtest_trades.csv",
                            mime="text/csv"
                        )
st.sidebar.markdown("## 📊 RSI Strategy Settings")
rsi_mode = st.sidebar.selectbox(
    "RSI Strategy Mode",
    [
        "Disabled (Only 3-MA)",
        "RSI Filter (MA Crossover + RSI Range)",
        "Standalone RSI (Oversold Cross Up)",
        "RSI Centerline Cross (Above 50)"
    ]
)

if rsi_mode != "Disabled (Only 3-MA)":
    rsi_period = st.sidebar.number_input("RSI Period", min_value=2, max_value=100, value=14)
    
    col1, col2 = st.sidebar.columns(2)
    with col1:
        rsi_lower = st.number_input("Oversold / Min RSI", min_value=1, max_value=99, value=30)
    with col2:
        rsi_upper = st.number_input("Overbought / Max RSI", min_value=1, max_value=99, value=70)
        
    use_rsi_exit = st.sidebar.checkbox("Exit trade when RSI hits Overbought?", value=False)
else:
    rsi_period, rsi_lower, rsi_upper, use_rsi_exit = 14, 30, 70, False
    def calculate_rsi(data, period=14):
    delta = data['Close'].diff()
    gain = delta.clip(lower=0)
    loss = -1 * delta.clip(upper=0)
    
    # Wilder's Smoothing (TradingView jaisa exact RSI)
    avg_gain = gain.ewm(alpha=1/period, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1/period, min_periods=period, adjust=False).mean()
    
    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    return rsi

# DataFrame mein column add karein
df['RSI'] = calculate_rsi(df, rsi_period)
# Maan lijiye 'ma_signal' aapka purana 3-MA crossover condition (True/False) hai

if rsi_mode == "Disabled (Only 3-MA)":
    buy_signal = ma_signal

elif rsi_mode == "RSI Filter (MA Crossover + RSI Range)":
    # MA crossover ho aur RSI overbought na ho (e.g., 40 se 70 ke beech)
    buy_signal = ma_signal and (rsi_lower <= row['RSI'] <= rsi_upper)

elif rsi_mode == "Standalone RSI (Oversold Cross Up)":
    # Sirf RSI ke base par entry: Pichli candle oversold (e.g., <30) thi aur ab upar nikli
    buy_signal = (prev_row['RSI'] < rsi_lower) and (row['RSI'] >= rsi_lower)

elif rsi_mode == "RSI Centerline Cross (Above 50)":
    # Momentum entry: RSI 50 ke upar cross kare
    buy_signal = (prev_row['RSI'] <= 50) and (row['RSI'] > 50)
    if use_rsi_exit and row['RSI'] >= rsi_upper:
    # Trade close kar dein (RSI Overbought Exit)
