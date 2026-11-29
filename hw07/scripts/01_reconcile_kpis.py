"""
HW7 Part D - Reconcile every HW7 KPI in Power BI to an independent pandas calculation,
then check data/growth_extract.csv against the reconciliation.

Extends hw06/scripts/01_reconcile_measures.py (same filter-context model, same output
columns, same tolerances). Adds a region dimension (fact[advisor_id] -> dim_advisor[region])
and the HW7 measure [Market Change].

Usage (from the hw07/ folder):
    python scripts/01_reconcile_kpis.py --make-dax      # writes reports/export_values.dax
    #   -> Power BI: DAX query view -> paste reports/export_values.dax -> Run -> Copy the grid
    #   -> save as reports/powerbi_values.csv (header: measure,slice,value)
    python scripts/01_reconcile_kpis.py --pandas-only   # print the pandas values
    python scripts/01_reconcile_kpis.py                 # reconcile + extract check

Inputs
    Wildcat Capital Clean CSVs - all from ONE folder: hw07/data/ if it holds all of them, else ../hw06/data/
    reports/powerbi_values.csv   (measure, slice, value) - exported from DAX query view
    data/growth_extract.csv      (from scripts/00_make_extract.py) - for the extract check
Outputs
    reports/kpi_reconciliation.csv   measure, slice, powerbi_value, pandas_value, abs_diff, match
    reports/sum_check.csv            tiers and regions each add up to the firm, in both tools
    reports/extract_check.csv        measure, slice, extract_value, pandas_value, powerbi_value, abs_diff, match

What is reconciled (all for 2024)
    Page 1 cards, firm level : Ending AUM, AUM YoY %, Net Flows, Market Change, Organic Growth Rate
                               (+ Ending AUM LY, the base of the YoY and the split)
    Flows/market split       : Ending AUM, Ending AUM LY, Net Flows, Market Change for each tier and each region
    Page 2 cards, one tier   : Ending AUM, Ending Clients, Avg AUM per Client, Fee Yield (bps),
                               AUM-Weighted Alpha, Alpha Signal for PAGE2_TIER
    Extra (from the Claude Code review): Retail alpha + signal (tests the suspect-return filter),
                               and 2020 Market Change, which must be BLANK (tests the DAX guard)

The pandas side NEVER reads anything from Power BI: every number is rebuilt from the CSVs.
"""
from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

HW_DIR = Path(__file__).resolve().parents[1]
REPORTS = HW_DIR / "reports"
SOURCE_DIRS = [HW_DIR / "data", HW_DIR.parent / "hw06" / "data"]
STEMS = ["dim_client", "dim_advisor", "fact_portfolio_snapshot", "fact_fees", "fact_transactions"]
EXTRACT = HW_DIR / "data" / "growth_extract.csv"

DATE_MIN, DATE_MAX = pd.Timestamp("2020-01-01"), pd.Timestamp("2024-12-31")  # dim_date range
YEAR = 2024
TIERS = ["HNW", "Retail", "UHNW"]
REGIONS = ["Mid-Atlantic", "Midwest", "Northeast", "Southeast", "West"]
PAGE2_TIER = "UHNW"          # the tier whose Page 2 cards are reconciled
ALPHA_TIER = "Retail"        # extra alpha/signal check: Retail has suspect returns on 2024-12-01 (UHNW has none)
FIRST_YEAR = 2020            # [Market Change] must be BLANK here (no prior year) - tests the DAX guard
TXN_TYPES = {"Buy", "Sell", "Dividend", "Deposit", "Withdrawal", "Advisory Fee"}


# --------------------------------------------------------------------------- data
def source_dir() -> Path:
    for folder in SOURCE_DIRS:
        if all((folder / f"{s}.csv").exists() for s in STEMS):
            return folder
    sys.exit(f"No folder holds all of {STEMS}: looked in {[str(d) for d in SOURCE_DIRS]}")


