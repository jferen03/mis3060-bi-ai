# HW6 — DAX Measure Library: AUM & Performance

All of my measures are in the `_Measures` table in `powerbi/hw06.pbix`. A few facts about the data shape every measure here:

- `fact_portfolio_snapshot` has **one row per client per month**. There are 60 monthly snapshots, each dated the 1st (2020-01-01 to 2024-12-01).
- `aum` is a **balance**. It can be added across clients, but not across months.
- `active_alpha_ytd` is a **year-to-date** return stored as a decimal (0.02 = 2%).

I used three additivity patterns:
- **SUM** for flows such as fees and deposits, which add up over time.
- **Last balance** for AUM: add across clients, but take only the last snapshot in the filter.
- **Recompute-and-weight** for ratios: build the ratio from its sums in the current filter, instead of averaging ratios.

Every number below is checked against pandas in `reports/measure_reconciliation.csv` (91 rows, all match).

---

## Base measures (from the ICEs)

```DAX
Total Fees = SUM ( fact_fees[amount] )

Net Flows =
    CALCULATE ( SUM ( fact_transactions[amount] ), fact_transactions[txn_type] = "Deposit" )
  - CALCULATE ( SUM ( fact_transactions[amount] ), fact_transactions[txn_type] = "Withdrawal" )
```
Both are plain **SUM** measures, because fees and cash flows are additive over time. Format: Currency, 0 decimals.

---

## 0. AUM (naive SUM) — wrong on purpose, not used on the report
```DAX
AUM (naive SUM) = SUM ( fact_portfolio_snapshot[aum] )
```
- **Pattern:** plain SUM, which is the wrong pattern for a balance.
- **What it means for a manager:** nothing useful. It adds every month's balance together, so the grand total is $566.68B when Wildcat really manages $12.73B. I kept it only to show the mistake, and pandas makes the same mistake when you sum the column.
- **Format:** Currency, 0 decimals.

## 1. Ending AUM
```DAX
Ending AUM =
CALCULATE (
    SUM ( fact_portfolio_snapshot[aum] ),
    LASTNONBLANK ( dim_date[date], CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ) ) )
)
```
- **Pattern:** last balance.
- **How it works:** `LASTNONBLANK` walks the dates in the current filter and finds the last one that has any AUM. That's the latest monthly snapshot, not Dec 31, which has no data. Then it sums every client's balance on that one date.
- **What it means for a manager:** how much money we manage as of the latest month-end in whatever period, tier or client is selected.
- **Format:** Currency, 0 decimals.

## 2. Ending Clients
```DAX
Ending Clients =
CALCULATE (
    DISTINCTCOUNT ( fact_portfolio_snapshot[client_id] ),
    LASTNONBLANK ( dim_date[date], CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ) ) )
)
```
- **Pattern:** last balance. It's a count taken on the same last date as Ending AUM.
- **What it means for a manager:** how many clients have money with us right now (2,325 at Dec 2024).
- **Format:** Whole number.

## 3. Avg AUM per Client
```DAX
Avg AUM per Client = DIVIDE ( [Ending AUM], [Ending Clients] )
```
- **Pattern:** recompute. It divides two last-balance measures in the current filter and never averages averages.
- **What it means for a manager:** the size of a typical relationship ($5.48M firm-wide), which shows whether we're growing through more clients or bigger ones.
- **Format:** Currency, 0 decimals.

## 4. Ending AUM LY and AUM YoY %
```DAX
Ending AUM LY = CALCULATE ( [Ending AUM], SAMEPERIODLASTYEAR ( dim_date[date] ) )

AUM YoY % = DIVIDE ( [Ending AUM] - [Ending AUM LY], [Ending AUM LY] )
```
- **Pattern:** last balance, shifted back one year. YoY is a recomputed ratio.
- **What it means for a manager:** how much AUM grew compared with a year ago (19.6% in 2024), from markets and new money combined.
- **Format:** Currency, 0 decimals / Percentage, 1 decimal.

