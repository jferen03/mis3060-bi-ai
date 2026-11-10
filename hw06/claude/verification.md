# Part D — Verification: `AUM-Weighted Alpha` (measure 9)

Sources: Claude Desktop session (`claude/dax_session.md`), DAX query view on `powerbi/hw06.pbix`, `reports/measure_reconciliation.csv`, and `scripts/02_part_c_evidence.py`.

## 1. Did Claude's measure run as written?
**Yes.** I pasted Claude's DEFINE/EVALUATE test query into DAX query view without changing anything, and it ran with no errors. The query defines the measure plus three helper measures (`_t Last Snapshot`, `_t AUM Used`, `_t Suspect AUM Excluded`) and returns three result grids:

| Context | Last Snapshot | AUM-Weighted Alpha |
|---|---|---:|
| Card (no filter) | 2024-12-01 | 0.014480 |
| 2020 / 2021 / 2022 / 2023 / 2024 | Dec 1 of each year | −0.006802 / −0.001574 / **0.028494** / 0.017689 / 0.014480 |
| Year-table grand total | 2024-12-01 | 0.014480 |
| 2024 HNW / Retail / UHNW | 2024-12-01 | 0.013988 / **0.024041** / 0.014097 |
| Tier-table grand total | 2024-12-01 | 0.014480 |

All four checks Claude said to look for passed. The card equals the 2024 row and both grand totals. Every year row uses a December 1 snapshot. The tier rows' AUM Used adds up to the total ($2,548,521,154.33 + $517,908,991.79 + $9,647,598,426.64 = $12,714,028,572.76). The full grids are in `dax_session.md`.

## 2. Reconciliation rows that prove it
From `reports/measure_reconciliation.csv`, where every row is `match = True` (ratio tolerance 0.0001). Claude's test values agree with these to all six decimals.

| measure | slice | Power BI | pandas | match |
|---|---|---:|---:|---|
| AUM-Weighted Alpha | Total | 0.014480 | 0.014480 | True |
| AUM-Weighted Alpha | 2020 | −0.006802 | −0.006802 | True |
| AUM-Weighted Alpha | 2022 | 0.028494 | 0.028494 | True |
| AUM-Weighted Alpha | 2024 \| Retail | 0.024041 | 0.024041 | True |
| AUM-Weighted Alpha | 2024 \| HNW | 0.013988 | 0.013988 | True |
| AUM-Weighted Alpha | 2024 \| UHNW | 0.014097 | 0.014097 | True |
| Alpha Signal | 2022 and 2024 \| Retail | Outperforming | Outperforming | True |

Across the whole reconciliation, all 91 rows match.

## 3. Edge cases checked
1. **Grand total (no filter).** The danger is that each client is measured at its own last date, which would bring in the 175 clients who left in 2022–23. Claude's `MAX ( snapshot_date )` returns one date, 2024-12-01, for the whole context. The result (0.014480) equals the 2024 row, so the measure is point-in-time, not a sum or average over five years.
2. **`dim_date[year]` = 2022.** This is the only year at or above +2%, so it's the only "Outperforming" year. The measure reads the **Dec 2022** snapshot (2.85%), not a mix of 2022's months, and Last Snapshot = 2022-12-01 confirms it.
3. **2024 tier table and the suspect filter.** All of Dec 2024's suspect AUM ($15,543,506.10, 0.12% of AUM) belongs to **Retail** clients. HNW and UHNW show blank for suspect AUM excluded. Retail still reconciles exactly (0.024041) after its suspect rows are removed from *both* the numerator and the denominator. With suspects included, the firm-wide figure would be 1.67% instead of 1.45% (pandas).
4. **Blank alpha.** Claude's denominator keeps AUM from rows with a blank alpha; mine leaves them out. pandas shows **0** null `active_alpha_ytd` values and **0** null `aum` values in the whole table, so the two versions give the same results on this data.

## 4. What I changed and why
**Nothing in the measure.** (The one model change, marking `dim_date` as the date table, is explained in section 5.) Claude's measure matched my existing `AUM-Weighted Alpha` and pandas on every slice, so I kept my measure in `_Measures`. Mine finds the date with `LASTNONBLANK` and leaves blank-alpha rows out of the denominator. I prefer it because an unknown alpha shouldn't count as 0% alpha, and Claude agreed with that in its second answer. I didn't add Claude's version; I only ran it as a query-scoped `DEFINE MEASURE` in DAX query view.

## 5. A claim Claude made that I confirmed or refuted
**Refuted:** In Prompt 2, Claude said that if alpha builds up steadily, weighting all twelve 2024 months together would give "around half of the 0.0145 year-end figure" (about 0.0072). pandas gives **0.0032**, only about 22% of the year-end value. I confirmed this in Power BI by running Claude's own comparison query for 2024 in DAX query view: *Year-End (correct)* = 0.014479946800564277 and *All 12 Months Blended* = 0.003225456332929843, the same as pandas. 2024's alpha wasn't steady. It stayed near zero through July (Jan −0.01%, Jun 0.03%, Jul 0.09%), then rose late (Aug 0.29%, Oct 0.57%, Nov 0.83%, Dec 1.45%). Claude's qualitative point is correct: the blend describes the path, not the year, and it's the wrong answer. But its estimate assumed a shape the data doesn't have.

**Confirmed:** Claude said using `LASTDATE ( dim_date[date] )` would return blank, because dim_date's last 2024 date (Dec 31) has no snapshot. In the CSVs every snapshot is dated the 1st of the month, and there's no 2024-12-31 row. That's why both versions find the last date from the data rather than the calendar.

**Confirmed, and it led to a fix:** From the metadata alone, Claude noticed an auto-generated `LocalDateTable_…` attached to `dim_date[date]` and warned that `dim_date` might not really be marked as a date table. I checked in Power BI (**Table tools → Mark as date table**), and it was **off**, even though the model was supposed to have it marked. I turned it on with `date` as the date column and saved. Then I re-ran `export_values.dax` and `01_reconcile_measures.py`: still **91 rows, 91 match**, so marking the table didn't change any measure value on this data. The model is now set up correctly for time intelligence (`SAMEPERIODLASTYEAR`, `DATEADD`).

**Confirmed:** Claude said `MAX ( snapshot_date )` and `LASTNONBLANK` are equivalent here. Both return Dec 1 in every context I tested, and both produce identical results to six decimals.