def load():
    src = source_dir()
    print(f"Source folder: {src}")
    client = pd.read_csv(src / "dim_client.csv")[["client_id", "client_tier"]]
    advisor = pd.read_csv(src / "dim_advisor.csv")[["advisor_id", "region"]]
    for name, df, key in (("dim_client", client, "client_id"), ("dim_advisor", advisor, "advisor_id")):
        if df[key].duplicated().any():
            sys.exit(f"{name}[{key}] is not unique")
    snap = pd.read_csv(src / "fact_portfolio_snapshot.csv", parse_dates=["snapshot_date"])
    fees = pd.read_csv(src / "fact_fees.csv", parse_dates=["fee_date"])
    txns = pd.read_csv(src / "fact_transactions.csv", parse_dates=["txn_date"])
    validate_raw(snap, fees, txns)

    # Same relationships as the model: tier through client_id, region through each fact's advisor_id
    def attach(fact, name):
        out = (fact.merge(client, on="client_id", how="left", validate="many_to_one")
                   .merge(advisor, on="advisor_id", how="left", validate="many_to_one"))
        if out[["client_tier", "region"]].isna().any().any():
            sys.exit(f"{name}: rows with no matching tier or region (they'd be (Blank) in Power BI)")
        return out

    snap = attach(snap, "snapshot")
    validate_lists(snap)
    return snap, attach(fees, "fees"), attach(txns, "transactions")


def validate_raw(snap, fees, txns) -> None:
    """Same input checks as 00_make_extract.py (Claude Code finding 11)."""
    if snap[["client_id", "advisor_id", "snapshot_date", "aum"]].isna().any().any() or (snap.aum <= 0).any():
        sys.exit("fact_portfolio_snapshot has null keys/dates/aum or non-positive aum")
    if snap.duplicated(["client_id", "snapshot_date"]).any():
        sys.exit("fact_portfolio_snapshot has duplicate client/date rows")
    if fees[["client_id", "advisor_id", "fee_date", "amount"]].isna().any().any() or fees.fee_id.duplicated().any():
        sys.exit("fact_fees has null keys/dates/amounts or duplicate fee_id")
    if txns[["client_id", "advisor_id", "txn_date", "txn_type", "amount"]].isna().any().any() or txns.txn_id.duplicated().any():
        sys.exit("fact_transactions has null keys/dates/types/amounts or duplicate txn_id")
    bad = set(txns.txn_type.unique()) - TXN_TYPES
    if bad:
        sys.exit(f"fact_transactions has unexpected txn_type values: {sorted(bad)}")
    if (txns.loc[txns.txn_type.isin(["Deposit", "Withdrawal"]), "amount"] <= 0).any():
        sys.exit("Deposit/Withdrawal amounts must be positive (the sign comes from txn_type)")


def validate_lists(snap) -> None:
    """The hardcoded tier/region lists must equal the data (Claude Code finding 2)."""
    for col, listed in (("client_tier", TIERS), ("region", REGIONS)):
        found = sorted(snap[col].unique())
        if found != sorted(listed):
            sys.exit(f"{col} values in the data {found} differ from the script's list {sorted(listed)}")


# --------------------------------------------------------------------------- filter context
@dataclass(frozen=True)
class Ctx:
    """A filter context: a date range on dim_date[date] plus an optional tier and region."""
    label: str
    start: pd.Timestamp
    end: pd.Timestamp
    tier: str | None = None
    region: str | None = None

    def shift(self, years: int = 0) -> "Ctx":
        # SAMEPERIODLASTYEAR shifts the dates, then keeps only dates that exist in dim_date
        off = pd.DateOffset(years=years)
        s, e = max(self.start + off, DATE_MIN), min(self.end + off, DATE_MAX)
        return Ctx(self.label, s, e, self.tier, self.region)


def rows(df, datecol, c: Ctx):
    m = (df[datecol] >= c.start) & (df[datecol] <= c.end)
    if c.tier:
        m &= df["client_tier"] == c.tier
    if c.region:
        m &= df["region"] == c.region
    return df[m]


def _sum(series):
    return series.sum() if len(series) else np.nan      # DAX SUM over no rows is BLANK


def _div(a, b):
    return np.nan if (pd.isna(a) or pd.isna(b) or b == 0) else a / b


