"""Day 7: hypothetical stress scenarios for USD and INR investors."""
import numpy as np
import pandas as pd
from data import load_table, PRICE_FILE, FX_FILE
from portfolio import asset_returns, portfolio_returns, check, RF_USD
from optimization import annual_inputs, min_volatility, max_sharpe
from risk import historical_es

# Hypothetical ONE-DAY shocks - illustrative, NOT forecasts.
# Stock shocks are USD returns; USDINR is the % change in rupees per dollar (+ = rupee weakens).
SCENARIOS = {
    "1. Tech sell-off": {"AAPL": -0.15, "MSFT": -0.15, "NVDA": -0.25, "JPM": -0.05, "XOM": 0.00,
                         "USDINR": +0.01},
    "2. Oil shock (West Asia)": {"AAPL": -0.06, "MSFT": -0.06, "NVDA": -0.08, "JPM": -0.04, "XOM": +0.10,
                                 "USDINR": +0.02},
    "3. Global sell-off + weak dollar": {"AAPL": -0.10, "MSFT": -0.10, "NVDA": -0.15, "JPM": -0.12,
                                         "XOM": -0.08, "USDINR": -0.03},
}


def scenario_impact(weights, shocks):
    """USD impact = weighted sum of stock shocks; INR impact adds the currency move on top."""
    w = pd.Series(weights)
    s = pd.Series(shocks)
    usd = float((w * s[w.index]).sum())                  # weighted sum of the stock shocks
    inr = (1 + usd) * (1 + s["USDINR"]) - 1               # compound with the rupee move
    return usd, inr


def stress_table(portfolios, scenarios=SCENARIOS):
    """Impact of every scenario on every portfolio, for both investors."""
    rows = []
    for scen, shocks in scenarios.items():
        for pname, w in portfolios.items():
            usd, inr = scenario_impact(w, shocks)
            rows.append({"Scenario": scen, "Portfolio": pname,
                         "USD investor": usd, "INR investor": inr})
    return pd.DataFrame(rows).set_index(["Scenario", "Portfolio"])


if __name__ == "__main__":
    prices = load_table(PRICE_FILE)
    fx = load_table(FX_FILE)["USDINR"]
    ret = asset_returns(prices)
    tickers = list(prices.columns)
    mu, cov = annual_inputs(ret)

    portfolios = {                                       # the three portfolios from Day 6
        "Equal": pd.Series(1 / len(tickers), index=tickers),
        "Min vol": min_volatility(mu, cov),
        "Max Sharpe": max_sharpe(mu, cov, RF_USD),
    }

    print("--- Scenario shocks (hypothetical, one day) ---")
    print((pd.DataFrame(SCENARIOS).T * 100).round(1))

    print("\n--- Portfolio impact (%) ---")
    print((stress_table(portfolios) * 100).round(2))

    # Real-world replay: the worst actual day in the data
    day = "2025-04-04"
    real = ret.loc[day].to_dict()
    real["USDINR"] = fx.pct_change().loc[day]
    print(f"\n--- Replay of the worst real day ({day}) (%) ---")
    print((stress_table(portfolios, {f"Replay {day}": real}) * 100).round(2))

    # Context: compare with the worst-1% average loss from history (Day 4)
    es99 = historical_es(portfolio_returns(ret, portfolios["Equal"].to_dict()), 0.99)
    print(f"\nFor context - equal-weight 99% one-day ES from history: {es99:.2%}")

    # Money terms for the Indian investor (equal weight, Rs 10 lakh)
    print("\n--- Equal weight, Rs 10 lakh portfolio ---")
    for scen, shocks in SCENARIOS.items():
        inr = scenario_impact(portfolios["Equal"], shocks)[1]
        print(f"{scen}: {inr:+.2%}  ->  Rs {inr * 1_000_000:+,.0f}")

    # ---------- Validation ----------
    print("\n--- Validation ---")
    eq = portfolios["Equal"]
    usd, inr = scenario_impact(eq, SCENARIOS["1. Tech sell-off"])
    check("Tech sell-off, equal weight = -12.00% (hand calc)", np.isclose(usd, -0.12))
    check("INR impact = 0.88 x 1.01 - 1 = -11.12% (hand calc)", np.isclose(inr, -0.1112))
    xom_only = pd.Series({t: 0.0 for t in tickers}); xom_only["XOM"] = 1.0
    check("100% XOM in the oil shock = +10%",
          np.isclose(scenario_impact(xom_only, SCENARIOS["2. Oil shock (West Asia)"])[0], 0.10))
    check("Replay matches the actual equal-weight return on the worst day",
          np.isclose(scenario_impact(eq, real)[0],
                     portfolio_returns(ret, eq.to_dict()).loc[day]))