## 5. Ending AUM PM and AUM MoM %
```DAX
Ending AUM PM = CALCULATE ( [Ending AUM], DATEADD ( dim_date[date], -1, MONTH ) )

AUM MoM % = DIVIDE ( [Ending AUM] - [Ending AUM PM], [Ending AUM PM] )
```
- **Pattern:** last balance, shifted back one month. MoM is a recomputed ratio.
- **What it means for a manager:** the short-term trend. December 2024 was up 4.2% on November.
- **Format:** Currency, 0 decimals / Percentage, 2 decimals.

## 6. Avg Monthly AUM
```DAX
Avg Monthly AUM =
DIVIDE (
    SUM ( fact_portfolio_snapshot[aum] ),
    DISTINCTCOUNT ( fact_portfolio_snapshot[snapshot_date] )
)
```
- **Pattern:** recompute. The sum of the balances divided by the number of snapshots gives the average balance.
- **What it means for a manager:** the average amount we managed during the period. That's the fair base for monthly fees, since fees build up all year, not just in December.
- **Format:** Currency, 0 decimals.

## 7. Fee Yield (bps)
```DAX
Fee Yield (bps) =
DIVIDE ( [Total Fees] * 12 * 10000, SUM ( fact_portfolio_snapshot[aum] ) )
```
- **Pattern:** recompute-and-weight across **two fact tables**. Fees come from `fact_fees` and AUM from `fact_portfolio_snapshot`; they only connect through `dim_date` and `dim_client`.
- **Why ×12:** fees ÷ the sum of the monthly AUM equals fees ÷ (number of months × average AUM), so multiplying by 12 annualizes it. Multiplying by 10,000 converts it to basis points.
- **What it means for a manager:** how much fee revenue we actually earn per dollar managed, per year (about 43 bps).
- **Format:** Decimal number, 1 decimal.

## 8. Organic Growth Rate
```DAX
Organic Growth Rate = DIVIDE ( [Net Flows], [Ending AUM LY] )
```
- **Pattern:** recompute. It's a flow (net new money) divided by last year's ending balance.
- **What it means for a manager:** how much we grew from clients adding money, with market gains left out.
- **Format:** Percentage, 1 decimal.

## 9. AUM-Weighted Alpha
```DAX
AUM-Weighted Alpha =
VAR LastDt =
    LASTNONBLANK ( dim_date[date], CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ) ) )
RETURN
CALCULATE (
    DIVIDE (
        SUMX ( fact_portfolio_snapshot,
               fact_portfolio_snapshot[aum] * fact_portfolio_snapshot[active_alpha_ytd] ),
        SUMX ( FILTER ( fact_portfolio_snapshot,
                        NOT ISBLANK ( fact_portfolio_snapshot[active_alpha_ytd] ) ),
               fact_portfolio_snapshot[aum] )
    ),
    LastDt,
    fact_portfolio_snapshot[is_return_suspect] <> 1
)
```
- **Pattern:** recompute-and-weight, at the last snapshot only.
- **How it works:** `LastDt` is worked out first, before the suspect rows are removed, so the date stays the real last snapshot. Then the measure keeps only that date, drops the suspect rows, and calculates Σ(aum × alpha) ÷ Σ(aum). Rows with no alpha are left out of the denominator.
- **What it means for a manager:** how much we're beating or trailing benchmarks this year, with big accounts counting more (1.45% in 2024).
- **Format:** Percentage, 2 decimals.

## 10. Alpha Signal
```DAX
Alpha Signal =
VAR a = [AUM-Weighted Alpha]
RETURN
SWITCH (
    TRUE (),
    ISBLANK ( a ), BLANK (),
    a >= 0.02,  "Outperforming",
    a <= -0.02, "Lagging",
    "In line"
)
```
- **Pattern:** a text label built on measure 9, so it follows the same filter logic.
- **What it means for a manager:** a quick flag that doesn't need reading percentages. 2022 and 2024 Retail are the only "Outperforming" rows. Alpha is stored as a decimal, so ±0.02 means ±2%.
- **Format:** text (no number format).

