# data/growth_extract.csv

Built by `scripts/00_make_extract.py` with pandas from the Wildcat Capital Clean CSVs in `hw06/data/`, the same files `hw06/scripts/01_reconcile_measures.py` reads. Nothing comes from Power BI. The script prints the folder it read from.

**Grain:** one row per **year × client tier × region**: 5 years (2020–2024) × 3 tiers (HNW, Retail, UHNW) × 5 regions (Mid-Atlantic, Midwest, Northeast, Southeast, West) = **75 rows**.

| Column | Type | Definition | Can you add it across years? |
|---|---|---|---|
| `year` | key | Calendar year (`dim_date[year]`) | n/a |
| `client_tier` | key | `dim_client[client_tier]`, through `client_id` | n/a |
| `region` | key | `dim_advisor[region]`, through the fact table's `advisor_id` (same relationship as the Power BI model) | n/a |
| `ending_aum` | **balance** | Sum of `aum` on the December snapshot of the year (`snapshot_date` = YYYY-12-01) = `[Ending AUM]` | **No.** It's a point-in-time snapshot. Add it across tiers or regions *within one year* only. |
| `ending_aum_ly` | **balance** | `ending_aum` for the same tier × region one year earlier = `[Ending AUM LY]`. Blank for 2020. | **No.** Same rule as `ending_aum`. |
| `net_flows` | **flow** | Deposits − Withdrawals summed over the calendar year = `[Net Flows]` | Yes |
| `market_change` | **flow** | `ending_aum − ending_aum_ly − net_flows` = `[Market Change]`. Blank for 2020. | Yes (it's a change over the year) |

## How to use it
For every row from **2021–2024**, and for any subtotal across tiers or regions within one of those years, `ending_aum_ly + net_flows + market_change = ending_aum`. The 2020 rows are kept so the grain is complete. `ending_aum_ly` and `market_change` are blank there because the data starts in January 2020.

Summing `ending_aum` across years gives a meaningless number. It's the same mistake as HW6's `AUM (naive SUM)`.

## Caveats on `market_change`
1. **It isn't pure market return.** It's everything that isn't net new money: investment performance, plus fees (`Advisory Fee` transactions) and any other cash effects.
2. **It includes clients joining and leaving.** A new client's first balance, or a departing client's last balance, lands in market change, not net flows. Claude Code measured this. 2024 is clean (no joiners or leavers). Earlier years are not:

   | Year | Market change | Continuing clients only | Cause |
   |---|---:|---:|---|
   | 2021 | $1,829.7M | $779.6M | 310 new clients |
   | 2022 | −$777.7M | −$1,897.0M | 343 new clients |
   | 2023 | $1,259.3M | $1,665.6M | 175 leavers |
3. **The timing windows don't line up exactly.** Snapshots are dated the 1st of the month (`YYYY-12-01`), but flows run through Dec 31. Flows from late December (about $1.0M net in 2024, 1.3% of net flows) count in this year's flows but aren't in this year's ending balance. Power BI's measures do the same, so the extract matches the model.
4. **Post-departure transactions are included.** 516 deposits and withdrawals, net $1.56M, all in 2023, are flagged (`is_post_departure_txn = 1`). This matches `[Net Flows]`, which doesn't exclude them.

## Comparing with Power BI
- **Always filter to one year.** With no year selected, `[Ending AUM]` is the 2024 balance and `[Ending AUM LY]` is the 2023 balance, but `[Net Flows]` is all five years. Power BI's unfiltered `[Market Change]` (about $1,757M) is therefore not the sum of the extract's years (about $4,318M).
- **2020:** the assignment's DAX treats a blank LY as 0, so unguarded it would show a 2020 Market Change of about $8.08B. The model uses a guarded version that returns BLANK when `[Ending AUM LY]` is blank, so the extract and Power BI agree.

**2024 firm check:** Ending AUM 12,729,572,078.86 · LY 10,644,971,737.00 · Net Flows 77,513,055.26 · Market Change 2,007,087,286.60
