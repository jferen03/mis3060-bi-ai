# HW7 Design Plan — Where Did 2024 Growth Come From?

## 1. Audience and question
- **Audience:** Wildcat Capital's managing director, who knows the business but has about a minute for this report.
- **Question:** Where did 2024 AUM growth come from, markets or new money, and which client segments and regions drove it?
- **The 10-second takeaway:** AUM grew about $2.08B (+19.6%) in 2024, and **about 96% of that came from markets, not new money** (organic growth was only 0.7%). UHNW clients drove most of the market gain, while Retail brought in the most new money.

## 2. Wireframes
| Page | File |
|---|---|
| Page 1: Growth Drivers | `design/wireframe_page1.png` |
| Page 2: Segment Detail (drill-through) | `design/wireframe_page2.png` |

Each box in the wireframes lists the visual, its fields and measures, and the question it answers.

**Card visuals:** as in HW6, card visuals don't render on Apporto. Each "card" is therefore a one-value **table visual**, styled to look like a card: no gridlines, a large value font, and the measure name as the column header.

## 3. Visual choices (Week 11 reasoning)

### Page 1
| Visual | Data types | Measures | Analysis type | Why this visual |
|---|---|---|---|---|
| KPI "cards" (Ending AUM, Net Flows, Market Change, Organic Growth Rate) | none (single values) | 1 each (AUM YoY % as Ending AUM's comparison) | Single headline number | One number answers "how much?". A chart would add nothing. |
| Waterfall: 2024 AUM bridge | 1 categorical (Growth Step: Prior-Year AUM, Net Flows, Market Change) | 1 (`[Growth Step Value]`) | **Composition of change** (how a starting value becomes an ending value) | A waterfall is built for "start + pieces = end". It shows the $77.5M flows step as a sliver next to the $2.01B market step, which is the point of the report. The axis starts at zero. |
| Stacked bar: change by client tier | 1 categorical (`client_tier`, 3 values) | 2 (Net Flows, Market Change) | **Comparison** across categories **plus composition** within each | Horizontal bars make category labels easy to read. Stacking shows the total change and its split in one bar. Sorted by size. |
| Stacked bar: change by region | 1 categorical (`dim_advisor[region]`, 5 values) | 2 (Net Flows, Market Change) | Comparison plus composition | Same encoding as the tier chart, so the reader learns it once. Sorted by size. |
| Text box: Market Change caveat | — | — | — | Required, and it keeps "Market Change" from being read as pure investment return. |

### Page 2
| Visual | Data types | Measures | Analysis type | Why this visual |
|---|---|---|---|---|
| Cards (Ending AUM, Ending Clients, Avg AUM per Client, Fee Yield, AUM-Weighted Alpha + Alpha Signal) | none | 1 each | Single headline numbers | A segment profile at a glance. |
| Line chart: segment AUM trend | 1 temporal (month), continuous | 1 (`[Ending AUM]`) | **Trend over time** | Lines are the standard encoding for change over continuous time. It shows the 12 month-end balances of the selected year. *Changed from the wireframe draft:* I first planned 2020–2024, but on a drill-through page with Keep all filters on, the year filter reaches every visual, so the axis only has the selected year's months. |
| Table: top 10 clients | 1 categorical (client) | 3 (Ending AUM, AUM YoY %, AUM-Weighted Alpha) | **Ranking** with exact values | A table gives exact values. Data bars add a quick sense of size, and the Top N filter keeps it to 10 rows. |

### Principles applied
- **Sorting:** every bar chart is sorted by total change, largest first.
- **One accent:** Market Change is the accent (blue `#257DE0`), Net Flows is a light blue-gray (`#A9C4E8`), and totals are gray (`#9C9C9C`). The waterfall uses the same colors (Increase = blue, Total = gray). The two blues differ mainly in lightness, so they stay distinct under color-vision deficiency.
- **Bars from zero:** the waterfall and bar axes start at $0.
- **Accessible color:** the colors are never the only cue. Series are labelled in the legend and in data labels, and every visual has alt text.
- **Insight titles:** each title states the finding, not the field names. The Page 1 title is a dynamic measure (see section 6).

## 4. Interaction plan
- **Slicers:** `dim_date[year]` (dropdown, saved with **2024** selected) and `dim_client[risk_profile]` (dropdown, All by default). I chose risk profile as the second slicer because it doesn't fight the tier and region charts, which would empty out if they were also filtered by a tier or region slicer.
- **Edited interactions:**
  - Tier bar → region bar: **Filter** instead of the default highlight. Clicking UHNW shows the region split *for UHNW*, which is easier to read than a partial highlight inside stacked bars.
  - Region bar → tier bar: **Filter** (same reason).
  - Waterfall → all visuals: **None**. Growth Step is a disconnected table, so a click on it means nothing to other visuals. Setting None makes that explicit.
  - The cards keep the default (they respond to bar clicks).
- **Drill-through:** Page 2 drills through on `dim_client[client_tier]` with **Keep all filters = On**, so the year and risk-profile selections carry over. To use it, right-click a tier bar → Drill through → Segment Detail. A back button sits top-left on Page 2.
- **Tooltip:** the tier and region bars add `[Organic Growth Rate]` and `[AUM YoY %]` to the default tooltip, so a reader can compare segments by rate, not just dollars.

## 5. Prototypes with Claude (before Power BI)

### The extract
`scripts/00_make_extract.py` builds `data/growth_extract.csv` (75 rows: year × tier × region) with pandas from the HW6 source CSVs. `data/README.md` labels `ending_aum` and `ending_aum_ly` as **balances** and `net_flows` and `market_change` as **flows**. Claude Code's review and my changes are in `README.md`.

### The options Claude produced (`design/prototypes/`)
I gave Claude the CSV and its README and asked for at least three Power BI-buildable ways to show the flows-vs-market split.

| Option | File | Strengths (Week 11 terms) | Weaknesses |
|---|---|---|---|
| 1. Waterfall | `option1_waterfall.png` | Built for composition of change: start + pieces = end. Bars from zero make the tiny flows step honest. | Firm level only (no tier or region). Power BI colors waterfall bars by increase/decrease, not by category. |
| 2. Stacked bar by tier | `option2_stacked_bar_tier.png` | Comparison and composition in one bar. Sorted. Shows UHNW's dominance in dollars. | The flows segment is nearly invisible for UHNW ($8.1M next to $1.57B). The data labels have to carry it. |
| 3. 100% stacked bar by region | `option3_100pct_stacked_region.png` | Isolates the *share* of growth from flows. Shows every region under 5%. | Hides size: Midwest ($60M) and Northeast ($735M) get bars of the same length. The MD's question asks "which drove it", which is about dollars. |
| 4. Two bar charts, one per measure | `option4_small_multiples_tier.png` | Each measure gets its own axis, so net flows are readable (Retail $44M leads). | The reader has to compare two scales, and the tier order flips between panels (see below). |

### What I'll build and why
- **Firm-level split: Option 1 (waterfall).** It answers the headline "markets or new money?" in one glance. I'll build it with a small disconnected `Growth Step` table so the first bar is last year's AUM and the total bar is this year's.
- **Tier and region: Option 2 (stacked bar, absolute dollars)**, sorted, with data labels on both segments. The question asks *which* segments *drove* growth, which is a dollar comparison. Option 3 would hide that UHNW's change is about 18× Retail's.
- **Kept as a fallback:** Option 4. If the flows segments turn out unreadable in Power BI, I'll switch the tier chart to this, with the panels in one shared order.
- **Adapted:** the prototypes use two accent colors (blue and orange). For the build I changed to one accent (Market Change in blue, Net Flows in light blue-gray) to follow the one-accent principle.

### What Claude got wrong
1. **Garbled labels on the first render.** Any label with two dollar signs (for example "$1.58B (flows $8.1M)") was treated as math notation and rendered in italics with the dollar signs gone. Claude caught it when it looked at its own images and re-rendered them.
2. **Inconsistent sorting in Option 4.** Each panel was sorted on its own, so the tier order flips (Retail first on the left, UHNW first on the right). A reader comparing panels row by row would match the wrong tiers.
3. **The Option 3 title overclaims.** "In every region, net flows were under 5% of 2024 growth" is true, but the 100% bars make the five regions look equally important. The chart hides the dollar differences the title skips over.
4. **Adding balances across years: checked, not made.** I checked that no prototype sums `ending_aum` across years. Every chart uses only the 2024 rows, and the 2020 blanks are excluded.

## 6. Claude-assisted formatting measure
Page 1 uses three dynamic insight titles: `Title Page 1` (waterfall), `Title Tier` and `Title Region`. Each is set through Format → General → Title → fx → Field value. Claude drafted all three, and I tested each with a DAX query for 2024 and 2022 before adding it to the model. This section documents `Title Region`, the one I changed.

### Claude's draft
```DAX
Title Region =
VAR topChg = MAXX ( TOPN ( 1, VALUES ( dim_advisor[region] ), [Ending AUM] - [Ending AUM LY] ), dim_advisor[region] )
RETURN
    IF ( ISBLANK ( [Ending AUM LY] ), "AUM change by region",
        topChg & " led regions ("
            & FORMAT ( CALCULATE ( [Ending AUM] - [Ending AUM LY], dim_advisor[region] = topChg ) / 1e6, "+$#,0;-$#,0" )
            & "M); markets drove most of the change in every region" )
```

### My final DAX
```DAX
Title Region =
VAR topChg = MAXX ( TOPN ( 1, VALUES ( dim_advisor[region] ), [Ending AUM] - [Ending AUM LY] ), dim_advisor[region] )
VAR nRegions = COUNTROWS ( VALUES ( dim_advisor[region] ) )
VAR nMarket = COUNTROWS ( FILTER ( VALUES ( dim_advisor[region] ), ABS ( [Market Change] ) > ABS ( [Net Flows] ) ) )
RETURN
    IF ( ISBLANK ( [Ending AUM LY] ), "AUM change by region",
        topChg & " led regions ("
            & FORMAT ( CALCULATE ( [Ending AUM] - [Ending AUM LY], dim_advisor[region] = topChg ) / 1e6, "+$#,0;-$#,0" )
            & "M); markets drove most of the change in "
            & IF ( nMarket = nRegions, "every region", nMarket & " of " & nRegions & " regions" ) )
```

### What I changed and why
- **The second half of the title was hard-coded.** Claude's draft computed the leading region, but "markets drove most of the change in every region" was fixed text. It was true for 2024, but nothing checked it. Because the title changes with the year slicer, a reader picking another year would see a claim the measure never tested. An insight title has to be as reliable as the numbers it summarizes.
- **The fix:** the measure now counts the regions where |Market Change| > |Net Flows|. It says "every region" only when that count equals the number of regions in the filter context, and otherwise "*n* of *N* regions". Using `VALUES(dim_advisor[region])` means it also works when the risk-profile slicer or a tier click narrows the context.
- **Result by year:** the claim holds every year, so the visible title is unchanged, but now the measure verifies it:

  | Year | Title |
  |---|---|
  | 2021 | Northeast led regions (+$615M); markets drove most of the change in every region |
  | 2022 | Midwest led regions (+$27M); markets drove most of the change in every region |
  | 2023 | Northeast led regions (+$510M); markets drove most of the change in every region |
  | 2024 | Northeast led regions (+$735M); markets drove most of the change in every region |

- **Known limitation I kept:** in 2022, "Midwest led regions (+$27M)" is accurate, but most regions *fell* that year, so "led" sounds more positive than the year was. The report is built around 2024, where every region grew, so I left the wording as it is.

**The other two titles:** I kept Claude's drafts for `Title Page 1` and `Title Tier` unchanged. I checked that they handle a falling year: `Title Page 1` for 2022 reads "2022 AUM fell $0.70B: markets -$0.78B, net new money +$76M".
