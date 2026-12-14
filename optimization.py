"""Day 6: portfolio optimisation - minimum volatility, maximum Sharpe and the efficient frontier."""
import numpy as np
import pandas as pd
from scipy.optimize import minimize
from data import load_table, PRICE_FILE, FX_FILE
from portfolio import (asset_returns, to_inr_returns, portfolio_returns, check,
                       TRADING_DAYS, RF_USD, RF_INR)


def annual_inputs(returns):
    """Annualised expected returns (x252) and covariance matrix (x252) from daily returns."""
    return returns.mean() * TRADING_DAYS, returns.cov() * TRADING_DAYS


def port_return(w, mu):
    """Portfolio expected return: weighted average of asset returns."""
    return float(np.dot(w, mu))


def port_vol(w, cov):
    """Portfolio volatility: sqrt(w' * Cov * w)."""
    return float(np.sqrt(w @ cov @ w))


def _solve(objective, n, extra_constraints=()):
    """Run SciPy's SLSQP optimiser with long-only, fully-invested rules."""
    start = np.full(n, 1 / n)                                       # start from equal weights
    bounds = [(0.0, 1.0)] * n                                       # each weight between 0 and 1
    constraints = [{"type": "eq", "fun": lambda w: w.sum() - 1}]    # weights must add up to 1
    constraints += list(extra_constraints)
    res = minimize(objective, start, method="SLSQP", bounds=bounds,
                   constraints=constraints, options={"ftol": 1e-12, "maxiter": 1000})
    if not res.success:
        raise RuntimeError(f"Optimisation failed: {res.message}")
    return res.x


def min_volatility(mu, cov):
    """Weights with the lowest possible volatility."""
    c = cov.values
    w = _solve(lambda w: port_vol(w, c), len(mu))
    return pd.Series(w, index=mu.index)


def max_sharpe(mu, cov, rf):
    """Weights with the highest Sharpe ratio (minimise negative Sharpe)."""
    m, c = mu.values, cov.values
    w = _solve(lambda w: -(port_return(w, m) - rf) / port_vol(w, c), len(mu))
    return pd.Series(w, index=mu.index)


def efficient_frontier(mu, cov, n_points=40):
    """For a range of target returns, find the lowest-volatility portfolio for each."""
    m, c = mu.values, cov.values
    r_min = port_return(min_volatility(mu, cov).values, m)          # frontier starts at min-vol
    targets = np.linspace(r_min, m.max() - 1e-4, n_points)          # ...and ends near the best stock
    rows = []
    for t in targets:
        target_rule = {"type": "eq", "fun": lambda w, t=t: np.dot(w, m) - t}   # return must equal t
        w = _solve(lambda w: port_vol(w, c), len(m), [target_rule])
        rows.append({"Return": t, "Volatility": port_vol(w, c)})
    return pd.DataFrame(rows)


def random_portfolios(mu, cov, rf, n=3000, seed=0):
    """Random long-only portfolios, for context on the chart and for validation."""
    rng = np.random.default_rng(seed)
    W = rng.dirichlet(np.ones(len(mu)), n)                          # random weights that sum to 1
    rets = W @ mu.values
    vols = np.sqrt(np.einsum("ij,jk,ik->i", W, cov.values, W))      # volatility of each row
    return pd.DataFrame({"Return": rets, "Volatility": vols, "Sharpe": (rets - rf) / vols})


def summarise(weights_dict, mu, cov, rf):
    """Weights plus return, volatility and Sharpe for several portfolios side by side."""
    out = {}
    for name, w in weights_dict.items():
        r, v = port_return(w.values, mu.values), port_vol(w.values, cov.values)
        out[name] = {**w.round(4).to_dict(), "Return": r, "Volatility": v, "Sharpe": (r - rf) / v}
    return pd.DataFrame(out)


