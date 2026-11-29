"""
HW7 Part A5 - Build data/growth_extract.csv for prototyping the flows-vs-market split.

Usage (from the hw07/ folder):
    python scripts/00_make_extract.py

Inputs   The same Wildcat Capital Clean CSVs that hw06/scripts/01_reconcile_measures.py reads.
         All four files must come from ONE folder: hw07/data/ if it holds all of them, else
         ../hw06/data/. Nothing is read from Power BI.
Output   data/growth_extract.csv
         Grain: one row per year x client_tier x region (5 x 3 x 5 = 75 rows)

Columns
    year, client_tier, region      keys
    ending_aum      BALANCE  sum of aum on the December snapshot of that year
    ending_aum_ly   BALANCE  the same balance one year earlier (blank for the first year)
    net_flows       FLOW     Deposits - Withdrawals summed over the calendar year (= [Net Flows])
    market_change   FLOW     ending_aum - ending_aum_ly - net_flows (blank for the first year)

Model rules mirrored
    * Region comes from fact_portfolio_snapshot[advisor_id] / fact_transactions[advisor_id]
      -> dim_advisor[region], the same relationships as the Power BI model.
    * Tier comes from fact[client_id] -> dim_client[client_tier].
    * Ending AUM = LASTNONBLANK date in the slice; the script checks that date is in December.

Every check stops the script with a message (sys.exit), so none disappear under python -O.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HW_DIR = Path(__file__).resolve().parents[1]
SOURCE_DIRS = [HW_DIR / "data", HW_DIR.parent / "hw06" / "data"]
HW6_RECON = HW_DIR.parent / "hw06" / "reports" / "measure_reconciliation.csv"
OUT = HW_DIR / "data" / "growth_extract.csv"
STEMS = ["dim_client", "dim_advisor", "fact_portfolio_snapshot", "fact_transactions"]
KEYS = ["year", "client_tier", "region"]
TXN_TYPES = {"Buy", "Sell", "Dividend", "Deposit", "Withdrawal", "Advisory Fee"}
TOL = 0.01


def fail(msg: str) -> None:
    sys.exit(f"CHECK FAILED: {msg}")


# --------------------------------------------------------------------------- load
def source_dir() -> Path:
    """Use one folder for every input, so a stray CSV can't mix two data versions."""
    for folder in SOURCE_DIRS:
        if all((folder / f"{s}.csv").exists() for s in STEMS):
            return folder
    fail(f"no folder holds all of {STEMS}: looked in {[str(d) for d in SOURCE_DIRS]}")


def load():
    src = source_dir()
    print(f"Source folder: {src}")
    for s in STEMS:
        print(f"  {s}.csv")

    client = pd.read_csv(src / "dim_client.csv", usecols=["client_id", "client_tier"])
    advisor = pd.read_csv(src / "dim_advisor.csv", usecols=["advisor_id", "region"])
    snap = pd.read_csv(src / "fact_portfolio_snapshot.csv",
                       usecols=["client_id", "advisor_id", "snapshot_date", "aum"],
                       parse_dates=["snapshot_date"])
    txns = pd.read_csv(src / "fact_transactions.csv",
                       usecols=["client_id", "advisor_id", "txn_date", "txn_type", "amount"],
                       parse_dates=["txn_date"])

    validate_raw(client, advisor, snap, txns)

    def attach(fact, name):
        out = (fact.merge(client, on="client_id", how="left", validate="many_to_one")
                   .merge(advisor, on="advisor_id", how="left", validate="many_to_one"))
        missing = out[["client_tier", "region"]].isna().any(axis=1).sum()
        if missing:
            # In Power BI these rows would land in a (Blank) tier/region; stop instead of hiding them
            fail(f"{name}: {missing} rows have no matching client tier or advisor region")
        return out

    return attach(snap, "fact_portfolio_snapshot"), attach(txns, "fact_transactions")


def validate_raw(client, advisor, snap, txns) -> None:
    """Checks on the raw inputs, before any joins (Claude Code finding 3)."""
    for name, df, key in (("dim_client", client, "client_id"), ("dim_advisor", advisor, "advisor_id")):
        if df[key].isna().any() or df[key].duplicated().any():
            fail(f"{name}[{key}] has nulls or duplicates - the relationship would break")
    if client.client_tier.isna().any() or advisor.region.isna().any():
        fail("dim_client[client_tier] or dim_advisor[region] has nulls")

    # snapshots: one row per client per date, no null or non-positive AUM, no null keys/dates
    if snap[["client_id", "advisor_id", "snapshot_date", "aum"]].isna().any().any():
        fail("fact_portfolio_snapshot has null keys, dates or aum")
    if (snap.aum <= 0).any():
        fail("fact_portfolio_snapshot has non-positive aum")
    if snap.duplicated(["client_id", "snapshot_date"]).any():
        fail("fact_portfolio_snapshot has duplicate client/date rows")

    # transactions: known types (exact spelling), no nulls, positive amounts (sign comes from type)
    if txns[["client_id", "advisor_id", "txn_date", "txn_type", "amount"]].isna().any().any():
        fail("fact_transactions has null keys, dates, types or amounts")
    bad_types = set(txns.txn_type.unique()) - TXN_TYPES
    if bad_types:
        fail(f"fact_transactions has unexpected txn_type values: {sorted(bad_types)}")
    flows = txns[txns.txn_type.isin(["Deposit", "Withdrawal"])]
    if (flows.amount <= 0).any():
        fail("Deposit/Withdrawal amounts must be positive (the sign comes from txn_type)")


