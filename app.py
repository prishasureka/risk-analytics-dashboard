"""Streamlit dashboard: Quantitative Portfolio Risk & Optimisation - US vs Indian investor."""
import numpy as np
import pandas as pd
import streamlit as st

from data import load_table, PRICE_FILE, FX_FILE, BAD_FX_DATES
from portfolio import (asset_returns, to_inr_returns, portfolio_returns, performance_summary,
                       cumulative_returns, drawdown_series, RF_USD, RF_INR)
from risk import risk_table, historical_var, historical_es, estimate_parameters, simulate_returns
from correlation import (correlation_matrix, average_pairwise_correlation,
                         diversification_summary, fx_on_worst_days)
from simulation import var_es_table, fat_tail_summary
from optimization import (annual_inputs, min_volatility, max_sharpe, efficient_frontier,
                          random_portfolios, summarise, port_return, port_vol)
from stress import SCENARIOS, scenario_impact
from visualizations import (growth_chart, drawdown_chart, var_histogram, correlation_heatmap,
                            return_distribution_chart, efficient_frontier_chart)

st.set_page_config(page_title="Portfolio Risk Dashboard", page_icon="📊", layout="wide")
N_SIMS, SEED = 10_000, 42


# ---------- Cached data and slow calculations ----------
@st.cache_data
def load_data():
    """Cleaned prices and FX; daily returns in USD and INR; daily USD/INR changes."""
    prices = load_table(PRICE_FILE)
    fx = load_table(FX_FILE)["USDINR"]
    ret_usd = asset_returns(prices)
    ret_inr = to_inr_returns(ret_usd, fx)
    fx_ret = fx.pct_change().reindex(ret_usd.index)
    return prices, fx, ret_usd, ret_inr, fx_ret


@st.cache_data(show_spinner="Optimising portfolios...")
def optimised(rets, rf):
    """Min-vol and max-Sharpe weights, frontier and random portfolios for one investor and rf."""
    mu, cov = annual_inputs(rets)
    return (min_volatility(mu, cov), max_sharpe(mu, cov, rf),
            efficient_frontier(mu, cov), random_portfolios(mu, cov, rf), mu, cov)


@st.cache_data(show_spinner="Checking stability...")
def stability(rets, rf):
    """Max-Sharpe weights estimated separately on each half of the data."""
    half = len(rets) // 2
    out = {}
    for name, r in {"First half": rets.iloc[:half], "Second half": rets.iloc[half:]}.items():
        mu, cov = annual_inputs(r)
        out[name] = max_sharpe(mu, cov, rf)
    return pd.DataFrame(out)


@st.cache_data(show_spinner="Simulating 10,000 days...")
def simulated_days(hist):
    """10,000 simulated days of joint stock + USD/INR returns (multivariate normal, fixed seed)."""
    mean, cov = estimate_parameters(hist)
    return simulate_returns(mean, cov, N_SIMS, SEED)


def money(x, sym):
    """Format a money amount with its sign, e.g. -Rs 1,234 or +$56."""
    return f"{'-' if x < 0 else '+'}{sym}{abs(x):,.0f}"


prices, fx, ret_usd, ret_inr, fx_ret = load_data()
tickers = list(prices.columns)


# ---------- Sidebar: user inputs ----------
st.sidebar.header("Portfolio settings")

investor = st.sidebar.radio("Investor", ["USD - US investor", "INR - Indian investor"])
is_inr = investor.startswith("INR")
sym = "₹" if is_inr else "$"
ccy, other_ccy = ("INR", "USD") if is_inr else ("USD", "INR")

rf_pct = st.sidebar.number_input(
    "Annual risk-free rate (%)", min_value=0.0, max_value=15.0, step=0.25,
    value=(RF_INR if is_inr else RF_USD) * 100, key="rf_inr" if is_inr else "rf_usd",
    help="Defaults: ~6.0% (India 91-day T-bill) and ~4.5% (US 3-month T-bill), "
         "approximate averages over Dec 2023 - Nov 2026.")
