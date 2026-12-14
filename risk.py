"""Day 4: historical Value at Risk (VaR) and Expected Shortfall (ES)."""
import numpy as np
import pandas as pd
from data import load_table, PRICE_FILE, FX_FILE
from portfolio import asset_returns, to_inr_returns, portfolio_returns, check

CONFIDENCE_LEVELS = [0.95, 0.99]


def historical_var(returns, confidence=0.95):
    """One-day historical VaR as a positive loss: -(the (1 - confidence) quantile of returns)."""
    return -returns.quantile(1 - confidence)


def historical_es(returns, confidence=0.95):
    """One-day historical ES: average loss on days at or below the VaR cutoff (positive number)."""
    cutoff = returns.quantile(1 - confidence)        # same cutoff as VaR
    tail = returns[returns <= cutoff]                # the bad days in the tail
    return -tail.mean()                              # average of them, shown as a positive loss


def risk_table(returns, levels=CONFIDENCE_LEVELS):
    """VaR, ES and the number of tail days used, at each confidence level."""
    rows = {}
    for c in levels:
        cutoff = returns.quantile(1 - c)
        rows[f"{c:.0%}"] = {
            "1-day VaR": historical_var(returns, c),
            "1-day ES": historical_es(returns, c),
            "Tail days used": int((returns <= cutoff).sum()),
        }
    return pd.DataFrame(rows).T                      # one row per confidence level


def split_sample_test(returns, levels=CONFIDENCE_LEVELS):
    """Trust check: build VaR on the first half, count how often the second half breached it."""
    half = len(returns) // 2
    first, second = returns.iloc[:half], returns.iloc[half:]
    rows = {}
    for c in levels:
        v = historical_var(first, c)                 # VaR estimated from the first half only
        rows[f"{c:.0%}"] = {
            "VaR from first half": v,
            "Breach rate in second half": (second < -v).mean(),   # share of days losing more than VaR
            "Expected breach rate": 1 - c,
        }
    return pd.DataFrame(rows).T

def estimate_parameters(returns):
    """Mean vector and covariance matrix of daily returns: the inputs to the simulation."""
    return returns.mean(), returns.cov()


def simulate_returns(mean, cov, n_sims=10_000, seed=42):
    """Draw n_sims days of joint returns from a multivariate normal distribution."""
    rng = np.random.default_rng(seed)                               # seeded random generator: same seed, same draws
    sims = rng.multivariate_normal(mean.values, cov.values, size=n_sims)   # 10,000 rows x one column per asset
    return pd.DataFrame(sims, columns=mean.index)                   # label the columns with the asset names

if __name__ == "__main__":
    prices = load_table(PRICE_FILE)
    fx = load_table(FX_FILE)["USDINR"]
    ret_usd = asset_returns(prices)
    ret_inr = to_inr_returns(ret_usd, fx)

    tickers = list(prices.columns)
    w = {t: 1 / len(tickers) for t in tickers}       # equal weight
    port_usd = portfolio_returns(ret_usd, w)
    port_inr = portfolio_returns(ret_inr, w)

    # 1. VaR and ES for both investors
    for name, r in [("USD investor", port_usd), ("INR investor", port_inr)]:
        print(f"\n--- {name}: one-day historical VaR and ES (losses shown as positive) ---")
        print(risk_table(r).round(4))

    # 2. In money terms
    print("\n--- In money terms (95%, one day) ---")
    print(f"$10,000 portfolio:    VaR ${historical_var(port_usd) * 10_000:,.0f}, "
          f"ES ${historical_es(port_usd) * 10_000:,.0f}")
    print(f"Rs 10 lakh portfolio: VaR Rs {historical_var(port_inr) * 1_000_000:,.0f}, "
          f"ES Rs {historical_es(port_inr) * 1_000_000:,.0f}")

    # 3. Sensitivity: how much does November 2026 (NVDA shock) drive the results?
    before_nov = port_usd[port_usd.index < "2026-11-01"]
    print("\n--- USD investor: full period vs excluding November 2026 ---")
    print(pd.DataFrame({"Full period": risk_table(port_usd)["1-day ES"],
                        "Excl. Nov 2026": risk_table(before_nov)["1-day ES"]}).round(4)
          .rename_axis("ES at"))

    # 4. Trust check: does VaR from the past hold up in the future?
    for name, r in [("USD investor", port_usd), ("INR investor", port_inr)]:
        print(f"\n--- {name}: split-sample test ---")
        print(split_sample_test(r).round(4))

    # ---------- Validation ----------
    print("\n--- Validation ---")
    for name, r in [("USD", port_usd), ("INR", port_inr)]:
        check(f"{name}: VaR is a positive loss at both levels",
              all(historical_var(r, c) > 0 for c in CONFIDENCE_LEVELS))
        check(f"{name}: 99% VaR >= 95% VaR",
              historical_var(r, 0.99) >= historical_var(r, 0.95))
        check(f"{name}: ES >= VaR at both levels",
              all(historical_es(r, c) >= historical_var(r, c) for c in CONFIDENCE_LEVELS))

    toy = pd.Series(np.arange(-50, 50) / 1000)       # 100 returns: -5.0%, -4.9%, ... +4.9%
    check("Toy example: 95% VaR = 4.505%", np.isclose(historical_var(toy, 0.95), 0.04505))
    check("Toy example: 95% ES = 4.8% (avg of -5.0, -4.9, -4.8, -4.7, -4.6)",
          np.isclose(historical_es(toy, 0.95), 0.048))

    x = np.sort(port_usd.values)                     # hand-calculate the 5th percentile
    pos = (len(x) - 1) * 0.05                        # its position in the sorted list
    lo, hi = int(np.floor(pos)), int(np.ceil(pos))
    manual = x[lo] + (x[hi] - x[lo]) * (pos - lo)    # interpolate between the two neighbours
    check("Portfolio VaR matches a hand-calculated percentile",
          np.isclose(historical_var(port_usd, 0.95), -manual))