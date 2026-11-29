# HW7 — Where Did 2024 Growth Come From? A Two-Page Wildcat Dashboard
MIS3060 Business Intelligence with AI · Villanova University

A two-page Power BI report showing how much of Wildcat Capital's 2024 AUM growth came from net new money and how much from markets, by client tier and by region. Every number is reconciled to pandas.

## Structure
```
hw07/
├── README.md
├── design_plan.md                 Part A (+ formatting-measure section, item 6)
├── design/                        wireframes
│   └── prototypes/                Claude's prototype visuals for the flows-vs-market split
├── scripts/
│   ├── 00_make_extract.py         Part A5: builds data/growth_extract.csv with pandas
│   └── 01_reconcile_kpis.py       Part D: reconciles Power BI to pandas
├── data/
│   ├── growth_extract.csv         75 rows: year x client tier x region
│   └── README.md                  balance vs. flow for every column, plus caveats
├── dashboard/                     hw07.pbix, page1.png, page2.png
├── reports/                       export_values.dax, powerbi_values.csv, kpi_reconciliation.csv,
│                                  sum_check.csv, extract_check.csv
├── claude/                        design_critique.md, before.png, after.png
└── executive_summary.md
```
Source data: the Wildcat Capital Clean CSVs in `../hw06/data/` (not duplicated here).

## How to run
```bash
cd hw07
python scripts/00_make_extract.py              # writes data/growth_extract.csv and prints the 2024 firm totals
python scripts/01_reconcile_kpis.py --make-dax # (re)writes reports/export_values.dax
#   -> Power BI: DAX query view -> paste reports/export_values.dax -> Run -> copy the grid
#   -> save as reports/powerbi_values.csv (header: measure,slice,value)
python scripts/01_reconcile_kpis.py            # writes kpi_reconciliation.csv, sum_check.csv, extract_check.csv
```
Both scripts need pandas and numpy, and both read the HW6 Clean CSVs from `../hw06/data/`. Each stops with a clear message if a check fails, and `01_reconcile_kpis.py` exits with code 1 on any mismatch.

## Verification results (Part D)
| Check | Result | File |
|---|---|---|
| Power BI vs. pandas, 2024: Page 1 cards (firm), flows/market split for 3 tiers and 5 regions, Page 2 cards for UHNW, plus Retail alpha/signal and 2020 Market Change | **46 rows, 46 match** | `reports/kpi_reconciliation.csv` |
| Tiers, and separately regions, add up to the firm row (Ending AUM, LY, Net Flows, Market Change), in pandas and in Power BI | **16 rows, 16 match** | `reports/sum_check.csv` |
| Extract check: 2024 rows of `data/growth_extract.csv` summed to tier and to region vs. the reconciliation rows (pandas *and* Power BI) | **32 rows, 32 match** | `reports/extract_check.csv` |

Tolerances are the same as Assignment 6: 0.01 for currency and counts, 0.0001 for ratios and bps. The largest actual differences were **1.1e-05** (currency) and **4.7e-11** (ratios). Values come from DAX query view, not a visual export, because visual exports are rounded to the display format.

**Extract check (Part D3):** the 2024 extract rows, summed to each tier and each region, match the reconciliation for all four columns (Ending AUM, Ending AUM LY, Net Flows, Market Change). That's 32 of 32, with the largest difference 9.5e-07. This checks the **2024 tier and region totals**, as the assignment asks. It doesn't check individual tier × region cells or the 2020–2023 rows.

**ICE12 alpha fix.** The `AUM-Weighted Alpha` measure in ICE12.pbix weighted `active_alpha_ytd` across **every 2024 monthly snapshot**, not just the last one. The Page 2 subtitle showed UHNW alpha of **0.30%**, against pandas' **1.41%**. Averaging January's one-month YTD alpha with December's twelve-month figure mixes different periods, so I replaced the ICE12 formula with my HW6 version (LASTNONBLANK snapshot, suspect returns excluded). After the fix, UHNW alpha is 1.41% ("In line") and Retail is 2.40% ("Outperforming"). Both reconcile.

**Card visuals:** as in HW6, card visuals don't render on Apporto, so each KPI "card" is a one-value table visual in the Minimal style.

## Claude Code review: `scripts/00_make_extract.py`
I asked Claude Code to review the script without editing it. It found **no bug in the output**: the 75 rows match the HW6 rules, and its rebuild matched the CSV on disk, the HW6 year and tier totals, and the five-year Net Flows total. It did find checks that would let bad data through, plus two places where Power BI and the extract would differ. I verified its numbers (joiners and leavers, and post-departure flows) before using them.

