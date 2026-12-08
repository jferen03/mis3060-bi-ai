"""Small Streamlit helpers shared by every page (kept out of metrics.py, which stays Streamlit-free)."""
import pandas as pd
import streamlit as st

ACCENT = "#1f4e9c"      # the one accent color (matches .streamlit/config.toml primaryColor)
MUTED = "#b8c0cc"       # everything that isn't the story
NEG = "#c0504d"         # used only for negative values


def get(name: str):
    """Fetch a shared object that streamlit_app.py put in session_state for this run."""
    return st.session_state["_app"][name]


def filter_caption() -> None:
    """Caption under every page title stating the active sidebar filters."""
    f = get("filters")
    tiers = "All tiers" if f["all_tiers"] else ", ".join(f["tiers"]) or "none"
    regions = "All regions" if f["all_regions"] else ", ".join(f["regions"]) or "none"
    st.caption(f"**Filters:** Year {f['year']} · {tiers} · {regions}")


def require_rows(df: pd.DataFrame, what: str = "this filter combination") -> None:
    """Empty state: warn and stop the page instead of drawing empty charts or a traceback."""
    if df is None or df.empty or df["aum"].sum() == 0:
        st.warning(f"No data for {what}. Change the sidebar filters (Year, Client tier, Region).")
        st.stop()


def base_layout(fig, height: int = 380):
    """Shared Plotly layout: clean white background, readable fonts, no chart junk."""
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=60, b=10), plot_bgcolor="white",
                      paper_bgcolor="white", font=dict(size=13), title_font=dict(size=16),
                      showlegend=False, uniformtext=dict(minsize=11, mode="hide"))  # hide labels too small to read
    fig.update_xaxes(showgrid=False, exponentformat="B")      # "B" for billions (Plotly's default "G" is SI)
    fig.update_yaxes(gridcolor="#eceff3", exponentformat="B")
    return fig


# Plotly options for st.plotly_chart: no floating toolbar over the chart titles
PLOTLY_CONFIG = {"displayModeBar": False}
