# Research question
Is a US stock portfolio riskier or safer for an Indian (INR) investor than for a US investor?

# Progress log
## Day 1
- Data: 751 trading days, 2023-12-01 to 2026-11-30, 5 stocks, no missing values
- FX: 1 date forward-filled (limitation to mention in README)
- Largest moves: NVDA +31.5% on 2026-11-23 (Huang reinstated as CEO) - real event, kept
- FX: largest daily move 2.27% - checking whether it's a data glitch
- Finding: USD/INR rose 11.56% (82.3 -> 96.88 range over the period), so the dollar strengthened.
  An Indian investor in these US stocks got an extra boost from the currency:
  e.g. a 50% gain in USD became about 67% in INR (1.50 x 1.1156 - 1).
- FX glitch: 2026-08-26 USD/INR printed 93.55 between 95.72 and 95.43 (one-day spike, reversed next day).
  Treated as bad data and replaced with the previous day's rate.
- Charts checked: no split cliffs, no gaps; NVDA Nov 2026 drop/rebound visible.
  USD/INR rose ~83 -> ~97 peak, then fell back to ~93 by end of period.

 ## Day 2
- Equal-weight portfolio (20% each), Dec 2023 - Nov 2026
- USD investor: total +119.3%, ann. return 28.2%, vol 19.0%, Sharpe 1.25, max DD -21.1%
- INR investor: total +144.7%, ann. return 32.0%, vol 19.8%, Sharpe 1.32, max DD -21.9%
- Check: INR total = (1 + USD total) x (1 + 11.56% FX) - 1, which matches exactly
- Finding: the currency boosted the Indian investor's return (+25 pts) and Sharpe, but slightly
  increased volatility and drawdown, so the rupee gave extra return, not protection.
  Rupee strengthening in late 2026 coincided with the NVDA shock and deepened the INR drawdown.
- Caveat: the advantage depends on INR depreciation in this window; it reverses if INR strengthens.
- Assumptions: daily rebalancing; arithmetic annualisation; rf 4.5% (US), 6.0% (India)