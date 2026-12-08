"""About - KPI definitions, data limitations, and the audited AI-assisted summary."""
import streamlit as st

from wildcat.ui import filter_caption

st.title("About this app")
filter_caption()
st.caption("This page is static: the definitions and the summary below are fixed and do not change with the filters.")

# ---------- audited summary (Part F.3) ----------
st.subheader("2024 summary for the managing director")
st.info("🤖 **AI-assisted, human-audited.** Drafted and revised with Claude from my verified 2024 values; I checked "
        "every number against the audit table below. No live AI calls: this text is fixed in the code.")

SUMMARY = """
In 2024, Wildcat Capital grew because markets went up, not because clients brought in new money. Ending AUM
reached **$12.73 billion**, up **$2.08 billion (+19.6%)** from $10.64 billion. Of that increase, **$2.01 billion
(96%)** was Market Change and only **$77.5 million** was net flows, an organic growth rate of **0.73%**.

The tiers tell two different stories. UHNW accounted for most of the gain (**$1.58 billion**) but added only
**$8.1 million** in net flows. Retail is where new money came from: **$44.2 million**, or **57%** of firm net
flows, more than its $41.5 million of Market Change. By region, the Northeast grew most (**$735 million**) and
also led net flows (**$32.2 million**).

The firm earned **$48.7 million** in fees (**43.2 bps** on all assets), and AUM-weighted alpha of **1.45%** is
in line with benchmarks. Keep in mind that Market Change is a residual, so it includes fees and cash effects too.
"""
st.markdown(SUMMARY)

with st.expander("Audit table: every number → metric function → test or reconciliation row", expanded=False):
    st.markdown("""
| Number in summary | Metric function (`wildcat/metrics.py`) | Verified by |
|---|---|---|
| $12.73B Ending AUM | `ending_aum` / `growth_split(df, 2024)["ending_aum"]` | `test_firm_kpis_2024`; HW6 row *Ending AUM / 2024* |
| $10.64B AUM a year earlier | `growth_split(...)["ending_aum_ly"]` | `test_growth_split_2024`; HW6 *Ending AUM LY / 2024* |
| $2.08B rise, +19.6% | `growth_split(...)["aum_change"]`, `["aum_yoy"]` | `test_growth_split_2024`; HW6 *AUM YoY % / 2024* (0.19583) |
| $2.01B Market Change | `growth_split(...)["market_change"]` | `test_growth_split_2024`; HW7 *Market Change / 2024* |
| 96% of the increase | derived: 2,007,087,286.60 ÷ 2,084,600,341.86 = 0.963 | from the two reconciled rows above |
| $77.5M net flows | `net_flows` | `test_firm_kpis_2024`; HW7 *Net Flows / 2024* |
| 0.73% organic growth | `growth_split(...)["organic_growth"]` | `test_growth_split_2024`; HW6 *Organic Growth Rate / 2024* |
| UHNW $1.58B gain | `growth_split(UHNW rows)["aum_change"]` | derived: HW6 *Ending AUM* − *Ending AUM LY*, 2024 \\| UHNW (9,647,598,426.64 − 8,067,021,937.91) |
| UHNW $8.1M net flows | `net_flows` (UHNW rows) | HW7 *Net Flows / 2024 \\| UHNW* |
| Retail $44.2M net flows | `net_flows` (Retail rows) | `test_segments_2024`; HW7 *Net Flows / 2024 \\| Retail* |
| 57% of firm net flows | derived: 44,184,047.61 ÷ 77,513,055.26 = 0.570 | from two reconciled rows |
| Retail $41.5M Market Change | `growth_split(Retail rows)["market_change"]` | `test_segments_2024`; HW7 *Market Change / 2024 \\| Retail* |
| Northeast $735M growth | `growth_split(Northeast rows)["aum_change"]` | derived: HW7 *Ending AUM* − *Ending AUM LY*, 2024 \\| Northeast (4,530,738,631.38 − 3,795,456,741.84) |
| Northeast $32.2M net flows | `net_flows` (Northeast rows) | `test_segments_2024`; HW7 *Net Flows / 2024 \\| Northeast* |
| $48.7M fees | `total_fees` | `test_firm_kpis_2024` |
| 43.2 bps fee yield | `fee_yield_bps` | `test_firm_kpis_2024`; HW6 *Fee Yield (bps) / 2024* |
| 1.45% alpha, "in line" | `weighted_alpha`, `alpha_signal` | `test_weighted_alpha_excludes_suspect_returns`; HW6 *AUM-Weighted Alpha / 2024* |
""")

st.divider()

# ---------- KPI definitions ----------
st.subheader("KPI definitions")
st.markdown("""
| KPI | Type | Definition |
|---|---|---|
| **Ending AUM** | Balance | Sum of AUM in the **last month** of the selection. Never summed across months. |
| **Ending Clients** | Balance | Clients with a snapshot in the last month of the selection |
| **Total Fees** | Flow | Sum of fee amounts over the selection |
| **Net Flows** | Flow | Deposits − Withdrawals only (advisory fees, buys, sells and dividends excluded) |
| **Ending AUM LY** | Balance | Ending AUM at the end of the prior year (n/a for 2020, the first year) |
| **AUM YoY %** | Rate | (Ending AUM − Ending AUM LY) ÷ Ending AUM LY |
| **Market Change** | Derived | (Ending AUM − Ending AUM LY) − Net Flows |
| **Organic Growth** | Rate | Net Flows ÷ Ending AUM LY |
| **Effective Fee Rate** | Rate | Total Fees × 12 × 10,000 ÷ sum of billed AUM basis (bps): price on billed assets |
| **Fee Yield** | Rate | Total Fees × 12 × 10,000 ÷ sum of monthly AUM (bps): earned on all assets |
| **AUM-Weighted Alpha** | Rate | Σ(AUM × active alpha YTD) ÷ Σ AUM at the last month, **suspect returns excluded** |
| **Alpha Signal** | Label | Outperforming if alpha ≥ +2.0%, Lagging if ≤ −2.0%, otherwise In line |

Rates are always recomputed from sums for the current filters, never averaged from smaller rates.
""")

# ---------- limitations ----------
st.subheader("Data limitations")
st.markdown("""
- **Synthetic data.** Wildcat Capital is a teaching dataset (2020–2024, 25 advisors, 2,500 clients, 2,325 with a December 2024 snapshot), not real client data.
- **Market Change is a residual.** It is whatever part of the AUM change net flows don't explain, so it includes
  fees and other cash effects as well as investment performance. It is not a pure market return.
- **Suspect returns.** 3,875 client-month snapshots are flagged `is_return_suspect = 1`. They still count in AUM but
  are excluded from AUM-weighted alpha. The Client Explorer can hide them.
- **Missing fee rows.** About 5% of client-months have no fee row, so Fee Yield (43.2 bps) is below the Effective
  Fee Rate (45.5 bps).
- **Region** comes from each row's own advisor (as in the Assignment 7 report).
- **2020 has no prior year**, so growth measures show n/a rather than 0.
""")
