import matplotlib.pyplot as plt                          # plotting library
from data import load_table, PRICE_FILE, FX_FILE          # reuse your own functions

p = load_table(PRICE_FILE)                                # load stock prices
f = load_table(FX_FILE)                                   # load USD/INR

p.plot(title="Adjusted stock prices (USD)")               # one line per stock
f.plot(title="USD/INR exchange rate")                     # the exchange rate over time
plt.show()                                                # open the charts in windows
