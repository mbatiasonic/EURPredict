import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime
import time

# ─── Page config ────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="EUR/USD Signal Dashboard",
    page_icon="📈",
    layout="wide",
)

st.markdown("""
<style>
    .signal-box {
        padding: 20px;
        border-radius: 12px;
        text-align: center;
        font-size: 28px;
        font-weight: bold;
        letter-spacing: 2px;
    }
    .buy  { background: #1a4a2e; color: #4ade80; border: 2px solid #4ade80; }
    .sell { background: #4a1a1a; color: #f87171; border: 2px solid #f87171; }
    .hold { background: #2a2a1a; color: #facc15; border: 2px solid #facc15; }
    .metric-card {
        background: #1e1e2e;
        border-radius: 10px;
        padding: 16px;
        text-align: center;
        border: 1px solid #333;
    }
</style>
""", unsafe_allow_html=True)

# ─── Indicator functions ─────────────────────────────────────────────────────
def compute_rsi(series, period=14):
    delta = series.diff()
    gain = delta.clip(lower=0).rolling(period).mean()
    loss = -delta.clip(upper=0).rolling(period).mean()
    rs = gain / loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))

def compute_macd(series, fast=12, slow=26, signal=9):
    ema_fast = series.ewm(span=fast, adjust=False).mean()
    ema_slow = series.ewm(span=slow, adjust=False).mean()
    macd = ema_fast - ema_slow
    signal_line = macd.ewm(span=signal, adjust=False).mean()
    hist = macd - signal_line
    return macd, signal_line, hist

def compute_bollinger(series, period=20, std=2):
    mid = series.rolling(period).mean()
    band = series.rolling(period).std()
    return mid + std * band, mid, mid - std * band

def get_signal(df):
    """
    Combine RSI + MACD + EMA cross to produce BUY / SELL / HOLD.
    Returns signal string, score, and reason list.
    """
    last = df.iloc[-1]
    score = 0
    reasons = []

    # RSI
    if last["rsi"] < 30:
        score += 2
        reasons.append(f"RSI oversold ({last['rsi']:.1f})")
    elif last["rsi"] > 70:
        score -= 2
        reasons.append(f"RSI overbought ({last['rsi']:.1f})")
    else:
        reasons.append(f"RSI neutral ({last['rsi']:.1f})")

    # MACD crossover
    prev = df.iloc[-2]
    if prev["macd"] < prev["macd_signal"] and last["macd"] > last["macd_signal"]:
        score += 2
        reasons.append("MACD bullish crossover")
    elif prev["macd"] > prev["macd_signal"] and last["macd"] < last["macd_signal"]:
        score -= 2
        reasons.append("MACD bearish crossover")
    elif last["macd"] > last["macd_signal"]:
        score += 1
        reasons.append("MACD above signal")
    else:
        score -= 1
        reasons.append("MACD below signal")

    # EMA 9 vs EMA 21
    if last["ema9"] > last["ema21"]:
        score += 1
        reasons.append("EMA9 > EMA21 (bullish)")
    else:
        score -= 1
        reasons.append("EMA9 < EMA21 (bearish)")

    # Bollinger
    if last["close"] < last["bb_lower"]:
        score += 1
        reasons.append("Price below lower Bollinger Band")
    elif last["close"] > last["bb_upper"]:
        score -= 1
        reasons.append("Price above upper Bollinger Band")

    if score >= 3:
        signal = "BUY"
    elif score <= -3:
        signal = "SELL"
    else:
        signal = "HOLD"

    return signal, score, reasons

# ─── Data fetching ───────────────────────────────────────────────────────────
@st.cache_data(ttl=60)
def load_data():
    df = yf.download("EURUSD=X", period="2d", interval="5m", progress=False)
    if df.empty:
        return None
    df = df.copy()
    df.columns = [c[0].lower() if isinstance(c, tuple) else c.lower() for c in df.columns]
    df["rsi"] = compute_rsi(df["close"])
    df["ema9"] = df["close"].ewm(span=9, adjust=False).mean()
    df["ema21"] = df["close"].ewm(span=21, adjust=False).mean()
    df["macd"], df["macd_signal"], df["macd_hist"] = compute_macd(df["close"])
    df["bb_upper"], df["bb_mid"], df["bb_lower"] = compute_bollinger(df["close"])
    df.dropna(inplace=True)
    return df

