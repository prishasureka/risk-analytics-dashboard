"""Day 3: correlation, diversification and the rupee's behaviour on bad days."""
import numpy as np
import pandas as pd
from data import load_table, PRICE_FILE, FX_FILE
from portfolio import asset_returns, portfolio_returns, check, TRADING_DAYS


def correlation_matrix(returns):
    """Pairwise correlation of daily returns (-1 to +1)."""
    return returns.corr()


def average_pairwise_correlation(corr):
    """Average correlation across all pairs (each pair counted once, diagonal ignored)."""
    mask = np.triu(np.ones(corr.shape, dtype=bool), k=1)    # cells above the diagonal
    return corr.where(mask).stack().mean()


def diversification_summary(returns, weights):
    """Compare portfolio volatility with the weighted average of each stock's volatility."""
    w = pd.Series(weights).reindex(returns.columns)
    asset_vols = returns.std() * np.sqrt(TRADING_DAYS)       # each stock's annual volatility
    avg_vol = (w * asset_vols).sum()                         # what risk would be with no diversification
    port_vol = portfolio_returns(returns, weights).std() * np.sqrt(TRADING_DAYS)
    return {
        "Weighted avg. stock volatility": avg_vol,
        "Portfolio volatility": port_vol,
        "Volatility removed by diversification": avg_vol - port_vol,
    }


def fx_on_worst_days(port_ret, fx_ret, pct=0.05):
    """What USD/INR did on the portfolio's worst days, compared with all days."""
    cutoff = port_ret.quantile(pct)                          # return marking the worst 5% of days
    worst = port_ret <= cutoff                               # True on those worst days
    return {
        "Worst-day cutoff (portfolio return)": cutoff,
        "Number of worst days": int(worst.sum()),
        "Avg USD/INR move on worst days": fx_ret[worst].mean(),
        "Avg USD/INR move on all days": fx_ret.mean(),
        "Share of worst days the rupee weakened": (fx_ret[worst] > 0).mean(),
    }


def show(d):
    """Print a dictionary of results neatly as percentages."""
    for k, v in d.items():
        print(f"{k}: {v:.3%}" if isinstance(v, float) else f"{k}: {v}")


if __name__ == "__main__":
    prices = load_table(PRICE_FILE)
    fx = load_table(FX_FILE)["USDINR"]
    ret = asset_returns(prices)                              # daily stock returns (USD)
    fx_ret = fx.pct_change().reindex(ret.index)              # daily USD/INR changes, same dates

    tickers = list(prices.columns)
    equal_w = {t: 1 / len(tickers) for t in tickers}
    port = portfolio_returns(ret, equal_w)                   # equal-weight portfolio (USD)

    # 1. How the stocks move together
    corr = correlation_matrix(ret)
    print("Correlation of daily stock returns:\n", corr.round(2))
    print("\nAverage pairwise correlation:", round(average_pairwise_correlation(corr), 3))

    # 2. How much risk diversification removes
    print("\n--- Diversification (equal weight) ---")
    show(diversification_summary(ret, equal_w))

    # 3. How the rupee moves with the stocks
    corr_fx = correlation_matrix(ret.assign(USDINR=fx_ret))  # add USD/INR as a 6th column
    print("\nCorrelation of USD/INR with each stock:\n", corr_fx["USDINR"].drop("USDINR").round(3))
    print("Correlation of USD/INR with the portfolio:", round(port.corr(fx_ret), 3))

    # 4. Does the rupee cushion bad days?
    print("\n--- Does the rupee cushion the worst days? ---")
    show(fx_on_worst_days(port, fx_ret))

    # ---------- Validation ----------
    print("\n--- Validation ---")
    check("Diagonal of correlation matrix is 1", np.allclose(np.diag(corr), 1))
    check("Correlation matrix is symmetric", np.allclose(corr, corr.T))
    check("All correlations between -1 and 1", ((corr >= -1) & (corr <= 1)).all().all())

    d = diversification_summary(ret, equal_w)
    check("Portfolio vol <= weighted average vol",
          d["Portfolio volatility"] <= d["Weighted avg. stock volatility"] + 1e-12)

    a, b = "AAPL", "MSFT"                                    # hand-check the two-stock formula
    s1, s2, rho = ret[a].std(), ret[b].std(), corr.loc[a, b]
    formula = np.sqrt(0.25 * s1**2 + 0.25 * s2**2 + 2 * 0.25 * s1 * s2 * rho)
    code = portfolio_returns(ret[[a, b]], {a: 0.5, b: 0.5}).std()
    check("50/50 AAPL-MSFT volatility matches the formula", np.isclose(formula, code))

    # ---------- Heatmap ----------
    from visualizations import correlation_heatmap
    correlation_heatmap(corr_fx, "Correlation of daily returns: 5 stocks + USD/INR").show()