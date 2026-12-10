import pandas as pd
from data import load_table, PRICE_FILE, FX_FILE

p = load_table(PRICE_FILE)                     # stock prices
f = load_table(FX_FILE)["USDINR"]              # exchange rate as a single column
r = p.pct_change()                             # daily stock returns
fr = f.pct_change()                            # daily FX returns

print("Date of each stock's biggest move:\n", r.abs().idxmax())

d = fr.abs().idxmax()                          # date of the biggest FX move
print("\nBiggest FX move on:", d.date(), f"({fr[d]:.2%})")
print(f.loc[d - pd.Timedelta(days=7): d + pd.Timedelta(days=7)])   # rates a week either side