| # | Severity | What Claude Code flagged | What I did |
|---|---|---|---|
| 1 | High | Power BI won't be blank for 2020. DAX treats a blank `[Ending AUM LY]` as 0, so `[Market Change]` for 2020 would be about $8.08B, where the extract is blank. | **Fixed in the DAX.** `[Market Change]` returns BLANK when `[Ending AUM LY]` is blank. For 2021–2024 it gives the same result as the assignment's formula. |
| 2 | High | With no year selected, Power BI's total (about $1,757M: 2024 AUM, 2023 LY, five years of flows) isn't the sum of the extract's years (about $4,318M). | **Documented** in `data/README.md`. Every reconciliation is filtered to a single year. |
| 3 | High | `check()` compared the AUM to the table it was built from and barely tested flows or regions. Relabelled deposits, flipped signs, duplicated rows, null amounts or AUM, and removed withdrawals all passed. | **Fixed.** The script now checks the raw inputs (unique keys, no nulls, exact `txn_type` values, positive Deposit/Withdrawal amounts, one snapshot per client per date). It also cross-checks the year Ending AUM, the 2024 tier Ending AUM and the five-year Net Flows against `hw06/reports/measure_reconciliation.csv`. I retested 9 of Claude Code's bad-data cases: 8 now stop the script. **Scrambled regions still pass**, because HW6 has no by-region values to compare against. Part D's reconciliation of the region rows against Power BI covers that. |
| 4 | Medium | Flows could drop out silently. The grid comes from snapshots, so flows with a year, tier or region not in the grid would disappear. | **Fixed.** The script stops unless the grid's net flows equal the raw Deposit − Withdrawal total. |
| 5 | Medium | `market_change` includes clients joining and leaving (2021: 310 new, 2022: 343 new, 2023: 175 leavers). 2024 is clean. | **Documented** as caveat 2 in `data/README.md`. It doesn't affect the 2024 story. |
| 6 | Medium | Each CSV was looked up separately, so one stray file in `hw07/data/` could override HW6 without notice. | **Fixed.** All four inputs must come from one folder, and the script prints which one. |
| 7 | Medium | Snapshots are dated Dec 1, but flows run through Dec 31 (about $1.0M net in 2024). | **Documented.** Power BI does the same, so I left the script as it is. |
| 8 | Low | The `assert` checks disappear under `python -O`. | **Fixed.** Every check uses `sys.exit("CHECK FAILED: …")`. |
| 9 | Low | LASTNONBLANK isn't fully mirrored: if a slice's December AUM were all null, DAX would use November. | **Acknowledged.** The new null-AUM check stops the script before that can happen. |
| 10 | Low | The December check hard-coded `-12-01`. | **Fixed.** It now uses the last snapshot in the year, whatever its day. |
| 11 | Low | Post-departure flows are included (516 deposits and withdrawals, net $1.56M, all in 2023). | **Documented.** This matches `[Net Flows]`. |
| 12 | Low | The README said the identity holds for "every row", but 2020 is blank. | **Fixed:** the wording now says 2021–2024. |

After the fixes, the script's output was **byte-for-byte identical** to the first run, which confirms the fixes changed no numbers.

## Claude Code review: `scripts/01_reconcile_kpis.py`
I asked Claude Code to review the script without editing it. It found **no wrong 2024 number**: the pandas logic matches the DAX, and the first version scored 43/43 and 32/32. It did show that several checks could pass when they shouldn't, and that three things I meant to test (the suspect-return filter, the `[Market Change]` guard and the region path) weren't actually tested. I re-ran its fault cases after my fixes.

