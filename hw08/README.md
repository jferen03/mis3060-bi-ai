# HW8 — Wildcat Capital Insights: Multi-Page Streamlit App
MIS3060 Business Intelligence with AI · Villanova University · Jack Ference

**Live app:** https://wildcat-insights-jference.streamlit.app/

> "Give us one app where we can see how the firm, each advisor and each client is doing — and trust the numbers."

This app rebuilds my Assignment 7 Power BI report ("Where did 2024 growth come from?") as a multi-page Streamlit app on the Wildcat Capital Clean data. It adds advisor and client drill-downs. All KPI logic lives in a tested Python module, `wildcat/metrics.py`, and every number matches my verified Assignment 6 values.

---

## Pages
| Page | Question it answers | Assignment 7 page it replaces / extends |
|---|---|---|
| **Growth Overview** | How much of AUM growth came from net new money vs. markets, by tier and region? | Replaces HW7 **Growth Drivers** (KPI cards, waterfall, tier and region splits) and the **Segment Detail** cards; adds an AUM trend and formatted split tables |
| **Advisor Explorer** | Which advisors are above or below the firm, and what does one advisor's book look like? | Extends HW7 **Segment Detail** (trend + top 10 clients) down to one advisor; **new** advisor scorecard with gap vs. firm and a flag |
| **Client Explorer** | Which clients fit a filter, and how did one client do vs. its benchmark? | **New**: client list with CSV download and a client detail view |
| **About** | How is each KPI defined, what are the data limits, and what's the summary? | **New**: definitions, caveats and the audited AI-assisted summary |

Shared sidebar filters (Year, Client tier, Region) apply on every page and are kept in `st.session_state` so they persist when you switch pages.

## Business rules (same as ICE 13 / HW6)
- **AUM and clients are balances:** last month in the selection, never summed across months
- **Fees and net flows are flows:** summed
- **Rates are recomputed from sums**, never averaged
- **Net flows = Deposits − Withdrawals only**
- **Market Change** = (Ending AUM − Ending AUM LY) − Net Flows; **Organic Growth** = Net Flows ÷ Ending AUM LY
- **First year (2020) has no prior year:** LY-based measures are `n/a`, not 0

## Folder structure
```
hw08/
├── streamlit_app.py        entry point: page config, cached data load, shared sidebar, st.navigation
├── app_pages/              one file per page
├── wildcat/
│   ├── data.py             load_tables(), build_monthly() (4,500 rows), client_snapshots()
│   ├── metrics.py          KPI functions (no Streamlit code)
│   └── ui.py               shared Streamlit helpers: filter caption, empty state, chart layout
├── tests/test_metrics.py   10 pytest tests against Assignment 6 values
├── conftest.py             empty: lets pytest import wildcat/
├── data/wildcat/*.csv      six Wildcat Capital Clean tables
├── design/                 HW7 page screenshots, Power BI → Streamlit map, side-by-side image
├── screenshots/            one screenshot per app page (2024 defaults)
├── .streamlit/config.toml  theme (also copied to the repo root for deployment)
├── requirements.txt
├── spec.md
└── claude/ai_use_log.md
```

## How to run locally
```
cd hw08
python -m venv .venv
.venv\Scripts\activate          # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt pytest
streamlit run streamlit_app.py
```

## Tests
Run from the `hw08/` folder with `pytest -q`. The tests call `wildcat/metrics.py` directly, not the app, and assert values from `hw06/reports/measure_reconciliation.csv` and `hw07/reports/kpi_reconciliation.csv`.

| Test | What it checks |
|---|---|
| `test_monthly_table_grain` | `build_monthly()` has 4,500 rows (60 months × 3 tiers × 25 advisors) with no duplicate keys |
| `test_firm_kpis_2024` | 2024 Ending AUM $12,729,572,078.86 · Total Fees $48,714,005.93 · Net Flows $77,513,055.26 · Effective Fee Rate 45.53 bps · Fee Yield 43.15 bps |
| `test_growth_split_2024` | AUM LY $10.64B · YoY 19.58% · Market Change $2,007,087,286.60 · Organic Growth 0.728%; flows + market = AUM change |
| `test_segments_2024` | Retail tier (Ending AUM, Net Flows, Market Change) and Northeast region match HW7; regions sum to the firm |
| `test_trap_ending_aum_is_not_sum_of_months` | **Trap:** summing 12 monthly balances gives $135.46B; Ending AUM is $12.73B |
| `test_first_year_has_no_prior_year` | 2020 LY, YoY, Market Change and Organic Growth are NaN, not 0 |
| `test_weighted_alpha_excludes_suspect_returns` | 2024 AUM-weighted alpha 1.448% (Retail 2.404%), suspect returns excluded; signals "In line" / "Outperforming" |
| `test_empty_selection_returns_nan` | An empty filter returns NaN, not 0 or an error |
| `test_money_format` | `-$1.2M` (sign first), `n/a` for NaN, B/M/K scaling |
| `test_client_year_end_total_excludes_leavers` | 2023 client list adds up to Ending AUM only when the 162 clients who left mid-year are left out (added after review finding 2) |

