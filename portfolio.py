"""Day 2: asset returns, INR conversion, portfolio returns and performance metrics."""
import numpy as np                                  # maths
import pandas as pd                                 # tables
from data import load_table, PRICE_FILE, FX_FILE    # reuse Day 1 functions

TRADING_DAYS = 252      # trading days in a year
RF_USD = 0.045          # assumed annual US risk-free rate (approx. 3-month T-bill average over the sample)
RF_INR = 0.060          # assumed annual Indian risk-free rate (approx. 91-day T-bill average over the sample)


def asset_returns(prices):
    """Simple daily returns: P_t / P_(t-1) - 1."""
    return prices.pct_change().dropna()                         # first row has no previous day, so drop it


def to_inr_returns(usd_returns, fx_rates):
    """Convert each stock's USD return into an INR return."""
    fx_ret = fx_rates.pct_change().reindex(usd_returns.index)   # daily USD/INR change on the same dates
    return (1 + usd_returns).mul(1 + fx_ret, axis=0) - 1        # (1 + r_USD) x (1 + r_FX) - 1, row by row


def portfolio_returns(returns, weights):
    """Daily portfolio return = weighted sum of asset returns (assumes daily rebalancing)."""
    w = pd.Series(weights).reindex(returns.columns)             # line weights up with the columns
    if w.isna().any():                                          # a stock with no weight given
        raise ValueError("A weight is missing for at least one asset")
    if (w < 0).any() or (w > 1).any():                          # no shorting, no leverage
        raise ValueError("Each weight must be between 0 and 1")
    if not np.isclose(w.sum(), 1.0):                            # must be fully invested
        raise ValueError(f"Weights must sum to 1, got {w.sum():.4f}")
    return returns.dot(w)                                       # multiply each return by its weight and add


def cumulative_returns(port_ret):
    """Wealth index: growth of 1 unit invested."""
    return (1 + port_ret).cumprod()                             # compound day after day


def max_drawdown(port_ret):
    """Largest peak-to-trough fall (negative, e.g. -0.30 = -30%)."""
    wealth = cumulative_returns(port_ret)
    peak = wealth.cummax()                                      # highest value reached so far
    drawdown = wealth / peak - 1                                # how far below that peak we are each day
    return drawdown.min()                                       # the worst point


def performance_summary(port_ret, rf_annual):
    """The headline metrics for one return series."""
    total_return = cumulative_returns(port_ret).iloc[-1] - 1    # final wealth minus the starting 1
    ann_return = port_ret.mean() * TRADING_DAYS                 # arithmetic annualisation
    ann_vol = port_ret.std() * np.sqrt(TRADING_DAYS)            # annualised volatility
    sharpe = (ann_return - rf_annual) / ann_vol if ann_vol > 0 else np.nan   # avoid dividing by zero
    return {
        "Total return": total_return,
        "Annualised return (arithmetic)": ann_return,
        "Annualised volatility": ann_vol,
        "Risk-free rate used": rf_annual,
        "Sharpe ratio": sharpe,
        "Max drawdown": max_drawdown(port_ret),
    }


def check(name, condition):
    """Print PASS or FAIL for a validation test."""
    print(f"{'PASS' if condition else 'FAIL'}  {name}")


if __name__ == "__main__":
    prices = load_table(PRICE_FILE)                             # stock prices (USD)
    fx = load_table(FX_FILE)["USDINR"]                          # exchange rate as one column

    ret_usd = asset_returns(prices)                             # daily returns in USD
    ret_inr = to_inr_returns(ret_usd, fx)                       # same returns seen by an Indian investor

    tickers = list(prices.columns)
    equal_w = {t: 1 / len(tickers) for t in tickers}            # 20% in each stock

    port_usd = portfolio_returns(ret_usd, equal_w)              # portfolio returns in USD
    port_inr = portfolio_returns(ret_inr, equal_w)              # portfolio returns in INR

    results = pd.DataFrame({
        "USD investor": performance_summary(port_usd, RF_USD),
        "INR investor": performance_summary(port_inr, RF_INR),
    })
    print("\nEqual-weight portfolio (20% each), Dec 2023 - Nov 2026")
    print(results.round(4))
    results.to_csv("results_day2.csv")                          # save the table

    # ---------- Validation ----------
    print("\n--- Validation ---")

    one = {t: 0.0 for t in tickers}                             # 100% in AAPL, 0% elsewhere
    one["AAPL"] = 1.0
    check("100% AAPL portfolio equals AAPL's own returns",
          np.allclose(portfolio_returns(ret_usd, one), ret_usd["AAPL"]))

    fx_ret = fx.pct_change().reindex(port_usd.index)            # converting the whole portfolio at once...
    check("INR portfolio = (1 + USD portfolio) x (1 + FX) - 1", # ...should match converting each stock first
          np.allclose((1 + port_usd) * (1 + fx_ret) - 1, port_inr))

    zero = pd.Series(0.0, index=port_usd.index)                 # a portfolio that never moves
    z = performance_summary(zero, 0.0)
    check("Zero returns -> zero volatility, zero drawdown, undefined Sharpe",
          z["Annualised volatility"] == 0 and z["Max drawdown"] == 0 and np.isnan(z["Sharpe ratio"]))

    try:
        portfolio_returns(ret_usd, {t: 0.3 for t in tickers})   # sums to 1.5, so it should be rejected
        check("Invalid weights are rejected", False)
    except ValueError:
        check("Invalid weights are rejected", True)

    import matplotlib.pyplot as plt
    pd.DataFrame({"USD investor": cumulative_returns(port_usd),
                  "INR investor": cumulative_returns(port_inr)}).plot(
        title="Growth of 1 unit invested (equal-weight portfolio)")
    plt.show()