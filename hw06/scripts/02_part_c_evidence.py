"""
HW6 Part C - pandas evidence for design questions (a)-(d).
Run from hw06/:  python scripts/02_part_c_evidence.py
Reads only the Wildcat Capital Clean CSVs (hw06/data/ or hw06/).
"""
import glob
import sys
from pathlib import Path

import pandas as pd

HW = Path(__file__).resolve().parents[1]


def csv(stem):
    for d in (HW / "data", HW):
        hits = sorted(glob.glob(str(d / f"{stem}*.csv")))
        if hits:
            return pd.read_csv(hits[0])
    sys.exit(f"missing {stem}*.csv")


client = csv("dim_client")
snap = csv("fact_portfolio_snapshot").merge(client[["client_id", "client_tier", "is_active"]])
snap["snapshot_date"] = pd.to_datetime(snap.snapshot_date)
fees = csv("fact_fees")
fees["fee_date"] = pd.to_datetime(fees.fee_date)
txns = csv("fact_transactions").merge(client[["client_id", "client_tier"]])
txns["txn_date"] = pd.to_datetime(txns.txn_date)
LAST = snap.snapshot_date.max()
wavg = lambda d: (d.aum * d.active_alpha_ytd).sum() / d.aum.sum()

print("=" * 70, "\n(a) Ending AUM vs SUMX(VALUES(client_id), [Ending AUM])")
ending = snap.loc[snap.snapshot_date == LAST, "aum"].sum()
own_last = snap.loc[snap.groupby("client_id").snapshot_date.idxmax()]
sumx = own_last.aum.sum()
gone = own_last[own_last.snapshot_date < LAST]
print(f"Ending AUM (firm last snapshot {LAST:%Y-%m-%d}): {ending:,.2f}")
print(f"SUMX over clients (each client's OWN last snapshot): {sumx:,.2f}")
print(f"Difference: {sumx - ending:,.2f}")
print(f"Clients whose last snapshot is before {LAST:%b %Y}: {len(gone)}  "
      f"(their last balances = {gone.aum.sum():,.2f}; is_active={gone.is_active.unique().tolist()})")
print("Year of last snapshot for those clients:", gone.snapshot_date.dt.year.value_counts().sort_index().to_dict())

print("=" * 70, "\n(b) 2024 Fee Yield vs Effective Fee Rate")
s24 = snap[snap.snapshot_date.dt.year == 2024].copy()
f24 = fees[fees.fee_date.dt.year == 2024].copy()
fee_yield = f24.amount.sum() * 12 * 1e4 / s24.aum.sum()
eff_rate = f24.amount.sum() * 12 * 1e4 / f24.aum_basis.sum()
print(f"Fee Yield (bps)      = fees*12*1e4 / SUM(snapshot aum) = {fee_yield:.2f}")
print(f"Effective Fee Rate   = fees*12*1e4 / SUM(fee aum_basis) = {eff_rate:.2f}")
print(f"(AUM-weighted bps_charged = {(f24.bps_charged * f24.aum_basis).sum() / f24.aum_basis.sum():.2f}; "
      f"simple AVERAGE(bps_charged) = {f24.bps_charged.mean():.2f})")
s24["key"] = list(zip(s24.client_id, s24.snapshot_date.dt.month))
f24["key"] = list(zip(f24.client_id, f24.fee_date.dt.month))
billed = s24.key.isin(set(f24.key))
print(f"2024 snapshot rows: {len(s24):,}   fee rows: {len(f24):,}")
print(f"Client-months with a balance but NO fee row: {(~billed).sum():,} "
      f"= {s24.loc[~billed, 'aum'].sum() / s24.aum.sum():.2%} of 2024 snapshot AUM")
m = f24.merge(s24[["key", "aum"]], on="key")
print(f"Where a fee row exists, aum_basis == snapshot aum on {(m.aum_basis.round(2) == m.aum.round(2)).mean():.1%} of rows")
print(f"Fee Yield on billed client-months only: "
      f"{f24.amount.sum() * 12 * 1e4 / s24.loc[billed, 'aum'].sum():.2f} bps  (= Effective Fee Rate)")
print("Unbilled share of AUM by tier:",
      (s24[~billed].groupby("client_tier").aum.sum() / s24.groupby("client_tier").aum.sum()).round(4).to_dict())
fees["y"] = fees.fee_date.dt.year
for y in range(2020, 2025):
    sy, fy = snap[snap.snapshot_date.dt.year == y], fees[fees.y == y]
    print(f"  {y}: unbilled client-months {len(sy) - len(fy):>5,}   Fee Yield {fy.amount.sum()*12e4/sy.aum.sum():6.2f}   "
          f"Eff. rate {fy.amount.sum()*12e4/fy.aum_basis.sum():6.2f}")

print("=" * 70, "\n(c) AUM-Weighted Alpha at the last snapshot")
L = snap[snap.snapshot_date == LAST]
ok = L[L.is_return_suspect != 1]
sus = L[L.is_return_suspect == 1]
print(f"Rows at {LAST:%Y-%m-%d}: {len(L)}  suspects: {len(sus)} ({sus.aum.sum() / L.aum.sum():.2%} of AUM)")
print(f"Weighted, suspects excluded (the measure): {wavg(ok):.4%}")
print(f"Simple mean, suspects excluded:            {ok.active_alpha_ytd.mean():.4%}")
print(f"Weighted, suspects INCLUDED:               {wavg(L):.4%}")
print(f"Simple mean, suspects INCLUDED:            {L.active_alpha_ytd.mean():.4%}")
print(f"Suspect alpha min/median/max: {sus.active_alpha_ytd.min():.2%} / "
      f"{sus.active_alpha_ytd.median():.2%} / {sus.active_alpha_ytd.max():.2%}")
s24ok = s24[s24.is_return_suspect != 1]
print(f"Wrong: weighting ALL 2024 months together: {wavg(s24ok):.4%}   "
      f"June 2024 alone: {wavg(s24ok[s24ok.snapshot_date.dt.month == 6]):.4%}")

print("=" * 70, "\n(d) 2024 Organic Growth vs AUM YoY by tier")
dec23 = pd.Timestamp("2023-12-01")
t24 = txns[(txns.txn_date.dt.year == 2024) & txns.txn_type.isin(["Deposit", "Withdrawal"])]
rows = []
for tier in ["Retail", "HNW", "UHNW", None]:
    sel = (lambda d: d if tier is None else d[d.client_tier == tier])
    e, ly = sel(L).aum.sum(), sel(snap[snap.snapshot_date == dec23]).aum.sum()
    t = sel(t24)
    dep, wd = t[t.txn_type == "Deposit"].amount.sum(), t[t.txn_type == "Withdrawal"].amount.sum()
    rows.append({"tier": tier or "Firm", "AUM Dec23": ly, "AUM Dec24": e, "Deposits": dep, "Withdrawals": wd,
                 "Net Flows": dep - wd, "Organic %": (dep - wd) / ly, "YoY %": e / ly - 1,
                 "Market/other %": e / ly - 1 - (dep - wd) / ly,
                 "Clients Dec23": sel(snap[snap.snapshot_date == dec23]).client_id.nunique(),
                 "Clients Dec24": sel(L).client_id.nunique()})
with pd.option_context("display.float_format", "{:,.4f}".format, "display.width", 200):
    print(pd.DataFrame(rows).to_string(index=False))
