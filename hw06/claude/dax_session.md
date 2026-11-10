# Part D — Claude Desktop session: `AUM-Weighted Alpha` (measure 9)

Workflow: **Draft → Test → Debug → Review**

---

## Prompt 1 — Draft  *(paste into Claude Desktop, then paste the metadata from `model_metadata.md` where shown)*

> I'm building a Power BI semantic model for Wildcat Capital, a wealth manager. Below is my model metadata (tables, columns, relationships) exported with INFO.VIEW.
>
> **[the full contents of `model_metadata.md` were pasted here]**
>
> Things the metadata can't tell you:
> - **Grain:** `fact_portfolio_snapshot` has one row per client per monthly snapshot. `snapshot_date` is always the 1st of the month (2020-01-01 to 2024-12-01, 60 snapshots). It relates to `dim_date[date]`, which is marked as the date table. `dim_client` filters it on `client_id`.
> - **Additivity:** `aum` is a **balance**. It adds up across clients but **not across time**. `active_alpha_ytd` is a **year-to-date** active return (portfolio return minus benchmark return), stored as a decimal (0.02 = 2%). It's a ratio, so it can't be summed or simply averaged.
> - `is_return_suspect` is an integer flag (1 = return data is unreliable).
>
> **Business definition:** `AUM-Weighted Alpha` = `active_alpha_ytd` weighted by `aum`, measured **at the last snapshot in the current filter context only**, **excluding rows where `is_return_suspect = 1`**. It must work in a card (no filter), in a table by `dim_date[year]`, and in a table by `dim_client[client_tier]` filtered to 2024.
>
> Please give me:
> 1. The DAX measure (to go in my `_Measures` table)
> 2. An explanation of its filter context: how the last date is found, how the suspect filter interacts with it, and what happens at the grand total and on a year row
> 3. A DAX query I can run in DAX query view to test it by year and by tier for 2024

### Claude's response

1. The measure
DAX
AUM-Weighted Alpha =
VAR _LastSnap =
    MAX ( fact_portfolio_snapshot[snapshot_date] )
VAR _Numerator =
    CALCULATE (
        SUMX (
            fact_portfolio_snapshot,
            fact_portfolio_snapshot[aum] * fact_portfolio_snapshot[active_alpha_ytd]
        ),
        KEEPFILTERS ( fact_portfolio_snapshot[snapshot_date] = _LastSnap ),
        KEEPFILTERS ( fact_portfolio_snapshot[is_return_suspect] <> 1 )
    )
VAR _Denominator =
    CALCULATE (
        SUM ( fact_portfolio_snapshot[aum] ),
        KEEPFILTERS ( fact_portfolio_snapshot[snapshot_date] = _LastSnap ),
        KEEPFILTERS ( fact_portfolio_snapshot[is_return_suspect] <> 1 )
    )
RETURN
    DIVIDE ( _Numerator, _Denominator )

Set the format to Percentage (2 decimals), because the result is a decimal like 0.0123.

2. How the filter context works

How the last date is found. _LastSnap is MAX over the fact table’s own snapshot_date, evaluated in whatever context the visual provides. It does not use LASTDATE(dim_date[Date]). dim_date is a daily calendar, so its last date in 2024 is 2024-12-31, which has no snapshot, and the measure would return blank. Taking the max from the fact column always gives a date that actually has data. Filters from dim_date (Year) and from dim_client (tier) both reach the fact table through your one-to-many relationships, so the MAX respects them.

Why it’s a weighted ratio. The measure computes Σ(aum × alpha) ÷ Σ(aum) over a single date. Because only one date is used, the balance never gets added across months. Because the numerator and denominator are summed separately before dividing, the ratio is never summed or averaged.

How the suspect filter interacts with the date. The last date is found before suspect rows are excluded, so it’s chosen from all rows in context. Suspect rows are then removed from both the numerator and the denominator. That second part matters: if suspect AUM stayed in the denominator, the result would be pulled toward zero. If a client’s latest row is suspect, that client simply drops out. The measure does not fall back to an earlier, clean month for that client, which matches “at the last snapshot only.”

