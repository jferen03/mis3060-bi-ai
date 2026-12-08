"""Growth Overview - rebuilds the Assignment 7 Power BI report: where did the year's AUM growth come from?"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from wildcat import metrics as m
from wildcat.ui import PLOTLY_CONFIG, ACCENT, MUTED, NEG, base_layout, filter_caption, get, require_rows

seg, sel, f = get("seg"), get("sel"), get("filters")
year = f["year"]

st.title("Growth Overview")
filter_caption()
require_rows(sel)

g = m.growth_split(seg, year)
no_prior = pd.isna(g["ending_aum_ly"])

# ---------- insight title ----------
if no_prior:
    st.subheader(f"{year} is the first year in the data, so there is no prior year to split growth against.")
else:
    # compare the SIZE of each part, so the sentence stays right when AUM falls or a part is negative
    mkt_bigger = abs(g["market_change"]) >= abs(g["net_flows"])
    driver = "markets, not new money" if mkt_bigger else "net new money more than markets"
    verb = "rose" if g["aum_change"] >= 0 else "fell"
    st.subheader(f"AUM {verb} {m.money(abs(g['aum_change']))} ({m.pct(g['aum_yoy'], signed=True)}) in {year}, "
                 f"mostly from {driver}")

# ---------- KPI cards ----------
c1, c2, c3, c4 = st.columns(4)
c1.metric("Ending AUM", m.money(g["ending_aum"]),
          delta=None if no_prior else f"{m.pct(g['aum_yoy'], signed=True)} YoY",
          help="AUM in the last month of the selection (a balance, never summed across months).")
c2.metric("Net Flows", m.money(g["net_flows"]), help="Deposits − Withdrawals over the year.")
c3.metric("Market Change", m.money(g["market_change"]),
          help="(Ending AUM − Ending AUM LY) − Net Flows. n/a in the first year.")
c4.metric("Organic Growth", m.pct(g["organic_growth"], digits=2),
          help="Net Flows ÷ Ending AUM LY. n/a in the first year.")

# second row: the Assignment 7 "Segment Detail" cards (they follow the tier/region filters)
alpha = m.weighted_alpha(sel)
d1, d2, d3, d4 = st.columns(4)
d1.metric("Fee Yield", m.bps(m.fee_yield_bps(sel)), help="Fees × 12 × 10,000 ÷ sum of monthly AUM.")
d2.metric("Ending Clients", f"{m.ending_clients(sel):,.0f}")
d3.metric("Avg AUM per Client", m.money(m.avg_aum_per_client(sel)))
d4.metric(f"AUM-Weighted Alpha · {m.alpha_signal(alpha) or 'n/a'}", m.pct(alpha, signed=True, digits=2), help="Suspect returns excluded. Outperforming ≥ +2%, Lagging ≤ −2%.")

st.divider()

# ---------- flows-vs-market waterfall ----------
left, right = st.columns([3, 2])
with left:
    if no_prior:
        st.info("The flows-vs-market waterfall needs a prior year. Pick 2021 or later in the sidebar.")
    else:
        mc_share = g["market_change"] / g["aum_change"] if g["aum_change"] else float("nan")
        fig = go.Figure(go.Waterfall(
            orientation="v", measure=["absolute", "relative", "relative", "total"],
            x=[f"Ending AUM {year - 1}", "Net Flows", "Market Change", f"Ending AUM {year}"],
            y=[g["ending_aum_ly"], g["net_flows"], g["market_change"], 0],
            text=[m.money(g["ending_aum_ly"]), m.money(g["net_flows"]),
                  m.money(g["market_change"]), m.money(g["ending_aum"])],
            textposition="outside",
            increasing=dict(marker=dict(color=ACCENT)), decreasing=dict(marker=dict(color=NEG)),
            totals=dict(marker=dict(color=MUTED)), connector=dict(line=dict(color="#d0d5dd")),
        ))
        base_layout(fig, 420)
        fig.update_layout(title=f"Markets added {m.pct(mc_share, digits=0)} of the change in AUM; "
                                f"net flows added {m.money(g['net_flows'])}")
        # bars start at zero (Week 11); the small Net Flows bar is readable from its label
        fig.update_yaxes(rangemode="tozero", tickprefix="$")
        st.plotly_chart(fig, width="stretch", config=PLOTLY_CONFIG)
        st.caption("Bars start at $0, so the net flows bar is thin: that thinness is the finding.")

# ---------- AUM trend ----------
with right:
    trend = seg.groupby("month", as_index=False)["aum"].sum()
    trend = trend[trend["aum"] > 0]
    peak = trend.loc[trend["aum"].idxmax()]
    fig = go.Figure(go.Scatter(x=trend["month"], y=trend["aum"], mode="lines",
                               line=dict(color=ACCENT, width=3),
                               customdata=[m.money(v) for v in trend["aum"]],
                               hovertemplate="%{x|%b %Y}<br>AUM %{customdata}<extra></extra>"))
    fig.add_vrect(x0=f"{year}-01-01", x1=f"{year}-12-01", fillcolor=ACCENT, opacity=0.08, line_width=0)
    base_layout(fig, 420)
    first = trend.iloc[0]
    fig.update_layout(title=f"AUM: {m.money(first['aum'])} ({first['month']:%b %Y}) → "
                            f"{m.money(trend.iloc[-1]['aum'])} ({trend.iloc[-1]['month']:%b %Y})")
    fig.update_yaxes(tickprefix="$", rangemode="tozero")
    st.plotly_chart(fig, width="stretch", config=PLOTLY_CONFIG)
    st.caption(f"Shaded: {year}. Each point is a month-end balance; months are never added together.")

st.divider()

# ---------- the same split by client tier and by region ----------
def split_chart(col: str, label: str):
    """Stacked horizontal bars: net flows (accent) + market change (muted) per segment, sorted by AUM change."""
    s = m.split_by(seg, year, col).dropna(subset=["aum_change"])
    if s.empty:
        st.info(f"No prior year to split by {label.lower()}.")
        return s
    s = s.sort_values("aum_change")                     # biggest at the top of a horizontal bar chart
    top = s.iloc[-1]
    fig = go.Figure()
    fig.add_trace(go.Bar(y=s[col], x=s["net_flows"], name="Net Flows", orientation="h",
                         marker_color=ACCENT, customdata=[m.money(v) for v in s["net_flows"]],
                         hovertemplate="%{y}<br>Net Flows %{customdata}<extra></extra>"))
    fig.add_trace(go.Bar(y=s[col], x=s["market_change"], name="Market Change", orientation="h",
                         marker_color=MUTED, text=[m.money(v) for v in s["market_change"]],
                         textposition="inside", textangle=0, customdata=[m.money(v) for v in s["market_change"]],
                         hovertemplate="%{y}<br>Market Change %{customdata}<extra></extra>"))
    base_layout(fig, 90 + 60 * len(s))
    fig.update_layout(barmode="relative", showlegend=True,
                      legend=dict(orientation="h", y=-0.15, x=0),
                      title=f"{top[col]} grew most ({m.money(top['aum_change'])}), "
                            f"{m.money(top['net_flows'])} of it from net flows")
    fig.update_xaxes(tickprefix="$", gridcolor="#eceff3", zeroline=True,
                     zerolinecolor="#888")
    fig.update_yaxes(showgrid=False)
    st.plotly_chart(fig, width="stretch", config=PLOTLY_CONFIG)
    return s


TABLE_CONFIG = {
    "ending_aum": st.column_config.NumberColumn("Ending AUM", format="dollar"),
    "aum_change": st.column_config.NumberColumn("AUM change", format="dollar"),
    "aum_yoy": st.column_config.NumberColumn("YoY", format="percent"),
    "net_flows": st.column_config.NumberColumn("Net Flows", format="dollar"),
    "market_change": st.column_config.NumberColumn("Market Change", format="dollar"),
    "organic_growth": st.column_config.NumberColumn("Organic growth", format="percent"),
}
SHOW = ["ending_aum", "aum_change", "aum_yoy", "net_flows", "market_change", "organic_growth"]

t1, t2 = st.columns(2)
with t1:
    st.markdown("**By client tier**")
    s = split_chart("client_tier", "Client tier")
    if not s.empty:
        st.dataframe(s.sort_values("aum_change", ascending=False)[["client_tier"] + SHOW], hide_index=True,
                     width="stretch", column_config={"client_tier": "Client tier", **TABLE_CONFIG})
with t2:
    st.markdown("**By region**")
    s = split_chart("region", "Region")
    if not s.empty:
        st.dataframe(s.sort_values("aum_change", ascending=False)[["region"] + SHOW], hide_index=True,
                     width="stretch", column_config={"region": "Region", **TABLE_CONFIG})

st.caption("Market Change is a residual: it includes fees and other cash effects, not only investment returns.")
