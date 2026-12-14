"""Day 7: one-command validation checklist for the whole project. Run: python tests.py"""
import numpy as np
import pandas as pd
from data import load_table, PRICE_FILE, FX_FILE
from portfolio import (asset_returns, to_inr_returns, portfolio_returns, performance_summary,
                       TRADING_DAYS, RF_USD)
from risk import historical_var, historical_es, estimate_parameters, simulate_returns
from optimization import annual_inputs, min_volatility, max_sharpe, random_portfolios, port_vol
from stress import SCENARIOS, scenario_impact

results = []


def check(name, condition):
    """Record and print a PASS/FAIL result."""
    results.append(bool(condition))
    print(f"{'PASS' if condition else 'FAIL'}  {name}")


prices = load_table(PRICE_FILE)
fx = load_table(FX_FILE)["USDINR"]
ret = asset_returns(prices)
tickers = list(prices.columns)
equal = {t: 1 / len(tickers) for t in tickers}
port = portfolio_returns(ret, equal)

print("\n[Data]")
check("No missing prices or FX rates", prices.notna().all().all() and fx.notna().all())
check("Stock and FX dates match", prices.index.equals(fx.index))
check("No infinite returns", np.isfinite(ret.values).all())

print("\n[Portfolio]")
check("Equal weights sum to 1", np.isclose(sum(equal.values()), 1))
try:
    portfolio_returns(ret, {t: 0.3 for t in tickers})
    check("Invalid weights are rejected", False)
except ValueError:
    check("Invalid weights are rejected", True)
one = {t: 0.0 for t in tickers}
one["NVDA"] = 1.0
check("100% NVDA reproduces NVDA's own returns", np.allclose(portfolio_returns(ret, one), ret["NVDA"]))
z = performance_summary(pd.Series(0.0, index=port.index), 0.0)
check("Zero returns: zero vol, zero drawdown, Sharpe undefined without crashing",
      z["Annualised volatility"] == 0 and z["Max drawdown"] == 0 and np.isnan(z["Sharpe ratio"]))
check("Annualised vol = daily vol x sqrt(252)",
      np.isclose(performance_summary(port, RF_USD)["Annualised volatility"],
                 port.std() * np.sqrt(TRADING_DAYS)))
fx_ret = fx.pct_change().reindex(port.index)
check("INR portfolio = (1 + USD portfolio) x (1 + FX) - 1",
      np.allclose(portfolio_returns(to_inr_returns(ret, fx), equal), (1 + port) * (1 + fx_ret) - 1))

print("\n[Risk]")
check("VaR and ES are positive losses at 95% and 99%",
      all(historical_var(port, c) > 0 and historical_es(port, c) > 0 for c in (0.95, 0.99)))
check("ES >= VaR at 95% and 99%",
      all(historical_es(port, c) >= historical_var(port, c) for c in (0.95, 0.99)))
mean, cov = estimate_parameters(ret)
sims = simulate_returns(mean, cov, 10_000, 42)
check("Monte Carlo produces 10,000 outcomes", len(sims) == 10_000)
check("Monte Carlo is reproducible with a fixed seed",
      simulate_returns(mean, cov, 10_000, 42).equals(sims))

print("\n[Optimisation]")
mu, cov_a = annual_inputs(ret)
w_min, w_max = min_volatility(mu, cov_a), max_sharpe(mu, cov_a, RF_USD)
for name, w in [("Min vol", w_min), ("Max Sharpe", w_max)]:
    check(f"{name}: weights in [0, 1] and sum to 1",
          np.isclose(w.sum(), 1, atol=1e-6) and (w >= -1e-8).all() and (w <= 1 + 1e-8).all())
check("Min vol is no more volatile than any random feasible portfolio",
      port_vol(w_min.values, cov_a.values)
      <= random_portfolios(mu, cov_a, RF_USD)["Volatility"].min() + 1e-9)

print("\n[Stress tests]")
check("Stress impact = simple weighted sum (tech sell-off, equal weight = -12%)",
      np.isclose(scenario_impact(pd.Series(equal), SCENARIOS["1. Tech sell-off"])[0], -0.12))

print("\n[Dashboard]  (added on Day 11: changing inputs updates every output)")

print(f"\n{sum(results)}/{len(results)} checks passed")