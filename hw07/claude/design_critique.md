# Part E — Design critique with Claude

## How I ran it
I opened a **new** Claude chat, separate from the one that helped me build the report, so the critique wouldn't come from the same conversation that designed the pages. I attached `dashboard/page1.png` and `dashboard/page2.png` (Page 2 after a drill-through on UHNW). I told Claude the audience (Wildcat Capital's managing director) and the question ("Where did 2024 AUM growth come from — markets or new money — and which client segments and regions drove it?"). I mentioned that card visuals don't render in my environment, so the KPIs are one-row tables. Then I asked for a critique against the Week 11 checklist and the top three changes. Claude also opened `hw07.pbix` and checked my reconciled numbers.

**Claude's overall verdict:** the numbers are sound and the Page 1 titles are strong, but the charts often don't show what the titles say.

### Claude's top three changes
1. **Page 1, tier and region charts:** make new money visible. Split each stacked bar into two charts (Market Change and Net Flows), so Retail's $44.2M of flows (more than its $41.5M of market change) can be seen.
2. **Page 1, waterfall:** show the growth itself (drop the Prior-Year AUM bar) and fix the colors: one accent, gray totals, no legend or axis titles.
3. **Both pages:** use one number format ($12.73B, $2.01B, $77.5M), plain field names, and stronger Page 2 titles.

## Suggestions and my decisions

| # | Claude's suggestion | Decision | Reason |
|---|---|---|---|
| 1 | **Number formatting (top change 3):** the same page showed `12,729,572,078.86`, `12.7bn` and `$2.08B`, and the KPI values had no `$` sign. Use one format everywhere. | **Accept** (this is my before/after change) | A reader shouldn't have to convert between three formats on one page. I gave Ending AUM and Market Change the custom format `$#,0,,,.00"B"`, Net Flows `$#,0,,.0"M"`, and the waterfall's Growth Step Value `$#,0,,,.00"B"`. I set each chart's display units to None so the scaling doesn't apply twice. The page now reads $12.73B · $2.01B · $77.5M. |
| 2 | **Labeling:** axis titles are raw field names (`client_tier`, `Growth Step Value`, `Step`, "Market Change and Net Flows"), and they repeat what the labels already say. | **Accept** | The insight titles and category labels already say what each axis is. I turned off the axis titles on all three charts. Together with #1, this also fixed the waterfall's Net Flows label, which had rounded $77.5M up to "0.1bn" and now reads $0.08B. |
| 3 | **Top change 1:** replace each stacked bar with two separate bar charts (Market Change and Net Flows), so the flows segments are readable. | **Adapt** | Claude is right that the flows slivers are hard to read, and Retail is the one tier where flows exceeded market change. But the MD's question is *which segments drove growth*, and the stacked bar's total length answers that directly. Two charts with different scales would make the reader compare them. I kept the stacked bars. The tier title already states Retail's new-money lead (+$44M), and Net Flows is in each bar's tooltip. |
| 4 | **Top change 2:** filter out the Prior-Year AUM bar so the waterfall shows only Net Flows, Market Change and the $2.08B of growth; fix the colors. | **Adapt** | I kept the Prior-Year AUM bar. The bridge from last year's balance to this year's is what shows the change in context: $2.08B on a $10.64B base. Removing it would also need a hidden visual-level filter, which my filter audit would then have to explain. I took the other half: the legend and axis titles are gone and the labels are formatted. The waterfall's increase/total colors are still default (green and navy). I couldn't change them reliably on Apporto, so I'm noting it as a remaining issue. |
| 5 | **Sorting:** both bar charts sort by Market Change, not by total change as the design plan and alt text say. "The order is the same for 2024, but may not be under other filters." | **Reject** | I checked every year. Sorting by Market Change gives the **same order as sorting by total change for 2021, 2022, 2023 and 2024**, for both tiers and regions, because market change is most of the total. The risk is theoretical for this data. |
| 6 | **Page 2 accessible color:** the green AUM YoY % text (`#45CA19`) has about 2.2:1 contrast on white, under the 4.5:1 minimum, and red/green is nearly color alone. | **Accept** | Contrast is a real accessibility failure. The conditional format now uses dark green `#1E7B34` for positive values and red `#B42318` for negative. The % sign and value stay visible, so color isn't the only cue. |
| 7 | **Page 2 insight titles:** "Ending AUM by Month" is a label, and the top-10 table has no title. | **Adapt** | The table gets the title "Top 10 clients by Ending AUM". The line chart keeps its dynamic subtitle (`Subtitle Page 2`, which names the segment, year, AUM, clients and alpha). A fixed insight sentence like "UHNW AUM was flat through May…" would be wrong for other tiers, as Claude itself noted. |
| 8 | **Page 2 scope:** the page doesn't continue the question, because it shows no Net Flows or Market Change for the tier. | **Reject** | The assignment defines Page 2 as a segment profile (Ending AUM, clients, Avg AUM, Fee Yield, Alpha, trend, top 10). The flows/market split by tier is on Page 1, one click back via the back button. |

## One claim Claude made that was wrong
**"Interactions: your README and design plan list Region → Tier as Filter, and None for the waterfall. The .pbix has only Tier → Region. Clicking a bar may therefore change the waterfall."**

That's wrong. When I turned on **Format → Edit interactions** in `hw07.pbix`, all of them were already set: Tier → Region = Filter, **Region → Tier = Filter**, every visual → waterfall = **None**, and waterfall → every visual = None. The filter audit in `README.md` is accurate. Claude read part of the saved file and drew a conclusion about something it couldn't fully see.

A second, smaller error: Claude said "the year slicer overlaps the KPI row". In the screenshot, the icons above the KPI row are the hover toolbar of the selected visual (filter, focus mode, "…"), not the slicer. The visuals don't overlap.

## Before and after (accepted changes #1 and #2)
**Before:** three number formats on one page, raw axis titles, Net Flows labelled "0.1bn".

![Before](before.png)

**After:** one format ($12.73B · $2.01B · $77.5M), no raw axis titles, and Net Flows labelled $0.08B.

![After](after.png)

## Remaining issues I'm aware of
- The waterfall still uses default sentiment colors (green increase, navy total), and navy means "Market Change" in the bar charts. One accent color isn't fully applied, because the color picker wouldn't apply reliably on Apporto.
- The bar-chart axes show repeated rounded ticks ($1B, $1B, $2B).
- The Page 2 data bars add little, because the top-10 UHNW clients span only $74M–$82M.

## Claude also flagged (handled outside this log)
- `kpi_reconciliation.csv` had 43 rows, while the README described 46. I re-ran `01_reconcile_kpis.py` after re-exporting from Power BI: 46/46, 16/16, 32/32.
- Alt text was missing on the Page 1 slicers and the caveat box. I added static alt text.
- Page 2 doesn't show a risk profile carried over from Page 1. I added this to the filter audit.
