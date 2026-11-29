# Executive Summary — Where Did 2024 Growth Come From?

Wildcat Capital's 2024 growth came almost entirely from markets, not new money. Ending AUM rose $2.08 billion (19.58%), from $10.64 billion to $12.73 billion. Market Change contributed $2.01 billion (96%), while net flows added just $77.5 million, an organic growth rate of 0.73%.

UHNW clients drove 76% of the increase ($1.58 billion), but only $8.1 million was net flows. HNW grew $418 million, including $25.2 million of net flows. Retail grew just $86 million yet brought in the most new money, $44.2 million (57% of firm net flows), and was the only tier where net flows exceeded Market Change ($41.5 million).

The Northeast led all regions with $735 million of growth and the most net flows ($32.2 million), followed by the Mid-Atlantic at $621 million; together they produced 65% of the increase. Markets drove at least 95% of growth in every region.

One caveat: Market Change is whatever part of the AUM change net flows don't explain, so it captures fees and other cash effects as well as investment performance, and isn't a pure market return.

*(176 words. Drafted by Claude from my verified KPI values; edited into my own voice.)*

---

## Audit table
Every number and claim above, traced to the measure and the row of `reports/kpi_reconciliation.csv` that supports it. Every cited row matched Power BI to pandas within tolerance (46/46). "Derived" means the number is computed from two or more reconciled rows; the calculation is shown.

| # | Number or claim in the summary | Measure(s) | Reconciliation row(s) (`measure` / `slice`) | Check | Status |
|---|---|---|---|---|---|
| 1 | AUM rose **$2.08 billion** | Ending AUM − Ending AUM LY | Ending AUM / 2024; Ending AUM LY / 2024 | 12,729,572,078.86 − 10,644,971,737.00 = 2,084,600,341.86 | Correct |
| 2 | **19.58%** | AUM YoY % | AUM YoY % / 2024 | 0.195830 | Correct |
| 3 | from **$10.64 billion** | Ending AUM LY | Ending AUM LY / 2024 | 10,644,971,737.00 | Correct |
| 4 | to **$12.73 billion** | Ending AUM | Ending AUM / 2024 | 12,729,572,078.86 | Correct |
| 5 | Market Change **$2.01 billion** | Market Change | Market Change / 2024 | 2,007,087,286.60 | Correct |
| 6 | **96%** of growth from Market Change | Market Change ÷ (Ending AUM − LY) | Market Change / 2024; row 1 | 2,007,087,286.60 ÷ 2,084,600,341.86 = 96.3% | Correct (derived) |
| 7 | Net flows **$77.5 million** | Net Flows | Net Flows / 2024 | 77,513,055.26 | Correct |
| 8 | Organic growth rate **0.73%** | Organic Growth Rate | Organic Growth Rate / 2024 | 0.007282 | Correct |
| 9 | UHNW **$1.58 billion** of the increase | Ending AUM − LY (tier) | Ending AUM / 2024 \| UHNW; Ending AUM LY / 2024 \| UHNW | 9,647,598,426.64 − 8,067,021,937.91 = 1,580,576,488.73 | Correct (derived) |
| 10 | UHNW **76%** of the increase | UHNW change ÷ firm change | rows 9 and 1 | 1,580,576,488.73 ÷ 2,084,600,341.86 = 75.8% | Correct (derived) |
| 11 | UHNW net flows only **$8.1 million** | Net Flows | Net Flows / 2024 \| UHNW | 8,101,601.39 | Correct |
| 12 | HNW grew **$418 million** | Ending AUM − LY (tier) | Ending AUM / 2024 \| HNW; Ending AUM LY / 2024 \| HNW | 2,548,521,154.33 − 2,130,154,150.42 = 418,367,003.91 | Correct (derived) |
| 13 | HNW net flows **$25.2 million** | Net Flows | Net Flows / 2024 \| HNW | 25,227,406.26 | Correct |
| 14 | Retail grew **$86 million** | Ending AUM − LY (tier) | Ending AUM / 2024 \| Retail; Ending AUM LY / 2024 \| Retail | 533,452,497.89 − 447,795,648.67 = 85,656,849.22 | Correct (derived) |
| 15 | Retail brought in the **most new money, $44.2 million** | Net Flows | Net Flows / 2024 \| Retail (vs. HNW and UHNW rows) | 44,184,047.61 > 25,227,406.26 > 8,101,601.39 | Correct |
| 16 | Retail = **57% of firm net flows** | Retail Net Flows ÷ firm Net Flows | Net Flows / 2024 \| Retail; Net Flows / 2024 | 44,184,047.61 ÷ 77,513,055.26 = 57.0% | Correct (derived) |
| 17 | Retail was the **only tier where net flows exceeded Market Change ($41.5 million)** | Net Flows vs. Market Change (each tier) | Net Flows and Market Change for 2024 \| Retail, HNW, UHNW | Retail 44.18M > 41.47M; HNW 25.23M < 393.14M; UHNW 8.10M < 1,572.47M | Correct |
| 18 | Northeast led regions with **$735 million** of growth | Ending AUM − LY (region) | Ending AUM / 2024 \| Northeast; Ending AUM LY / 2024 \| Northeast (vs. the other 4 regions) | 4,530,738,631.38 − 3,795,456,741.84 = 735,281,889.54, the largest of the 5 regions | Correct (derived) |
| 19 | Northeast had the **most net flows ($32.2 million)** | Net Flows | Net Flows / 2024 \| Northeast (vs. the other 4 regions) | 32,200,393.44; next is Mid-Atlantic at 22,187,226.96 | Correct |
| 20 | Mid-Atlantic **$621 million** | Ending AUM − LY (region) | Ending AUM / 2024 \| Mid-Atlantic; Ending AUM LY / 2024 \| Mid-Atlantic | 3,763,923,872.00 − 3,142,940,677.46 = 620,983,194.54 | Correct (derived) |
| 21 | Northeast + Mid-Atlantic = **65%** of the increase | (NE + MA change) ÷ firm change | rows 18, 20 and 1 | 1,356,265,084.08 ÷ 2,084,600,341.86 = 65.1% | Correct (derived) |
| 22 | Markets drove **at least 95%** of growth **in every region** | Market Change ÷ (Ending AUM − LY), each region | Market Change, Ending AUM, Ending AUM LY for 2024 \| each region | Northeast 95.6%, Mid-Atlantic 96.4%, Southeast 96.6%, Midwest 97.0%, West 97.4%; minimum 95.6% | Correct (derived) |
| 23 | Growth came "almost entirely from markets, not new money" | Market Change vs. Net Flows | rows 5–7 | 96.3% Market Change vs. 3.7% net flows | Correct, with the caveat below |
| 24 | **Limitation:** Market Change includes fees and other cash effects, not just investment performance | Market Change definition | Market Change = (Ending AUM − Ending AUM LY) − Net Flows | Stated on Page 1 and in `data/README.md` | Correct |

**Result:** 24 of 24 items are correct. Nothing needed correcting after verification. Every rounded figure rounds correctly from the reconciled value.

**Further limitations, not in the 200-word summary:**
- In years before 2024, Market Change also absorbs clients joining (2021: 310, 2022: 343) and leaving (2023: 175). 2024 had no joiners or leavers, so the 2024 numbers above aren't affected.
- Snapshots are dated the 1st of each month, so late-December flows count in 2024's net flows but not in the December balance (about $1.0M net). See `data/README.md`.