rf = rf_pct / 100

amount = st.sidebar.number_input(
    f"Portfolio value ({sym})", min_value=1_000.0, step=50_000.0 if is_inr else 1_000.0, format="%.0f",
    value=1_000_000.0 if is_inr else 10_000.0, key="amt_inr" if is_inr else "amt_usd",
    help="Used to show risk in money terms. Default: Rs 10 lakh or $10,000.")

returns = ret_inr if is_inr else ret_usd
w_min, w_max, frontier, rand, mu, cov = optimised(returns, rf)


def set_weights(w):
    """Button callback: write preset weights (whole %, summing to exactly 100) into the sliders' memory."""
    pct = (pd.Series(w, index=tickers).astype(float) * 100).round().astype(int)
    pct[pct.idxmax()] += 100 - pct.sum()          # fix rounding so the total is exactly 100
    for t in tickers:
        st.session_state[f"w_{t}"] = int(pct[t])


st.sidebar.subheader("Stock weights")
st.sidebar.caption("Set any values (rescaled to 100%), or load a preset for the selected investor:")
b1, b2, b3 = st.sidebar.columns([5, 5.5, 8], gap="xxsmall")      # wider last column so "Max Sharpe" fits
b1.button("Equal", on_click=set_weights, args=(pd.Series(0.2, index=tickers),), width="stretch")
b2.button("Min vol", on_click=set_weights, args=(w_min,), width="stretch")
b3.button("Max Sharpe", on_click=set_weights, args=(w_max,), width="stretch")

for t in tickers:
    st.session_state.setdefault(f"w_{t}", 20)              # default 20% each, set once
raw = {t: st.sidebar.slider(t, 0, 100, step=1, key=f"w_{t}") for t in tickers}
total = sum(raw.values())


# ---------- Header ----------
st.title("📊 Portfolio Risk & Optimisation Dashboard")
st.markdown(
    "Five US stocks (**AAPL, MSFT, NVDA, JPM, XOM**), Dec 2023 – Nov 2026, "
    "seen by a **US investor (USD)** or an **Indian investor (INR)**. "
    "Switch the investor in the sidebar to see how the rupee changes returns and risk.")
st.caption("Educational project; figures are historical or model-based estimates.")
with st.expander("How to use this dashboard"):
    st.markdown("""
1. **Choose the investor** (USD or INR) in the sidebar. Every number and chart switches currency.
2. **Set the weights** with the sliders, or load **Equal**, **Min vol** or **Max Sharpe**.
3. **Explore the tabs:** Overview (performance) → Risk (VaR/ES) → Diversification (incl. the rupee test)
   → Simulation (fat tails) → Optimisation (efficient frontier) → Stress tests (what-if shocks).
4. Hover over the **?** icons for definitions. Risk figures are **one-day** unless labelled **annualised**.
""")

if total == 0:
    st.error("All weights are zero. Give at least one stock a weight in the sidebar.")
    st.stop()

weights = pd.Series(raw, dtype=float) / total
if total != 100:
    st.sidebar.info(f"Your inputs add up to {total}%, so they were rescaled to 100%.")


# ---------- Calculations (done by the modules) ----------
other_rf = RF_USD if is_inr else RF_INR
port = portfolio_returns(returns, weights)                                # selected investor
port_other = portfolio_returns(ret_usd if is_inr else ret_inr, weights)   # same weights, other investor
port_usd = portfolio_returns(ret_usd, weights)                            # USD version, for the rupee test
perf = performance_summary(port, rf)
perf_other = performance_summary(port_other, other_rf)


# ---------- Headline facts ----------
c1, c2, c3, c4 = st.columns([2, 3.4, 2, 2])      # wider second column so the period fits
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

tabs = st.tabs(["Overview", "Risk", "Diversification", "Simulation", "Optimisation", "Stress tests"])


