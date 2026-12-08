"""Wildcat Capital KPI functions: the HW6 measures (used in the HW7 report) rewritten in pandas.

Every function takes the monthly table from data.build_monthly(), already filtered, and returns a number.
Rules (same as ICE 13 / HW6):
  * AUM and clients are BALANCES: take the last month in the selection, never sum across months.
  * Fees and net flows are FLOWS: sum them.
  * Rates are recomputed from sums (numerator sum / denominator sum), never averaged.
  * Net flows = Deposits - Withdrawals only.
  * No data, or no prior year, gives NaN (like a BLANK in DAX), never 0.
No Streamlit code in this file, so it can be tested with pytest.
"""
import math

import numpy as np
import pandas as pd

ALPHA_OUTPERFORM = 0.02     # alpha >= +2.0% -> "Outperforming"
ALPHA_LAG = -0.02           # alpha <= -2.0% -> "Lagging"; anything between -> "In line"


# ---------------------------------------------------------------- helpers
def _div(a, b) -> float:
    """a / b, or NaN when either side is missing or b is zero (DAX DIVIDE)."""
    if a is None or b is None or pd.isna(a) or pd.isna(b) or b == 0:
        return np.nan
    return float(a) / float(b)


def last_month_rows(df: pd.DataFrame) -> pd.DataFrame:
    """Rows of the last month in the selection that has any AUM (DAX LASTNONBLANK on SUM(aum))."""
    if df.empty:
        return df
    by_month = df.groupby("month")["aum"].sum()
    held = by_month[by_month > 0]
    if held.empty:
        return df.iloc[0:0]
    return df[df["month"] == held.index.max()]


# ---------------------------------------------------------------- balances
def ending_aum(df: pd.DataFrame) -> float:
    """Ending AUM = sum of AUM in the last month of the selection (a balance, never summed across months)."""
    last = last_month_rows(df)
    return float(last["aum"].sum()) if not last.empty else np.nan


def ending_clients(df: pd.DataFrame) -> float:
    """Ending Clients = number of clients with a snapshot in the last month of the selection."""
    last = last_month_rows(df)
    return float(last["clients"].sum()) if not last.empty else np.nan


def avg_aum_per_client(df: pd.DataFrame) -> float:
    """Avg AUM per Client = Ending AUM / Ending Clients."""
    return _div(ending_aum(df), ending_clients(df))


# ---------------------------------------------------------------- flows
def total_fees(df: pd.DataFrame) -> float:
    """Total Fees = sum of fee amounts over every month in the selection (a flow)."""
    return float(df["fees"].sum()) if not df.empty else np.nan


def net_flows(df: pd.DataFrame) -> float:
    """Net Flows = Deposits - Withdrawals over the selection (fees, buys, sells, dividends excluded)."""
    return float(df["net_flows"].sum()) if not df.empty else np.nan


# ---------------------------------------------------------------- rates (from sums)
def effective_fee_rate_bps(df: pd.DataFrame) -> float:
    """Effective Fee Rate (bps) = Total Fees x 12 x 10,000 / sum of billed AUM basis (price on billed assets)."""
    if df.empty:
        return np.nan
    return _div(df["fees"].sum() * 12 * 10_000, df["fee_aum_basis"].sum())


def fee_yield_bps(df: pd.DataFrame) -> float:
    """Fee Yield (bps) = Total Fees x 12 x 10,000 / sum of monthly AUM (earned on all assets)."""
    if df.empty:
        return np.nan
    return _div(df["fees"].sum() * 12 * 10_000, df["aum"].sum())


def weighted_alpha(df: pd.DataFrame) -> float:
    """AUM-Weighted Alpha = alpha_num / alpha_den at the last month (suspect returns excluded in data.py)."""
    last = last_month_rows(df)
    if last.empty:
        return np.nan
    return _div(last["alpha_num"].sum(), last["alpha_den"].sum())


def alpha_signal(alpha: float) -> str:
    """Alpha Signal: 'Outperforming' if alpha >= +2%, 'Lagging' if <= -2%, else 'In line'; '' if no value."""
    if alpha is None or pd.isna(alpha):
        return ""
    if alpha >= ALPHA_OUTPERFORM:
        return "Outperforming"
    if alpha <= ALPHA_LAG:
        return "Lagging"
    return "In line"


# ---------------------------------------------------------------- growth split (HW7)
def growth_split(df: pd.DataFrame, year: int) -> dict:
    """Ending AUM, Ending AUM LY, AUM YoY %, Net Flows, Market Change = (AUM - AUM LY) - Net Flows, Organic Growth = Net Flows / AUM LY."""
    this = df[df["year"] == year]
    prior = df[df["year"] == year - 1]
    aum = ending_aum(this)
    aum_ly = ending_aum(prior)                       # NaN when there is no prior year (2020)
    flows = net_flows(this)
    change = aum - aum_ly if not (pd.isna(aum) or pd.isna(aum_ly)) else np.nan
    return {
        "ending_aum": aum,
        "ending_aum_ly": aum_ly,
        "aum_change": change,
        "aum_yoy": _div(change, aum_ly),
        "net_flows": flows,
        "market_change": change - flows if not pd.isna(change) else np.nan,
        "organic_growth": _div(flows, aum_ly),
    }


def split_by(df: pd.DataFrame, year: int, col: str) -> pd.DataFrame:
    """growth_split() for each value of col (e.g. client_tier or region): one row per segment."""
    rows = [{col: k, **growth_split(g, year)} for k, g in df.groupby(col)]
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- formatting
def money(x) -> str:
    """$1.23B / $45.6M / $7.8K / $950, sign first for negatives (-$1.2M), 'n/a' for missing values."""
    if x is None or (isinstance(x, float) and math.isnan(x)) or pd.isna(x):
        return "n/a"
    sign = "-" if x < 0 else ""
    v = abs(float(x))
    for size, unit in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if v >= size:
            return f"{sign}${v / size:,.2f}{unit}" if unit == "B" else f"{sign}${v / size:,.1f}{unit}"
    return f"{sign}${v:,.0f}"


def pct(x, signed: bool = False, digits: int = 1) -> str:
    """12.3% (or +12.3% when signed); 'n/a' for missing values."""
    if x is None or pd.isna(x):
        return "n/a"
    return f"{x:+.{digits}%}" if signed else f"{x:.{digits}%}"


def bps(x) -> str:
    """45.5 bps; 'n/a' for missing values."""
    return "n/a" if x is None or pd.isna(x) else f"{x:,.1f} bps"
