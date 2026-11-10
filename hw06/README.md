# HW6 — DAX Measure Library: AUM & Performance
MIS3060 Business Intelligence with AI · Villanova University

Twelve DAX measures on the Wildcat Capital star model, each reconciled to an independent pandas calculation.

## Structure
```
hw06/
├── README.md
├── data/                          Wildcat Capital Clean CSVs (8 files)
├── powerbi/
│   ├── hw06.pbix                  posted model + _Measures table + "Measures" report page
│   ├── measures.md                Part A documentation + Part C answers
│   ├── define_all_measures.dax    DEFINE block that creates all 16 measures
│   └── export_values.dax          DAX query that exports every reconciliation value
├── scripts/
│   ├── 01_reconcile_measures.py   Part B: pandas twin of every measure + reconciliation
│   └── 02_part_c_evidence.py      Part C: pandas evidence for (a)–(d)
├── reports/
│   ├── powerbi_values.csv         measure, slice, value (from DAX query view)
│   └── measure_reconciliation.csv measure, slice, powerbi_value, pandas_value, abs_diff, match
└── claude/
    ├── model_metadata.md          INFO.VIEW exports
    ├── dax_session.md             Part D prompts + Claude's responses
    └── verification.md            Part D verification
```

## How to run
```bash
cd hw06
python scripts/01_reconcile_measures.py --make-dax     # (re)writes powerbi/export_values.dax
#   → Power BI: DAX query view → paste export_values.dax → Run → Copy the grid
#   → save it as reports/powerbi_values.csv (header: measure,slice,value)
python scripts/01_reconcile_measures.py                # writes reports/measure_reconciliation.csv
python scripts/02_part_c_evidence.py                   # prints Part C evidence
```
The scripts read the CSVs from `data/` (they also look in `hw06/` itself and accept file names like `dim_client (2).csv`). They need pandas and numpy.

## Reconciliation coverage (91 rows)
| Slice | Measures |
|---|---|
| Grand total | all 16 (11 library measures with their LY/PM partners, the naive SUM, and the two base measures) |
| By year 2020–2024 | Ending AUM, Ending AUM LY, AUM YoY %, Avg Monthly AUM, Fee Yield, Organic Growth, AUM-Weighted Alpha, Alpha Signal, AUM (naive SUM) |
| By client tier, 2024 | Ending AUM, Avg AUM per Client, Ending AUM LY, AUM YoY %, Fee Yield, Organic Growth, AUM-Weighted Alpha, Alpha Signal, Top 10 Client Share |
| December 2024 | Ending AUM, Ending AUM PM, AUM MoM % |

Tolerance: 0.01 for currency and counts, 0.0001 for ratios and bps. Blank in both tools counts as a match (e.g. `Ending AUM LY` for 2020). Values come from DAX query view rather than a visual export, because visual exports are rounded to the display format and would fail the 0.0001 tolerance.

**Naive SUM.** `AUM (naive SUM)` reconciles too ($566.68B at the grand total vs $12.73B of real Ending AUM). Both tools make the same mistake, which shows the error comes from the pattern, not the tool.

**Result: 91 rows, 91 match, 0 mismatches.** Every row matched on the first full run, so there was nothing to fix on either side. The three 2020 blanks (`Ending AUM LY`, `AUM YoY %`, `Organic Growth Rate`) are expected, because the model has no 2019 data. After Part D showed that `dim_date` was not actually marked as a date table, I marked it and re-ran the export and reconciliation. The result was still 91/91.

## Claude Code review
Before committing, I asked Claude Code to review `scripts/01_reconcile_measures.py` without editing it. It ran the script (91/91), checked the data (no out-of-range dates, orphan clients, or null `aum` or alpha), and reported 10 findings. Most were hidden risks that don't change today's numbers but could let a bad run pass.

| # | Severity | What Claude Code flagged | What I did |
|---|---|---|---|
| 1 | High | A row **missing** from the Power BI export counted as a match when pandas expected a blank. The left merge turned it into NaN and "blank = blank" passed it. Deleting the 2020 rows from the export still left 3 of them "matching". Extra and duplicate rows also went unnoticed. | **Fixed.** The script now uses an outer merge with an indicator. Any row missing from either side fails, extra rows fail, and duplicates stop the script. Retested: deleting the 2020 rows now fails all 9 of them. |
| 2 | Medium | The tolerances (0.01 / 0.0001) are much looser than the actual differences | **Kept**, because the assignment sets these tolerances. I documented the real maximum differences: **9.2e-05** (currency) and **4.7e-11** (ratios). |
| 3 | Medium | Empty slices: DAX `SUM` over no rows is BLANK, but pandas `.sum()` is 0 | **Fixed.** Empty sums now return NaN (BLANK), and that carries through `DIVIDE`. Net Flows is blank only when both deposits and withdrawals are empty. |
| 4 | Low | Small DAX vs pandas differences: LASTNONBLANK vs the max date, text case in `txn_type`, DISTINCTCOUNT of BLANK, DATEADD month-end handling | **Acknowledged.** None can occur in this data (no null `aum` or `client_id`, consistent `txn_type` values, whole-month and whole-year shifts only). |
| 5 | Low | The CSV lookup could pick `dim_client (2).csv` over `dim_client.csv`, or an unrelated file | **Fixed.** It looks for the exact file name first, falls back to `name (n).csv`, and warns when there are several matches. |
| 6 | Low | The date range is hard-coded, and there are no `validate=` checks on the merges | **Acknowledged.** The range matches `dim_date.csv`, and `client_id` is unique in `dim_client`. |
| 7 | Low | The script exits with code 0 even when rows don't match | **Fixed.** It now exits with code 1. |
| 8 | Low | The DAX filter is built from the slice label text | **Acknowledged.** The labels are generated in one place (`checks()`). |
| 9 | Low | Fee Yield (bps) and Ending Clients use mislabelled tolerance categories | **Acknowledged.** The tolerances match the assignment either way. |
| 10 | Nit | An unused parameter, unparseable text silently becoming NaN, and no encoding on `write_text` | **Fixed**: removed the parameter, unparseable values now fail, and the file is written with `encoding="utf-8"`. |

After the fixes, I re-ran it: **91 rows, 91 match, exit code 0**.

## Notes
- `powerbi/hw06.pbix` is about 22 MB, under GitHub's 100 MB limit, so it's committed to the repo.
- **Measures page:** card visuals wouldn't render on the Apporto virtual desktop (they showed an empty frame, while table visuals with the same measures worked). The four headline KPIs (Ending AUM, Ending Clients, Avg AUM per Client, Top 10 Client Share) are therefore shown in a table visual instead of cards. The year table and the 2024 tier table (visual-level filter on `dim_date[year]` = 2024) are built as specified.
- **Model fix:** `dim_date` was not marked as a date table in the posted model (an auto `LocalDateTable` was still attached). I marked it in `hw06.pbix` with `date` as the date column.
- `powerbi/define_all_measures.dax` creates all 16 measures at once from DAX query view.
- Claude Desktop drafted the DAX and scripts; I ran and verified them (see `claude/`).