if __name__ == "__main__":
    prices = load_table(PRICE_FILE)
    fx = load_table(FX_FILE)["USDINR"]
    ret_usd = asset_returns(prices)
    ret_inr = to_inr_returns(ret_usd, fx)
    tickers = list(prices.columns)
    equal = pd.Series(1 / len(tickers), index=tickers)

    # 1. USD investor
    mu, cov = annual_inputs(ret_usd)
    w_minvol, w_maxsh = min_volatility(mu, cov), max_sharpe(mu, cov, RF_USD)
    print("\n--- USD investor (rf 4.5%) ---")
    print(summarise({"Equal": equal, "Min vol": w_minvol, "Max Sharpe": w_maxsh},
                    mu, cov, RF_USD).round(4))

    # 2. INR investor: same stocks, rupee returns, Indian risk-free rate
    mu_i, cov_i = annual_inputs(ret_inr)
    w_minvol_i, w_maxsh_i = min_volatility(mu_i, cov_i), max_sharpe(mu_i, cov_i, RF_INR)
    print("\n--- INR investor (rf 6.0%) ---")
    print(summarise({"Equal": equal, "Min vol": w_minvol_i, "Max Sharpe": w_maxsh_i},
                    mu_i, cov_i, RF_INR).round(4))

    # 3. Trust check: do the "optimal" weights hold up in a different period?
    half = len(ret_usd) // 2
    halves = {"First half": ret_usd.iloc[:half], "Second half": ret_usd.iloc[half:]}
    print("\n--- Stability check: max-Sharpe weights estimated on each half (USD) ---")
    print(pd.DataFrame({k: max_sharpe(*annual_inputs(r), RF_USD) for k, r in halves.items()})
          .round(3))
    print("\n--- Stability check: min-vol weights estimated on each half (USD) ---")
    print(pd.DataFrame({k: min_volatility(*annual_inputs(r)) for k, r in halves.items()})
          .round(3))

    # 4. Frontier and random portfolios
    frontier = efficient_frontier(mu, cov)
    rand = random_portfolios(mu, cov, RF_USD)

    # ---------- Validation ----------
    print("\n--- Validation ---")
    for name, w in [("Min vol USD", w_minvol), ("Max Sharpe USD", w_maxsh),
                    ("Min vol INR", w_minvol_i), ("Max Sharpe INR", w_maxsh_i)]:
        check(f"{name}: weights sum to 1 and lie in [0, 1]",
              np.isclose(w.sum(), 1, atol=1e-6) and (w >= -1e-8).all() and (w <= 1 + 1e-8).all())

    v_min = port_vol(w_minvol.values, cov.values)
    check("Min vol is no more volatile than equal weight",
          v_min <= port_vol(equal.values, cov.values) + 1e-9)
    check("Min vol is no more volatile than any of 3,000 random portfolios",
          v_min <= rand["Volatility"].min() + 1e-9)

    s_max = (port_return(w_maxsh.values, mu.values) - RF_USD) / port_vol(w_maxsh.values, cov.values)
    check("Max Sharpe beats every random portfolio's Sharpe", s_max >= rand["Sharpe"].max() - 1e-9)
    check("Frontier starts at the min-vol portfolio",
          np.isclose(frontier["Volatility"].iloc[0], v_min, atol=1e-6))
    check("Frontier volatility rises as target return rises",
          (frontier["Volatility"].diff().dropna() >= -1e-6).all())

    day2_vol = portfolio_returns(ret_usd, equal.to_dict()).std() * np.sqrt(TRADING_DAYS)
    check("Formula vol of equal weights matches Day 2 (19.03%)",
          np.isclose(port_vol(equal.values, cov.values), day2_vol))

    # ---------- Chart ----------
    from visualizations import efficient_frontier_chart
    assets = pd.DataFrame({"Return": mu, "Volatility": np.sqrt(np.diag(cov))}, index=tickers)
    points = {
        "Equal weight": (port_vol(equal.values, cov.values), port_return(equal.values, mu.values)),
        "Min volatility": (v_min, port_return(w_minvol.values, mu.values)),
        "Max Sharpe": (port_vol(w_maxsh.values, cov.values), port_return(w_maxsh.values, mu.values)),
    }
    efficient_frontier_chart(frontier, rand, assets, points).show()