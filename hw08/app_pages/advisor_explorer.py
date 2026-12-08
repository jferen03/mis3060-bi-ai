"""Advisor Explorer - a scorecard for every advisor vs. the firm, and a drill-down into one advisor."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from wildcat import metrics as m
from wildcat.ui import PLOTLY_CONFIG, ACCENT, MUTED, base_layout, filter_caption, get, require_rows

seg, sel, clients_year, f = get("seg"), get("sel"), get("clients_year"), get("filters")
year = f["year"]
GAP_BPS = 2.0          # flag an advisor whose effective fee rate is more than 2 bps from the firm

st.title("Advisor Explorer")
filter_caption()
require_rows(sel)

# ---------- scorecard ----------
firm_rate = m.effective_fee_rate_bps(sel)
# with tier/region filters on, advisors are compared with the filtered group, so say so
group = "firm" if (f["all_tiers"] and f["all_regions"]) else "selected segment"
rows = []
for (aid, name, region), a_all in seg.groupby(["advisor_id", "advisor_name", "region"]):
    a = a_all[a_all["year"] == year]
    if a.empty or a["aum"].sum() == 0:
        continue
    g = m.growth_split(a_all, year)
    rate = m.effective_fee_rate_bps(a)
    gap = rate - firm_rate if not (pd.isna(rate) or pd.isna(firm_rate)) else float("nan")
    flag = ("" if pd.isna(gap) else "▲ Above" if gap > GAP_BPS
            else "▼ Below" if gap < -GAP_BPS else "In line")
    rows.append({"advisor": name, "region": region, "ending_aum": g["ending_aum"],
                 "clients": m.ending_clients(a), "aum_yoy": g["aum_yoy"], "net_flows": g["net_flows"],
                 "fee_rate_bps": rate, "gap_bps": gap, "flag": flag, "alpha": m.weighted_alpha(a),
                 "advisor_id": aid})
card = pd.DataFrame(rows)
if card.empty:
    st.warning("No advisors match these filters.")
    st.stop()
card = card.sort_values("ending_aum", ascending=False)

n_below = int((card["flag"] == "▼ Below").sum())
n_above = int((card["flag"] == "▲ Above").sum())
st.subheader(f"{len(card)} advisors · {group} fee rate {m.bps(firm_rate)} · "
             f"{n_below} priced more than {GAP_BPS:.0f} bps below it, {n_above} above")

st.dataframe(
    card.drop(columns="advisor_id"), hide_index=True, width="stretch",
    column_config={
        "advisor": "Advisor", "region": "Region",
        "ending_aum": st.column_config.ProgressColumn(
            "Ending AUM", format="dollar", min_value=0, max_value=float(card["ending_aum"].max())),
        "clients": st.column_config.NumberColumn("Clients", format="%d"),
        "aum_yoy": st.column_config.NumberColumn("AUM YoY", format="percent"),
        "net_flows": st.column_config.NumberColumn("Net Flows", format="dollar"),
        "fee_rate_bps": st.column_config.NumberColumn("Fee rate (bps)", format="%.1f"),
        "gap_bps": st.column_config.NumberColumn(f"Gap vs {group} (bps)", format="%+.1f",
                                                 help=f"Advisor effective fee rate − {group} rate, same filters."),
        "flag": st.column_config.TextColumn("Flag", help=f"More than {GAP_BPS:.0f} bps above/below the {group} rate."),
        "alpha": st.column_config.NumberColumn("AUM-wtd alpha", format="percent",
                                               help="Suspect returns excluded."),
    },
)
st.caption("Fee rate = Total Fees × 12 × 10,000 ÷ billed AUM basis, recomputed from sums for each advisor. "
           "Ending AUM and clients are the last month of the year.")

st.divider()

# ---------- drill-down into one advisor ----------
st.subheader("Drill into one advisor")
names = card["advisor"].tolist()
st.session_state.setdefault("adv_pick", names[0])
if st.session_state["adv_pick"] not in names:           # filters changed and removed the advisor
    st.session_state["adv_pick"] = names[0]
pick = st.selectbox("Advisor", names, key="adv_pick")
row = card[card["advisor"] == pick].iloc[0]
a_all = seg[seg["advisor_id"] == row["advisor_id"]]
a = a_all[a_all["year"] == year]
g = m.growth_split(a_all, year)

k1, k2, k3, k4 = st.columns(4)
k1.metric("Ending AUM", m.money(g["ending_aum"]),
          delta=None if pd.isna(g["aum_yoy"]) else f"{m.pct(g['aum_yoy'], signed=True)} YoY")
k2.metric("Clients", f"{m.ending_clients(a):,.0f}")
k3.metric("Net Flows", m.money(g["net_flows"]))
k4.metric("Fee rate", m.bps(row["fee_rate_bps"]),
          delta=None if pd.isna(row["gap_bps"]) else f"{row['gap_bps']:+.1f} bps vs {group}",
          delta_color="off")

c1, c2 = st.columns(2)
with c1:
    trend = a_all.groupby("month", as_index=False)["aum"].sum()
    trend = trend[trend["aum"] > 0]
    fig = go.Figure(go.Scatter(x=trend["month"], y=trend["aum"], mode="lines",
                               line=dict(color=ACCENT, width=3),
                               customdata=[m.money(v) for v in trend["aum"]],
                               hovertemplate="%{x|%b %Y}<br>AUM %{customdata}<extra></extra>"))
    fig.add_vrect(x0=f"{year}-01-01", x1=f"{year}-12-01", fillcolor=ACCENT, opacity=0.08, line_width=0)
    base_layout(fig, 380)
    fig.update_layout(title=f"{pick}'s book: {m.money(trend.iloc[0]['aum'])} → {m.money(trend.iloc[-1]['aum'])}")
    fig.update_yaxes(tickprefix="$", rangemode="tozero")
    st.plotly_chart(fig, width="stretch", config=PLOTLY_CONFIG)

with c2:
    cy = clients_year[clients_year["advisor_id"] == row["advisor_id"]]
    last = cy[cy["month"] == cy["month"].max()]
    top = last.nlargest(10, "aum").sort_values("aum")
    if top.empty:
        st.info("No client snapshots for this advisor in the selected year.")
    else:
        share = top["aum"].sum() / last["aum"].sum()
        # ascending sort puts the largest client last (top of the chart): accent on it only
        colors = [MUTED] * (len(top) - 1) + [ACCENT]
        fig = go.Figure(go.Bar(x=top["aum"], y=top["client_name"], orientation="h", marker_color=colors,
                               text=[m.money(v) for v in top["aum"]], textposition="outside", cliponaxis=False))
        base_layout(fig, 380)
        fig.update_layout(title=f"Top {len(top)} clients hold {m.pct(share, digits=0)} of {pick}'s AUM")
        fig.update_xaxes(tickprefix="$", range=[0, top["aum"].max() * 1.18])   # room for the outside labels
        st.plotly_chart(fig, width="stretch", config=PLOTLY_CONFIG)

if not top.empty:
    st.dataframe(
        top.sort_values("aum", ascending=False)[
            ["client_name", "client_tier", "risk_profile", "aum", "return_ytd", "benchmark_return_ytd",
             "active_alpha_ytd", "is_return_suspect"]],
        hide_index=True, width="stretch",
        column_config={
            "client_name": "Client", "client_tier": "Tier", "risk_profile": "Risk profile",
            "aum": st.column_config.NumberColumn("AUM", format="dollar"),
            "return_ytd": st.column_config.NumberColumn("Return YTD", format="percent"),
            "benchmark_return_ytd": st.column_config.NumberColumn("Benchmark YTD", format="percent"),
            "active_alpha_ytd": st.column_config.NumberColumn("Alpha YTD", format="percent"),
            "is_return_suspect": st.column_config.CheckboxColumn("Suspect return"),
        })