KEEPFILTERS adds these two conditions on top of the existing context instead of replacing any filter already on those columns. For example, if someone puts a snapshot_date slicer on the page, the slicer is still respected.
<> 1 keeps rows where the flag is 0 or blank, so the measure excludes exactly the rows flagged 1, as your definition says.

Card (no filters): _LastSnap = 2024-12-01. The result is the AUM-weighted alpha of all non-suspect clients on that date.

Table by dim_date[Year]:

Year row: the Year filter limits the fact table to that year, so _LastSnap = Dec 1 of that year. Because the alpha is year-to-date, the December snapshot is close to that year’s full-year active return.
Grand total: there’s no year filter, so _LastSnap = 2024-12-01. The total equals the 2024 row. It is not a sum or an average of the five years. That’s correct for a point-in-time measure, but it may surprise people reading the report, so consider hiding the total or labeling it.

Table by client_tier, filtered to 2024: each tier row finds its own last snapshot within 2024 (normally 2024-12-01). The total is all tiers on that date, which works out to an AUM-weighted average of the tier rows. One edge case: a client who left before December 2024 has no Dec-2024 row, so they don’t count. That’s the correct treatment for a balance.

Two things to check in your model:

Is dim_date really marked as a date table? Your metadata shows an auto-generated LocalDateTable_30b0… attached to dim_date[date]. Power BI removes that table once a table is marked as a date table, so the marking may not have taken. Re-mark it under Table tools → Mark as date table, and consider turning off Auto date/time. The measure works either way because it filters the fact column, not dim_date.
Which Year column the visual uses: use dim_date[Year] in visuals, not fact_portfolio_snapshot[Year]. Both would work for this measure, but mixing them across visuals gets confusing.

Optional: if a non-suspect row can have aum filled in but active_alpha_ytd blank, that AUM would sit in the denominator with nothing in the numerator. To prevent that, add KEEPFILTERS ( NOT ISBLANK ( fact_portfolio_snapshot[active_alpha_ytd] ) ) to both CALCULATEs.

3. Test query (DAX query view)

The DEFINE block creates the measure just for this query, so you can test it before adding it to _Measures. If the measure already exists in the model, the query version overrides it while the query runs. The helper columns show which date was used and how much AUM was included or excluded.

DAX
DEFINE
    MEASURE _Measures[AUM-Weighted Alpha] =
        VAR _LastSnap = MAX ( fact_portfolio_snapshot[snapshot_date] )
        VAR _Num =
            CALCULATE (
                SUMX ( fact_portfolio_snapshot,
                    fact_portfolio_snapshot[aum] * fact_portfolio_snapshot[active_alpha_ytd] ),
                KEEPFILTERS ( fact_portfolio_snapshot[snapshot_date] = _LastSnap ),
                KEEPFILTERS ( fact_portfolio_snapshot[is_return_suspect] <> 1 )
            )
        VAR _Den =
            CALCULATE (
                SUM ( fact_portfolio_snapshot[aum] ),
                KEEPFILTERS ( fact_portfolio_snapshot[snapshot_date] = _LastSnap ),
                KEEPFILTERS ( fact_portfolio_snapshot[is_return_suspect] <> 1 )
            )
        RETURN DIVIDE ( _Num, _Den )

    MEASURE _Measures[_t Last Snapshot] =
        MAX ( fact_portfolio_snapshot[snapshot_date] )

    MEASURE _Measures[_t AUM Used] =
        VAR _LastSnap = MAX ( fact_portfolio_snapshot[snapshot_date] )
        RETURN CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ),
            KEEPFILTERS ( fact_portfolio_snapshot[snapshot_date] = _LastSnap ),
            KEEPFILTERS ( fact_portfolio_snapshot[is_return_suspect] <> 1 ) )

    MEASURE _Measures[_t Suspect AUM Excluded] =
        VAR _LastSnap = MAX ( fact_portfolio_snapshot[snapshot_date] )
        RETURN CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ),
            KEEPFILTERS ( fact_portfolio_snapshot[snapshot_date] = _LastSnap ),
            KEEPFILTERS ( fact_portfolio_snapshot[is_return_suspect] = 1 ) )