class Model:
    def __init__(self, snap, fees, txns):
        self.snap, self.fees, self.txns = snap, fees, txns

    def _last(self, c):
        """Rows at LASTNONBLANK(dim_date[date], SUM(aum)) - the last snapshot in the context."""
        s = rows(self.snap, "snapshot_date", c)
        return s[s.snapshot_date == s.snapshot_date.max()] if len(s) else s

    def total_fees(self, c):
        return _sum(rows(self.fees, "fee_date", c).amount)

    def net_flows(self, c):
        t = rows(self.txns, "txn_date", c)
        dep = _sum(t.loc[t.txn_type == "Deposit", "amount"])
        wd = _sum(t.loc[t.txn_type == "Withdrawal", "amount"])
        if pd.isna(dep) and pd.isna(wd):
            return np.nan
        return np.nan_to_num(dep) - np.nan_to_num(wd)

    def ending_aum(self, c):
        s = self._last(c)
        return s.aum.sum() if len(s) else np.nan

    def ending_clients(self, c):
        s = self._last(c)
        return float(s.client_id.nunique()) if len(s) else np.nan

    def avg_aum_per_client(self, c):
        return _div(self.ending_aum(c), self.ending_clients(c))

    def ending_aum_ly(self, c):
        ly = c.shift(years=-1)
        return self.ending_aum(ly) if ly.start <= ly.end else np.nan

    def aum_yoy(self, c):
        ly = self.ending_aum_ly(c)
        return _div(self.ending_aum(c) - ly, ly)

    def market_change(self, c):
        # [Market Change] = IF(ISBLANK([Ending AUM LY]), BLANK(), [Ending AUM] - [Ending AUM LY] - [Net Flows])
        ly = self.ending_aum_ly(c)
        if pd.isna(ly):
            return np.nan
        return self.ending_aum(c) - ly - np.nan_to_num(self.net_flows(c))

    def fee_yield_bps(self, c):
        return _div(self.total_fees(c) * 12 * 10000, _sum(rows(self.snap, "snapshot_date", c).aum))

    def organic_growth(self, c):
        return _div(self.net_flows(c), self.ending_aum_ly(c))

    def weighted_alpha(self, c):
        s = self._last(c)
        s = s[(s.is_return_suspect != 1) & s.active_alpha_ytd.notna()]
        return _div((s.aum * s.active_alpha_ytd).sum(), s.aum.sum())

    def alpha_signal(self, c):
        a = self.weighted_alpha(c)
        if pd.isna(a):
            return ""
        return "Outperforming" if a >= 0.02 else "Lagging" if a <= -0.02 else "In line"


# measure name -> (method, kind)   kind sets the tolerance (same as Assignment 6)
MEASURES = {
    "Ending AUM":          ("ending_aum", "currency"),
    "Ending AUM LY":       ("ending_aum_ly", "currency"),
    "AUM YoY %":           ("aum_yoy", "ratio"),
    "Net Flows":           ("net_flows", "currency"),
    "Market Change":       ("market_change", "currency"),
    "Organic Growth Rate": ("organic_growth", "ratio"),
    "Ending Clients":      ("ending_clients", "currency"),   # whole number; 0.01 tolerance
    "Avg AUM per Client":  ("avg_aum_per_client", "currency"),
    "Fee Yield (bps)":     ("fee_yield_bps", "ratio"),
    "AUM-Weighted Alpha":  ("weighted_alpha", "ratio"),
    "Alpha Signal":        ("alpha_signal", "text"),
}
TOL = {"currency": 0.01, "ratio": 0.0001}
SPLIT = ["Ending AUM", "Ending AUM LY", "Net Flows", "Market Change"]


# --------------------------------------------------------------------------- required slices
def ctx(tier=None, region=None, year=YEAR):
    label = f"{year}" + (f" | {tier}" if tier else "") + (f" | {region}" if region else "")
    return Ctx(label, pd.Timestamp(f"{year}-01-01"), pd.Timestamp(f"{year}-12-31"), tier, region)


def checks():
    firm = ["Ending AUM", "Ending AUM LY", "AUM YoY %", "Net Flows", "Market Change", "Organic Growth Rate"]
    out = [(m, ctx()) for m in firm]                                            # Page 1 cards
    out += [(m, ctx(tier=t)) for t in TIERS for m in SPLIT]                     # split by tier
    out += [(m, ctx(region=r)) for r in REGIONS for m in SPLIT]                 # split by region
    page2 = ["Ending Clients", "Avg AUM per Client", "Fee Yield (bps)", "AUM-Weighted Alpha", "Alpha Signal"]
    out += [(m, ctx(tier=PAGE2_TIER)) for m in page2]                           # Page 2 cards (Ending AUM is already in the split)
    out += [(m, ctx(tier=ALPHA_TIER)) for m in ["AUM-Weighted Alpha", "Alpha Signal"]]  # tests the suspect filter
    out += [("Market Change", ctx(year=FIRST_YEAR))]                            # must be BLANK: tests the guard
    return out


# The only rows allowed to be BLANK (in both tools). Any other blank is a failure (finding 2).
EXPECTED_BLANK = {("Market Change", f"{FIRST_YEAR}")}


