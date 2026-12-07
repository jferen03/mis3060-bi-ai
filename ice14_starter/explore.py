"""ICE 14 - quick look at the Final Trades data before building anything."""
from market import load_trades, load_snapshot

trades = load_trades()      # one row = one pick by one guest on one episode
prices = load_snapshot()    # one row = one ticker's close on one trading day

print("=== Final Trades (2025) ===")
print("Mentions:            ", len(trades))
print("Different tickers:   ", trades["ticker"].nunique())
print("Different analysts:  ", trades["guest"].nunique())
print("First episode date:  ", trades["episode_date"].min().date())
print("Last episode date:   ", trades["episode_date"].max().date())

print("\n=== Price snapshot ===")
print("First price date:    ", prices["date"].min().date())
print("Last price date:     ", prices["date"].max().date())

print("\n=== Top 5 most-mentioned tickers ===")
print(trades["ticker"].value_counts().head(5).to_string())

print("\n=== Top 5 analysts by number of mentions ===")
print(trades["guest"].value_counts().head(5).to_string())
