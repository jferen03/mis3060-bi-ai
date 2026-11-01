# HW5 — Wildcat Capital Star Schema in Power BI
MIS3060 Business Intelligence with AI · Villanova University · Jack Ference

The eight clean Wildcat Capital tables are modeled here as a star schema: keys, grain and measure types are identified, every key claim is proven in Python, and the relationships are built in Power BI Desktop.

## Folder structure

```
hw05/
├── README.md                     this file
├── star_design.md                Parts A (keys), B (grain), C (measures), E (design), F (reflection)
├── check_star.py                 proves keys, grain, measure relationships, row counts
├── powerbi/
│   ├── hw05.pbix                 Power BI model (Part D)
│   └── model_view.png            Model view screenshot, all tables and relationships
├── dim_advisor.csv               ┐
├── dim_benchmark.csv             │
├── dim_client.csv                │
├── dim_date.csv                  │ the eight clean tables from
├── dim_security.csv              │ "Wildcat Capital Clean"
├── fact_fees.csv                 │ (some carry a download suffix,
├── fact_portfolio_snapshot.csv   │  e.g. "dim_client (2).csv")
├── fact_transactions.csv         ┘
├── HW05_Star_Schema_and_Power_BI.md   assignment handout
└── powerbi_guide.md              Power BI instructions
```

## How to run

Requires Python 3 and pandas (`pip install pandas`).

```
cd hw05
python check_star.py
```

The script finds each CSV by table name, so browser download suffixes such as `(2)` don't matter. It prints PASS/FAIL for each check and ends with `ALL CHECKS PASSED` (exit code 0) or the number of failed checks (exit code 1).

**What it checks**
- Row counts match the handout for all eight tables
- **Part A:** all eight primary keys are unique and non-blank; all 13 foreign keys have zero orphans and no unexpected blanks; `dim_date` covers 2020–2024 with no gaps and every fact date falls inside it; blank `security_id` occurs on exactly the Deposit, Withdrawal and Advisory Fee rows (101,528), with `shares` and `price` blank on the same rows
- **Part B:** `client_id + fee_date` and `client_id + snapshot_date` are unique; monthly facts are always dated the 1st; no duplicate transactions apart from `txn_id`
- **Part C:** `active_alpha_ytd = return_ytd − benchmark_return_ytd` to rounding; `benchmark_return_ytd` has one value per benchmark and date; `bps_charged` matches `amount × 12 × 10,000 / aum_basis`; `amount = shares × price` on trade and dividend rows
- **Part E:** each fact's `advisor_id` agrees with `dim_client[advisor_id]` (0 mismatches), and the snapshot benchmark is fixed per client
- **Info only:** the `return_ytd` outliers flagged by `is_return_suspect`, and the gap between the two fee totals (Part F)

Every claim is a pass/fail check against an expected value, so a change in the data makes the script fail instead of printing a different number.

**Result on the clean data:** all checks pass.

## Power BI model (Part D)

- Eight tables loaded with types set in Power Query (keys as Whole Number, dates as Date, `zip_code` as Text, amounts as Decimal)
- 13 relationships, all many-to-one with single cross-filter direction; 12 active, 1 inactive (`dim_client[advisor_id]` → `dim_advisor[advisor_id]`, a second path to `dim_advisor`)
- Fact dates join to `dim_date[date]`; `dim_date` is marked as the date table on `date`
- The report page has one `COUNTROWS` card per table; all eight match the handout row counts

Relationship choices are explained in `star_design.md`, Part E.

## Claude Code review findings

Before committing, Claude Code reviewed `check_star.py` against the claims in `star_design.md` and checked each claim against the data. Every finding below was confirmed against the CSVs and fixed.

**1. Claims the script did not actually prove.** `star_design.md` said every claim was checked in code, but several were only printed as information or not tested at all:
- Advisor consistency (E(b)) and the per-client benchmark (E(d)) were printed as info, so a mismatch would never fail. *Fixed:* both are now `check()` calls.
- The blank-`security_id` test only checked that the cash and trade types didn't overlap, so it would still pass if every Dividend row lost its key. *Fixed:* it now compares against the exact type sets and the expected count of 101,528.
- Missing checks: `shares`/`price` blank on the same rows, the alpha identity, one benchmark return per benchmark and date, the blended-bps formula, and the date range and `date_id` sequence. *Fixed:* all added.
- The alpha identity was described as "within 0.000001", but the largest gap is 1.00000001e-06. *Fixed:* the doc now says "to rounding (max gap 1e-6)" and the check uses a 2e-6 tolerance.

**2. Small script bugs.**
- A non-optional key with blanks would print `FAIL … 0 orphans` without saying why. *Fixed:* the blank count is always printed.
- `load()` silently took the first file when there were two downloads of the same table (e.g. `(2)` and `(3)`). *Fixed:* it now stops with an error naming the duplicates.

**3. Measure explanations that needed a caveat.**
- Dividend rows also carry `shares` and `price`, so "sum shares by Buy/Sell" and "average price = SUM(amount)/SUM(shares)" hold only when filtered to Buy/Sell rows. *Fixed* in Part C.
- `return_ytd` reaches 94.67 (+9,467%) on rows flagged `is_return_suspect`. *Fixed:* Part C now says to exclude flagged rows before averaging.
- `aum_target_mm`: summing the targets gives a firm-wide target, so "a total is meaningless" was wrong. The real risk is that it repeats on every fact row. *Fixed.*

**4. Unclear or missing explanations.**
- E(a) said the `(Blank)` member appears "because the relationship has no orphans", which reads backwards. *Fixed:* it appears because the key is blank, and having no orphans means it holds only cash rows.
- `star_design.md` jumped from Part C to Part E. *Fixed:* a Part D pointer to the `.pbix` and screenshot was added.
- Fees appear in two places: Advisory Fee transactions total $263.7M, but `fact_fees` totals $204.7M, and they rarely match by client and date. *Added* to Part F as a question the model can't answer.

After these changes `python check_star.py` reports **ALL CHECKS PASSED**.

## Tools used
Claude drafted `check_star.py` and `star_design.md`; VS Code ran the script; Claude Code reviewed it before commit; the model was built in Power BI Desktop on the Apporto virtual desktop.