def pandas_values(model: Model) -> pd.DataFrame:
    return pd.DataFrame([{"measure": m, "slice": c.label, "pandas_value": getattr(model, MEASURES[m][0])(c)}
                         for m, c in checks()])


# --------------------------------------------------------------------------- DAX export query
def dax_filter(c: Ctx) -> str:
    f = f", dim_date[year] = {c.start.year}"
    if c.tier:
        f += f', dim_client[client_tier] = "{c.tier}"'
    if c.region:
        f += f', dim_advisor[region] = "{c.region}"'
    return f


def make_dax() -> str:
    lines = []
    for m, c in checks():
        expr = f"CALCULATE ( [{m}]{dax_filter(c)} )"
        val = expr if MEASURES[m][1] == "text" else f'FORMAT ( {expr}, "0.0000000000" )'
        lines.append(f'    ROW ( "measure", "{m}", "slice", "{c.label}", "value", {val} )')
    return ("// HW7 - export every reconciliation value. Paste into DAX query view, Run,\n"
            "// then Copy the result grid into reports/powerbi_values.csv (keep the header row).\n"
            "EVALUATE\nUNION (\n" + ",\n".join(lines) + "\n)\n")


# --------------------------------------------------------------------------- reconcile (unchanged from HW6)
def to_num(x):
    """'' -> NaN (a genuine BLANK); unparseable text -> None (always a mismatch)."""
    s = str(x).strip().replace(",", "")
    if s == "":
        return np.nan
    try:
        return float(s)
    except ValueError:
        return None


def reconcile(pv: pd.DataFrame, pbi: pd.DataFrame) -> pd.DataFrame:
    pbi = pbi.rename(columns=lambda s: s.strip().strip("[]").lower())
    pbi["measure"], pbi["slice"] = pbi.measure.str.strip(), pbi["slice"].astype(str).str.strip()
    pbi["value"] = pbi["value"].fillna("").astype(str)
    dupes = pbi[pbi.duplicated(["measure", "slice"], keep=False)]
    if len(dupes):
        sys.exit(f"Duplicate rows in powerbi_values.csv:\n{dupes.to_string(index=False)}")
    # outer merge: a row missing from the export, or an extra one, can never pass silently
    df = pv.merge(pbi.rename(columns={"value": "powerbi_value"}), on=["measure", "slice"],
                  how="outer", indicator="src")
    out = []
    for r in df.itertuples():
        kind = MEASURES.get(r.measure, (None, "unknown"))[1]
        raw = "" if pd.isna(r.powerbi_value) else r.powerbi_value.strip()
        if r.src != "both":
            pval, diff, ok = raw, np.nan, False
        elif kind == "text":
            pval, diff, ok = raw, np.nan, raw == r.pandas_value
        else:
            pval = to_num(raw)
            if pval is None:
                pval, diff, ok = raw, np.nan, False
            elif pd.isna(pval) and pd.isna(r.pandas_value):
                diff, ok = 0.0, (r.measure, r.slice) in EXPECTED_BLANK     # blank only where expected
            elif (r.measure, r.slice) in EXPECTED_BLANK:
                diff, ok = np.nan, False                                     # must be blank in both tools
            else:
                diff = abs(pval - r.pandas_value)
                ok = not pd.isna(diff) and diff <= TOL[kind]
        out.append({"measure": r.measure, "slice": r.slice, "powerbi_value": pval,
                    "pandas_value": r.pandas_value, "abs_diff": diff, "match": bool(ok)})
    return pd.DataFrame(out)


def sum_check(rec: pd.DataFrame) -> pd.DataFrame:
    """Tiers, and separately regions, must add up to the firm row - in pandas AND in Power BI."""
    r = rec.set_index(["measure", "slice"])
    out = []
    for m in SPLIT:
        firm = r.loc[(m, f"{YEAR}")]
        for dim, keys in (("tiers", TIERS), ("regions", REGIONS)):
            parts = [r.loc[(m, f"{YEAR} | {k}")] for k in keys]
            for side in ("pandas_value", "powerbi_value"):
                vals = [pd.to_numeric(p[side], errors="coerce") for p in parts]
                total, target = sum(vals), pd.to_numeric(firm[side], errors="coerce")
                diff = abs(total - target)
                out.append({"measure": m, "check": f"sum of {dim} = firm ({side.split('_')[0]})",
                            "sum_of_parts": total, "firm": target, "abs_diff": diff,
                            "match": bool(pd.notna(diff) and diff <= TOL["currency"])})
    return pd.DataFrame(out)