## 11. Top 10 Client Share
```DAX
Top 10 Client Share =
VAR LastDt =
    LASTNONBLANK ( dim_date[date], CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ) ) )
VAR Top10 =
    TOPN (
        10,
        VALUES ( dim_client[client_id] ),
        CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ), LastDt )
    )
RETURN
DIVIDE (
    CALCULATE ( SUM ( fact_portfolio_snapshot[aum] ), LastDt, Top10 ),
    [Ending AUM]
)
```
- **Pattern:** last balance, then a recomputed ratio within the current filter.
- **How it works:** it ranks clients by their balance on the filter's last date. I didn't use each client's own `[Ending AUM]`, because that would let clients who already left rank on old balances (the same problem as Part C(a)). `VALUES ( dim_client[client_id] )` respects the tier filter, so on the tier table it's the top 10 *within that tier*. TOPN keeps ties, and the pandas version does too (`nlargest(keep="all")`).
- **What it means for a manager:** concentration risk, meaning how much of the business sits with our ten biggest clients (6.2% firm-wide, 8.1% within UHNW).
- **Format:** Percentage, 1 decimal.

---

### A note on the grand total for LY and PM
With no date filter, the context is every date from 2020 to 2024. `SAMEPERIODLASTYEAR` shifts that back to 2019–2023, but there's no 2019 data, so `Ending AUM LY` at the grand total is the Dec 2023 balance ($10.64B). `DATEADD (-1 MONTH)` gives Nov 2024. That means the grand-total Organic Growth Rate (3.08%) is five years of net flows divided by the Dec 2023 balance. The DAX is technically correct, but the number isn't meaningful, so Organic Growth should be read by year.

---

# Part C — Design questions
*All numbers come from `python scripts/02_part_c_evidence.py`.*

### (a) `Ending AUM` vs `SUMX ( VALUES ( dim_client[client_id] ), [Ending AUM] )`

| | Value |
|---|---:|
| `Ending AUM` (no filters) | **$12,729,572,078.86** |
| `SUMX ( VALUES ( dim_client[client_id] ), [Ending AUM] )` | **$13,149,297,713.80** |
| Difference | **$419,725,634.94** |

`Ending AUM` picks **one** last date for the whole report (Dec 1, 2024) and adds up everyone's balance on that day.

The SUMX version runs `[Ending AUM]` separately for each client. Inside SUMX, each client becomes the filter, so `LASTNONBLANK` finds **that client's own** last snapshot. For the 2,325 current clients that's still Dec 2024, so nothing changes for them. But 175 clients have already left (all `is_active = False`): 13 in 2022 and 162 in 2023. Their last snapshot is from before they left, so SUMX adds those old balances back in. Together those balances are exactly $419,725,634.94, which is the whole difference.

That money isn't with Wildcat any more. **`Ending AUM` ($12.73B) is the right answer to "How much do we manage today?"** The SUMX version mixes balances from different dates, which is the same mistake as summing a balance over time.

### (b) Why 2024 `Fee Yield (bps)` (43.15) is lower than ICE 9's `Effective Fee Rate (bps)` (45.53)

Both use the same 2024 fees ($48,714,005.93). The difference is what they divide by:
- **Fee Yield** divides by the sum of `fact_portfolio_snapshot[aum]`, which covers **every** client-month with a balance (27,900 rows).
- **Effective Fee Rate** divides by the sum of `fact_fees[aum_basis]`, which covers only client-months that **actually have a fee row** (26,216 rows).

In pandas I matched snapshots to fee rows by client and month:
- **1,684 client-months in 2024 have a balance but no fee record.** That's **5.22% of 2024 AUM**.
- Where a fee row does exist, `aum_basis` equals the snapshot `aum` on 100% of rows.
- If I drop the unbilled months from Fee Yield's denominator, I get exactly **45.53 bps**, the same as the Effective Fee Rate.

