"""Streamlit dashboard: Quantitative Portfolio Risk & Optimisation - US vs Indian investor."""
import pandas as pd
import streamlit as st

from data import load_table, PRICE_FILE, FX_FILE, BAD_FX_DATES
from portfolio import asset_returns, to_inr_returns, RF_USD, RF_INR

st.set_page_config(page_title="Portfolio Risk Dashboard", page_icon="📊", layout="wide")


# ---------- Data: loaded once, then reused on every rerun ----------
@st.cache_data
def load_data():
    """Load cleaned prices and FX, and compute daily returns in USD and INR."""
    prices = load_table(PRICE_FILE)
    fx = load_table(FX_FILE)["USDINR"]
    ret_usd = asset_returns(prices)
    ret_inr = to_inr_returns(ret_usd, fx)
    return prices, fx, ret_usd, ret_inr


prices, fx, ret_usd, ret_inr = load_data()
tickers = list(prices.columns)


# ---------- Sidebar: user inputs ----------
st.sidebar.header("Portfolio settings")

investor = st.sidebar.radio("Investor", ["USD - US investor", "INR - Indian investor"])
is_inr = investor.startswith("INR")

rf_pct = st.sidebar.number_input(
    "Annual risk-free rate (%)",
    min_value=0.0, max_value=15.0, step=0.25,
    value=(RF_INR if is_inr else RF_USD) * 100,
    key="rf_inr" if is_inr else "rf_usd",                 # separate memory per currency
    help="Defaults: ~6.0% (India 91-day T-bill) and ~4.5% (US 3-month T-bill), "
         "approximate averages over Dec 2023 - Nov 2026.",
)
rf = rf_pct / 100

st.sidebar.subheader("Stock weights")
st.sidebar.caption("Set any values; they are rescaled to add up to 100%.")
raw = {t: st.sidebar.slider(t, 0, 100, 20, step=1, key=f"w_{t}") for t in tickers}
total = sum(raw.values())


# ---------- Header ----------
st.title("📊 Portfolio Risk & Optimisation Dashboard")
st.markdown(
    "Five US stocks (**AAPL, MSFT, NVDA, JPM, XOM**), Dec 2023 – Nov 2026, "
    "seen by a **US investor (USD)** or an **Indian investor (INR)**. "
    "Switch the investor in the sidebar to see how the rupee changes returns and risk."
)
st.caption("Educational project, not investment advice. Figures are historical or model-based estimates.")

# Invalid input: stop with a clear message instead of crashing
if total == 0:
    st.error("All weights are zero. Give at least one stock a weight in the sidebar.")
    st.stop()

weights = pd.Series(raw, dtype=float) / total             # rescale so weights sum to 1
if total != 100:
    st.sidebar.info(f"Your inputs add up to {total}%, so they were rescaled to 100%.")

returns = ret_inr if is_inr else ret_usd                  # the return series every section will use
ccy = "INR" if is_inr else "USD"


# ---------- Headline facts about the data ----------
c1, c2, c3, c4 = st.columns(4)
c1.metric("Trading days", f"{len(prices):,}")
c2.metric("Period", f"{prices.index[0]:%b '%y} – {prices.index[-1]:%b '%y}")
c3.metric("USD/INR change", f"{fx.iloc[-1] / fx.iloc[0] - 1:+.1%}",
          help="Positive = the dollar strengthened, which helps an Indian investor in US stocks.")
c4.metric("Investor view", ccy, help=f"Risk-free rate in use: {rf:.2%}")

with st.expander("Data source and cleaning"):
    st.markdown(f"""
- **Source:** Yahoo Finance via `yfinance`; daily adjusted closes (splits and dividends included).
- **Exchange rate:** USD/INR (`USDINR=X`), aligned to stock trading dates; 1 missing date forward-filled.
- **FX corrections:** a one-day spike on 2026-08-26 was removed; {", ".join(BAD_FX_DATES)} were replaced
  by interpolation because Yahoo's values were inconsistent with reported closes.
- **Returns:** simple daily returns. INR return = (1 + USD return) × (1 + USD/INR change) − 1.
""")


# ---------- Sections ----------
tabs = st.tabs(["Overview", "Risk", "Diversification", "Simulation", "Optimisation", "Stress tests"])

with tabs[0]:
    st.subheader("Your portfolio")
    st.dataframe((weights * 100).round(1).rename("Weight (%)").to_frame().T, hide_index=True)
    st.bar_chart(weights * 100, y_label="Weight (%)")
    st.caption(f"Using {ccy} returns: {returns.shape[0]} days × {returns.shape[1]} stocks.")
    st.info("Performance metrics and charts arrive on Day 9.")

for tab, text, day in [(tabs[1], "Historical VaR and Expected Shortfall", 9),
                       (tabs[2], "Correlation heatmap and the rupee test", 10),
                       (tabs[3], "Monte Carlo simulation", 10),
                       (tabs[4], "Efficient frontier and optimised portfolios", 10),
                       (tabs[5], "Stress scenarios", 10)]:
    with tab:
        st.info(f"{text}: coming on Day {day}.")