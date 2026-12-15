# Portfolio Risk & Optimisation Dashboard: US vs Indian Investor

**[Open the live dashboard](https://risk-analytics-dashboard-ps.streamlit.app/)**

An interactive Streamlit dashboard that measures the performance, downside risk, diversification and optimal weights of a five-stock US equity portfolio, and asks a question most portfolio projects skip:

> **Is a US stock portfolio riskier or safer for an Indian (INR) investor than for a US investor?**

Every metric, chart and scenario can be viewed through either investor's eyes. A single switch converts all returns into rupees and uses an Indian risk-free rate.

![Overview tab](images/overview.png)

---

## Key findings (Dec 2023 – Nov 2026, equal-weight portfolio)

| # | Finding | Evidence |
|---|---|---|
| 1 | **The rupee boosted the Indian investor's return** | Total return +144.7% (INR) vs +119.3% (USD); USD/INR rose 11.6%. Sharpe 1.32 vs 1.25, even with a higher hurdle (6.0% vs 4.5% risk-free rate). |
| 2 | **…but it gave no protection** | USD/INR correlation with the portfolio ≈ 0.03. On the portfolio's worst 5% of days the rupee weakened only 45% of the time. Currency is an *independent* extra risk (~5% a year): INR volatility 19.7% vs 19.0%, max drawdown −21.9% vs −21.1%. |
| 3 | **Currency risk can't be diversified away within US stocks** | The optimiser picks the same weights for both investors (within 0.5 pts), yet every INR portfolio stays ~1 pt more volatile. All US stocks carry the same dollar exposure. |
| 4 | **Whether the rupee helps depends on what caused the crisis** | Oil shock (rupee weakens): equal-weight loss −2.8% (USD) → −0.9% (INR), a *cushion*. US-centred sell-off with a weak dollar: −11.0% → −13.7%, a *double hit*. |
| 5 | **Real returns have fat tails** | Worst day (4 Apr 2025, tariff crash): −6.58% = 5.6 standard deviations; a normal model expects such a day about once every ~331,000 years. 7 days fell beyond −3σ vs ~1 expected. The normal Monte Carlo understates 99% ES by ~31% (3.12% vs 4.53%). |
| 6 | **"Optimal" weights are unstable** | Max-Sharpe weights from the first half of the data: JPM 67% / NVDA 33%. From the second half: AAPL 46% / XOM 41%. The optimiser chases past winners. |
| 7 | **Historical VaR depends on its window** | 95% VaR estimated on the first half was breached on only 2.9% of second-half days (expected 5%), because the first half contained the April 2025 crash. |

---

## Features

| Tab | What it shows |
|---|---|
| **Overview** | Total and annualised return, volatility, Sharpe ratio, max drawdown, each compared with the other investor; growth chart (USD vs INR); drawdown chart |
| **Risk** | One-day historical VaR and Expected Shortfall at 95% and 99%, in % and in money; return histogram with VaR/ES marked |
| **Diversification** | Correlation heatmap (5 stocks + USD/INR); volatility removed by diversification; *"Does the rupee cushion bad days?"* test |
| **Simulation** | 10,000-day multivariate-normal Monte Carlo vs history; VaR/ES comparison; fat-tail test |
| **Optimisation** | Efficient frontier with the user's portfolio marked; minimum-volatility and maximum-Sharpe portfolios; stability check |
| **Stress tests** | Three hypothetical one-day shocks (each with a rupee move) plus a replay of the worst real day; impact for both investors and in money |

**Controls:** investor (USD / INR), editable risk-free rate, portfolio value, five weight sliders (rescaled to 100%), and one-click presets: *Equal*, *Min vol*, *Max Sharpe*.

---

## Data

- **Stocks:** AAPL (consumer tech), MSFT (software/cloud), NVDA (semiconductors), JPM (banking), XOM (energy)
- **Period:** 1 Dec 2023 – 30 Nov 2026 (751 trading days), fixed dates for reproducibility
- **Source:** Yahoo Finance via `yfinance`, daily adjusted closes (`auto_adjust=True`, so splits and dividends are included)
- **Exchange rate:** USD/INR (`USDINR=X`), aligned to stock trading dates; 1 missing date forward-filled
- **Data cleaning (documented in `data.py` and `NOTES.md`):**
  - 26 Aug 2026: one-day FX spike that reversed the next day, removed automatically
  - 13–14 Apr 2026: Yahoo values (~94.5–94.9) inconsistent with the reported close (~93.4), replaced by interpolation
- Cleaned data is saved to `stock_prices.csv` and `fx_usdinr.csv`, so the app never needs to re-download.

---

## Methodology

| Measure | Definition / convention |
|---|---|
| Daily return | r = P<sub>t</sub> / P<sub>t−1</sub> − 1 |
| INR return | (1 + USD return) × (1 + USD/INR change) − 1 |
| Portfolio return | Weighted sum of asset returns (long-only, weights sum to 1, daily rebalancing) |
| Annualised return | Mean daily return × 252 (arithmetic) |
| Annualised volatility | Std. dev. of daily returns × √252 |
| Sharpe ratio | (Annualised return − risk-free rate) ÷ annualised volatility. Risk-free: 4.5% (US 3-month T-bill) and 6.0% (India 91-day T-bill), approximate averages over the period; editable in the app |
| Max drawdown | Largest peak-to-trough fall in the cumulative wealth index |
| Historical VaR | −(1 − α) quantile of daily portfolio returns, reported as a positive one-day loss |
| Expected Shortfall | −mean of returns at or below the VaR cutoff |
| Monte Carlo | 10,000 one-day draws from a multivariate normal with the historical mean vector and covariance matrix of the 5 stocks + USD/INR (seed 42) |
| Optimisation | SciPy SLSQP; min volatility, max Sharpe, and an efficient frontier of 40 target returns; long-only, fully invested |
| Stress tests | Portfolio impact = weighted sum of hypothetical stock shocks; INR impact adds the scenario's USD/INR move |

---

## Validation

`tests.py` runs **26 automated checks** in one command:

```bash
python tests.py
```

- **Data:** no missing values, matching stock/FX dates, no infinite returns
- **Portfolio:** weights validated; a 100% single-stock portfolio reproduces that stock; zero-return edge case; √252 scaling; INR conversion identity
- **Risk:** VaR/ES are positive losses, ES ≥ VaR; Monte Carlo gives 10,000 reproducible outcomes
- **Optimisation:** weights within bounds and summing to 1; min-vol beats 3,000 random feasible portfolios
- **Stress tests:** impact matches a hand-calculated weighted sum
- **Dashboard (Streamlit `AppTest`):** the app's displayed numbers match the backend for USD and INR; switching investor and changing weights update the outputs; invalid input is handled; presets load the correct weights; random portfolios and extreme settings render without errors

Each analysis script (`portfolio.py`, `risk.py`, `optimization.py` and so on) also prints its own hand-calculation checks when run directly.

---

## How to run

```bash
git clone https://github.com/prishasureka/risk-analytics-dashboard.git
cd risk-analytics-dashboard
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

The app opens at http://localhost:8501. To re-download the data, run `python data.py`.

---

## Project structure

```
risk-analytics-dashboard/
├── app.py              # Streamlit dashboard (inputs and display only)
├── data.py             # Download, clean, validate and save prices + USD/INR
├── portfolio.py        # Returns, INR conversion, performance metrics, drawdown
├── correlation.py      # Correlation, diversification, rupee worst-day test
├── risk.py             # Historical VaR/ES, split-sample test, Monte Carlo engine
├── simulation.py       # Monte Carlo analysis and fat-tail test
├── optimization.py     # Min-vol, max-Sharpe, efficient frontier, stability check
├── stress.py           # Hypothetical scenarios and real-day replay
├── visualizations.py   # Reusable Plotly charts
├── tests.py            # 26 automated checks (backend + dashboard)
├── check_moves.py      # Data-quality helper: inspect the largest daily moves
├── stock_prices.csv    # Cleaned adjusted prices
├── fx_usdinr.csv       # Cleaned USD/INR rates
├── NOTES.md            # Day-by-day development log, predictions and findings
├── requirements.txt
└── images/             # Screenshots
```

---

## Assumptions and limitations

- **Sample dependence:** all estimates come from one three-year window, which includes the April 2025 tariff crash and the November 2026 NVDA leadership shock.
- **Daily returns are not independent or identically distributed:** volatility and correlations change over time and tend to rise in crises.
- **The normal Monte Carlo understates extreme losses** (see finding 5). It is an illustration, not a forecast.
- **Optimisation is sensitive to estimated returns:** small changes in inputs or window produce very different weights (see finding 6).
- **VaR is not a maximum loss;** 99% figures rest on only about 8 tail observations.
- **Stress scenarios are hypothetical** judgement calls, not calibrated predictions.
- **Risk-free rates** are approximate period averages; the INR view ignores conversion costs, taxes and remittance limits.
- **Daily rebalancing** to fixed weights is assumed, with no transaction costs.

---

## Screenshots

| Risk | Optimisation |
|---|---|
| ![Risk tab](images/risk.png) | ![Optimisation tab](images/optimization.png) |

---

## Technology

Python · pandas · NumPy · SciPy · yfinance · Plotly · Streamlit

---

*Built by Prisha Sureka as an independent learning project. Educational only, not investment advice.*
