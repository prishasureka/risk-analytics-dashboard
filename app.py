"""Streamlit dashboard: Quantitative Portfolio Risk & Optimisation - US vs Indian investor."""
import pandas as pd
import streamlit as st

from data import load_table, PRICE_FILE, FX_FILE, BAD_FX_DATES
from portfolio import (asset_returns, to_inr_returns, portfolio_returns, performance_summary,
                       cumulative_returns, drawdown_series, RF_USD, RF_INR)              # NEW
from risk import risk_table                                                               # NEW
from visualizations import growth_chart, drawdown_chart, var_histogram                   # NEW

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
sym = "₹" if is_inr else "$"                                                            # NEW

rf_pct = st.sidebar.number_input(
    "Annual risk-free rate (%)",
    min_value=0.0, max_value=15.0, step=0.25,
    value=(RF_INR if is_inr else RF_USD) * 100,
    key="rf_inr" if is_inr else "rf_usd",
    help="Defaults: ~6.0% (India 91-day T-bill) and ~4.5% (US 3-month T-bill), "
         "approximate averages over Dec 2023 - Nov 2026.",
)
rf = rf_pct / 100

amount = st.sidebar.number_input(                                                        # NEW
    f"Portfolio value ({sym})",
    min_value=1_000.0, step=50_000.0 if is_inr else 1_000.0, format="%.0f",
    value=1_000_000.0 if is_inr else 10_000.0,
    key="amt_inr" if is_inr else "amt_usd",
    help="Used to show risk in money terms. Default: Rs 10 lakh or $10,000.",
)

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

if total == 0:
    st.error("All weights are zero. Give at least one stock a weight in the sidebar.")
    st.stop()

weights = pd.Series(raw, dtype=float) / total
if total != 100:
    st.sidebar.info(f"Your inputs add up to {total}%, so they were rescaled to 100%.")

returns = ret_inr if is_inr else ret_usd
ccy = "INR" if is_inr else "USD"


# ---------- Calculations (all done by the modules) ----------                         # NEW
other_ccy = "USD" if is_inr else "INR"
other_rf = RF_USD if is_inr else RF_INR
port = portfolio_returns(returns, weights)                                  # selected investor
port_other = portfolio_returns(ret_usd if is_inr else ret_inr, weights)     # same weights, other investor
perf = performance_summary(port, rf)
perf_other = performance_summary(port_other, other_rf)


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

# ===== Overview =====                                                                  # NEW
with tabs[0]:
    st.subheader(f"Performance: {ccy} investor")

    def pts(a, b):
        """Difference between two percentages, in percentage points, vs the other investor."""
        return f"{(a - b) * 100:+.1f} pts vs {other_ccy}"

    m = st.columns(5)
    m[0].metric("Total return", f"{perf['Total return']:.1%}",
                pts(perf["Total return"], perf_other["Total return"]))
    m[1].metric("Annualised return", f"{perf['Annualised return (arithmetic)']:.1%}",
                pts(perf["Annualised return (arithmetic)"], perf_other["Annualised return (arithmetic)"]))
    m[2].metric("Annualised volatility", f"{perf['Annualised volatility']:.1%}",
                pts(perf["Annualised volatility"], perf_other["Annualised volatility"]),
                delta_color="inverse")                                     # higher volatility = worse
    m[3].metric("Sharpe ratio", f"{perf['Sharpe ratio']:.2f}",
                f"{perf['Sharpe ratio'] - perf_other['Sharpe ratio']:+.2f} vs {other_ccy}")
    m[4].metric("Max drawdown", f"{perf['Max drawdown']:.1%}",
                pts(perf["Max drawdown"], perf_other["Max drawdown"]))
    st.caption(f"Arrows compare with the same weights seen by a {other_ccy} investor "
               f"(at their default risk-free rate of {other_rf:.1%}). Annualised return = daily mean × 252; "
               f"volatility = daily std × √252. Assumes daily rebalancing to the chosen weights.")

    st.plotly_chart(growth_chart({f"{ccy} investor": cumulative_returns(port),
                                  f"{other_ccy} investor": cumulative_returns(port_other)}),
                    use_container_width=True)
    st.caption("The gap between the two lines is the currency effect: it widens when the dollar "
               "strengthens against the rupee and narrows when it weakens.")

    dd = drawdown_series(port)
    st.plotly_chart(drawdown_chart(dd), use_container_width=True)
    st.caption(f"Worst point: {dd.min():.1%} on {dd.idxmin():%d %b %Y}. "
               "Drawdown shows how far the portfolio sat below its previous high on each day.")

    with st.expander("Your weights"):
        st.dataframe((weights * 100).round(1).rename("Weight (%)").to_frame().T, hide_index=True)
        st.bar_chart(weights * 100, y_label="Weight (%)")

# ===== Risk =====                                                                      # NEW
with tabs[1]:
    st.subheader(f"Downside risk: {ccy} investor (one day, historical)")

    tbl = risk_table(port)
    tbl_other = risk_table(port_other)
    show = pd.DataFrame({
        "1-day VaR": tbl["1-day VaR"].map("{:.2%}".format),
        f"VaR ({sym})": (tbl["1-day VaR"] * amount).map(lambda x: f"{sym}{x:,.0f}"),
        "1-day ES": tbl["1-day ES"].map("{:.2%}".format),
        f"ES ({sym})": (tbl["1-day ES"] * amount).map(lambda x: f"{sym}{x:,.0f}"),
        "Tail days used": tbl["Tail days used"].astype(int),
    })
    st.dataframe(show, use_container_width=True)

    v95, e95 = tbl.loc["95%", "1-day VaR"], tbl.loc["95%", "1-day ES"]
    st.markdown(
        f"**In plain words:** on about **1 day in 20**, this portfolio lost more than **{v95:.2%}** "
        f"({sym}{v95 * amount:,.0f} on {sym}{amount:,.0f}). On those bad days, the average loss was "
        f"**{e95:.2%}** ({sym}{e95 * amount:,.0f})."
    )
    st.caption(f"Same weights for a {other_ccy} investor: 95% VaR {tbl_other.loc['95%', '1-day VaR']:.2%}, "
               f"99% ES {tbl_other.loc['99%', '1-day ES']:.2%}.")

    st.plotly_chart(var_histogram(port, v95, e95, tbl.loc["99%", "1-day VaR"],
                                  tbl.loc["99%", "1-day ES"]), use_container_width=True)

    with st.expander("How to read this, and its limits"):
        st.markdown("""
- **VaR** is the loss threshold for the worst 5% (or 1%) of days. It is **not** a maximum: losses can exceed it.
- **ES** is the average loss on the days beyond VaR, so it describes how bad the bad days were.
- **Convention:** one-day, historical, losses shown as positive numbers; ES = average of days at or below the VaR cutoff.
- **99% figures rest on only about 8 days** of data, so treat them as rough.
- **Fat tails:** real extreme days were far more common than a bell curve predicts (see the Simulation tab).
- Results depend on the Dec 2023 – Nov 2026 window, which includes the April 2025 tariff crash
  and the November 2026 NVDA shock.
""")

# ===== Remaining tabs (Day 10) =====
for tab, text in [(tabs[2], "Correlation heatmap and the rupee test"),
                  (tabs[3], "Monte Carlo simulation"),
                  (tabs[4], "Efficient frontier and optimised portfolios"),
                  (tabs[5], "Stress scenarios")]:
    with tab:
        st.info(f"{text}: coming on Day 10.")