# --------------------------------------------------------------------------- build
def build(snap: pd.DataFrame, txns: pd.DataFrame) -> pd.DataFrame:
    snap = snap.assign(year=snap.snapshot_date.dt.year)
    txns = txns.assign(year=txns.txn_date.dt.year)

    # ---- BALANCE: AUM on the last snapshot in each slice (LASTNONBLANK), which must be December
    last_dt = snap.groupby(KEYS).snapshot_date.transform("max")
    at_last = snap[snap.snapshot_date == last_dt]
    not_dec = at_last.loc[at_last.snapshot_date.dt.month != 12, KEYS].drop_duplicates()
    if len(not_dec):
        fail(f"these slices have no December snapshot:\n{not_dec.to_string(index=False)}")
    ending = at_last.groupby(KEYS, as_index=False).aum.sum().rename(columns={"aum": "ending_aum"})

    # ---- FLOW: Deposits - Withdrawals over the calendar year (same as the [Net Flows] measure)
    signed = txns[txns.txn_type.isin(["Deposit", "Withdrawal"])].copy()
    signed["flow"] = np.where(signed.txn_type == "Deposit", signed.amount, -signed.amount)
    flows = signed.groupby(KEYS, as_index=False).flow.sum().rename(columns={"flow": "net_flows"})

    # ---- full 75-row grid so no slice silently disappears
    years = range(int(snap.year.min()), int(snap.year.max()) + 1)
    grid = pd.MultiIndex.from_product(
        [years, sorted(snap.client_tier.unique()), sorted(snap.region.unique())], names=KEYS
    ).to_frame(index=False)

    df = grid.merge(ending, on=KEYS, how="left").merge(flows, on=KEYS, how="left")

    # ---- every raw flow must land in the grid (Claude Code finding 4)
    if abs(df.net_flows.sum() - signed.flow.sum()) > TOL:
        lost = signed.merge(grid, on=KEYS, how="left", indicator=True)
        lost = lost[lost._merge == "left_only"]
        fail(f"{len(lost)} Deposit/Withdrawal rows fall outside the year x tier x region grid "
             f"(net {lost.flow.sum():,.2f})")

    # ---- prior-year balance: same tier x region, year - 1 (SAMEPERIODLASTYEAR)
    ly = ending.assign(year=ending.year + 1).rename(columns={"ending_aum": "ending_aum_ly"})
    df = df.merge(ly, on=KEYS, how="left")

    df["market_change"] = df.ending_aum - df.ending_aum_ly - df.net_flows  # NaN in the first year
    df = df[KEYS + ["ending_aum", "ending_aum_ly", "net_flows", "market_change"]]
    return df.sort_values(KEYS).reset_index(drop=True)


# --------------------------------------------------------------------------- checks
def check(df: pd.DataFrame, snap: pd.DataFrame) -> None:
    first = df.year.min()
    if len(df) != 75 or df.duplicated(KEYS).any():
        fail(f"expected 75 unique year x tier x region rows, got {len(df)}")
    if not df.loc[df.year == first, ["ending_aum_ly", "market_change"]].isna().all().all():
        fail(f"{first} rows should have blank ending_aum_ly and market_change")
    if df.loc[df.year > first, ["ending_aum", "ending_aum_ly", "net_flows"]].isna().any().any():
        fail("a later-year slice is missing ending_aum, ending_aum_ly or net_flows")

    # slices add back up to the firm's last (December) snapshot each year - any day in December
    for y, grp in df.groupby("year"):
        yr = snap[snap.snapshot_date.dt.year == y]
        firm = yr.loc[yr.snapshot_date == yr.snapshot_date.max(), "aum"].sum()
        if abs(grp.ending_aum.sum() - firm) > TOL:
            fail(f"{y}: slices sum to {grp.ending_aum.sum():,.2f}, firm December AUM is {firm:,.2f}")

    # independent cross-check against HW6's reconciled pandas values (Claude Code finding 3)
    if not HW6_RECON.exists():
        print(f"WARNING: {HW6_RECON} not found - skipped the HW6 cross-check")
        return
    hw6 = pd.read_csv(HW6_RECON, dtype={"slice": str})
    hw6 = pd.to_numeric(hw6.set_index(["measure", "slice"]).pandas_value, errors="coerce")
    expected = {f"Ending AUM|{y}": df.loc[df.year == y, "ending_aum"].sum() for y in df.year.unique()}
    for tier, v in df[df.year == 2024].groupby("client_tier").ending_aum.sum().items():
        expected[f"Ending AUM|2024 | {tier}"] = v
    expected["Net Flows|Total"] = df.net_flows.sum()
    for key, mine in expected.items():
        m, s = key.split("|", 1)
        theirs = hw6.get((m, str(s)))
        if theirs is None:
            fail(f"HW6 reconciliation has no row for {m} / {s}")
        if abs(mine - theirs) > TOL:
            fail(f"{m} / {s}: extract {mine:,.2f} vs HW6 {theirs:,.2f}")
    print(f"HW6 cross-check: {len(expected)} values match measure_reconciliation.csv")


def main():
    snap, txns = load()
    df = build(snap, txns)
    check(df, snap)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False, float_format="%.2f")
    print(f"Wrote {OUT.relative_to(HW_DIR)} ({len(df)} rows)")

    y = df.year.max()
    firm = df[df.year == y][["ending_aum", "ending_aum_ly", "net_flows", "market_change"]].sum()
    print(f"\nFirm {y}: Ending AUM {firm.ending_aum:,.2f} | LY {firm.ending_aum_ly:,.2f} | "
          f"Net Flows {firm.net_flows:,.2f} | Market Change {firm.market_change:,.2f}")


if __name__ == "__main__":
    main()
