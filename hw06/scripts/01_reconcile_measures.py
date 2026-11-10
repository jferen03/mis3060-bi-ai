"""
HW6 Part B - Reconcile every Power BI measure to an independent pandas calculation.

Usage (from the hw06/ folder):
    python scripts/01_reconcile_measures.py                 # reconcile
    python scripts/01_reconcile_measures.py --pandas-only   # just print the pandas values
    python scripts/01_reconcile_measures.py --make-dax      # write powerbi/export_values.dax

Inputs
    Wildcat Capital Clean CSVs  (looked up in hw06/data/ then hw06/; "(2)"-style suffixes are fine)
    reports/powerbi_values.csv  (measure, slice, value) - exported from DAX query view
Output
    reports/measure_reconciliation.csv
        measure, slice, powerbi_value, pandas_value, abs_diff, match

The pandas side NEVER reads anything from Power BI: every number is rebuilt from the CSVs
using the same filter-context rules the DAX measures follow.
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
DATE_MIN, DATE_MAX = pd.Timestamp("2020-01-01"), pd.Timestamp("2024-12-31")  # dim_date range
TIERS = ["Retail", "HNW", "UHNW"]


# --------------------------------------------------------------------------- data
def find_csv(stem: str) -> Path:
    """Exact name first (data/dim_client.csv), then download-style names (dim_client (2).csv)."""
    for folder in (HW_DIR / "data", HW_DIR):
        exact = folder / f"{stem}.csv"
        if exact.exists():
            return exact
        hits = sorted(folder.glob(f"{stem} (*).csv"))
        if hits:
            if len(hits) > 1:
                print(f"WARNING: several {stem} files in {folder}; using {hits[0].name}")
            return hits[0]
    sys.exit(f"Could not find {stem}.csv in {HW_DIR/'data'} or {HW_DIR}")


def load():
    client = pd.read_csv(find_csv("dim_client"))[["client_id", "client_tier"]]
    snap = pd.read_csv(find_csv("fact_portfolio_snapshot"), parse_dates=["snapshot_date"])
    fees = pd.read_csv(find_csv("fact_fees"), parse_dates=["fee_date"])
    txns = pd.read_csv(find_csv("fact_transactions"), parse_dates=["txn_date"])
    # dim_client filters every fact table through client_id
    snap = snap.merge(client, on="client_id", how="left")
    fees = fees.merge(client, on="client_id", how="left")
    txns = txns.merge(client, on="client_id", how="left")
    return snap, fees, txns


# --------------------------------------------------------------------------- filter context
@dataclass(frozen=True)
class Ctx:
    """A filter context: a date range on dim_date[date] plus an optional client tier."""
    label: str
    start: pd.Timestamp
    end: pd.Timestamp
    tier: str | None = None

    def shift(self, years: int = 0, months: int = 0) -> "Ctx":
        # SAMEPERIODLASTYEAR / DATEADD shift the dates, then keep only dates that exist in dim_date
        off = pd.DateOffset(years=years, months=months)
        s, e = max(self.start + off, DATE_MIN), min(self.end + off, DATE_MAX)
        return Ctx(self.label, s, e, self.tier)


def rows(df, datecol, ctx: Ctx):
    m = (df[datecol] >= ctx.start) & (df[datecol] <= ctx.end)
    if ctx.tier:
        m &= df["client_tier"] == ctx.tier
    return df[m]


class Model:
    def __init__(self, snap, fees, txns):
        self.snap, self.fees, self.txns = snap, fees, txns

    # helpers ---------------------------------------------------------------
    def _snap(self, c):
        return rows(self.snap, "snapshot_date", c)

    def _last(self, c):
        """Rows at LASTNONBLANK(dim_date[date], SUM(aum)) - the last snapshot in the context."""
        s = self._snap(c)
        return s[s.snapshot_date == s.snapshot_date.max()] if len(s) else s

    # measures --------------------------------------------------------------
    # DAX: SUM over no rows is BLANK (not 0), and BLANK propagates through DIVIDE -> mirror with NaN
    def total_fees(self, c):
        return _sum(rows(self.fees, "fee_date", c).amount)

    def net_flows(self, c):
        t = rows(self.txns, "txn_date", c)
        dep, wd = _sum(t.loc[t.txn_type == "Deposit", "amount"]), _sum(t.loc[t.txn_type == "Withdrawal", "amount"])
        if pd.isna(dep) and pd.isna(wd):
            return np.nan
        return np.nan_to_num(dep) - np.nan_to_num(wd)   # BLANK - x = -x in DAX

    def aum_naive(self, c):
        return _sum(self._snap(c).aum)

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

    def ending_aum_pm(self, c):
        pm = c.shift(months=-1)
        return self.ending_aum(pm) if pm.start <= pm.end else np.nan

    def aum_mom(self, c):
        pm = self.ending_aum_pm(c)
        return _div(self.ending_aum(c) - pm, pm)

    def avg_monthly_aum(self, c):
        s = self._snap(c)
        return _div(s.aum.sum(), s.snapshot_date.nunique())

    def fee_yield_bps(self, c):
        return _div(self.total_fees(c) * 12 * 10000, self.aum_naive(c))

    def organic_growth(self, c):
        return _div(self.net_flows(c), self.ending_aum_ly(c))

    def weighted_alpha(self, c):
        s = self._last(c)                      # last date found BEFORE excluding suspects
        s = s[s.is_return_suspect != 1]
        s = s[s.active_alpha_ytd.notna()]
        return _div((s.aum * s.active_alpha_ytd).sum(), s.aum.sum())

    def alpha_signal(self, c):
        a = self.weighted_alpha(c)
        if pd.isna(a):
            return ""
        return "Outperforming" if a >= 0.02 else "Lagging" if a <= -0.02 else "In line"

    def top10_share(self, c):
        s = self._last(c)
        if not len(s):
            return np.nan
        by_client = s.groupby("client_id").aum.sum()
        top = by_client.nlargest(10, keep="all")   # DAX TOPN keeps ties at the 10th place
        return _div(top.sum(), self.ending_aum(c))


def _sum(series):
    return series.sum() if len(series) else np.nan


def _div(a, b):
    return np.nan if (pd.isna(a) or pd.isna(b) or b == 0) else a / b


# measure name -> (method, kind)   kind sets the tolerance
MEASURES = {
    "AUM (naive SUM)":     ("aum_naive", "currency"),
    "Total Fees":          ("total_fees", "currency"),
    "Net Flows":           ("net_flows", "currency"),
    "Ending AUM":          ("ending_aum", "currency"),
    "Ending Clients":      ("ending_clients", "currency"),   # whole number; 0.01 tolerance
    "Avg AUM per Client":  ("avg_aum_per_client", "currency"),
    "Ending AUM LY":       ("ending_aum_ly", "currency"),
    "AUM YoY %":           ("aum_yoy", "ratio"),
    "Ending AUM PM":       ("ending_aum_pm", "currency"),
    "AUM MoM %":           ("aum_mom", "ratio"),
    "Avg Monthly AUM":     ("avg_monthly_aum", "currency"),
    "Fee Yield (bps)":     ("fee_yield_bps", "ratio"),
    "Organic Growth Rate": ("organic_growth", "ratio"),
    "AUM-Weighted Alpha":  ("weighted_alpha", "ratio"),
    "Alpha Signal":        ("alpha_signal", "text"),
    "Top 10 Client Share": ("top10_share", "ratio"),
}
TOL = {"currency": 0.01, "ratio": 0.0001}


# --------------------------------------------------------------------------- required slices
def year_ctx(y, tier=None):
    label = f"{y}" if tier is None else f"{y} | {tier}"
    return Ctx(label, pd.Timestamp(f"{y}-01-01"), pd.Timestamp(f"{y}-12-31"), tier)


def checks():
    """(measure, ctx) pairs required by the assignment."""
    total = Ctx("Total", DATE_MIN, DATE_MAX)
    out = [(m, total) for m in MEASURES]                                             # every measure, grand total
    by_year = ["Ending AUM", "Ending AUM LY", "AUM YoY %", "Avg Monthly AUM", "Fee Yield (bps)",
               "Organic Growth Rate", "AUM-Weighted Alpha", "Alpha Signal", "AUM (naive SUM)"]  # 1, 4, 6-10
    out += [(m, year_ctx(y)) for y in range(2020, 2025) for m in by_year]
    by_tier = ["Ending AUM", "Avg AUM per Client", "Ending AUM LY", "AUM YoY %", "Fee Yield (bps)",
               "Organic Growth Rate", "AUM-Weighted Alpha", "Alpha Signal", "Top 10 Client Share"]  # 1, 3, 4, 7-11
    out += [(m, year_ctx(2024, t)) for t in TIERS for m in by_tier]
    dec24 = Ctx("2024-12", pd.Timestamp("2024-12-01"), pd.Timestamp("2024-12-31"))
    out += [(m, dec24) for m in ["Ending AUM", "Ending AUM PM", "AUM MoM %"]]       # 5, Dec 2024
    return out


def pandas_values(model: Model) -> pd.DataFrame:
    recs = []
    for m, c in checks():
        v = getattr(model, MEASURES[m][0])(c)
        recs.append({"measure": m, "slice": c.label, "pandas_value": v})
    return pd.DataFrame(recs)


# --------------------------------------------------------------------------- DAX export query
def dax_filter(c: Ctx) -> str:
    if c.label == "Total":
        return ""
    if c.label == "2024-12":
        return ", dim_date[year] = 2024, dim_date[month] = 12"
    f = f", dim_date[year] = {c.start.year}"
    if c.tier:
        f += f', dim_client[client_tier] = "{c.tier}"'
    return f


def make_dax() -> str:
    lines = []
    for m, c in checks():
        expr = f"CALCULATE ( [{m}]{dax_filter(c)} )"
        val = expr if MEASURES[m][1] == "text" else f'FORMAT ( {expr}, "0.0000000000" )'
        lines.append(f'    ROW ( "measure", "{m}", "slice", "{c.label}", "value", {val} )')
    return ("// HW6 - export every reconciliation value. Paste into DAX query view, Run,\n"
            "// then Copy the result grid into reports/powerbi_values.csv (keep the header row).\n"
            "EVALUATE\nUNION (\n" + ",\n".join(lines) + "\n)\n")


# --------------------------------------------------------------------------- reconcile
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
        if r.src != "both":                      # only in pandas, or only in the export
            pval, diff, ok = raw, np.nan, False
        elif kind == "text":
            pval, diff, ok = raw, np.nan, raw == r.pandas_value
        else:
            pval = to_num(raw)
            if pval is None:                    # unparseable Power BI value
                pval, diff, ok = raw, np.nan, False
            elif pd.isna(pval) and pd.isna(r.pandas_value):
                diff, ok = 0.0, True            # BLANK in both tools (row present in the export)
            else:
                diff = abs(pval - r.pandas_value)
                ok = not pd.isna(diff) and diff <= TOL[kind]
        out.append({"measure": r.measure, "slice": r.slice, "powerbi_value": pval,
                    "pandas_value": r.pandas_value, "abs_diff": diff, "match": bool(ok)})
    return pd.DataFrame(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pandas-only", action="store_true")
    ap.add_argument("--make-dax", action="store_true")
    a = ap.parse_args()

    if a.make_dax:
        p = HW_DIR / "powerbi" / "export_values.dax"
        p.parent.mkdir(exist_ok=True)
        p.write_text(make_dax(), encoding="utf-8")
        print(f"Wrote {p} ({len(checks())} rows)")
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
    rec.to_csv(REPORTS / "measure_reconciliation.csv", index=False)
    n_ok = int(rec.match.sum())
    print(f"{len(rec)} rows, {n_ok} match, {len(rec) - n_ok} mismatch -> reports/measure_reconciliation.csv")
    if n_ok < len(rec):
        print(rec[~rec.match].to_string(index=False))
        sys.exit(1)                              # non-zero exit so a hook/CI run fails


if __name__ == "__main__":
    main()