# ===== Overview =====
with tabs[0]:
    st.subheader(f"Performance: {ccy} investor")

    def pts(a, b):
        return f"{(a - b) * 100:+.1f} pts vs {other_ccy}"

    m = st.columns(5)
    m[0].metric("Total return", f"{perf['Total return']:.1%}",
                pts(perf["Total return"], perf_other["Total return"]),
                help="Growth of the portfolio over the whole period, Dec 2023 – Nov 2026.")
    m[1].metric("Annualised return", f"{perf['Annualised return (arithmetic)']:.1%}",
                pts(perf["Annualised return (arithmetic)"], perf_other["Annualised return (arithmetic)"]),
                help="Average daily return × 252 trading days (simple arithmetic annualisation).")
    m[2].metric("Annualised volatility", f"{perf['Annualised volatility']:.1%}",
                pts(perf["Annualised volatility"], perf_other["Annualised volatility"]), delta_color="inverse",
                help="Standard deviation of daily returns × √252: how much returns swing over a year.")
    m[3].metric("Sharpe ratio", f"{perf['Sharpe ratio']:.2f}",
                f"{perf['Sharpe ratio'] - perf_other['Sharpe ratio']:+.2f} vs {other_ccy}",
                help="(Annualised return − risk-free rate) ÷ annualised volatility: return per unit of risk.")
    m[4].metric("Max drawdown", f"{perf['Max drawdown']:.1%}",
                pts(perf["Max drawdown"], perf_other["Max drawdown"]),
                help="Largest fall from a previous peak to a later low.")
    st.caption(f"Arrows compare with the same weights seen by a {other_ccy} investor "
               f"(at their default risk-free rate of {other_rf:.1%}). Annualised return = daily mean × 252; "
               f"volatility = daily std × √252. Assumes daily rebalancing to the chosen weights.")

    st.plotly_chart(growth_chart({f"{ccy} investor": cumulative_returns(port),
                                  f"{other_ccy} investor": cumulative_returns(port_other)},
                                 f"Growth of 1 unit invested: {ccy} vs {other_ccy} investor"),
                    width="stretch")
    st.caption("The gap between the two lines is the currency effect: it widens when the dollar "
               "strengthens against the rupee and narrows when it weakens.")

    dd = drawdown_series(port)
    st.plotly_chart(drawdown_chart(dd, f"Drawdown from previous peak ({ccy} investor)"), width="stretch")
    st.caption(f"Worst point: {dd.min():.1%} on {dd.idxmin():%d %b %Y}.")

    with st.expander("Your weights"):
        st.dataframe((weights * 100).round(1).rename("Weight (%)").to_frame().T, hide_index=True)


# ===== Risk =====
with tabs[1]:
    st.subheader(f"Downside risk: {ccy} investor (one day, historical)")
    tbl, tbl_other = risk_table(port), risk_table(port_other)
    st.dataframe(pd.DataFrame({
        "1-day VaR": tbl["1-day VaR"].map("{:.2%}".format),
        f"VaR ({sym})": (tbl["1-day VaR"] * amount).map(lambda x: f"{sym}{x:,.0f}"),
        "1-day ES": tbl["1-day ES"].map("{:.2%}".format),
        f"ES ({sym})": (tbl["1-day ES"] * amount).map(lambda x: f"{sym}{x:,.0f}"),
        "Tail days used": tbl["Tail days used"].astype(int),
    }), width="stretch")

    v95, e95 = tbl.loc["95%", "1-day VaR"], tbl.loc["95%", "1-day ES"]
    st.markdown(f"**In plain words:** on about **1 day in 20**, this portfolio lost more than **{v95:.2%}** "
                f"({sym}{v95 * amount:,.0f} on {sym}{amount:,.0f}). On those bad days the average loss was "
                f"**{e95:.2%}** ({sym}{e95 * amount:,.0f}).")
    st.caption(f"Same weights for a {other_ccy} investor: 95% VaR {tbl_other.loc['95%', '1-day VaR']:.2%}, "
               f"99% ES {tbl_other.loc['99%', '1-day ES']:.2%}.")
    st.plotly_chart(var_histogram(port, v95, e95, tbl.loc["99%", "1-day VaR"], tbl.loc["99%", "1-day ES"],
                                  title=f"Daily returns with VaR and ES ({ccy} investor)"),
                    width="stretch")
    with st.expander("How to read this, and its limits"):
        st.markdown("""
- **VaR** is the loss threshold for the worst 5% (or 1%) of days. It is **not** a maximum.
- **ES** is the average loss on the days beyond VaR.
- **Convention:** one-day, historical, losses as positive numbers; ES = average of days at or below the VaR cutoff.
- **99% figures rest on only about 8 days**, so treat them as rough.
- Results depend on the Dec 2023 – Nov 2026 window (April 2025 tariff crash, November 2026 NVDA shock).
""")


