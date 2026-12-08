# AI Use Log — HW8

Tools: Claude (desktop chat, with access to my repo) for drafting code and text; Claude Code for the review (Part F.2).
Workflow: describe → run → check → understand → save.

---

## Prompt 1: orient Claude on the repo
**Prompt:** "get familiar with this" (pointed Claude at `C:\MIS3060\mis3060-bi-ai`), then shared the HW8 handout: "Please walk me through everything that needs to be done step by step."
**What I used:** Claude's summary of HW1–HW7 and ICE 14, and a 10-step plan for HW8 in build order: data → metrics → tests → pages → deploy.
**What I changed:** Claude found that my `Ice13/` folder has no `wildcat_data.py`, `check_data.py` or `app.py`. I confirmed I don't have the ICE 13 code, so we rebuilt the data layer from my HW6/HW7 pandas logic instead.

## Prompt 2: data layer, metrics and tests
**Prompt:** (five-part recipe) *Who I am:* MIS3060 student. *Goal:* build `wildcat/data.py`, `wildcat/metrics.py` and `tests/test_metrics.py` for HW8. *Data:* the six Wildcat Capital Clean CSVs. *Business rules:* AUM is a balance (last month), flows are summed, rates come from sums, net flows = Deposits − Withdrawals, suspect returns excluded from alpha, 2020 has no prior year. *How to work with me:* check every number against my HW6/HW7 reconciliation CSVs before writing files.
**What I used:** all three files. `build_monthly()` returns 4,500 rows; 9 tests pass locally (`9 passed in 30.68s`).
**What I changed / checked:** I ran `pytest -q` myself on Windows (Python 3.14, pandas 3.1.2) and compared the values with `hw06/reports/measure_reconciliation.csv`.

## Prompt 3: the four pages from my Power BI screenshots
**Prompt:** "Build `streamlit_app.py` and the four pages." Claude read my Assignment 7 screenshots (`hw07/dashboard/page1.png`, `page2.png`) and mapped each visual to a Streamlit element (see `spec.md`).
**What I used:** `streamlit_app.py`, `app_pages/*.py`, `wildcat/ui.py`.
**What I changed:** compared the pages with my Power BI screenshots. I set the waterfall back to a $0 baseline (see the error below) and added a second row of KPI cards so the Segment Detail cards (Fee Yield, Ending Clients, Avg AUM per Client, AUM-Weighted Alpha + signal) are covered. I checked them with Client tier = UHNW: 36.14 bps, 244 clients, $39.54M, 1.41%, In line, the same as Power BI.

## Prompt 4: audited summary
**Prompt:** "Using only these verified 2024 values [Ending AUM $12,729,572,078.86, AUM LY $10,644,971,737.00, Market Change $2,007,087,286.60, Net Flows $77,513,055.26, ...], write a 120–150-word summary for the managing director."
**What I used:** a 138-word first draft, then a second prompt asking Claude to rewrite it in plainer language ("The tiers tell two different stories..."). The final 150-word version is on the About page, with an audit table tracing each number to a metric function and a test or reconciliation row.
**What I checked:** every number in the summary against the reconciled HW6/HW7 rows. The two percentages (96% and 57%) are derived, and the audit table shows the division.

---

## Errors Claude made that my checks caught
**1. "$14G" instead of "$14B" on every chart axis.** The page code passed my pytest tests, because the tests check `metrics.py`, not chart labels. Running the app locally showed Plotly's SI tick format (`.2s`) labels billions as "G" (giga), so the axes read $14G, $8.0G and so on, while the cards said $12.73B. Fix: `exponentformat="B"` in the shared chart layout (`wildcat/ui.py`), and hover labels built with `money()`.

**2. Advisor flag that never fired.** The first Advisor Explorer flagged advisors more than 5 bps from the firm fee rate. On screen, all 25 showed "In line", because the real gaps run from −3.4 to +8.2 bps. I lowered the threshold to ±2 bps, so the flag now separates advisors.

**3. Waterfall axis not starting at zero.** Claude's first Growth Overview draft zoomed the waterfall's y-axis (starting at 90% of prior-year AUM) so the small net-flows bar would look bigger. Comparing the page with my Assignment 7 Power BI screenshot, which starts at $0, and with the Week 11 rule "bars from zero" showed the zoom exaggerated net flows relative to the $10.6B starting balance. Fix: `rangemode="tozero"`, with a caption explaining that the thin net-flows bar is the finding.

---

## Prompt 5: Claude Code review of `hw08/`
**Prompt (Claude Code, desktop app Code tab):** "Review the whole hw08/ folder. Check: 1. correctness of balances vs. flows ... 2. caching ... 3. empty states ... 4. deployment readiness ... List each finding with file, line, severity, and a suggested fix. Don't change any files."
**What I used:** 10 findings. I fixed 9 of them and decided not to fix 1; the full table is in `README.md`.

| # | Finding | Fix / won't fix | Reason |
|---|---|---|---|
| 1 | `*.csv` in the repo `.gitignore` would keep the data out of GitHub, so the deployed app would crash | Fix | `!data/wildcat/*.csv` in `hw08/.gitignore` |
| 2 | Client Explorer counted 162 clients who left in 2023 at their exit AUM (+$358.7M) | Fix | Year-end clients by default, "As of" column, new pytest test |
| 3 | Theme must be at the repo root for Cloud | Fix | Root `.streamlit/config.toml` added |
| 4 | Version ranges too loose | Fix | Tested versions as minimums, capped below the next major release |
| 5 | Missing CSV shows a traceback | Fix | `st.error` + `st.stop()` |
| 6 | "Firm" fee rate was really the filtered segment | Fix | Label switches to "selected segment" when a filter is on |
| 7 | "Driven by" title wrong when AUM falls | Fix | Compare absolute sizes; word it to match the direction |
| 8 | Hard-coded month grid | Fix | Built from the data |
| 9 | `cache_data` copies frames on every rerun | Won't fix | Fast enough; `cache_resource` shares one object across users, so it's riskier |
| 10 | `SettingWithCopyWarning` on pandas 2.x | Fix | `.copy()` |

**What this caught that my tests didn't:** finding 2 is a balance error, the exact kind of mistake the business rules warn about. My pytest tests only checked `metrics.py`, and the Client Explorer added up its own numbers without going through those functions. The new test `test_client_year_end_total_excludes_leavers` now covers it.
