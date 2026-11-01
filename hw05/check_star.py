"""HW5 - Star schema checks for the Wildcat Capital clean tables.

Proves, in code, the claims made in star_design.md:
  Part A - every primary key is unique and non-null; every foreign key has
           no orphans; blank security_id appears only (and always) on cash rows
  Part B - the grain of each fact table (no duplicates at the stated grain)
  Part C - the relationships between measures that the classifications rely on
  Part E - advisor consistency and the per-client snapshot benchmark
Every claim is a check() with an expected value, so a change in the data
makes the script FAIL rather than just print a different number.

Run from the hw05 folder:   python check_star.py
"""
from pathlib import Path
import sys

import pandas as pd

HERE = Path(__file__).resolve().parent

# Handout row counts (HW5 "Data" table)
EXPECTED_ROWS = {
    "dim_advisor": 25, "dim_benchmark": 8, "dim_client": 2500, "dim_date": 1827,
    "dim_security": 500, "fact_fees": 122197, "fact_portfolio_snapshot": 129547,
    "fact_transactions": 298572,
}

PRIMARY_KEYS = {
    "dim_advisor": "advisor_id", "dim_benchmark": "benchmark_id",
    "dim_client": "client_id", "dim_date": "date_id",
    "dim_security": "security_id", "fact_fees": "fee_id",
    "fact_portfolio_snapshot": "snapshot_id", "fact_transactions": "txn_id",
}

# (child table, child column, parent table, parent column, blanks allowed?)
FOREIGN_KEYS = [
    ("dim_client", "advisor_id", "dim_advisor", "advisor_id", False),
    ("dim_security", "benchmark_id", "dim_benchmark", "benchmark_id", False),
    ("fact_fees", "client_id", "dim_client", "client_id", False),
    ("fact_fees", "advisor_id", "dim_advisor", "advisor_id", False),
    ("fact_fees", "fee_date", "dim_date", "date", False),
    ("fact_portfolio_snapshot", "client_id", "dim_client", "client_id", False),
    ("fact_portfolio_snapshot", "advisor_id", "dim_advisor", "advisor_id", False),
    ("fact_portfolio_snapshot", "benchmark_id", "dim_benchmark", "benchmark_id", False),
    ("fact_portfolio_snapshot", "snapshot_date", "dim_date", "date", False),
    ("fact_transactions", "client_id", "dim_client", "client_id", False),
    ("fact_transactions", "advisor_id", "dim_advisor", "advisor_id", False),
    ("fact_transactions", "security_id", "dim_security", "security_id", True),
    ("fact_transactions", "txn_date", "dim_date", "date", False),
]

# Part A - which transaction types have a security and which do not
CASH_TYPES = {"Advisory Fee", "Deposit", "Withdrawal"}
SECURITY_TYPES = {"Buy", "Dividend", "Sell"}
EXPECTED_BLANK_SECURITY = 101_528

DATE_MIN, DATE_MAX = "2020-01-01", "2024-12-31"

# Part B - the column set that should identify one row of each fact
GRAINS = {
    "fact_fees": ["client_id", "fee_date"],
    "fact_portfolio_snapshot": ["client_id", "snapshot_date"],
}

failures = []


def check(ok, msg):
    print(("  PASS  " if ok else "  FAIL  ") + msg)
    if not ok:
        failures.append(msg)


def load(name):
    # Accept "dim_client.csv" or one browser-renamed copy like "dim_client (2).csv"
    matches = sorted(HERE.glob(f"{name}.csv")) or sorted(HERE.glob(f"{name} (*).csv"))
    if not matches:
        sys.exit(f"Cannot find {name}.csv in {HERE}")
    if len(matches) > 1:
        sys.exit(f"More than one file for {name}: {[m.name for m in matches]}. Keep only one.")
    return pd.read_csv(matches[0], dtype={"zip_code": str})


tables = {name: load(name) for name in EXPECTED_ROWS}
dt = tables["dim_date"]
fee = tables["fact_fees"]
snap = tables["fact_portfolio_snapshot"]
tx = tables["fact_transactions"]

print("\nRow counts vs. handout")
for name, expected in EXPECTED_ROWS.items():
    n = len(tables[name])
    check(n == expected, f"{name}: {n:,} rows (expected {expected:,})")

print("\nPart A - primary keys (unique, no blanks)")
for name, pk in PRIMARY_KEYS.items():
    col = tables[name][pk]
    check(col.is_unique and col.notna().all(), f"{name}[{pk}]")
check(dt["date"].is_unique, "dim_date[date] is also unique (join target for fact dates)")

print("\nPart A - foreign keys (no orphans, no unexpected blanks)")
for child, ccol, parent, pcol, blanks_ok in FOREIGN_KEYS:
    values = tables[child][ccol]
    blanks = int(values.isna().sum())
    orphans = int((~values.dropna().isin(tables[parent][pcol])).sum())
    allowed = " (allowed)" if blanks_ok else ""
    check(orphans == 0 and (blanks == 0 or blanks_ok),
          f"{child}[{ccol}] -> {parent}[{pcol}]: {orphans} orphans, {blanks:,} blank{allowed}")