# ===== Diversification =====
with tabs[2]:
    st.subheader("How the stocks (and the rupee) move together")
    corr = correlation_matrix(ret_usd.assign(USDINR=fx_ret))
    st.plotly_chart(correlation_heatmap(corr, "Correlation of daily returns: 5 stocks + USD/INR"),
                    width="stretch")

    d = diversification_summary(returns, weights)
    removed, avg_vol = d["Volatility removed by diversification"], d["Weighted avg. stock volatility"]
    k = st.columns(4)
    k[0].metric("Average stock correlation", f"{average_pairwise_correlation(correlation_matrix(ret_usd)):.2f}")
    k[1].metric("Weighted avg. stock volatility", f"{avg_vol:.1%}")
    k[2].metric("Portfolio volatility", f"{d['Portfolio volatility']:.1%}")
    k[3].metric("Risk removed by diversification", f"{removed * 100:.1f} pts",
                f"{removed / avg_vol:.0%} of the risk" if avg_vol > 0 else None, delta_color="off")
    st.caption("Without diversification (all stocks perfectly correlated), the portfolio's volatility would equal "
               "the weighted average of the stocks' volatilities. The difference is the risk that disappears "
               "because the stocks don't move in lockstep.")

    st.subheader("Does the rupee cushion bad days for an Indian investor?")
    w5 = fx_on_worst_days(port_usd, fx_ret)
    r = st.columns(3)
    r[0].metric("USD/INR correlation with portfolio", f"{port_usd.corr(fx_ret):.2f}")
    r[1].metric("Avg USD/INR move on worst 5% of days", f"{w5['Avg USD/INR move on worst days']:+.3%}",
                f"all days: {w5['Avg USD/INR move on all days']:+.3%}", delta_color="off")
    r[2].metric("Worst days the rupee weakened", f"{w5['Share of worst days the rupee weakened']:.0%}",
                f"of {w5['Number of worst days']} days", delta_color="off")
    if w5["Avg USD/INR move on worst days"] > 0 and w5["Share of worst days the rupee weakened"] > 0.5:
        st.success("On this portfolio's worst days the rupee tended to weaken, which **cushioned** "
                   "the Indian investor's losses.")
    else:
        st.warning("On this portfolio's worst days the rupee did **not** reliably weaken, so there was **no cushion**. "
                   "The currency is an independent extra risk. (With only ~38 days, small differences may be chance.)")


# ===== Simulation =====
with tabs[3]:
    st.subheader(f"Monte Carlo: {N_SIMS:,} simulated days vs history ({ccy} investor)")
    sims = simulated_days(ret_usd.assign(USDINR=fx_ret))
    sim_usd = portfolio_returns(sims[tickers], weights)
    sim = (1 + sim_usd) * (1 + sims["USDINR"]) - 1 if is_inr else sim_usd

    st.plotly_chart(return_distribution_chart(sim, port, var_sim=historical_var(sim, 0.95),
                                              var_hist=historical_var(port, 0.95),
                                          title=f"One-day returns: simulated vs historical ({ccy} investor)"),
                    width="stretch")
    st.dataframe(var_es_table({"Historical": port, "Simulated (normal model)": sim}).map("{:.2%}".format),
                 width="stretch")

    counts, worst = fat_tail_summary(port)
    st.markdown("**Fat-tail test:** how often did extreme days really happen, compared with the bell curve?")
    st.dataframe(counts, width="stretch")
    st.markdown(f"Worst real day: **{worst['date']:%d %b %Y}**, **{worst['return']:.2%}** "
                f"({worst['z']:.1f} standard deviations). The normal model says a day this bad happens "
                f"about **once every {worst['years']:,.0f} years**.")
    st.warning("**Model assumptions:** returns follow a multivariate normal (bell-curve) distribution with constant "
               f"means, volatilities and correlations; one-day horizon; seed {SEED}. Real returns have fat tails, "
               "so this model **understates extreme losses**. It is an illustration, not a forecast.")