-- Card (no filter)
EVALUATE
ROW (
    "Last Snapshot", [_t Last Snapshot],
    "AUM-Weighted Alpha", [AUM-Weighted Alpha]
)

-- By year, with grand total
EVALUATE
SUMMARIZECOLUMNS (
    ROLLUPADDISSUBTOTAL ( dim_date[Year], "Is Total" ),
    "Last Snapshot", [_t Last Snapshot],
    "AUM Used", [_t AUM Used],
    "Suspect AUM Excluded", [_t Suspect AUM Excluded],
    "AUM-Weighted Alpha", [AUM-Weighted Alpha]
)
ORDER BY [Is Total], dim_date[Year]

-- By client tier, 2024 only, with grand total
EVALUATE
SUMMARIZECOLUMNS (
    ROLLUPADDISSUBTOTAL ( dim_client[client_tier], "Is Total" ),
    TREATAS ( { 2024 }, dim_date[Year] ),
    "Last Snapshot", [_t Last Snapshot],
    "AUM Used", [_t AUM Used],
    "Suspect AUM Excluded", [_t Suspect AUM Excluded],
    "AUM-Weighted Alpha", [AUM-Weighted Alpha]
)
ORDER BY [Is Total], dim_client[client_tier]

The three EVALUATEs each produce their own result grid, which you can switch between with the results dropdown. If the measure is correct, you should see:

The card value equals both the year table’s 2024 row and its grand-total row.
The tier table’s total also equals the 2024 value.
Each year row shows a December Last Snapshot.
The tier total’s AUM Used equals the sum of the tier rows’ AUM Used.

### Test query results (run in DAX query view on `hw06.pbix`, as written, with no edits)

The query ran without errors. All three result grids are below.

**Grid 1: Card (no filter)**

| Last Snapshot | AUM-Weighted Alpha |
|---|---:|
| 2024-12-01 | 0.014479946800564277 |

**Grid 2: By `dim_date[year]`, with grand total**

| year | Is Total | Last Snapshot | AUM Used | Suspect AUM Excluded | AUM-Weighted Alpha |
|---|---|---|---:|---:|---:|
| 2020 | false | 2020-12-01 | 8,120,077,423.96 | 10,113,365.41 | -0.006801702781131989 |
| 2021 | false | 2021-12-01 | 10,003,159,502.72 | 7,142,446.39 | -0.0015743692248397741 |
| 2022 | false | 2022-12-01 | 9,302,568,019.09 | 5,591,267.44 | 0.02849406991081533 |
| 2023 | false | 2023-12-01 | 10,627,010,218.78 | 17,961,518.22 | 0.01768904713557521 |
| 2024 | false | 2024-12-01 | 12,714,028,572.76 | 15,543,506.10 | 0.014479946800564277 |
| *(total)* | true | 2024-12-01 | 12,714,028,572.76 | 15,543,506.10 | 0.014479946800564277 |

**Grid 3: By `dim_client[client_tier]`, 2024 only, with grand total**

| client_tier | Is Total | Last Snapshot | AUM Used | Suspect AUM Excluded | AUM-Weighted Alpha |
|---|---|---|---:|---:|---:|
| HNW | false | 2024-12-01 | 2,548,521,154.33 | *(blank)* | 0.013988042826855621 |
| Retail | false | 2024-12-01 | 517,908,991.79 | 15,543,506.10 | 0.02404100892382476 |
| UHNW | false | 2024-12-01 | 9,647,598,426.64 | *(blank)* | 0.014096625252727852 |
| *(total)* | true | 2024-12-01 | 12,714,028,572.76 | 15,543,506.10 | 0.014479946800564277 |

