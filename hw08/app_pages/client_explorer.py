"""Client Explorer - filter the client list, download it, and see one client's return vs. its benchmark."""
import plotly.graph_objects as go
import streamlit as st

from wildcat import metrics as m
from wildcat.ui import PLOTLY_CONFIG, ACCENT, MUTED, base_layout, filter_caption, get

clients_year, f = get("clients_year"), get("filters")
year = f["year"]

st.title("Client Explorer")
filter_caption()

if clients_year.empty:
    st.warning("No clients match the sidebar filters. Change Year, Client tier or Region.")
    st.stop()

# Each client's LAST snapshot in the selected year (AUM is a balance; YTD returns are as of that month).
# Clients who left mid-year have an earlier last month, so they are NOT year-end balances:
# by default show only clients present in the year's last month (matches Ending AUM / Ending Clients).
year_end = clients_year["month"].max()
last = (clients_year.sort_values("month").groupby("client_id", as_index=False).tail(1)
        .sort_values("aum", ascending=False))
last["label"] = last["client_name"] + " (#" + last["client_id"].astype(str) + ")"
n_left = int((last["month"] < year_end).sum())

# ---------- page-specific filters ----------
c1, c2, c3 = st.columns([2, 2, 1])
include_left = c3.checkbox(f"Include {n_left} clients who left in {year}", value=False, key="ce_left",
                           disabled=n_left == 0,
                           help="Their AUM is from their last snapshot (see 'As of'), not a year-end balance.")
if not include_left:
    last = last[last["month"] == year_end]
risks = sorted(last["risk_profile"].dropna().unique())
# keys include the option set / range, so a sidebar change that moves the bounds starts the widget fresh
# (a stored value outside the new range would otherwise raise an error)
pick_risk = c1.multiselect("Risk profile", risks, default=risks, key=f"ce_risk_{'|'.join(risks)}")
top_m = round(float(last["aum"].max() / 1e6) + 0.5, 1)
lo, hi = c2.slider("AUM ($M)", 0.0, top_m, (0.0, top_m), step=0.1, key=f"ce_aum_{top_m}")
no_suspect = c2.checkbox("Exclude suspect returns", value=False, key="ce_suspect",
                         help="Drop clients whose latest return is flagged is_return_suspect = 1.")

shown = last[last["risk_profile"].isin(pick_risk) & last["aum"].between(lo * 1e6, hi * 1e6)]
if no_suspect:
    shown = shown[shown["is_return_suspect"] == 0]
if shown.empty:
    st.warning("No clients match these filters. Widen the AUM range or add risk profiles.")
    st.stop()

beat = (shown["return_ytd"] > shown["benchmark_return_ytd"]).mean()
at_end = shown[shown["month"] == year_end]                  # only year-end balances are added up
st.subheader(f"{len(shown):,} clients · {m.money(at_end['aum'].sum())} AUM at {year_end:%b %Y} · "
             f"{m.pct(beat, digits=0)} beat their benchmark in {year}")
if include_left and len(at_end) < len(shown):
    st.caption(f"The AUM total counts only the {len(at_end):,} clients still here in {year_end:%B}; "
               f"{len(shown) - len(at_end)} clients who left are listed with their last AUM and 'As of' month.")

COLS = ["client_name", "client_id", "client_tier", "risk_profile", "advisor_name", "region", "benchmark",
        "month", "aum", "return_ytd", "benchmark_return_ytd", "active_alpha_ytd", "is_return_suspect"]
st.dataframe(
    shown[COLS], hide_index=True, width="stretch", height=380,
    column_config={
        "client_name": "Client", "client_id": st.column_config.NumberColumn("ID", format="%d"),
        "client_tier": "Tier", "risk_profile": "Risk profile", "advisor_name": "Advisor",
        "region": "Region", "benchmark": "Benchmark",
        "month": st.column_config.DateColumn("As of", format="MMM YYYY"),
        "aum": st.column_config.NumberColumn("AUM (as of)", format="dollar"),
        "return_ytd": st.column_config.NumberColumn("Return YTD", format="percent"),
        "benchmark_return_ytd": st.column_config.NumberColumn("Benchmark YTD", format="percent"),
        "active_alpha_ytd": st.column_config.NumberColumn("Alpha YTD", format="percent"),
        "is_return_suspect": st.column_config.CheckboxColumn("Suspect return"),
    })
st.download_button("Download this list (CSV)", shown[COLS].to_csv(index=False).encode("utf-8"),
                   file_name=f"wildcat_clients_{year}.csv", mime="text/csv")

st.divider()

# ---------- one client: return vs. benchmark ----------
st.subheader("Client detail")
labels = shown["label"].tolist()
if st.session_state.get("ce_pick") not in labels:        # filters removed the previous pick
    st.session_state["ce_pick"] = labels[0]
pick = st.selectbox("Client", labels, key="ce_pick")
cl = shown[shown["label"] == pick].iloc[0]
hist = clients_year[clients_year["client_id"] == cl["client_id"]].sort_values("month")

k1, k2, k3, k4 = st.columns(4)
k1.metric(f"AUM ({cl['month']:%b %Y})", m.money(cl["aum"]))
k2.metric("Return YTD", m.pct(cl["return_ytd"]))
k3.metric(f"Benchmark ({cl['benchmark']})", m.pct(cl["benchmark_return_ytd"]))
k4.metric("Alpha YTD", m.pct(cl["active_alpha_ytd"], signed=True))
st.caption(f"{cl['client_tier']} · {cl['risk_profile']} · advisor {cl['advisor_name']} ({cl['region']}) · "
           f"client since {cl['client_since']}")
if hist["is_return_suspect"].eq(1).any():
    st.warning("Some of this client's returns in this year are flagged as suspect "
               "(is_return_suspect = 1). Treat the return line with caution.")

gap = cl["return_ytd"] - cl["benchmark_return_ytd"]
fig = go.Figure()
fig.add_trace(go.Scatter(x=hist["month"], y=hist["return_ytd"], name="Client", mode="lines+markers",
                         line=dict(color=ACCENT, width=3)))
fig.add_trace(go.Scatter(x=hist["month"], y=hist["benchmark_return_ytd"], name=cl["benchmark"],
                         mode="lines", line=dict(color=MUTED, width=3, dash="dash")))
base_layout(fig, 400)
fig.update_layout(showlegend=True, legend=dict(orientation="h", y=-0.15, x=0), hovermode="x unified",
                  title=f"{cl['client_name']} {'beat' if gap >= 0 else 'trailed'} the {cl['benchmark']} "
                        f"by {abs(gap) * 100:.1f} points year to date")
fig.update_yaxes(tickformat=".0%", zeroline=True, zerolinecolor="#888")
st.plotly_chart(fig, width="stretch", config=PLOTLY_CONFIG)
