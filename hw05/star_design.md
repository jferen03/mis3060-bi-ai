# HW5 — Wildcat Capital Star Schema Design

Every claim below about keys, orphans, grain, measure relationships and advisor/benchmark consistency is a pass/fail check in `check_star.py`. Run `python check_star.py` from this folder; all checks pass on the eight clean files.

---

## Part A — Keys

| Table | Type | Primary key | Foreign keys (column → table[column]) |
|---|---|---|---|
| dim_advisor | Dimension | `advisor_id` | — |
| dim_benchmark | Dimension | `benchmark_id` | — |
| dim_client | Dimension | `client_id` | `advisor_id` → dim_advisor[advisor_id] |
| dim_date | Dimension | `date_id` (`date` is also unique, and is the column the facts join to) | — |
| dim_security | Dimension | `security_id` | `benchmark_id` → dim_benchmark[benchmark_id] |
| fact_fees | Fact | `fee_id` | `client_id` → dim_client[client_id]<br>`advisor_id` → dim_advisor[advisor_id]<br>`fee_date` → dim_date[date] |
| fact_portfolio_snapshot | Fact | `snapshot_id` | `client_id` → dim_client[client_id]<br>`advisor_id` → dim_advisor[advisor_id]<br>`benchmark_id` → dim_benchmark[benchmark_id]<br>`snapshot_date` → dim_date[date] |
| fact_transactions | Fact | `txn_id` | `client_id` → dim_client[client_id]<br>`advisor_id` → dim_advisor[advisor_id]<br>`security_id` → dim_security[security_id] *(may be blank)*<br>`txn_date` → dim_date[date] |

**Integrity:** all eight primary keys are unique and never blank. All 13 foreign keys have zero orphans, so every value matches a row in its parent table. `dim_date` covers 2020-01-01 to 2024-12-31 with no missing days, and every fact date falls inside it. `dim_date[date_id]` is an integer running from 1 to 1827.

**Keys that can legitimately be blank:** `fact_transactions[security_id]` is blank on 101,528 rows. Every one of them is a Deposit, Withdrawal or Advisory Fee. These are cash movements that don't involve buying or holding a security. Buy, Sell and Dividend rows always have a `security_id`. `shares` and `price` are blank on exactly the same rows. No other key column has blanks.

---

## Part B — Grain

- **fact_fees:** One row represents one fee charged to one client for one month (dated the 1st of the month), and it holds that month's single fee type.
- **fact_portfolio_snapshot:** One row represents one client's account position (AUM, year-to-date returns and cash share) as of the 1st of one month.
- **fact_transactions:** One row represents one transaction event (a trade, dividend, deposit, withdrawal or fee debit) on one client's account on one day.

Checked in code: `client_id + fee_date` and `client_id + snapshot_date` have no duplicates, both monthly dates always fall on the 1st, and `txn_id` is unique with no rows duplicated in their other columns.

---

## Part C — Measures

### Fact measures

| Table | Column | Type | How it may be summed or averaged |
|---|---|---|---|
| fact_fees | `amount` | **Additive** | A flow of money, so it can be summed across clients, advisors, fee types and months; the total is fee revenue. |
| fact_fees | `aum_basis` | **Semi-additive** | A balance: summing across clients for one month gives the fee-bearing AUM, but summing across months counts the same dollars again each month. Across time, use the period-end or the average. |
| fact_fees | `bps_charged` | **Non-additive** | A rate. Sums are meaningless and a simple average is misleading; the true blended rate is `SUM(amount) / SUM(aum_basis) × 12 × 10,000`. |
| fact_portfolio_snapshot | `aum` | **Semi-additive** | Can be summed across clients, advisors or tiers at one snapshot date, never across months. Over time, take the last month in the period or the average. |
| fact_portfolio_snapshot | `return_ytd` | **Non-additive** | A cumulative percentage. Never sum it across clients or months; compare it at one date, or AUM-weight it across clients. Exclude `is_return_suspect = 1` rows first: the raw maximum is 94.67 (+9,467%), while the largest unflagged value is 0.75, so one flagged row can distort any average. |
| fact_portfolio_snapshot | `benchmark_return_ytd` | **Non-additive** | Same as `return_ytd`, and it repeats for every client on the same benchmark, so summing multiplies it by the number of clients. |
| fact_portfolio_snapshot | `active_alpha_ytd` | **Non-additive** | The difference `return_ytd − benchmark_return_ytd` (equal to rounding, max gap 1e-6). It is a percentage-point gap, so you average or AUM-weight it; summing has no meaning. |
| fact_portfolio_snapshot | `cash_pct` | **Non-additive** | A share of AUM. Across clients, weight it by `aum` (cash ÷ total AUM); never sum it. |
| fact_transactions | `amount` | **Additive (within a `txn_type`)** | It sums across clients, securities and days, but every value is stored as positive. Adding Buys to Sells, or Deposits to Withdrawals, gives gross activity, not a net figure. Net flows need a sign based on `txn_type`. |
| fact_transactions | `shares` | **Additive (within one security, Buy/Sell rows)** | For one security, Buy and Sell shares can be summed across clients and days, with Buy as + and Sell as −, to get the net position change. Dividend rows also carry shares (the holding the dividend was paid on), so they must be filtered out. Adding shares of different securities gives a number with no meaning. Blank on cash rows. |
| fact_transactions | `price` | **Non-additive** | A per-share price. Never sum it. `SUM(amount) / SUM(shares)` for one security gives the average trade price only when filtered to Buy/Sell; Dividend rows also satisfy `amount = shares × price` and would mix in. Blank on cash rows. |

