# Risk Analytics Dashboard

**Research question:** Is a US stock portfolio riskier or safer for an Indian (INR) investor than for a US investor?

An Indian investor who buys US stocks has two sources of risk: the stock prices themselves, and the USD/INR exchange rate. This project measures how much the currency adds or takes away from that risk.

## Status

Work in progress. The data pipeline is done: daily prices are downloaded, checked, cleaned and saved. The risk analysis and dashboard are next.

## Data

| File | Contents |
|---|---|
| `stock_prices.csv` | Adjusted daily closing prices in USD for AAPL, MSFT, NVDA, JPM and XOM |
| `fx_usdinr.csv` | Daily USD/INR exchange rate (rupees per 1 US dollar), matched to the same trading days |

- **Source:** Yahoo Finance, via the [`yfinance`](https://github.com/ranaroussi/yfinance) library
- **Period:** 1 Dec 2023 to 30 Nov 2026 (751 trading days)
- **Stocks:** five large US companies from different sectors: technology (Apple, Microsoft, NVIDIA), banking (JPMorgan Chase) and energy (ExxonMobil)

### How the data is cleaned

`data.py` does the following:

1. Downloads adjusted closing prices for the stocks, so dividends and splits are accounted for, and downloads the USD/INR rate.
2. Checks each table for missing values, duplicate dates, wrong date order and non-positive prices.
3. Drops stock rows with missing prices.
4. Aligns the exchange rate to the stock trading days. When a trading day has no FX quote, it uses the most recent rate.
5. Saves both tables to CSV, reloads them and runs sanity checks on daily returns.

The start and end dates are fixed, so rerunning the script gives the same data.

## Getting started

Requires Python 3.13.

```bash
git clone https://github.com/prishasureka/risk-analytics-dashboard.git
cd risk-analytics-dashboard

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

To download the data again and rerun the checks:

```bash
python data.py
```

You don't have to do this, because the CSV files are already in the repo. To load them in your own code:

```python
from data import load_table

prices = load_table("stock_prices.csv")
fx = load_table("fx_usdinr.csv")
```

## Project files

```
data.py            Download, check, clean and save the data
stock_prices.csv   Stock prices (USD)
fx_usdinr.csv      USD/INR exchange rate
NOTES.md           Research question and progress log
requirements.txt   Python dependencies
```