print("\nPart A - dim_date range and the fact date join")
ids = dt["date_id"]
check(ids.min() == 1 and ids.max() == len(dt) and ids.is_unique,
      f"dim_date[date_id] runs 1..{len(dt)} (an integer, not a date, so facts cannot join to it)")
check(dt["date"].min() == DATE_MIN and dt["date"].max() == DATE_MAX,
      f"dim_date[date] covers {dt['date'].min()} to {dt['date'].max()}")
check(pd.to_datetime(dt["date"]).diff().dropna().dt.days.eq(1).all(),
      "dim_date has no missing days (required to mark it as a date table)")
for name, col in [("fact_fees", "fee_date"), ("fact_portfolio_snapshot", "snapshot_date"),
                  ("fact_transactions", "txn_date")]:
    d = tables[name][col]
    check(d.min() >= DATE_MIN and d.max() <= DATE_MAX,
          f"{name}[{col}] falls inside dim_date ({d.min()} to {d.max()})")

print("\nPart A / E(a) - blank security_id appears only, and always, on cash rows")
blank = tx["security_id"].isna()
blank_types = set(tx.loc[blank, "txn_type"])
filled_types = set(tx.loc[~blank, "txn_type"])
check(blank_types == CASH_TYPES, f"blank security_id only on {sorted(blank_types)}")
check(filled_types == SECURITY_TYPES, f"security_id always filled on {sorted(filled_types)}")
check(int(blank.sum()) == EXPECTED_BLANK_SECURITY,
      f"{int(blank.sum()):,} blank security_id rows (expected {EXPECTED_BLANK_SECURITY:,})")
check(tx["shares"].isna().equals(blank) and tx["price"].isna().equals(blank),
      "shares and price are blank on exactly the same rows as security_id")

print("\nPart B - grain (no duplicate rows at the stated grain)")
for name, cols in GRAINS.items():
    dups = int(tables[name].duplicated(cols).sum())
    check(dups == 0, f"{name}: one row per {' + '.join(cols)} ({dups} duplicates)")
for name, col in [("fact_fees", "fee_date"), ("fact_portfolio_snapshot", "snapshot_date")]:
    days = pd.to_datetime(tables[name][col]).dt.day.unique()
    check(list(days) == [1], f"{name}[{col}] always falls on the 1st of the month")
dups = int(tx.drop(columns="txn_id").duplicated().sum())
check(dups == 0, f"fact_transactions: no two rows identical apart from txn_id ({dups} duplicates), "
      "so txn_id is the grain (one row per transaction event)")

print("\nPart C - measure relationships behind the classifications")
gap = (snap["return_ytd"] - snap["benchmark_return_ytd"] - snap["active_alpha_ytd"]).abs().max()
check(gap <= 2e-6, f"active_alpha_ytd = return_ytd - benchmark_return_ytd to rounding (max gap {gap:.2e})")
per_bm_date = snap.groupby(["benchmark_id", "snapshot_date"])["benchmark_return_ytd"].nunique().max()
check(per_bm_date == 1,
      "benchmark_return_ytd has one value per benchmark and date (it repeats for every client)")
implied_bps = fee["amount"] * 12 * 10_000 / fee["aum_basis"]
bps_gap = (implied_bps - fee["bps_charged"]).abs().max()
check(bps_gap < 1, f"bps_charged = amount x 12 x 10,000 / aum_basis on every row (max gap {bps_gap:.2f} bps)")
trades = tx.loc[~blank]
px_gap = (trades["shares"] * trades["price"] - trades["amount"]).abs().max()
check(px_gap <= 0.01, f"amount = shares x price on Buy, Sell and Dividend rows (max gap ${px_gap:.3f})")
clean_max = snap.loc[snap["is_return_suspect"] == 0, "return_ytd"].max()
print(f"  info  return_ytd max {snap['return_ytd'].max():.2f} overall, "
      f"{clean_max:.2f} when is_return_suspect = 0 (exclude flagged rows before averaging)")

print("\nPart E(b) - fact advisor_id vs. the client's advisor in dim_client")
client_adv = tables["dim_client"].set_index("client_id")["advisor_id"]
for name in ["fact_fees", "fact_portfolio_snapshot", "fact_transactions"]:
    f = tables[name]
    mismatches = int((f["advisor_id"] != f["client_id"].map(client_adv)).sum())
    check(mismatches == 0, f"{name}: {mismatches} rows where advisor_id differs from dim_client[advisor_id]")

print("\nPart E(d) - snapshot benchmark is fixed per client")
per_client = snap.groupby("client_id")["benchmark_id"].nunique().max()
check(per_client == 1, f"max distinct benchmark_id per client in snapshots: {per_client}")

print("\nPart F - fees recorded in two places")
tx_fees = tx.loc[tx["txn_type"] == "Advisory Fee", "amount"].sum()
print(f"  info  fact_transactions Advisory Fee total ${tx_fees:,.2f} vs. "
      f"fact_fees[amount] total ${fee['amount'].sum():,.2f}")

print("\n" + ("ALL CHECKS PASSED" if not failures else f"{len(failures)} CHECK(S) FAILED"))
sys.exit(1 if failures else 0)