So the 2.4 bps gap is entirely AUM that was never billed. It happens every year (1,139 to 1,684 unbilled client-months a year) and in every tier (5.1%–5.9% of AUM).

**The data limitation:** `fact_fees` is incomplete compared with the snapshot table. For about 5% of client-months there's no fee row, and the data can't tell us why: the fee could have been waived, billed late or elsewhere, or simply be missing. The Effective Fee Rate tells you our **price on billed assets**. Fee Yield tells you **what we actually earned on all assets**, which is the more honest number for revenue planning.

*(If ICE 9 used `AVERAGE ( bps_charged )` instead, it would show 75.91, because a simple average lets the many small, high-fee Retail accounts dominate. Weighted by AUM, `bps_charged` is 45.53.)*

### (c) Why `AUM-Weighted Alpha` has to be read at the last snapshot, and why suspects are excluded

**Last snapshot only.** `active_alpha_ytd` is year-to-date, so the June value covers six months and the December value covers twelve. Averaging across months mixes different time spans. Because `aum` is a balance, the same dollars would also be counted again every month. For 2024:
- Weighting all twelve months together gives **0.32%**.
- June alone gives **0.03%**.
- The correct value, at the Dec 2024 snapshot, is **1.45%**.

(I also confirmed the 0.32% in Power BI during Part D.)

**Excluding `is_return_suspect = 1`.** At Dec 2024, 148 of the 2,325 rows are flagged. Their alphas range from −120.90% to **+7,133.78%** (median +53.56%), which isn't possible for a real managed portfolio. They're only 0.12% of AUM, all in Retail, but they still distort the result:

| Dec 2024 snapshot | Suspects excluded | Suspects included |
|---|---:|---:|
| **AUM-weighted** | **1.45%** (my measure, "In line") | 1.67% |
| **Simple mean** | 0.88% | 15.56% |

The simple mean (0.88%) is lower than the weighted value (1.45%), which tells me the bigger accounts beat their benchmarks by more than the small ones. Weighting answers "how did the **dollars** we manage perform?" Including suspects adds 0.22 points to the weighted figure and pushes the simple mean up to 15.6%, which is exactly why the flag exists.

### (d) Organic Growth Rate by tier, 2024

| Tier | Organic Growth | AUM YoY % | Market & other | Net flows |
|---|---:|---:|---:|---:|
| Retail | **9.87%** | 19.13% | 9.26% | $44.2M |
| HNW | 1.18% | 19.64% | 18.46% | $25.2M |
| UHNW | 0.10% | 19.59% | 19.49% | $8.1M |
| **Firm** | **0.73%** | **19.58%** | 18.85% | $77.5M |

**What it tells me:** every tier grew by about 19–20%, but for different reasons.
- **Retail** is the only tier where new money really matters: about half its growth (9.9 of 19.1 points) came from deposits minus withdrawals.
- **HNW and UHNW** grew almost entirely from the market. UHNW holds 76% of our AUM but brought in only $8.1M of net new money.
- **Firm-wide**, about **96% of 2024's AUM growth came from markets**, not new money.
- In dollars, Retail brought in the most net new money ($44.2M) even though it's our smallest tier.

**What it doesn't tell me:**
- **Whether growth came from new or existing clients.** Every tier had exactly the same client count in Dec 2023 and Dec 2024 (1,394 / 687 / 244), so all of 2024's organic growth came from existing clients adding money. The rate on its own can't show that.
- **How much money moved in total.** Retail's net $44M is the result of $245M of deposits and $201M of withdrawals. That's a lot of activity hidden behind one net number.
- **Why the rest of the growth happened.** The other ~19 points of YoY (market moves, investment skill, dividends) aren't explained. `Net Flows` also leaves out `Advisory Fee` and `Dividend` transactions.
- **Whether it will last.** It's one year, Retail's denominator is small, and there's nothing about why clients withdrew.