**Checked against Claude's expectations:** the card equals the 2024 row and the year-table total. The tier-table total equals the 2024 value. Every year row's Last Snapshot is a December 1. The tier rows' AUM Used adds up to the total (2,548,521,154.33 + 517,908,991.79 + 9,647,598,426.64 = 12,714,028,572.76). All of Dec 2024's suspect AUM is in Retail.

---

## Prompt 2 — Test / Debug

> I ran your measure and test query in DAX query view. It ran as written with no errors. Results: grand total 0.014480, by year 2020 −0.006802, 2021 −0.001574, 2022 0.028494, 2023 0.017689, 2024 0.014480; by tier for 2024 HNW 0.013988, Retail 0.024041, UHNW 0.014097. Suspect AUM excluded in Dec 2024 was $15,543,506.10, and all of it is in Retail. My independent pandas calculation matches every value to 6 decimals.
>
> My existing measure finds the last date with `LASTNONBLANK ( dim_date[date], CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ) ) )` instead of `MAX ( fact_portfolio_snapshot[snapshot_date] )`, and it leaves blank-alpha rows out of the denominator. Are the two versions equivalent? When would they give different answers? Also, what would the measure return for 2024 if I removed the last-date filter and weighted all twelve months together, and why would that be wrong?

### Claude's response

Short answer: yes. On your data the two versions are equivalent, and they can diverge only in a few edge cases. Weighting all twelve months together would blend twelve different YTD horizons and count every client about 12 times, so it would not measure 2024 alpha.

1. Is the LASTNONBLANK version equivalent?

The two approaches find the date differently:

MAX(fact[snapshot_date]) scans the fact column once and returns the latest date that has any row in the current context.
LASTNONBLANK(dim_date[date], CALCULATE(SUM(aum))) steps backward through the visible dim_date dates. At each date the CALCULATE triggers context transition, and it returns the last date where SUM(aum) isn’t blank.

With your data both land on the Dec 1 snapshot in every context, so the date logic is equivalent. They would give different answers in these cases:

Situation	MAX	LASTNONBLANK
Rows exist on the latest date but every aum there is blank	Picks that date, and the measure returns blank	Skips back to the previous month that has AUM
Latest date’s AUM sums to exactly 0	Picks it	Also picks it, because 0 isn’t blank
A fact snapshot_date is missing from dim_date (broken referential integrity)	Still finds it, because it reads the fact column and the measure filters the fact column	Can’t find it, because it only iterates dim_date dates
Performance	One storage-engine scan	Iterates about 1,800 daily dates with context transition. Fine at this size, but slower in principle

Neither version looks at the suspect flag when choosing the date, so both handle a fully suspect last month the same way: that month still wins, and its result is blank.

About the blank-alpha exclusion: this is the difference that can actually change the numbers. If a non-suspect row on the last date has aum filled in but active_alpha_ytd blank:

My version keeps that AUM in the denominator. The row contributes 0 to the numerator, so it drags the result toward 0.
Your version drops the row entirely.

Pandas behaves like my version unless you called dropna, because a NaN product is skipped in .sum() while its aum still counts in the denominator. Since every value matched to 6 decimals, there are probably no blank-alpha rows on any year-end snapshot. The first query below confirms that. If the count is 0, the two measures give identical results for every visual you listed. Either way, your treatment is the better rule: an unknown alpha shouldn’t count as 0% alpha.

2. What happens if you weight all twelve months of 2024 together

Without the last-date filter, the 2024 result becomes:

$$\frac{\sum_{m=\text{Jan}}^{\text{Dec}} \sum_{c} \text{aum}_{c,m} \cdot \alpha^{\text{YTD}}_{c,m}}{\sum_{m}\sum_{c} \text{aum}_{c,m}}$$

I can’t give you the exact number without your data. The second query below computes it next to the month-by-month path, so you can see it directly. It’s wrong for two separate reasons:

