"""Tests for wildcat/metrics.py against the verified Assignment 6 values
(hw06/reports/measure_reconciliation.csv and hw07/reports/kpi_reconciliation.csv, Power BI = pandas).

Run from hw08/:  pytest -q
"""
import math

import pytest

from wildcat import data, metrics as m

CENT = 0.01          # currency tolerance (same as the HW6 reconciliation)
RATE = 1e-6          # ratio tolerance


@pytest.fixture(scope="module")
def monthly():
    return data.build_monthly(data.load_tables())


@pytest.fixture(scope="module")
def y2024(monthly):
    return monthly[monthly["year"] == 2024]


def test_monthly_table_grain(monthly):
    """build_monthly() is month x client tier x advisor: 60 x 3 x 25 = 4,500 rows, one per key."""
    assert len(monthly) == 4500
    assert not monthly.duplicated(["month", "client_tier", "advisor_id"]).any()


def test_firm_kpis_2024(y2024):
    """2024 firm-level KPIs (ICE 13 Checkpoint 2b / HW6 values)."""
    assert m.ending_aum(y2024) == pytest.approx(12_729_572_078.86, abs=CENT)
    assert m.total_fees(y2024) == pytest.approx(48_714_005.93, abs=CENT)
    assert m.net_flows(y2024) == pytest.approx(77_513_055.26, abs=CENT)
    assert m.effective_fee_rate_bps(y2024) == pytest.approx(45.5323, abs=1e-3)
    assert m.fee_yield_bps(y2024) == pytest.approx(43.154344109, abs=RATE)


def test_growth_split_2024(monthly):
    """2024 growth split from HW7: Market Change $2.007B, Organic Growth 0.728%, YoY 19.58%."""
    g = m.growth_split(monthly, 2024)
    assert g["ending_aum_ly"] == pytest.approx(10_644_971_737.00, abs=CENT)
    assert g["aum_yoy"] == pytest.approx(0.1958295798, abs=RATE)
    assert g["market_change"] == pytest.approx(2_007_087_286.60, abs=CENT)
    assert g["organic_growth"] == pytest.approx(0.0072816591, abs=RATE)
    # the split adds back up: flows + market = change in AUM
    assert g["net_flows"] + g["market_change"] == pytest.approx(g["aum_change"], abs=CENT)


def test_segments_2024(monthly, y2024):
    """One tier and one region match HW6/HW7, and the regions add up to the firm."""
    retail = monthly[monthly["client_tier"] == "Retail"]
    g = m.growth_split(retail, 2024)
    assert g["ending_aum"] == pytest.approx(533_452_497.89, abs=CENT)
    assert g["net_flows"] == pytest.approx(44_184_047.61, abs=CENT)
    assert g["market_change"] == pytest.approx(41_472_801.61, abs=CENT)

    ne = m.growth_split(monthly[monthly["region"] == "Northeast"], 2024)
    assert ne["ending_aum"] == pytest.approx(4_530_738_631.38, abs=CENT)
    assert ne["net_flows"] == pytest.approx(32_200_393.44, abs=CENT)

    by_region = m.split_by(monthly, 2024, "region")
    assert by_region["ending_aum"].sum() == pytest.approx(m.ending_aum(y2024), abs=CENT)


def test_trap_ending_aum_is_not_sum_of_months(y2024):
    """TRAP: Ending AUM is a balance. Summing 12 monthly balances gives $135.46B, not $12.73B."""
    naive = y2024["aum"].sum()
    assert naive == pytest.approx(135_459_843_783.73, abs=CENT)       # HW6 'AUM (naive SUM)'
    assert m.ending_aum(y2024) != pytest.approx(naive)
    assert m.ending_aum(y2024) < naive / 10


def test_first_year_has_no_prior_year(monthly):
    """2020 is the first year: LY, YoY, Market Change and Organic Growth are NaN, not zero."""
    g = m.growth_split(monthly, 2020)
    assert not math.isnan(g["ending_aum"])
    for k in ("ending_aum_ly", "aum_yoy", "market_change", "organic_growth"):
        assert math.isnan(g[k]), f"{k} should be NaN in 2020, got {g[k]}"


def test_weighted_alpha_excludes_suspect_returns(y2024):
    """2024 AUM-weighted alpha = 1.448% (HW6), suspect returns excluded; signals use +/-2% thresholds."""
    assert m.weighted_alpha(y2024) == pytest.approx(0.0144799468, abs=RATE)
    retail = y2024[y2024["client_tier"] == "Retail"]
    assert m.weighted_alpha(retail) == pytest.approx(0.0240410089, abs=RATE)
    assert m.alpha_signal(m.weighted_alpha(y2024)) == "In line"
    assert m.alpha_signal(m.weighted_alpha(retail)) == "Outperforming"


def test_empty_selection_returns_nan(y2024):
    """A filter with no rows gives NaN (an empty state), never 0 or an error."""
    empty = y2024[y2024["region"] == "Nowhere"]
    assert math.isnan(m.ending_aum(empty))
    assert math.isnan(m.weighted_alpha(empty))
    assert math.isnan(m.fee_yield_bps(empty))


def test_money_format():
    """money(): sign before the dollar sign, n/a for missing, B/M/K scaling."""
    assert m.money(-1_200_000) == "-$1.2M"
    assert m.money(float("nan")) == "n/a"
    assert m.money(12_729_572_078.86) == "$12.73B"
    assert m.money(77_513_055.26) == "$77.5M"
    assert m.money(950) == "$950"


def test_client_year_end_total_excludes_leavers():
    """Review finding 2: in 2023, 162 clients left mid-year. Summing each client's LAST snapshot overstates
    AUM by $358.7M; only clients present in the year's last month add up to Ending AUM."""
    t = data.load_tables()
    cs = data.client_snapshots(t)
    c = cs[cs["year"] == 2023]
    last = c.sort_values("month").groupby("client_id").tail(1)
    year_end = last[last["month"] == c["month"].max()]
    ending = m.ending_aum(data.build_monthly(t).query("year == 2023"))
    assert year_end["aum"].sum() == pytest.approx(ending, abs=CENT)
    assert last["aum"].sum() - ending == pytest.approx(358_700_000, abs=100_000)
