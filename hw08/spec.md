# HW8 Spec — Wildcat Capital Insights (Streamlit)

**Request:** "Give us one app where we can see how the firm, each advisor and each client is doing — and trust the numbers."
**Design source:** my Assignment 7 Power BI report, pages **Growth Drivers** (`design/hw07_page1_growth_drivers.png`) and **Segment Detail** (`design/hw07_page2_segment_detail.png`).

---

## 1. Users and questions

| Page | Who opens it | The one question it answers |
|---|---|---|
| **Growth Overview** | Managing director, leadership team | Where did this year's AUM growth come from: net new money or markets, and in which tiers and regions? |
| **Advisor Explorer** | Managing director, practice leads | Which advisors are above or below the firm, and what does one advisor's book look like? |
| **Client Explorer** | Advisors, client service | Which clients match my criteria, and how did one client do against its benchmark? |
| **About** | Anyone checking the numbers | How is each KPI defined, what are the data's limits, and what's the headline? |

## 2. Design from Power BI

### Assignment 7 page 1: "Growth Drivers" → **Growth Overview**
| Power BI visual | Streamlit element | Add / change |
|---|---|---|
| `year` slicer | Sidebar `st.selectbox("Year", key="f_year")` | **Change:** a shared sidebar filter for every page instead of a page slicer |
| `risk_profile` slicer | Page filter on **Client Explorer** (`st.multiselect`) | **Change:** risk profile describes clients, so it moves to the client page. The sidebar adds **Client tier** and **Region**, as the handout requires. |
| Cards: Ending AUM + AUM YoY %, Market Change, Net Flows, Organic Growth Rate | 4 × `st.metric` (YoY shown as the Ending AUM delta) | Same values. Organic growth shown with 2 decimals |
| Waterfall: Prior-Year AUM → Net Flows → Market Change → Total | Plotly `go.Waterfall` | Same layout, bars from $0. Increases use the accent color, totals are muted, negatives red (Market Change is negative in 2022) |
| Stacked bars by client tier (Market Change + Net Flows) | Plotly horizontal stacked `go.Bar`, sorted by AUM change | **Add:** a formatted `st.dataframe` under the chart (Ending AUM, change, YoY, flows, market, organic growth). **Change:** net flows in the accent color and Market Change muted, so the eye goes to new money (one accent color) |
| Stacked bars by region | Same as above, by region | Same additions |
| Market Change footnote | `st.caption` | Same caveat |
| — | **Add:** AUM trend line (`go.Scatter`, all months, selected year shaded) | Required by HW8; Power BI page 1 had no trend |

### Assignment 7 page 2: "Segment Detail" (drill-through by tier) → **Growth Overview** + **Advisor Explorer**
| Power BI visual | Streamlit element | Add / change |
|---|---|---|
| Drill-through on `client_tier` | Sidebar **Client tier** filter | **Change:** a filter on every page replaces the right-click drill-through. Picking one tier gives the same segment view |
| Cards: Fee Yield (bps), Ending Clients, Avg AUM per Client, Ending AUM, AUM-Weighted Alpha, Alpha Signal | Second row of `st.metric` on Growth Overview | Same values (UHNW 2024: 36.14 bps, 244 clients, $39.54M, 1.41%, In line). The signal is shown as the alpha card's delta |
| Line: Ending AUM by Month | Growth Overview trend line, plus a per-advisor trend in Advisor Explorer | **Add:** an advisor-level trend |
| Table: Top 10 clients by Ending AUM | Advisor Explorer: top-10 bar chart + `st.dataframe` for the chosen advisor | **Change:** top 10 **per advisor** (the drill the MD asked for), with return, benchmark, alpha and a suspect flag |

### New in Streamlit (beyond Power BI)
- **Advisor Explorer:** scorecard for all advisors (Ending AUM, clients, AUM YoY, net flows, fee rate, **gap vs. firm** in bps, **flag**, alpha) with `st.column_config`, then a `selectbox` drill-down into one advisor
- **Client Explorer:** client list with risk, AUM-range and suspect-return filters, a **CSV download**, and a one-client return vs. benchmark chart
- **About:** KPI definitions, limitations and the audited AI-assisted summary
- **Tests:** `tests/test_metrics.py` proves the numbers before they reach a page
- **Empty states:** `st.warning` + `st.stop()` whenever filters leave no data

## 3. Data plan

| Page | Table(s) used | Grain |
|---|---|---|
| Growth Overview | `build_monthly()` (from `fact_portfolio_snapshot`, `fact_fees`, `fact_transactions`, `dim_client`, `dim_advisor`) | month × client tier × advisor (4,500 rows) |
| Advisor Explorer | `build_monthly()` for the scorecard; `client_snapshots()` for the top 10 | monthly table grouped by advisor; client-month rows |
| Client Explorer | `client_snapshots()` (adds `dim_benchmark` for the benchmark name) | client × month, reduced to each client's last month in the year |
| About | none (static text) | — |

**Balances (last month in the selection, never summed across months):** Ending AUM, Ending AUM LY, Ending Clients, Avg AUM per Client, client AUM, YTD return / benchmark / alpha (these are as-of-month values).
**Flows (summed over the selection):** Total Fees, Deposits, Withdrawals, Net Flows (Deposits − Withdrawals only).
**Rates (recomputed from sums, never averaged):** AUM YoY %, Organic Growth, Effective Fee Rate, Fee Yield, AUM-Weighted Alpha (`alpha_num` ÷ `alpha_den` at the last month, suspect returns excluded).
**Derived:** Market Change = (Ending AUM − Ending AUM LY) − Net Flows. 2020 has no prior year, so it shows `n/a`.

Tier comes through `client_id → dim_client`; region comes through each fact row's `advisor_id → dim_advisor`, the same as Assignment 7.

## 4. Shared state

| Filter | Where | Key | Applies to |
|---|---|---|---|
| Year | Sidebar (`streamlit_app.py`) | `f_year` | All pages |
| Client tier | Sidebar | `f_tiers` | All pages |
| Region | Sidebar | `f_regions` | All pages |
| Advisor pick | Advisor Explorer | `adv_pick` | That page only |
| Risk profile, Ending AUM range, Exclude suspect returns | Client Explorer | `ce_risk_*`, `ce_aum_*`, `ce_suspect` | That page only |
| Client pick | Client Explorer | `ce_pick` | That page only |

The sidebar widgets live in `streamlit_app.py`, which runs on every page change, so their `key=` values stay in `st.session_state` across pages. Every page shows a caption with the active Year, tiers and regions. Page-specific filters reset when you leave the page, which is intended.