### Numeric columns that are not measures
- **Keys:** every `*_id` column in every fact (`fee_id`, `snapshot_id`, `txn_id`, `client_id`, `advisor_id`, `benchmark_id`, `security_id`)
- **Date parts:** `fact_portfolio_snapshot[year]` and `[month]`. They repeat `snapshot_date`, so slice by `dim_date` instead
- **Flags:** `fact_portfolio_snapshot[is_return_suspect]` and `fact_transactions[is_post_departure_txn]`. They're for filtering; summing one only counts flagged rows

### Numeric dimension attributes that should never be summed
- `dim_advisor`: `years_experience`; `aum_target_mm` (summing the 25 advisors' targets gives a firm-wide target, but placed next to a fact it repeats once for every fact row, so it must not be summed through the model)
- `dim_client`: `age`, `zip_code` (a label; load it as Text), `initial_aum` (the balance at onboarding, from different dates for each client, so it is not a current total)
- `dim_security`: `expense_ratio_bps` (a rate)
- `dim_date`: `year`, `quarter`, `month`, `week_of_year`, and the `is_*` flags
- Every `*_id` column in the dimensions

---

## Part E — Relationships and design questions

*Part D deliverables:* `powerbi/hw05.pbix` (the model, with one `COUNTROWS` card per table that matches the handout row counts) and `powerbi/model_view.png` (the Model view screenshot).

### Relationships in `hw05.pbix`

All relationships are many-to-one (\*:1) with single cross-filter direction (the dimension filters the fact). The keys are Whole Number and the dates are Date on both sides.

| From (many) | To (one) | Active? |
|---|---|---|
| fact_fees[client_id] | dim_client[client_id] | Active |
| fact_fees[advisor_id] | dim_advisor[advisor_id] | Active |
| fact_fees[fee_date] | dim_date[date] | Active |
| fact_portfolio_snapshot[client_id] | dim_client[client_id] | Active |
| fact_portfolio_snapshot[advisor_id] | dim_advisor[advisor_id] | Active |
| fact_portfolio_snapshot[benchmark_id] | dim_benchmark[benchmark_id] | Active |
| fact_portfolio_snapshot[snapshot_date] | dim_date[date] | Active |
| fact_transactions[client_id] | dim_client[client_id] | Active |
| fact_transactions[advisor_id] | dim_advisor[advisor_id] | Active |
| fact_transactions[security_id] | dim_security[security_id] | Active |
| fact_transactions[txn_date] | dim_date[date] | Active |
| dim_security[benchmark_id] | dim_benchmark[benchmark_id] | Active |
| dim_client[advisor_id] | dim_advisor[advisor_id] | **Inactive** (second path to dim_advisor) |

**Conformed dimensions:** `dim_client`, `dim_advisor` and `dim_date` are shared by all three facts, so one slicer on any of them filters fees, snapshots and transactions together. `dim_benchmark` is shared by the snapshot (directly) and the transactions (through `dim_security`), though it means something different in each (see (d)).

`dim_date` is marked as the date table on its `date` column.

### (a) Why do some transactions have no `security_id`? Is that a defect?
The 101,528 blank rows are all Deposits, Withdrawals and Advisory Fee debits. These move cash into or out of the account without involving a security, so there is no security to point to. `shares` and `price` are blank on exactly the same rows. This is not a defect: it is a legitimately optional foreign key, and Buy, Sell and Dividend rows always have one. In Power BI these rows appear as a `(Blank)` member when you slice by `dim_security`, because their key is blank. Since the relationship has no orphans, that `(Blank)` member holds only the cash rows. Filling the blanks with a fake "Cash" security would hide that difference, which is why it was left alone (the assignment also forbids new keys).

### (b) `advisor_id` is in `dim_client` and in all three facts. Which relationship stays active?
I kept the three **fact → dim_advisor** relationships active and made **dim_client → dim_advisor inactive**. With both paths active, a filter from `dim_advisor` could reach each fact two ways, which Power BI won't allow. The fact-level `advisor_id` records the advisor responsible for that specific fee, snapshot or trade. That is what fee, AUM and trading-activity reports need, and it is the most direct path. `dim_client[advisor_id]` is only the client's current advisor. Today the two always agree (0 mismatching rows in all three facts, checked in `check_star.py`). If a client is ever reassigned, though, the fact column keeps history correct while the client column would move all of the old activity to the new advisor. The inactive relationship stays in the model so a later DAX measure can use `USERELATIONSHIP` for "book of business by current advisor."

### (c) Which date column did we join on, and why?
The fact dates (`fee_date`, `snapshot_date`, `txn_date`) are calendar dates, so they join to `dim_date[date]`, which is unique. `dim_date[date_id]` is an integer from 1 to 1827 that no fact table stores, so joining to it would match nothing. Both sides are set to the **Date** type (not Date/Time and not Text) so the values compare exactly. Marking `dim_date` as the date table on `date` also makes time-intelligence functions work in HW6.

### (d) Star or snowflake?
Two links connect one dimension to another: **dim_client → dim_advisor** and **dim_security → dim_benchmark**. That makes the source data a light snowflake.
- **dim_client → dim_advisor:** kept but **inactive**. Every fact already links directly to `dim_advisor`, so this path would be a second, ambiguous route (see (b)). The active model behaves as a pure star for advisors.
- **dim_security → dim_benchmark:** kept **active**. This is the only way to see transactions by benchmark (the transactions table has no `benchmark_id`), and it creates no ambiguity because the snapshot reaches `dim_benchmark` only through its own direct key. One caution: a benchmark slicer filters snapshots by the *client's* portfolio benchmark (fixed per client) but filters transactions by the *security's* benchmark. These are two different meanings, so a report should label which one it shows.

---

## Part F — Reflection

**1. Fees: "How much fee revenue did each advisor region bring in per quarter in 2024, by fee type?"**
This works in a single visual: a matrix with `dim_advisor[region]` × `dim_date[quarter]`, `fee_type` as a legend, and the sum of `fact_fees[amount]`. `amount` is fully additive and every relationship is direct, so no DAX workaround is needed.

**2. Snapshot: "What was total AUM by client tier at the end of each quarter?"**
This does **not** work in one visual. Putting the sum of `aum` against quarters adds three monthly balances together and roughly triples AUM. A DAX measure that picks the last snapshot in the period is needed (that's HW6). The schema makes this harder: snapshots are dated the **1st** of each month, but `dim_date[is_month_end]` and `[is_quarter_end]` flag the **last** day. Filtering on those flags returns no snapshot rows at all. *Fix:* store snapshots on the month-end date, or add an `is_month_start` / `snapshot_period` attribute to `dim_date`, so a simple filter isolates one balance for each period.

**3. Transactions: "What was each advisor's net new money (deposits minus withdrawals) per month?"**
This does **not** work cleanly in one visual. `amount` is always positive, so summing it gives deposits *plus* withdrawals. You can show the two side by side with `txn_type` in the legend, but not one net number without DAX. *Fix:* add a small `dim_txn_type` dimension with a `flow_sign` (+1 / −1 / 0) and a category (trade, income, cash flow, fee), or store a signed amount. Then net flow becomes an ordinary sum.

**A question the model raises rather than answers: which fee figure is right?** Fees appear in two places. `fact_transactions` Advisory Fee debits total $263.7M, while `fact_fees[amount]` totals $204.7M. The two rarely line up by client and date (1,043 of 35,742 rows). Part C calls `fact_fees[amount]` "fee revenue", but a manager comparing the two tables would get two different answers. The schema doesn't say whether the debits include other charges, are billed on a different schedule, or are simply a different record. That needs to be settled with the data owner before either figure is reported as revenue.

**What the model can and cannot answer:** additive flows (fees, gross trade volume, dividends) slice freely by any conformed dimension. Balances and rates (AUM, returns, `cash_pct`, `bps_charged`) need period-end or weighted-average DAX before they give correct totals. Any analysis by benchmark needs a label for which meaning of "benchmark" it uses.
