"""Download, check, clean and save daily prices: 5 US stocks (USD) + USD/INR rate."""
import numpy as np
import pandas as pd
import yfinance as yf

TICKERS = ["AAPL", "MSFT", "NVDA", "JPM", "XOM"]
FX_TICKER = "USDINR=X"      # INR per 1 USD
START = "2023-12-01"        # fixed dates = reproducible results
END = "2026-12-01"          # yfinance treats END as exclusive
PRICE_FILE = "stock_prices.csv"
FX_FILE = "fx_usdinr.csv"
BAD_FX_DATES = ["2026-04-13", "2026-04-14"]   # Yahoo values (~94.5-94.9) inconsistent with reported close (~93.4)


def download_prices(tickers=TICKERS, start=START, end=END):
    """Adjusted daily closing prices for the stocks, in USD."""
    data = yf.download(tickers, start=start, end=end, interval="1d",
                       auto_adjust=True, progress=False)
    if data.empty:
        raise ValueError("Stock download returned no data - check connection or retry.")
    prices = data["Close"]
    missing = [t for t in tickers if t not in prices.columns or prices[t].isna().all()]
    if missing:
        raise ValueError(f"No data for: {missing}")
    return prices[tickers]


def download_fx(ticker=FX_TICKER, start=START, end=END):
    """Daily USD/INR exchange rate."""
    data = yf.download(ticker, start=start, end=end, interval="1d",
                       auto_adjust=True, progress=False)
    if data.empty:
        raise ValueError(f"No FX data for {ticker}")
    return data["Close"].squeeze().rename("USDINR")


def check_table(obj, name):
    """Basic quality checks for a DataFrame or Series."""
    df = obj.to_frame() if isinstance(obj, pd.Series) else obj
    print(f"\n--- {name} ---")
    print("Shape (rows, cols):", df.shape)
    print("Date range:", df.index.min().date(), "to", df.index.max().date())
    print("Columns:", list(df.columns))
    print("Chronological:", df.index.is_monotonic_increasing)
    print("Duplicate dates:", int(df.index.duplicated().sum()))
    print("Missing values:\n", df.isna().sum())
    print("Non-positive values:", int((df <= 0).sum().sum()))


def clean_prices(prices):
    prices = prices.sort_index()
    prices = prices[~prices.index.duplicated(keep="first")]
    before = len(prices)
    prices = prices.dropna()
    print(f"Stocks: dropped {before - len(prices)} rows with missing values")
    return prices


def align_fx(fx, dates):
    """Match FX to stock trading dates; fill gaps with the last known rate."""
    fx = fx.sort_index()
    fx = fx[~fx.index.duplicated(keep="first")].dropna()
    n_unmatched = int((~dates.isin(fx.index)).sum())
    aligned = fx.reindex(dates, method="ffill")
    print(f"FX: {n_unmatched} stock dates had no exact FX quote and were forward-filled")
    if aligned.isna().any():
        raise ValueError("FX still has gaps after aligning - check the start date.")
    return aligned


def remove_fx_spikes(fx, threshold=0.015):
    """Treat one-day spikes that immediately reverse as bad data, then fill with the previous rate."""
    ret = fx.pct_change()
    spike = (ret.abs() > threshold) & (ret.shift(-1).abs() > threshold) & (ret * ret.shift(-1) < 0)  # big move, then big opposite move next day
    print(f"FX: removed {int(spike.sum())} one-day spike(s) on {list(fx.index[spike].date)}")
    return fx.mask(spike).ffill()                     # blank out the spike day(s), use the previous day's rate

def fix_bad_fx_dates(fx, bad_dates=BAD_FX_DATES):
    """Replace specific dates known to be wrong by drawing a straight line between the good days either side."""
    bad = fx.index.isin(pd.to_datetime(bad_dates))   # True on the listed dates
    print(f"FX: replaced {int(bad.sum())} known-bad date(s) by interpolation: {bad_dates}")
    return fx.mask(bad).interpolate()                # blank them, then fill the gap in a straight line

def save_table(obj, path):
    obj.to_csv(path)


def load_table(path):
    return pd.read_csv(path, index_col=0, parse_dates=True)


if __name__ == "__main__":
    raw = download_prices()
    check_table(raw, "Stocks (raw)")
    prices = clean_prices(raw)
    save_table(prices, PRICE_FILE)

    fx_raw = download_fx()
    check_table(fx_raw, "USD/INR (raw)")
    fx = fix_bad_fx_dates(remove_fx_spikes(align_fx(fx_raw, prices.index)))
    save_table(fx, FX_FILE)

    p = load_table(PRICE_FILE)
    f = load_table(FX_FILE)
    stock_ret = p.pct_change().dropna()
    fx_ret = f.pct_change().dropna()

    print("\n--- Sanity checks ---")
    print("Same dates in both files:", p.index.equals(f.index))
    print("Infinite returns:", int(np.isinf(stock_ret).sum().sum() + np.isinf(fx_ret).sum().sum()))
    print("Largest daily stock move:\n", stock_ret.abs().max().round(3))
    print("Largest daily FX move:", round(float(fx_ret.abs().max().iloc[0]), 4))
    print("USD/INR range:", round(float(f.min().iloc[0]), 2), "to", round(float(f.max().iloc[0]), 2))

    fx_change = f.iloc[-1, 0] / f.iloc[0, 0] - 1
    print(f"\nUSD/INR change over the period: {fx_change:.2%}")
    print("Positive = USD strengthened (helped Indian investors); negative = it hurt them.")