# ===== Optimisation =====
with tabs[4]:
    st.subheader(f"Efficient frontier: {ccy} investor (long-only, fully invested)")
    eq = pd.Series(1 / len(tickers), index=tickers)

    def point(w):
        return port_vol(w.values, cov.values), port_return(w.values, mu.values)

    points = {"Your portfolio": point(weights), "Equal weight": point(eq),
              "Min volatility": point(w_min), "Max Sharpe": point(w_max)}
    assets = pd.DataFrame({"Return": mu, "Volatility": np.sqrt(np.diag(cov))}, index=tickers)
    st.plotly_chart(efficient_frontier_chart(frontier, rand, assets, points), width="stretch")

    tbl = summarise({"Your portfolio": weights, "Equal": eq, "Min vol": w_min, "Max Sharpe": w_max},
                    mu, cov, rf)
    shown = tbl.astype(object)
    for row in tbl.index:
        shown.loc[row] = tbl.loc[row].map("{:.2f}".format if row == "Sharpe" else "{:.1%}".format)
    st.dataframe(shown, width="stretch")
    st.caption("Use the sidebar buttons to load the Min vol or Max Sharpe weights into the sliders.")

    st.markdown("**Stability check:** max-Sharpe weights if you had only one half of the data")
    st.dataframe(stability(returns, rf).map("{:.0%}".format), width="stretch")
    st.warning("The 'optimal' weights change completely between the two halves: the optimiser chases whichever "
               "stocks did best in the period it sees. Treat the full-period result as hindsight, not a recipe.")


# ===== Stress tests =====
with tabs[5]:
    st.subheader("Stress tests: hypothetical one-day shocks (not forecasts)")
    st.dataframe(pd.DataFrame(SCENARIOS).T.map("{:+.0%}".format), width="stretch")
    st.caption("Stock shocks are USD returns. USDINR is the change in rupees per dollar (+ = rupee weakens).")

    day = "2025-04-04"
    real = ret_usd.loc[day].to_dict()
    real["USDINR"] = fx_ret.loc[day]
    rows = {}
    for name, shocks in {**SCENARIOS, f"Replay {day} (actual)": real}.items():
        usd, inr = scenario_impact(weights, shocks)
        rows[name] = {"US investor": f"{usd:+.2%}", "Indian investor": f"{inr:+.2%}",
                      f"Your impact ({sym})": money((inr if is_inr else usd) * amount, sym)}
    st.dataframe(pd.DataFrame(rows).T, width="stretch")
    st.caption(f"For comparison, this portfolio's 99% one-day ES from history is {historical_es(port, 0.99):.2%}.")

    with st.expander("Why the rupee helps in one crisis and hurts in another"):
        st.markdown("""
- **Oil shock:** India imports most of its oil, so the rupee *weakens*. Dollar assets are worth more in rupees,
  which **cushions** the Indian investor.
- **Global sell-off + weak dollar:** a US-centred crisis where the dollar falls. The rupee *strengthens*,
  so the Indian investor is **hit twice**.
- **The lesson:** whether currency exposure helps or hurts depends on *what caused* the crisis.
""")

st.divider()
st.caption("Data: Yahoo Finance via yfinance, Dec 2023 – Nov 2026. Methods: historical VaR/ES, multivariate-normal "
           "Monte Carlo, SciPy SLSQP optimisation, hypothetical stress tests. Built by Prisha Sureka as a learning "
           "project. Not investment advice.")