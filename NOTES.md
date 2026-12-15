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
- Update after FX fix 2: INR ann. return 32.0%, vol 19.7%, Sharpe 1.32 (conclusions unchanged)

## Day 3
- Diversification only helps when assets aren't perfectly correlated
- Diversification benefit = (weighted average of each stock's volatility) - (the portfolio's volatility)
- If USD/INR *rises* (rupee weakening) when US stocks fall, an Indian investor's losses shrink (cushion); vice versa
- Day 2 findings (higher INR volatility & drawdown) suggests no cushion. Tests: 
*1. correlation of USD/INR with the portfolio*
*2. what the rupee did on the portfolio's worst 5% of the days*
- Most correlated pair: NVDA & MSFT; least correlated: MSFT & XOM
- Average pairwise correlation: 0.2
- Diversification removed 11.5% of volatility (weighted avg 30.492% -> portfolio 19.025%)
- USD/INR correlation with portfolio: 0.027 (updated after FX fix 2)
- Worst 5% of days (38 days): avg USD/INR move -0.064%, rupee weakened on 44.737% of them
- Finding: the rupee **did not** cushion bad days, which confirms the Day 2 result (no cushion)
- Limitation: correlations are full-period averages; they change over time and tend to rise in crises
- The share of risk removed: 11.467 ÷ 30.492 ≈ 38% of the risk eliminated by diversification.
- The pair values and XOM: MSFT–NVDA 0.40, MSFT–XOM −0.05, and XOM as the best diversifier.
- How strong the worst-day evidence is: On bad days the rupee strengthened slightly on average (−0.064% vs +0.015% on all days), and it weakened on only 17 of the 38 days (45%). That leans toward a small double hit. But with only 38 days, both differences are small enough that they could be chance.
- conclusion: no cushion, possibly a slight double hit, but weak evidence.

## Day 4
- FX data fix 2: Yahoo showed USD/INR at 94.51 (Apr 13) and 94.95 (Apr 14, 2026), then 93.17.
  News reports put the Apr 13 close at ~93.39 (a ~0.6% fall after failed US-Iran talks).
  Real event, wrong size: two-day spike the one-day filter missed.
  Replaced both days by linear interpolation; listed in BAD_FX_DATES in data.py.
- Lesson: automatic filters catch simple glitches; checking unusual values against news catches the rest.
- VaR = loss threshold for the worst 5% (or 1%) of days; NOT a maximum loss
- ES = average loss beyond VaR; always >= VaR; better at capturing extreme days
- Convention: one-day, historical, losses shown as positive; ES = average of days at or below the VaR cutoff
- INR investor's tail risk is ~3% higher at every level, consistent with Day 3
  (the rupee adds independent risk, no cushion)
- Fat tails: ES/VaR = 1.6 at 95% and 1.4 at 99%, vs ~1.25 and ~1.15 for a normal distribution.
  Historical VaR is below the normal-model figure at 95% (1.67% vs ~1.86%) but above it at 99%
  (3.21% vs ~2.68%). Real returns have more quiet days AND more extreme days than a bell curve.
  Prediction: the normal Monte Carlo will understate extreme tail risk.
- Split-sample: VaR from the first half overestimated second-half risk, because the first half
  contained the April 2025 tariff crash. Historical VaR reflects whichever crises fall in its window.
- 99% figures rest on only 8 tail days; one month (Nov 2026) moves 99% ES by ~7%
- Results depend on the window; the split-sample test shows past VaR can mis-estimate future risk
- ~375 test days is a small sample; the breach shortfall is close to what chance could produce