aum is a balance, so it can’t be added across time. The denominator is about 12× the firm’s actual AUM, with each client counted once per month. A client who joined in October gets 3/12 of the weight of a client who was there all year, and a client whose AUM grew late in the year counts mostly at their smaller early balances. The weights stop meaning “money managed at the measurement point.”
YTD returns are cumulative, so averaging them mixes time horizons. January’s value covers one month of active return and December’s covers twelve. Averaging them gives roughly the average point along the YTD path, not where the year ended.
If alpha built up steadily, the blend comes out at around half of the 0.0145 year-end figure.
If alpha spiked mid-year and then gave some back, the blend can be larger than the year-end figure.
Either way it describes the shape of the path, not 2024 performance.

The last-snapshot rule fixes both problems: one date means each client’s AUM counts once, and the December YTD value covers the full year.

3. Queries to confirm both points
DAX
DEFINE
    MEASURE _Measures[AUM-Weighted Alpha] =
        VAR _LastSnap = MAX ( fact_portfolio_snapshot[snapshot_date] )
        RETURN DIVIDE (
            CALCULATE ( SUMX ( fact_portfolio_snapshot,
                    fact_portfolio_snapshot[aum] * fact_portfolio_snapshot[active_alpha_ytd] ),
                KEEPFILTERS ( fact_portfolio_snapshot[snapshot_date] = _LastSnap ),
                KEEPFILTERS ( fact_portfolio_snapshot[is_return_suspect] <> 1 ) ),
            CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ),
                KEEPFILTERS ( fact_portfolio_snapshot[snapshot_date] = _LastSnap ),
                KEEPFILTERS ( fact_portfolio_snapshot[is_return_suspect] <> 1 ) ) )

    MEASURE _Measures[_t All-Months Weighted] =
        DIVIDE (
            CALCULATE ( SUMX ( fact_portfolio_snapshot,
                    fact_portfolio_snapshot[aum] * fact_portfolio_snapshot[active_alpha_ytd] ),
                KEEPFILTERS ( fact_portfolio_snapshot[is_return_suspect] <> 1 ) ),
            CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ),
                KEEPFILTERS ( fact_portfolio_snapshot[is_return_suspect] <> 1 ) ) )

    MEASURE _Measures[_t Blank-Alpha Rows at Last Snap] =
        VAR _LastSnap = MAX ( fact_portfolio_snapshot[snapshot_date] )
        RETURN COUNTROWS ( FILTER ( fact_portfolio_snapshot,
            fact_portfolio_snapshot[snapshot_date] = _LastSnap
                && fact_portfolio_snapshot[is_return_suspect] <> 1
                && NOT ISBLANK ( fact_portfolio_snapshot[aum] )
                && ISBLANK ( fact_portfolio_snapshot[active_alpha_ytd] ) ) ) + 0

-- 1) Does the blank-alpha difference ever apply? (0 everywhere = measures identical)
EVALUATE
SUMMARIZECOLUMNS (
    ROLLUPADDISSUBTOTAL ( dim_date[Year], "Is Total" ),
    "Blank-Alpha Rows", [_t Blank-Alpha Rows at Last Snap]
)

-- 2) 2024: correct year-end value vs. the all-months blend
EVALUATE
SUMMARIZECOLUMNS (
    TREATAS ( { 2024 }, dim_date[Year] ),
    "Year-End (correct)", [AUM-Weighted Alpha],
    "All 12 Months Blended", [_t All-Months Weighted]
)

-- 3) The YTD path through 2024 that the blend averages over
EVALUATE
SUMMARIZECOLUMNS (
    dim_date[Month],
    TREATAS ( { 2024 }, dim_date[Year] ),
    "AUM-Weighted Alpha (YTD at month)", [AUM-Weighted Alpha]
)
ORDER BY dim_date[Month]

---

## Prompt 3 — Review  *(optional)*

> Review the final measure for edge cases: a filter context with no snapshot rows, a client whose only row at the last date is a suspect, and blank alpha values. Is anything about the denominator wrong?

> **TODO:** paste Claude's full response here