# ─── Chart ───────────────────────────────────────────────────────────────────
def build_chart(df, signal):
    color_map = {"BUY": "#4ade80", "SELL": "#f87171", "HOLD": "#facc15"}
    sig_color = color_map.get(signal, "#facc15")

    fig = make_subplots(
        rows=3, cols=1,
        shared_xaxes=True,
        row_heights=[0.55, 0.25, 0.20],
        vertical_spacing=0.04,
        subplot_titles=("EUR/USD 5-min Candlestick", "MACD", "RSI"),
    )

    # Candlesticks
    fig.add_trace(go.Candlestick(
        x=df.index,
        open=df["open"], high=df["high"],
        low=df["low"],  close=df["close"],
        name="EUR/USD",
        increasing_line_color="#4ade80",
        decreasing_line_color="#f87171",
    ), row=1, col=1)

    # EMAs
    fig.add_trace(go.Scatter(x=df.index, y=df["ema9"],  name="EMA 9",
                             line=dict(color="#60a5fa", width=1.2)), row=1, col=1)
    fig.add_trace(go.Scatter(x=df.index, y=df["ema21"], name="EMA 21",
                             line=dict(color="#f97316", width=1.2)), row=1, col=1)

    # Bollinger Bands
    fig.add_trace(go.Scatter(x=df.index, y=df["bb_upper"], name="BB Upper",
                             line=dict(color="#a78bfa", width=0.8, dash="dot")), row=1, col=1)
    fig.add_trace(go.Scatter(x=df.index, y=df["bb_lower"], name="BB Lower",
                             line=dict(color="#a78bfa", width=0.8, dash="dot"),
                             fill="tonexty", fillcolor="rgba(167,139,250,0.05)"), row=1, col=1)

    # Entry marker
    last = df.iloc[-1]
    entry_color = "#4ade80" if signal == "BUY" else ("#f87171" if signal == "SELL" else "#facc15")
    entry_symbol = "triangle-up" if signal == "BUY" else ("triangle-down" if signal == "SELL" else "circle")
    fig.add_trace(go.Scatter(
        x=[df.index[-1]], y=[last["close"]],
        mode="markers+text",
        marker=dict(symbol=entry_symbol, size=16, color=entry_color),
        text=[f" {signal}  {last['close']:.5f}"],
        textposition="middle right",
        textfont=dict(color=entry_color, size=13),
        name="Signal",
        showlegend=False,
    ), row=1, col=1)

    # MACD
    colors = ["#4ade80" if v >= 0 else "#f87171" for v in df["macd_hist"]]
    fig.add_trace(go.Bar(x=df.index, y=df["macd_hist"], name="MACD Hist",
                         marker_color=colors, showlegend=False), row=2, col=1)
    fig.add_trace(go.Scatter(x=df.index, y=df["macd"], name="MACD",
                             line=dict(color="#60a5fa", width=1.2)), row=2, col=1)
    fig.add_trace(go.Scatter(x=df.index, y=df["macd_signal"], name="Signal",
                             line=dict(color="#f97316", width=1.2)), row=2, col=1)

    # RSI
    fig.add_trace(go.Scatter(x=df.index, y=df["rsi"], name="RSI",
                             line=dict(color="#e879f9", width=1.5)), row=3, col=1)
    fig.add_hline(y=70, line_dash="dot", line_color="#f87171", line_width=0.8, row=3, col=1)
    fig.add_hline(y=30, line_dash="dot", line_color="#4ade80", line_width=0.8, row=3, col=1)

    fig.update_layout(
        height=620,
        paper_bgcolor="#0f0f1a",
        plot_bgcolor="#0f0f1a",
        font=dict(color="#c9cdd4", size=12),
        xaxis_rangeslider_visible=False,
        legend=dict(orientation="h", yanchor="bottom", y=1.01,
                    xanchor="left", x=0, bgcolor="rgba(0,0,0,0)"),
        margin=dict(l=60, r=40, t=50, b=20),
    )
    fig.update_xaxes(gridcolor="#1e1e2e", showgrid=True)
    fig.update_yaxes(gridcolor="#1e1e2e", showgrid=True)

    return fig