# --------------------------------------------------------------------------- Part D3: extract check
EXTRACT_COLS = {"ending_aum": "Ending AUM", "ending_aum_ly": "Ending AUM LY",
                "net_flows": "Net Flows", "market_change": "Market Change"}


def extract_check(rec: pd.DataFrame) -> pd.DataFrame:
    """Sum the 2024 extract rows to tier and to region; compare with the reconciliation rows."""
    if not EXTRACT.exists():
        sys.exit(f"Missing {EXTRACT}. Run scripts/00_make_extract.py first.")
    ex = pd.read_csv(EXTRACT)
    ex = ex[ex.year == YEAR]
    if ex.empty:
        sys.exit(f"{EXTRACT} has no {YEAR} rows. Re-run scripts/00_make_extract.py.")
    rec = rec.set_index(["measure", "slice"])
    out = []
    for dim in ("client_tier", "region"):
        for key, grp in ex.groupby(dim):
            label = f"{YEAR} | {key}"
            for col, m in EXTRACT_COLS.items():
                e = grp[col].sum()
                if (m, label) not in rec.index:
                    out.append({"measure": m, "slice": label, "extract_value": e, "pandas_value": np.nan,
                                "powerbi_value": np.nan, "abs_diff": np.nan, "match": False})
                    continue
                r = rec.loc[(m, label)]
                pbi = pd.to_numeric(r.powerbi_value, errors="coerce")
                pdv = pd.to_numeric(r.pandas_value, errors="coerce")
                # both values must exist: max() would silently ignore a NaN (Claude Code finding 1)
                if pd.isna(e) or pd.isna(pdv) or pd.isna(pbi):
                    diff, ok = np.nan, False
                else:
                    diff = max(abs(e - pdv), abs(e - pbi))
                    ok = diff <= TOL["currency"]
                out.append({"measure": m, "slice": label, "extract_value": e, "pandas_value": pdv,
                            "powerbi_value": pbi, "abs_diff": diff, "match": bool(ok)})
    expected = (len(TIERS) + len(REGIONS)) * len(EXTRACT_COLS)
    if len(out) != expected:
        sys.exit(f"Extract check built {len(out)} rows, expected {expected}")
    return pd.DataFrame(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pandas-only", action="store_true")
    ap.add_argument("--make-dax", action="store_true")
    a = ap.parse_args()

    if a.make_dax:
        REPORTS.mkdir(exist_ok=True)
        p = REPORTS / "export_values.dax"
        p.write_text(make_dax(), encoding="utf-8")
        print(f"Wrote {p.relative_to(HW_DIR)} ({len(checks())} rows)")
        return

    pv = pandas_values(Model(*load()))
    if a.pandas_only:
        with pd.option_context("display.max_rows", None, "display.float_format", "{:,.6f}".format):
            print(pv.to_string(index=False))
        return

    pbi_path = REPORTS / "powerbi_values.csv"
    if not pbi_path.exists():
        sys.exit(f"Missing {pbi_path}. Run --make-dax, run the query in Power BI, and save the result there.")
    rec = reconcile(pv, pd.read_csv(pbi_path, dtype=str, keep_default_na=False))
    REPORTS.mkdir(exist_ok=True)
    rec.to_csv(REPORTS / "kpi_reconciliation.csv", index=False)
    n_ok = int(rec.match.sum())
    print(f"Reconciliation: {len(rec)} rows, {n_ok} match, {len(rec) - n_ok} mismatch -> reports/kpi_reconciliation.csv")
    if n_ok < len(rec):
        print(rec[~rec.match].to_string(index=False))

    sc = sum_check(rec)
    sc.to_csv(REPORTS / "sum_check.csv", index=False)
    s_ok = int(sc.match.sum())
    print(f"Sum check:      {len(sc)} rows, {s_ok} match, {len(sc) - s_ok} mismatch -> reports/sum_check.csv")
    if s_ok < len(sc):
        print(sc[~sc.match].to_string(index=False))

    xc = extract_check(rec)
    xc.to_csv(REPORTS / "extract_check.csv", index=False)
    x_ok = int(xc.match.sum())
    print(f"Extract check:  {len(xc)} rows, {x_ok} match, {len(xc) - x_ok} mismatch -> reports/extract_check.csv")
    if x_ok < len(xc):
        print(xc[~xc.match].to_string(index=False))

    if n_ok < len(rec) or s_ok < len(sc) or x_ok < len(xc):
        sys.exit(1)


if __name__ == "__main__":
    main()
