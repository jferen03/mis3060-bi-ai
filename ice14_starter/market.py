"""Final Trades data layer (MIS3060 Week 14).

2025 CNBC Halftime Report "Final Trades" picks + daily prices -> long-term returns on $1,000 per
mention vs SPY, a holding-period curve, and a "follow the picks" portfolio over time.
"""
from pathlib import Path
import os
import pandas as pd

DATA_DIR = Path(os.environ.get("FT_DATA_DIR", Path(__file__).parent / "data"))
TRADES_FILE = "final_trades_2025.csv"     # instructor-provided: episode_date, guest, ticker, company
SNAPSHOT_FILE = "prices_snapshot.csv"     # built by build_market_snapshot.py: date, ticker, close
BENCH = "SPY"
STAKE = 1_000.0
PRICE_START = "2024-12-31"                # prices are needed from just before the first 2025 episode

# Holding periods in trading days (about 21 trading days per month)
HORIZONS = {
    "3 months (63 trading days)": 63,
    "6 months (126 trading days)": 126,
    "12 months (252 trading days)": 252,
    "To latest close": None,
}
CURVE_DAYS = (63, 126, 189, 252)          # 3, 6, 9 and 12 months


def load_trades(data_dir: Path = DATA_DIR) -> pd.DataFrame:
    t = pd.read_csv(Path(data_dir) / TRADES_FILE, parse_dates=["episode_date"])
    t["ticker"] = t["ticker"].str.strip().str.upper()
    t["mention_id"] = range(1, len(t) + 1)
    return t


def load_snapshot(data_dir: Path = DATA_DIR) -> pd.DataFrame:
    p = pd.read_csv(Path(data_dir) / SNAPSHOT_FILE, parse_dates=["date"])
    return p[["date", "ticker", "close"]]


def download_prices(tickers, start, end) -> pd.DataFrame:
    """Live adjusted closes from Yahoo Finance via yfinance, in long format. Raises on failure."""
    import logging
    import yfinance as yf
    logging.getLogger("yfinance").setLevel(logging.CRITICAL)      # silence per-ticker error spam
    tickers = sorted(set(tickers))
    raw = yf.download(tickers, start=start, end=end, auto_adjust=True, progress=False)
    close = raw["Close"] if isinstance(raw.columns, pd.MultiIndex) else raw[["Close"]].rename(columns={"Close": tickers[0]})
    long = close.reset_index().melt(id_vars="Date", var_name="ticker", value_name="close").dropna()
    long = long.rename(columns={"Date": "date"})
    if long.empty:
        raise RuntimeError("yfinance returned no data")
    return long


def get_prices(tickers, start, end, live: bool = False, data_dir: Path = DATA_DIR):
    """Try live data if asked; fall back to the committed snapshot. Returns (prices, source).
    Live is used only if every ticker that is in the snapshot also came back live."""
    snap = load_snapshot(data_dir)
    snap = snap[snap["ticker"].isin(set(tickers))]
    if live:
        try:
            live_prices = download_prices(tickers, start, end)
            if set(snap["ticker"]) <= set(live_prices["ticker"]):
                return live_prices, "live (Yahoo Finance)"
        except Exception:
            pass
    return snap, "snapshot CSV"


def price_table(prices: pd.DataFrame) -> pd.DataFrame:
    """Prices pivoted wide: one row per trading day, one column per ticker."""
    return prices.pivot_table(index="date", columns="ticker", values="close").sort_index()


def mention_returns(trades: pd.DataFrame, prices: pd.DataFrame, horizon_days) -> pd.DataFrame:
    """TODO (ICE 14 Task 3, with Claude): one row per mention with mention_id, episode_date, guest, ticker,
    company, entry_date, exit_date, trading_days, return, spy_return, excess, pnl ($1,000 stake) and beat_spy.
    Entry = close on the episode date or the next trading day; exit = horizon_days trading days later,
    or the latest close when horizon_days is None. SPY over the same two dates is the benchmark.
    Skip mentions whose holding period has not been reached yet or whose prices are missing."""
    wide = price_table(prices)
    dates = wide.index
    rows = []
    for _, m in trades.iterrows():
        t = m["ticker"]
        if t not in wide.columns or BENCH not in wide.columns:
            continue                                         # no prices at all for this ticker (e.g. BLD, SNV)

        # Entry: first trading day on or after the episode date
        entry_pos = dates.searchsorted(m["episode_date"])
        if entry_pos >= len(dates):
            continue
        entry_px = wide[t].iloc[entry_pos]
        spy_entry = wide[BENCH].iloc[entry_pos]
        if pd.isna(entry_px) or pd.isna(spy_entry):
            continue                                         # no real price on the entry day

        # Exit: horizon_days trading days later, or the ticker's latest close
        if horizon_days is None:
            exit_pos = dates.get_loc(wide[t].last_valid_index())
        else:
            exit_pos = entry_pos + horizon_days
            if exit_pos >= len(dates):
                continue                                     # holding period not reached yet
        exit_px = wide[t].iloc[exit_pos]
        spy_exit = wide[BENCH].iloc[exit_pos]
        if pd.isna(exit_px) or pd.isna(spy_exit):
            continue                                         # price missing on the exit day

        ret = exit_px / entry_px - 1
        spy_ret = spy_exit / spy_entry - 1
        rows.append({
            "mention_id": m["mention_id"], "episode_date": m["episode_date"], "guest": m["guest"],
            "ticker": t, "company": m["company"],
            "entry_date": dates[entry_pos], "exit_date": dates[exit_pos],
            "trading_days": exit_pos - entry_pos,
            "return": ret, "spy_return": spy_ret, "excess": ret - spy_ret,
            "pnl": STAKE * ret, "beat_spy": ret > spy_ret,
        })
    cols = ["mention_id", "episode_date", "guest", "ticker", "company", "entry_date", "exit_date",
            "trading_days", "return", "spy_return", "excess", "pnl", "beat_spy"]
    return pd.DataFrame(rows, columns=cols)


