"""Wildcat Capital data layer: load the clean CSVs and build the aggregated tables the app uses.

No Streamlit code here. streamlit_app.py wraps these functions in @st.cache_data, so the raw
facts are read once per session and pages only ever see the small aggregated tables.
"""
from pathlib import Path

import numpy as np
import pandas as pd

# data.py sits in hw08/wildcat/, so go up one folder to hw08/ before adding data/wildcat
DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "wildcat"

TABLES = ["dim_advisor", "dim_client", "dim_benchmark",
          "fact_portfolio_snapshot", "fact_fees", "fact_transactions"]
DATE_COLS = {"fact_portfolio_snapshot": ["snapshot_date"], "fact_fees": ["fee_date"],
             "fact_transactions": ["txn_date"]}
TIER_ORDER = ["Retail", "HNW", "UHNW"]


def load_tables(data_dir: Path = DATA_DIR) -> dict:
    """Read the six Wildcat Capital Clean CSVs into a dict of DataFrames keyed by table name."""
    data_dir = Path(data_dir)
    out = {}
    for name in TABLES:
        path = data_dir / f"{name}.csv"
        if not path.exists():
            raise FileNotFoundError(f"Missing {path}. Copy the Clean CSVs into {data_dir}.")
        out[name] = pd.read_csv(path, parse_dates=DATE_COLS.get(name, []))
    a = out["dim_advisor"]
    a["advisor_name"] = a["first_name"] + " " + a["last_name"]
    c = out["dim_client"]
    c["client_name"] = c["first_name"] + " " + c["last_name"]
    return out


def _add_tier_region(fact: pd.DataFrame, t: dict) -> pd.DataFrame:
    """Tier comes through client_id; region comes through the fact row's own advisor_id (as in HW7)."""
    tier = t["dim_client"][["client_id", "client_tier"]]
    region = t["dim_advisor"][["advisor_id", "region"]]
    return (fact.merge(tier, on="client_id", how="left", validate="many_to_one")
                .merge(region, on="advisor_id", how="left", validate="many_to_one"))


def build_monthly(t: dict) -> pd.DataFrame:
    """Month x client tier x advisor table (4,500 rows): AUM and clients (balances), fees and flows (flows), alpha parts."""
    keys = ["month", "client_tier", "advisor_id"]

    # --- balances: AUM and client count at each month-end snapshot
    s = _add_tier_region(t["fact_portfolio_snapshot"], t)
    s["month"] = s["snapshot_date"].dt.to_period("M").dt.to_timestamp()
    ok = (s["is_return_suspect"] == 0) & s["active_alpha_ytd"].notna()      # suspect returns excluded from alpha
    s["alpha_num"] = np.where(ok, s["aum"] * s["active_alpha_ytd"], 0.0)
    s["alpha_den"] = np.where(ok, s["aum"], 0.0)
    snap = s.groupby(keys).agg(aum=("aum", "sum"), clients=("client_id", "nunique"),
                               alpha_num=("alpha_num", "sum"), alpha_den=("alpha_den", "sum"))

    # --- flows: fees (with the billed AUM basis for the effective fee rate)
    f = _add_tier_region(t["fact_fees"], t)
    f["month"] = f["fee_date"].dt.to_period("M").dt.to_timestamp()
    fees = f.groupby(keys).agg(fees=("amount", "sum"), fee_aum_basis=("aum_basis", "sum"))

    # --- flows: deposits and withdrawals only (Advisory Fee, Buy, Sell, Dividend are NOT net flows)
    x = _add_tier_region(t["fact_transactions"], t)
    x = x[x["txn_type"].isin(["Deposit", "Withdrawal"])].copy()
    x["month"] = x["txn_date"].dt.to_period("M").dt.to_timestamp()
    flows = (x.pivot_table(index=keys, columns="txn_type", values="amount", aggfunc="sum")
               .rename(columns={"Deposit": "deposits", "Withdrawal": "withdrawals"}))

    # --- full grid so every month x tier x advisor exists (60 x 3 x 25 = 4,500)
    months = pd.date_range(s["month"].min(), s["month"].max(), freq="MS")   # from the data, not hard-coded
    grid = pd.MultiIndex.from_product([months, TIER_ORDER, sorted(t["dim_advisor"]["advisor_id"])], names=keys)
    m = pd.concat([snap, fees, flows], axis=1).reindex(grid).fillna(0.0).reset_index()
    m["net_flows"] = m["deposits"] - m["withdrawals"]
    m["clients"] = m["clients"].astype(int)

    adv = t["dim_advisor"][["advisor_id", "advisor_name", "region"]]
    m = m.merge(adv, on="advisor_id", how="left")
    m["year"] = m["month"].dt.year
    cols = ["month", "year", "client_tier", "advisor_id", "advisor_name", "region", "aum", "clients",
            "fees", "fee_aum_basis", "deposits", "withdrawals", "net_flows", "alpha_num", "alpha_den"]
    return m[cols]


def client_snapshots(t: dict) -> pd.DataFrame:
    """Client-month rows with name, tier, risk profile, advisor, region and benchmark name, for the Client Explorer."""
    s = t["fact_portfolio_snapshot"].copy()
    s["month"] = s["snapshot_date"].dt.to_period("M").dt.to_timestamp()
    c = t["dim_client"][["client_id", "client_name", "client_tier", "risk_profile", "state", "client_since"]]
    a = t["dim_advisor"][["advisor_id", "advisor_name", "region"]]
    b = t["dim_benchmark"][["benchmark_id", "name"]].rename(columns={"name": "benchmark"})
    out = (s.merge(c, on="client_id", how="left", validate="many_to_one")
             .merge(a, on="advisor_id", how="left", validate="many_to_one")
             .merge(b, on="benchmark_id", how="left", validate="many_to_one"))
    cols = ["client_id", "client_name", "client_tier", "risk_profile", "state", "client_since",
            "advisor_id", "advisor_name", "region", "benchmark", "month", "year", "aum",
            "return_ytd", "benchmark_return_ytd", "active_alpha_ytd", "is_return_suspect"]
    return out[cols]