Output (Windows, Python 3.14, pandas 3.1.2, streamlit 1.68.0, plotly 7.2.0), after the Claude Code review fixes:
```
PS C:\MIS3060\mis3060-bi-ai\hw08> pytest -q
..........                                                               [100%]
10 passed in 1.05s
```

## App check (2024 defaults: all tiers, all regions)
| Number | App (Growth Overview) | Assignment 6 verified value | Assignment 7 Power BI (Growth Drivers, 2024) |
|---|---|---|---|
| Ending AUM | $12.73B | $12,729,572,078.86 | $12.73B |
| Net Flows | $77.5M | $77,513,055.26 | $77.5M |
| Market Change | $2.01B | $2,007,087,286.60 | $2.01B |

The app reads all three from `wildcat/metrics.py`, the same functions `test_firm_kpis_2024` and `test_growth_split_2024` check. Segment check: with Client tier = UHNW, the Growth Overview cards show Fee Yield 36.1 bps, 244 clients, $39.54M average AUM per client and 1.41% alpha ("In line"), matching the Assignment 7 Segment Detail page.

Screenshots of each page are in `screenshots/`. The Assignment 7 pages and a side-by-side image (`design/side_by_side_growth_overview.png`: Power BI Growth Drivers vs. Streamlit Growth Overview) are in `design/`.

## Claude Code review findings
I ran Claude Code on the whole `hw08/` folder, asking it to check balances vs. flows, caching, empty states and deployment readiness without changing any files. It confirmed that balances, flows, rates, net flows, caching, empty states and paths were correct, and reported 10 findings:

| # | Severity | Finding (Claude Code) | Decision | What I did / why |
|---|---|---|---|---|
| 1 | Critical | The repo-level `.gitignore` has `*.csv`, so the six data files in `hw08/data/wildcat/` would never be pushed and the deployed app would crash | **Fix** | Added `!data/wildcat/*.csv` to `hw08/.gitignore`, so the repo-wide rule stays as it is. Checked with `git check-ignore -v`. |
| 2 | High | Client Explorer added each client's *last* snapshot together, so in 2023 the 162 clients who left mid-year were counted at their exit AUM, overstating AUM by $358.7M | **Fix** | The list now shows only clients present in the year's last month by default; a checkbox adds the clients who left, with an "As of" column. The headline total only adds year-end balances (2023 = $10.64B = Ending AUM). New test `test_client_year_end_total_excludes_leavers`. |
| 3 | Medium | Community Cloud reads `.streamlit/config.toml` only from the repo root | **Fix** | Root copy added at `mis3060-bi-ai/.streamlit/config.toml`. The `hw08/` copy stays because the handout requires it and local runs use it; both files are identical. |
| 4 | Medium | `requirements.txt` has lower bounds only; Cloud could install a pandas 2.x I never tested | **Fix** | Minimums are now the versions I tested, capped below the next major release (e.g. `pandas>=3.0,<4`). Deployed with Python 3.13 (Cloud → Advanced settings), because 3.14, which I used locally, may not be offered. |
| 5 | Low | A missing CSV shows a raw `FileNotFoundError` traceback | **Fix** | `streamlit_app.py` catches it and shows `st.error` + `st.stop()`. |
| 6 | Low | "Firm fee rate" is computed with the tier/region filters applied; `firm_year` was unused | **Fix** | The label now says "selected segment" whenever a filter is on (gap column, flag help and drill-down delta too). Removed `firm_year`. |
| 7 | Low | The "driven by" title used `market_change / aum_change`, which gives the wrong wording when AUM falls | **Fix** | It now compares `abs(market_change)` with `abs(net_flows)` and says "rose" or "fell" to match the direction. |
| 8 | Low | The month grid was hard-coded to 2020-01 through 2024-12 | **Fix** | Built from the data's first and last month. |
| 9 | Low | `st.cache_data` copies the 129,547-row client table on every rerun | **Won't fix** | The app runs fast enough, and `st.cache_resource` would share one object across users, so a page that ever modified it would corrupt everyone's data. Copy-on-read is the safer default. |
| 10 | Nit | Filtering `x` and then adding a column triggers `SettingWithCopyWarning` on pandas 2.x | **Fix** | Added `.copy()`. |

## Known limitations
- **Synthetic data:** Wildcat Capital is a teaching dataset, not real client data.
- **Market Change is a residual:** it is whatever part of the AUM change net flows don't explain, so it includes fees and other cash effects as well as investment performance. It is not a pure market return.
- **Suspect returns:** 3,875 snapshot rows are flagged `is_return_suspect = 1` and are excluded from AUM-weighted alpha (but still count in AUM).
- **Missing fee rows:** about 5% of client-months have no fee row, which is why Fee Yield (43.15 bps, all assets) is lower than the Effective Fee Rate (45.53 bps, billed assets only).
- **Clients who left mid-year** (162 in 2023) appear in the Client Explorer only if you tick the checkbox, with their last AUM and an "As of" month; they never count in a year-end total.
- **Region** comes from each fact row's own advisor (as in HW7), so a client who changed advisors counts in the advisor's region for that month.
