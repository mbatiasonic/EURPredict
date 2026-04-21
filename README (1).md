# 📈 EUR/USD Signal Dashboard

A Streamlit app that shows live EUR/USD 5-minute candlestick charts with trading signals (BUY / SELL / HOLD), entry price, take profit, and stop loss levels.

## What it shows
- **5-minute candlestick chart** with EMA 9, EMA 21, and Bollinger Bands
- **Signal badge** — BUY 🟢 / SELL 🔴 / HOLD 🟡
- **Entry price** (current close)
- **Take Profit & Stop Loss** in pips
- **MACD** and **RSI** sub-charts
- **Signal breakdown** explaining each indicator vote
- **Auto-refresh** every 60 seconds

## Indicators used
| Indicator | Setting | Role |
|-----------|---------|------|
| RSI | Period 14 | Overbought / oversold |
| MACD | 12 / 26 / 9 | Momentum & crossovers |
| EMA | 9 & 21 | Trend direction |
| Bollinger Bands | 20 period, 2σ | Volatility extremes |

## Quickstart — Local

```bash
git clone https://github.com/YOUR_USERNAME/eurusd-signal-app
cd eurusd-signal-app
pip install -r requirements.txt
streamlit run app.py
```

Open http://localhost:8501 in your browser.

## Run on Google Colab + ngrok

1. Open `colab_runner.ipynb` in Google Colab
2. Get a free ngrok token at https://dashboard.ngrok.com
3. Paste your GitHub repo URL and ngrok token into the cells
4. Run all cells — you'll get a public URL in Step 3

## Push to GitHub

```bash
git init
git add .
git commit -m "Initial commit: EUR/USD signal dashboard"
git remote add origin https://github.com/YOUR_USERNAME/eurusd-signal-app.git
git branch -M main
git push -u origin main
```

## Disclaimer
This app is for **educational purposes only**. It is not financial advice. Always test on a demo account before using any signal in live trading.