## Day 5
- Prediction: the normal model will give a HIGHER 95% VaR than history (~1.86% vs 1.67%) but a LOWER 99% VaR and ES (~2.7% vs 3.21%), because real returns have fat tails.
- model used: multivariate normal
- estimate mean daily return of each asset (5 stocks + USD/INR); estimate covariance matrix (each asset's volatility & how every pair moves together) - draw 10000 random samples from bell curve distribution - apply the 20% weights
- INR investor's simulated return: (1 + simulated USD portfolio return) × (1 + simulated FX move) − 1
- Assumptions: Returns follow a bell curve, which rules out fat tails by design; Means, volatilities and correlations stay constant; One-day horizon: 10,000 simulated days, not 10,000 one-year paths; A fixed random seed (42) makes results reproducible during development
- the bell curve overstates moderate bad days and understates extreme ones
- bell curve does fine for ordinary bad days but fails badly for extreme ones (Worst real day: 4 April 2025, −6.58% (the tariff crash). That's 5.6 standard deviations. The normal model says a day like that should happen about once every 331,000 years, and it happened within the three-year window.)
- model also reproduces the small extra risk the rupee adds
- shape name of model outcome: leptukrtic (typical in financial models)
- Prediction CONFIRMED: the normal model overstates moderate losses (95% VaR too high) and
  understates extreme losses (99% VaR ~16% too low, 99% ES ~31% too low)
- The bell curve works for ordinary bad days (-2 sd count about right) but fails in the extreme tail
  (7x too few -3 sd days, ~100x too few -4 sd days)
- The gap is model error, not simulation noise (seed range << gap to history)
- Chart: historical returns are leptokurtic (taller peak, thinner shoulders, long tails on BOTH sides,
  e.g. +11% rally day); the normal model has no mass beyond ~+/-4%
- INR figures sit slightly above USD in simulation too, consistent with Days 2-4
- Limitations / trust: Normal Monte Carlo would understate crash risk if used for risk limits; Historical VaR captures fat tails only if extreme days fall inside the window (Day 4 split-sample)
  -> neither method alone is fully trustworthy; comparing them is the point

## Day 6
- Goal: find minimum volatility and maximum sharpe portfolios, draw the efficient frontier
- Predictions:
Min-volatility portfolio will lean on the low-volatility, low-correlation stocks (likely XOM and JPM)
Max-Sharpe portfolio will be concentrated in a few stocks, not spread evenly
For the INR investor, the min-vol weights will barely change
Optimal weights from the first half of the data will look quite different from the second half
- 2 inputs: expected returns, covariance matrix
- we give optimizer: objective, constraints (weights add up to fully 1), bounds (0,1)
- SLSQP Method (handles both constraints and bounds)
- optimizers only minimize so minimize and flip sign to maximize if needed
- efficient frontier = curve of the best possible portfolios (for each level of return, the lowest risk you can achieve)
- optimized portfolios are often concentrated and unstable
- currency risk can't be diversified away by re-mixing US stocks -> optimizer has no reason to change min-vol weights much
- the optimal portfolio isn't stable
- Findings
Predictions confirmed (MSFT in min vol was a surprise: low correlation with XOM)
Currency risk is undiversifiable within US stocks: same weights, ~1 pt extra vol in every portfolio
Max-Sharpe weights unstable: 1st half JPM 67/NVDA 33 vs 2nd half AAPL 46/XOM 41; min vol more stable (risk easier to estimate than returns)
Full-period max Sharpe is in-sample; equal weight may be more robust
- INR comparison: the best mix is the same for Indian and US investors, because currency risk hits every US stock equally and can't be diversified away.
- Stability check: the "best" mix changes completely depending on which period you use, so the optimiser's answer is a reflection of the past, not a reliable recipe for the future.

## Day 7
- Predictions:
Tech sell-off: equal weight loses ~12%; min vol and max Sharpe lose less (less tech, more XOM/JPM)
Indian investor is hit harder when the dollar weakens during a sell-off (double hit)
Indian investor is cushioned when the rupee itself weakens (e.g. an oil shock)
- Scenarios (hypothetical, one day)
1. Tech sell-off: AAPL/MSFT -15, NVDA -25, JPM -5, XOM 0; USD/INR +1
2. Oil shock (West Asia): tech -6 to -8, JPM -4, XOM +10; USD/INR +2 (grounded in Apr 2026)
3. Global sell-off + weak dollar: all -8 to -15; USD/INR -3
Results (USD -> INR)
- 1: equal -12.0 -> -11.1 | min vol -7.0 -> -6.1 | max Sharpe -8.3 -> -7.4
- 2: equal -2.8 -> -0.9 | min vol +0.5 -> +2.5 | max Sharpe -0.6 -> +1.4
- 3: equal -11.0 -> -13.7 | min vol -9.7 -> -12.4 | max Sharpe -11.0 -> -13.7
Replay 2025-04-04: equal -6.6 -> -7.0 | min vol -6.4 -> -6.8 | max Sharpe -7.3 -> -7.7
Rs 10 lakh equal weight, scenario 3: -Rs 1.37 lakh
- Findings
All 3 predictions confirmed
Rupee's effect depends on the crisis: India-specific (oil) -> cushion; US-specific (weak dollar) -> double hit
In a broad sell-off all portfolios lose ~10-11%: diversification fails when everything falls
Real worst day: max Sharpe did WORST (XOM fell with oil); rupee strengthened -> small double hit
Scenarios are 2.5-3x the 99% ES -> stress tests cover what history hasn't shown

## Day 8
- app.py: sidebar (investor USD/INR, editable risk-free rate, 5 weight sliders), headline facts,
  data-cleaning notes, 6 tabs (placeholders for Days 9-10)
- Weights rescaled to 100% with a visible note; all-zero weights -> error + stop
- Risk-free default switches with currency (4.5% USD / 6.0% INR)
- One `returns` variable (USD or INR) feeds every section -> currency switch updates everything
- Calculations stay in modules; app.py only collects inputs and displays
- tests.py still 17/17

## Day 9
- Overview: 5 metrics with deltas vs the other investor, growth chart (USD vs INR), drawdown chart
- Risk: VaR/ES table (% and money), plain-language summary, histogram with VaR/ES lines, limitations
- New: portfolio value input; drawdown_series() in portfolio.py
- Dashboard matches terminal results for equal weight (USD and INR) - verified
- tests.py still 17/17

## Day 10
- All 6 tabs live; presets (Equal / Min vol / Max Sharpe) load weights via st.session_state callbacks
- Slow parts cached: frontier + optimisation (per investor & rf), simulation, stability check
- Diversification: heatmap + live rupee "cushion" verdict | Simulation: VaR/ES vs history + fat-tail test
- Optimisation: frontier with user's portfolio, stability check | Stress: scenarios + replay, USD vs INR, money
- Fixed: VaR label overlap (Day 5 chart), frontier legend overlap (Day 6 chart)
- Dashboard matches Day 3-7 terminal results (USD, equal weight) - verified; tests.py 17/17
- Note: preset weights rounded to whole % for the sliders

## Day 11
- Polish: presets sum to exactly 100%; loading messages; "How to use" guide; metric help tooltips;
  currency in every chart title; footer
- tests.py: added Dashboard section using Streamlit AppTest (8 checks): runs cleanly, matches backend
  (USD & INR), currency switch updates outputs, weight changes flow through, all-zero handled,
  Min vol preset correct, 5 random portfolios render, extreme rf safe
- tests.py: 26/26 pass
- Manual edge cases checked: single stock, rf 0%/15%, large amounts, narrow window

## Day 12
- README written (findings, methodology, validation, limitations); screenshots added
- requirements.txt trimmed to 7 direct dependencies; .DS_Store ignored; scratch file removed
- Published to GitHub & live app deployed
- Project complete: 26/26 checks pass