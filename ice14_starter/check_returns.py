"""ICE 14 - check the return functions in market.py."""
import pandas as pd
from market import (load_trades, get_prices, mention_returns, summary,
                    holding_curve, portfolio_curve, HORIZONS, BENCH, PRICE_START)

pd.set_option("display.width", 140)
pd.set_option("display.float_format", "{:,.4f}".format)

trades = load_trades()
tickers = list(trades["ticker"].unique()) + [BENCH]
prices, source = get_prices(tickers, PRICE_START, None)     # snapshot by default
print("Price source:", source)

# Task 3: one summary line per holding period
print("\n=== Task 3: summary by holding period ===")
rows = []
for label, days in HORIZONS.items():
    rows.append({"horizon": label, **summary(mention_returns(trades, prices, days))})
print(pd.DataFrame(rows).to_string(index=False))

# Task 4a: holding-period curve (same mentions at every point)
print("\n=== Task 4: holding_curve() ===")
print(holding_curve(trades, prices).to_string(index=False))

# Task 4b: follow-the-picks portfolio - first and last day
curve = portfolio_curve(trades, prices)
print("\n=== Task 4: portfolio_curve() first and last rows ===")
print(pd.concat([curve.head(1), curve.tail(1)]).to_string(index=False))