# ─── TP / SL calculator ──────────────────────────────────────────────────────
def calc_tp_sl(entry, signal, atr_pct=0.0008):
    pip = atr_pct
    if signal == "BUY":
        return entry + 2 * pip, entry - pip
    elif signal == "SELL":
        return entry - 2 * pip, entry + pip
    else:
        return None, None

# ─── Main layout ─────────────────────────────────────────────────────────────
def main():
    st.title("📈 EUR/USD Forex Signal Dashboard")
    st.caption("5-minute chart · Auto-refreshes every 60 seconds · For educational use only")

    # Sidebar controls
    with st.sidebar:
        st.header("⚙️ Settings")
        auto_refresh = st.toggle("Auto-refresh (60s)", value=True)
        show_bb = st.toggle("Show Bollinger Bands", value=True)
        st.divider()
        st.markdown("**Indicators used**")
        st.markdown("- RSI (14)\n- MACD (12/26/9)\n- EMA 9 & 21\n- Bollinger Bands (20, 2σ)")
        st.divider()
        st.warning("⚠️ Not financial advice. Always use a demo account first.")

    # Load data
    with st.spinner("Fetching live EUR/USD data…"):
        df = load_data()

    if df is None or len(df) < 30:
        st.error("Could not fetch data. Check your internet connection and try again.")
        return

    signal, score, reasons = get_signal(df)
    last = df.iloc[-1]
    entry = float(last["close"])
    tp, sl = calc_tp_sl(entry, signal)

    # ── Top KPI row ──────────────────────────────────────────────────────────
    c1, c2, c3, c4, c5 = st.columns([1.5, 1, 1, 1, 1])

    signal_class = signal.lower()
    c1.markdown(f'<div class="signal-box {signal_class}">🔔 {signal}</div>',
                unsafe_allow_html=True)

    c2.metric("Entry price",  f"{entry:.5f}")
    c3.metric("Take profit",  f"{tp:.5f}" if tp else "—",
              delta=f"+{(tp-entry)*10000:.1f} pips" if tp and signal == "BUY" else
                    (f"-{(entry-tp)*10000:.1f} pips" if tp else None))
    c4.metric("Stop loss",    f"{sl:.5f}" if sl else "—",
              delta=f"-{(entry-sl)*10000:.1f} pips" if sl and signal == "BUY" else
                    (f"+{(sl-entry)*10000:.1f} pips" if sl else None),
              delta_color="inverse")
    c5.metric("Signal score", f"{score:+d} / 6")

    st.divider()

    # ── Chart ────────────────────────────────────────────────────────────────
    if not show_bb:
        df_plot = df.drop(columns=["bb_upper", "bb_mid", "bb_lower"])
    else:
        df_plot = df

    fig = build_chart(df_plot, signal)
    st.plotly_chart(fig, use_container_width=True)

    # ── Signal reasons ───────────────────────────────────────────────────────
    with st.expander("📋 Signal breakdown", expanded=True):
        cols = st.columns(2)
        for i, r in enumerate(reasons):
            icon = "🟢" if "bull" in r.lower() or "oversold" in r.lower() or "above signal" in r.lower() or "below lower" in r.lower() else \
                   "🔴" if "bear" in r.lower() or "overbought" in r.lower() or "below signal" in r.lower() or "above upper" in r.lower() else "🟡"
            cols[i % 2].markdown(f"{icon} {r}")

    # ── Recent OHLCV ─────────────────────────────────────────────────────────
    with st.expander("🕯️ Recent candles"):
        show_df = df[["open", "high", "low", "close", "volume", "rsi", "macd"]].tail(10).copy()
        show_df.index = show_df.index.strftime("%H:%M")
        show_df.columns = ["Open", "High", "Low", "Close", "Volume", "RSI", "MACD"]
        st.dataframe(show_df.style.format({
            "Open": "{:.5f}", "High": "{:.5f}", "Low": "{:.5f}", "Close": "{:.5f}",
            "RSI": "{:.1f}", "MACD": "{:.6f}", "Volume": "{:,.0f}",
        }), use_container_width=True)

    # ── Last updated ─────────────────────────────────────────────────────────
    st.caption(f"Last updated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}")

    # Auto-refresh
    if auto_refresh:
        time.sleep(60)
        st.rerun()

if __name__ == "__main__":
    main()
