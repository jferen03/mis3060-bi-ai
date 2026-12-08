"""Wildcat Capital Insights - entry point.

Run from hw08/:  streamlit run streamlit_app.py
This file runs on every page change: it sets the page config, loads the data once (cached),
draws the shared sidebar filters and hands the filtered tables to the page through session_state.
"""
import streamlit as st

from wildcat import data

st.set_page_config(page_title="Wildcat Capital Insights", page_icon="🐾", layout="wide")


# ---------- data: read the raw CSVs once, keep only the aggregated tables ----------
@st.cache_data(show_spinner="Loading Wildcat Capital data...")
def load_app_data():
    """Read the six CSVs once and return the monthly table and the client-month table."""
    tables = data.load_tables()
    return data.build_monthly(tables), data.client_snapshots(tables)


try:
    monthly, clients = load_app_data()
except FileNotFoundError as e:
    st.error(f"Data files not found. {e}")
    st.stop()

YEARS = sorted(monthly["year"].unique())
TIERS = ["Retail", "HNW", "UHNW"]
REGIONS = sorted(monthly["region"].unique())

# ---------- shared sidebar (key= keeps each choice when you switch pages) ----------
# Defaults are set once; after that the widget value lives in st.session_state under its key.
st.session_state.setdefault("f_year", max(YEARS))
st.session_state.setdefault("f_tiers", TIERS)
st.session_state.setdefault("f_regions", REGIONS)

with st.sidebar:
    st.header("Filters")
    year = st.selectbox("Year", YEARS, key="f_year")
    tiers = st.multiselect("Client tier", TIERS, key="f_tiers")
    regions = st.multiselect("Region", REGIONS, key="f_regions")
    st.caption("Filters apply to every page.")

# seg = tier/region filter over ALL years (growth split needs the prior year);
# sel = seg for the selected year only
seg = monthly[monthly["client_tier"].isin(tiers) & monthly["region"].isin(regions)]
sel = seg[seg["year"] == year]
seg_clients = clients[clients["client_tier"].isin(tiers) & clients["region"].isin(regions)]

st.session_state["_app"] = {
    "monthly": monthly, "seg": seg, "sel": sel,
    "clients": seg_clients, "clients_year": seg_clients[seg_clients["year"] == year],
    "filters": {"year": year, "tiers": tiers, "regions": regions,
                "all_tiers": set(tiers) == set(TIERS), "all_regions": set(regions) == set(REGIONS)},
}

# ---------- navigation ----------
pg = st.navigation([
    st.Page("app_pages/growth_overview.py", title="Growth Overview", icon="📈", default=True),
    st.Page("app_pages/advisor_explorer.py", title="Advisor Explorer", icon="🧑‍💼"),
    st.Page("app_pages/client_explorer.py", title="Client Explorer", icon="👤"),
    st.Page("app_pages/about.py", title="About", icon="ℹ️"),
])
pg.run()
