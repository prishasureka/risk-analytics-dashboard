"""Day 5: Monte Carlo simulation of one-day portfolio returns (multivariate normal model)."""
import numpy as np
import pandas as pd
from scipy.stats import norm                                       # the normal (bell-curve) distribution
from data import load_table, PRICE_FILE, FX_FILE
from portfolio import asset_returns, to_inr_returns, portfolio_returns, check
from risk import historical_var, historical_es, estimate_parameters, simulate_returns

N_SIMS = 10_000
SEED = 42
PERCENTILES = [0.01, 0.05, 0.25, 0.50, 0.75, 0.95, 0.99]


def var_es_table(series_dict, levels=(0.95, 0.99)):
    """VaR and ES side by side for several return series (works on historical or simulated returns)."""
    rows = {}
    for c in levels:
        rows[f"{c:.0%} VaR"] = {k: historical_var(v, c) for k, v in series_dict.items()}
        rows[f"{c:.0%} ES"] = {k: historical_es(v, c) for k, v in series_dict.items()}
    return pd.DataFrame(rows).T

def fat_tail_summary(port_ret, ks=(2, 3, 4)):
    """Actual vs normal-model counts of extreme days, plus how rare the model thinks the worst day was."""
    mu, sd = port_ret.mean(), port_ret.std()
    counts = pd.DataFrame({
        f"Worse than -{k} std devs": {"Actual days": int((port_ret < mu - k * sd).sum()),
                                      "Normal model expects": round(len(port_ret) * norm.cdf(-k), 2)}
        for k in ks}).T
    worst_day, worst = port_ret.idxmin(), port_ret.min()
    z = (worst - mu) / sd
    return counts, {"date": worst_day, "return": worst, "z": z, "years": 1 / norm.cdf(z) / 252}

if __name__ == "__main__":
    prices = load_table(PRICE_FILE)
    fx = load_table(FX_FILE)["USDINR"]
    ret_usd = asset_returns(prices)
    fx_ret = fx.pct_change().reindex(ret_usd.index)
    tickers = list(prices.columns)
    w = {t: 1 / len(tickers) for t in tickers}                     # equal weight

    # 1. Estimate the model's inputs from history (5 stocks + USD/INR together)
    hist = ret_usd.assign(USDINR=fx_ret)
    mean, cov = estimate_parameters(hist)

    # 2. Simulate 10,000 days
    sims = simulate_returns(mean, cov, N_SIMS, SEED)

    # 3. Portfolio returns for both investors: simulated and historical
    sim_usd = portfolio_returns(sims[tickers], w)
    sim_inr = (1 + sim_usd) * (1 + sims["USDINR"]) - 1
    hist_usd = portfolio_returns(ret_usd, w)
    hist_inr = portfolio_returns(to_inr_returns(ret_usd, fx), w)

    # 4. Distribution summary
    print(f"\n--- Simulated one-day portfolio returns ({N_SIMS:,} draws, seed {SEED}) ---")
    print(pd.DataFrame({"USD investor": sim_usd.quantile(PERCENTILES),
                        "INR investor": sim_inr.quantile(PERCENTILES)})
          .rename_axis("Percentile").round(4))

    # 5. Test the prediction: simulated vs historical VaR/ES
    print("\n--- VaR / ES: historical vs simulated (losses shown as positive) ---")
    print(var_es_table({"Historical USD": hist_usd, "Simulated USD": sim_usd,
                        "Historical INR": hist_inr, "Simulated INR": sim_inr}).round(4))

    # 6. Fat-tail test: how often did extreme days really happen vs the bell curve?
    mu, sd = hist_usd.mean(), hist_usd.std()
    print("\n--- Fat-tail test (USD portfolio, 751 days) ---")
    for k in [2, 3, 4]:
        actual = int((hist_usd < mu - k * sd).sum())
        expected = len(hist_usd) * norm.cdf(-k)
        print(f"Days worse than -{k} std devs: actual {actual}, normal model expects {expected:.2f}")

    worst_day, worst = hist_usd.idxmin(), hist_usd.min()
    z = (worst - mu) / sd                                          # how many std devs below average
    p = norm.cdf(z)                                                # normal model's probability of a day this bad
    print(f"Worst real day: {worst_day.date()}, {worst:.2%} ({z:.1f} std devs)")
    print(f"Normal model says a day this bad happens about once every {1 / p / 252:,.0f} years")

    # 7. Simulation noise: how much does the 99% VaR change with a different seed?
    v99 = [historical_var(portfolio_returns(simulate_returns(mean, cov, N_SIMS, s)[tickers], w), 0.99)
           for s in range(5)]
    print(f"\nSimulated 99% VaR across 5 different seeds: {min(v99):.2%} to {max(v99):.2%}")

    # ---------- Validation ----------
    print("\n--- Validation ---")
    check(f"Simulation has {N_SIMS:,} rows and 6 columns", sims.shape == (N_SIMS, 6))
    check("Simulated means close to historical means", np.allclose(sims.mean(), mean, atol=1e-3))
    check("Simulated correlations close to historical", np.allclose(sims.corr(), hist.corr(), atol=0.05))
    check("Same seed gives identical results",
          simulate_returns(mean, cov, N_SIMS, SEED).equals(sims))

    wv = pd.Series(w)[tickers]                                     # weights as a vector
    mu_p = wv @ mean[tickers]                                      # portfolio mean (formula)
    sd_p = np.sqrt(wv @ cov.loc[tickers, tickers] @ wv)            # portfolio std dev: sqrt(w' * Cov * w)
    analytic_var = -(mu_p + norm.ppf(0.05) * sd_p)                 # 95% VaR of a normal distribution
    check("Simulated 95% VaR within 5% of the normal-formula VaR",
          np.isclose(historical_var(sim_usd, 0.95), analytic_var, rtol=0.05))
    check("Formula portfolio std dev equals historical portfolio std dev", np.isclose(sd_p, sd))
    check("Simulated ES >= VaR at both levels",
          all(historical_es(sim_usd, c) >= historical_var(sim_usd, c) for c in (0.95, 0.99)))

    # ---------- Chart ----------
    from visualizations import return_distribution_chart
    return_distribution_chart(sim_usd, hist_usd,
                              var_sim=historical_var(sim_usd, 0.95),
                              var_hist=historical_var(hist_usd, 0.95)).show()