| # | Severity | What Claude Code flagged | What I did |
|---|---|---|---|
| 1 | High | The extract check could pass with no Power BI value: `max(abs(e − pandas), abs(e − pbi))` ignores a NaN in second place. Blanking or deleting the West rows still gave 32/32. | **Fixed.** Both values must be present, or the row fails. Retested: blanking or deleting West now fails 4 extract rows. |
| 2 | High | Matching blanks passed, and the tier/region lists were hardcoded. A renamed tier with blank Power BI values, or half of West moved to a new "Mountain" region, still scored 43/43. | **Fixed.** A blank passes only in rows listed as expected blanks (2020 Market Change). The tier and region lists must equal the values in the data. A new **sum check** requires tiers, and separately regions, to add up to the firm row in *both* tools. Retested: the "Mountain" region stops the script, and blank West values fail 4 sum-check rows. |
| 3 | Medium | UHNW has no suspect returns on 2024-12-01, so its alpha doesn't test the suspect filter. Retail has 148: 2.40% with the filter, 7.62% without. | **Fixed.** Added Retail `AUM-Weighted Alpha` and `Alpha Signal`. That also tests the "Outperforming" branch. Both reconcile (0.024041, Outperforming). |
| 4 | Medium | The `[Market Change]` guard was never triggered: no reconciled row had a blank LY, so an unguarded measure would also have scored 43/43. | **Fixed.** Added 2020 Market Change, which must be blank in both tools. Power BI returns blank. Retested: an unguarded value ($8.08B) fails. |
| 5 | Medium | The region path is right, but the data can't prove it: fact `advisor_id` equals `dim_client.advisor_id` on every row, so both routes give the same totals. | **Documented.** Either relationship gives the same numbers in this data. The model uses fact `advisor_id` → `dim_advisor` (the HW6 relationships, carried into ICE12). |
| 6 | Medium | The export tests measures, not cards: DAX query view ignores slicers and page filters. | **Documented.** The cards in `page1.png` and `page2.png` agree with the export at display precision. The saved layout has year = 2024, no risk-profile selection, and the UHNW drill-through. |
| 7 | Medium | The extract check only tests totals; moving $1M between tier × region cells wouldn't be caught. | **Documented.** The README now says it checks the 2024 tier and region totals, which is what the assignment asks for. |
| 8 | Low | Some blank handling differs from DAX (e.g. LY present but current AUM blank). | **Acknowledged.** It can't happen in this data, and the first case would show up as a mismatch. |
| 9 | Low | The ratio tolerance (0.0001) is loose for alpha and organic growth. | **Kept**, because it's the Assignment 6 tolerance. The actual maximum ratio difference is 4.7e-11. |
| 10 | Low | The extract tolerance (one cent per summed row) was looser than needed. | **Fixed:** it's now 0.01. |
| 11 | Low | The inputs were checked less than in script 00, and the two scripts required different file sets. | **Fixed.** The script now has the same input checks (no nulls, unique ids, exact `txn_type` values, positive flow amounts). Both scripts resolve to `../hw06/data/`. |
| 12 | Low | An extract with no 2024 rows crashed unclearly, the row count wasn't checked, and there was an unused variable. | **Fixed:** there's a clear message, a 32-row check, and the variable is removed. |

After the fixes: **46/46 reconciliation, 16/16 sum check, 32/32 extract check**, exit code 0.

## Filter audit (Part D4)
**Page 1: Growth Drivers**
| Level | Filter / interaction | Effect | Silent? |
|---|---|---|---|
| Report (all pages) | None | — | — |
| Page | None | — | — |
| Visual | None on any visual | — | — |
| Slicer | `dim_date[year]`, single select, saved = **2024** | Filters every visual | No: visible on the page |
| Slicer | `dim_client[risk_profile]`, saved = All | Filters every visual when used | No: visible on the page |
| Edited interaction | Tier bar → region bar: **Filter** (default was highlight) | Clicking a tier redraws the region chart for that tier | No: the selection is highlighted, and the chart redraws |
| Edited interaction | Region bar → tier bar: **Filter** | Same, in the other direction | No |
| Edited interaction | Waterfall → all visuals, and all visuals → waterfall: **None** | Growth Step is a disconnected table, so a click on it means nothing to other visuals. The waterfall also ignores bar clicks, so it always shows the firm bridge for the slicer selection. | No: it removes a misleading interaction |
| Default interaction | Bars → KPI tables: filter | The cards show the clicked segment | No: the bar stays selected |

**Page 2: Segment Detail**
| Level | Filter / interaction | Effect | Silent? |
|---|---|---|---|
| Drill-through | `dim_client[client_tier]` (from the tier chart), **Keep all filters = On** | Every visual shows the chosen tier, with Page 1's year and risk-profile slicers carried over | No: the subtitle names the tier and year, and the drill-through well shows the value |
| Visual | Top-10 table: **Top N = 10 by `[Ending AUM]` on `client_id`** | The table shows only the 10 largest clients | No: the table's purpose. Its Total row sums those 10 clients only, not the segment. |
| Report / page / other visual | None | — | — |

**Two effects to know about** (the second was raised in the Part E critique):
- With Keep all filters on, a **bar selected on Page 1** (for example a region) also carries into Page 2. It would filter Page 2 to that region without the subtitle saying so.
- The **risk-profile slicer** carries into Page 2 the same way. Page 2's subtitle names the tier and year but not the risk profile, so a reader who picked "Conservative" on Page 1 would see Conservative-only numbers on Page 2 without a label saying so.

The submitted screenshots were taken with risk profile = All and no bar selected, so neither applies to them. Clearing selections before drilling through avoids both.

No filter changes a number silently. Every number that changes does so because of a visible slicer, a visible selection, or the drill-through the subtitle names.