def summary(r: pd.DataFrame) -> dict:
    """TODO (Task 3): dictionary with mentions, avg_return, avg_spy_return, avg_excess,
    hit_rate (share that beat SPY) and pnl (sum). Handle an empty table."""
    if r.empty:
        return {"mentions": 0, "avg_return": None, "avg_spy_return": None,
                "avg_excess": None, "hit_rate": None, "pnl": 0.0}
    return {
        "mentions": len(r),
        "avg_return": r["return"].mean(),
        "avg_spy_return": r["spy_return"].mean(),
        "avg_excess": r["excess"].mean(),
        "hit_rate": r["beat_spy"].mean(),                    # True counts as 1, so the mean = share that beat SPY
        "pnl": r["pnl"].sum(),
    }


def holding_curve(trades: pd.DataFrame, prices: pd.DataFrame, days=CURVE_DAYS) -> pd.DataFrame:
    """TODO (Task 4): average return, SPY return, excess and hit rate after each holding period in
    `days` (3, 6, 9, 12 months), using the SAME mentions at every point: only those that have reached the
    longest period. One row per period with months, trading_days and the summary() values."""
    # Step 1: find the mentions that have reached the LONGEST holding period
    longest = mention_returns(trades, prices, max(days))
    keep_ids = set(longest["mention_id"])

    # Step 2: measure every holding period using only those same mentions
    rows = []
    for d in days:
        r = mention_returns(trades, prices, d)
        r = r[r["mention_id"].isin(keep_ids)]
        rows.append({"months": round(d / 21), "trading_days": d, **summary(r)})
    return pd.DataFrame(rows)


def portfolio_curve(trades: pd.DataFrame, prices: pd.DataFrame) -> pd.DataFrame:
    """TODO (Task 4): 'follow the picks'. $1,000 invested in every mention at its entry close and never
    sold, vs the same dollars put into SPY on the same dates. One row per trading day from the first
    entry: date, invested, picks_value, spy_value. An entry needs a real price that day; a ticker that
    stops trading later is carried at its last price."""
    # Entries: reuse mention_returns() "to latest close" - it already finds each entry date
    # and skips mentions with no real price on that day
    entries = mention_returns(trades, prices, None)
    if entries.empty:
        return pd.DataFrame(columns=["date", "invested", "picks_value", "spy_value"])

    wide = price_table(prices)
    filled = wide.ffill()                                    # a ticker that stops trading keeps its last price
    entries["entry_px"] = [wide.at[d, t] for d, t in zip(entries["entry_date"], entries["ticker"])]
    entries["spy_px"] = [wide.at[d, BENCH] for d in entries["entry_date"]]
    entries["shares"] = STAKE / entries["entry_px"]          # shares bought with $1,000
    entries["spy_shares"] = STAKE / entries["spy_px"]        # SPY shares bought with the same $1,000

    # Shares held of each ticker on each day = running total of shares bought up to that day
    bought = entries.pivot_table(index="entry_date", columns="ticker", values="shares", aggfunc="sum")
    held = bought.reindex(wide.index).fillna(0).cumsum()
    picks_value = (held * filled[held.columns]).sum(axis=1)

    spy_held = entries.groupby("entry_date")["spy_shares"].sum().reindex(wide.index).fillna(0).cumsum()
    spy_value = spy_held * filled[BENCH]
    invested = entries.groupby("entry_date").size().reindex(wide.index).fillna(0).cumsum() * STAKE

    out = pd.DataFrame({"date": wide.index, "invested": invested.values,
                        "picks_value": picks_value.values, "spy_value": spy_value.values})
    return out[out["date"] >= entries["entry_date"].min()].reset_index(drop=True)
