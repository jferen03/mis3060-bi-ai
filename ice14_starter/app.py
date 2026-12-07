"""ICE 14 - CNBC Halftime Report "Final Trades" (2025) scored over the long run.

Run with:  streamlit run app.py
All return math lives in market.py; this file only filters, displays and charts.
"""
from datetime import date, timedelta

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import market

st.set_page_config(page_title="Final Trades Scorecard", page_icon="📈", layout="wide")


# ---------- helpers ----------
def money(x: float) -> str:
    """$1,234 or -$1,041 (minus sign before the dollar sign)."""
    return f"-${abs(x):,.0f}" if x < 0 else f"${x:,.0f}"


def pct(x: float, signed: bool = False) -> str:
    return f"{x:+.1%}" if signed else f"{x:.1%}"


BLUE, ORANGE, GRAY = "#1f77b4", "#ff7f0e", "#7f7f7f"


def show_table(df: pd.DataFrame, pct_cols=(), money_cols=()):
    """Display a table with % and $ columns formatted for reading."""
    out = df.copy()
    for c in pct_cols:
        out[c] = out[c].map(lambda v: "" if pd.isna(v) else pct(v))
    for c in money_cols:
        out[c] = out[c].map(lambda v: "" if pd.isna(v) else money(v))
    st.dataframe(out, hide_index=True)


MENTION_COLS = ["episode_date", "guest", "ticker", "company", "entry_date", "exit_date",
                "return", "spy_return", "excess", "pnl"]


# ---------- data (cached) ----------
@st.cache_data
def load_trades() -> pd.DataFrame:
    return market.load_trades()


@st.cache_data(ttl=6 * 60 * 60, show_spinner="Loading prices...")   # remember for 6 hours
def load_prices(tickers: tuple, live: bool, end: str):
    return market.get_prices(list(tickers), market.PRICE_START, end, live=live)


@st.cache_data(show_spinner="Building the holding-period curve...")
def cached_holding_curve(trades: pd.DataFrame, prices: pd.DataFrame) -> pd.DataFrame:
    return market.holding_curve(trades, prices)


@st.cache_data(show_spinner="Building the portfolio...")
def cached_portfolio_curve(trades: pd.DataFrame, prices: pd.DataFrame) -> pd.DataFrame:
    return market.portfolio_curve(trades, prices)


trades_all = load_trades()

# ---------- sidebar ----------
st.sidebar.header("Settings")
live = st.sidebar.toggle("Try live prices (Yahoo Finance)", value=False,
                         help="About 300 tickers - the download can take a minute. "
                              "Falls back to the saved snapshot if anything is missing.")
horizon_labels = list(market.HORIZONS)
horizon_label = st.sidebar.selectbox("Holding period", horizon_labels,
                                     index=horizon_labels.index("12 months (252 trading days)"))
horizon_days = market.HORIZONS[horizon_label]

all_analysts = sorted(trades_all["guest"].unique())
analysts = st.sidebar.multiselect("Analysts to include", all_analysts, default=all_analysts)

# ---------- prices ----------
tickers = tuple(sorted(set(trades_all["ticker"]) | {market.BENCH}))
end = (date.today() + timedelta(days=1)).isoformat()                 # yfinance's end date is exclusive
prices, source = load_prices(tickers, live, end)

# ---------- title + captions ----------
st.title("📈 Did following CNBC's Final Trades beat the market?")
st.caption("Every 2025 Halftime Report \"Final Trade\", $1,000 per mention, compared with buying SPY on the same days.")

trades = trades_all[trades_all["guest"].isin(analysts)]
if trades.empty:
    st.warning("No mentions match your filters. Pick at least one analyst in the sidebar.")
    st.stop()

r = market.mention_returns(trades, prices, horizon_days)

# Why mentions are skipped: "to latest close" only drops mentions with missing prices;
# anything else dropped at this horizon hasn't been held long enough yet.
with_prices = market.mention_returns(trades, prices, None)
n_total = len(trades)
n_no_price = n_total - len(with_prices)
n_too_new = len(with_prices) - len(r)
reasons = []
if n_too_new:
    verb = "hasn't" if n_too_new == 1 else "haven't"
    reasons.append(f"{n_too_new} {verb} been held for {horizon_label.split(' (')[0]} yet")
if n_no_price:
    reasons.append(f"{n_no_price} {'has' if n_no_price == 1 else 'have'} no price data")

last_price = pd.to_datetime(prices["date"]).max().date()
st.caption(f"**Prices:** {source} · **Last price date:** {last_price:%b %d, %Y}")
st.caption(f"**{len(r)} of {n_total} mentions included**"
           + (f" — skipped: {'; '.join(reasons)}." if reasons else "."))

if r.empty:
    st.warning("None of the selected mentions have reached this holding period yet. "
               "Try a shorter holding period or 'To latest close'.")
    st.stop()

s = market.summary(r)

# ---------- KPI cards ----------
c1, c2, c3, c4 = st.columns(4)
c1.metric("Mentions included", f"{s['mentions']:,}")
c2.metric("Average return", pct(s["avg_return"]),
          delta=f"{pct(s['avg_excess'], signed=True)} vs SPY")
c3.metric("Beat SPY", pct(s["hit_rate"]),
          help="Share of mentions whose return was higher than SPY's over the same dates.")
c4.metric("Total P&L ($1,000 each)", money(s["pnl"]))

st.divider()
tab1, tab2, tab3, tab4 = st.tabs(["Holding period", "Follow the picks", "Analysts", "Mentions"])

# ---------- Tab 1: holding period ----------
with tab1:
    hc = cached_holding_curve(trades, prices)
    n_curve = int(hc["mentions"].iloc[0]) if not hc.empty else 0
    if n_curve == 0:
        st.info("None of the selected mentions have been held for 12 months yet, so there is no curve to show.")
    else:
        last = hc.iloc[-1]
        gap = last["avg_excess"]
        title = (f"After {int(last['months'])} months the picks averaged {pct(last['avg_return'])} vs SPY's "
                 f"{pct(last['avg_spy_return'])} — {'ahead' if gap >= 0 else 'behind'} by "
                 f"{abs(gap) * 100:.1f} points")
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=hc["months"], y=hc["avg_return"], name="Picks",
                                 mode="lines+markers", line=dict(color=BLUE, width=3)))
        fig.add_trace(go.Scatter(x=hc["months"], y=hc["avg_spy_return"], name="SPY",
                                 mode="lines+markers", line=dict(color=GRAY, width=3, dash="dash")))
        fig.update_layout(title=title, xaxis_title="Months held", yaxis_title="Average return",
                          yaxis_tickformat=".0%", xaxis=dict(tickvals=list(hc["months"])), hovermode="x unified")
        st.plotly_chart(fig)
        show_table(hc, pct_cols=["avg_return", "avg_spy_return", "avg_excess", "hit_rate"], money_cols=["pnl"])
        st.caption(f"Uses the same {n_curve} mentions at every point — only those held for a full 12 months — "
                   "so the months compare like with like. (This tab ignores the holding-period setting.)")

# ---------- Tab 2: follow the picks ----------
with tab2:
    pc = cached_portfolio_curve(trades, prices)
    if pc.empty:
        st.info("No mentions with prices to build a portfolio from.")
    else:
        end_row = pc.iloc[-1]
        inv, picks_v, spy_v = end_row["invested"], end_row["picks_value"], end_row["spy_value"]
        k1, k2, k3 = st.columns(3)
        k1.metric("Dollars invested", money(inv), help="$1,000 at every mention's entry, never sold.")
        k2.metric("Picks portfolio", money(picks_v), delta=f"{pct(picks_v / inv - 1, signed=True)} return")
        k3.metric("Same dollars in SPY", money(spy_v), delta=f"{pct(spy_v / inv - 1, signed=True)} return")

        diff = picks_v - spy_v
        title = (f"Following the picks turned {money(inv)} into {money(picks_v)} — "
                 f"{money(abs(diff))} {'more' if diff >= 0 else 'less'} than SPY")
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=pc["date"], y=pc["picks_value"], name="Picks portfolio", line=dict(color=BLUE)))
        fig.add_trace(go.Scatter(x=pc["date"], y=pc["spy_value"], name="Same dollars in SPY", line=dict(color=GRAY)))
        fig.add_trace(go.Scatter(x=pc["date"], y=pc["invested"], name="Dollars invested",
                                 line=dict(color="black", dash="dot")))
        fig.update_layout(title=title, yaxis_title="Value ($)", yaxis_tickprefix="$", yaxis_tickformat=",.0f",
                          hovermode="x unified")
        st.plotly_chart(fig)
        st.caption(f"Through {end_row['date']:%b %d, %Y}. Buys and holds every selected mention regardless of "
                   "the holding-period setting; a ticker that stops trading keeps its last price.")

# ---------- Tab 3: analysts ----------
with tab3:
    by_guest = pd.DataFrame([{"analyst": g, **market.summary(grp)} for g, grp in r.groupby("guest")])
    max_n = int(by_guest["mentions"].max())
    min_n = st.slider("Minimum mentions per analyst", 1, max(max_n, 2), min(5, max_n))
    shown = by_guest[by_guest["mentions"] >= min_n].sort_values("avg_excess")
    if shown.empty:
        st.info("No analyst has that many mentions. Lower the slider.")
    else:
        n_beat = int((shown["avg_excess"] > 0).sum())
        best = shown.iloc[-1]
        title = (f"{n_beat} of {len(shown)} analyst{'s' if len(shown) != 1 else ''} beat SPY on average — "
                 f"best: {best['analyst']} ({pct(best['avg_excess'], signed=True)})")
        colors = [BLUE if v > 0 else ORANGE for v in shown["avg_excess"]]
        fig = go.Figure(go.Bar(x=shown["avg_excess"], y=shown["analyst"], orientation="h", marker_color=colors,
                               customdata=shown["mentions"],
                               hovertemplate="%{y}<br>Excess vs SPY: %{x:.1%}<br>Mentions: %{customdata}<extra></extra>"))
        fig.update_layout(title=title, xaxis_title=f"Average excess return vs SPY ({horizon_label})",
                          xaxis_tickformat=".0%", height=max(350, 28 * len(shown)))
        st.plotly_chart(fig)
        show_table(shown.sort_values("avg_excess", ascending=False),
                   pct_cols=["avg_return", "avg_spy_return", "avg_excess", "hit_rate"], money_cols=["pnl"])

# ---------- Tab 4: mentions ----------
with tab4:
    n_trail = int((r["excess"] < 0).sum())
    title = (f"{n_trail / len(r):.0%} of mentions trailed SPY — "
             f"the median pick was {pct(r['excess'].median(), signed=True)} vs SPY")
    fig = go.Figure(go.Histogram(x=r["excess"], nbinsx=40, marker_color=BLUE))
    fig.add_vline(x=0, line_dash="dash", line_color="black", annotation_text="Matched SPY")
    fig.update_layout(title=title, xaxis_title=f"Excess return vs SPY ({horizon_label})",
                      yaxis_title="Number of mentions", xaxis_tickformat=".0%", bargap=0.05)
    st.plotly_chart(fig)

    ranked = r.sort_values("excess", ascending=False)[MENTION_COLS]
    left, right = st.columns(2)
    with left:
        st.subheader("Best 10 mentions")
        show_table(ranked.head(10), pct_cols=["return", "spy_return", "excess"], money_cols=["pnl"])
    with right:
        st.subheader("Worst 10 mentions")
        show_table(ranked.tail(10).iloc[::-1], pct_cols=["return", "spy_return", "excess"], money_cols=["pnl"])

    with st.expander(f"All mentions ({len(r)})"):
        all_m = r.sort_values("episode_date")[MENTION_COLS]
        st.dataframe(all_m, hide_index=True, column_config={
            "return": st.column_config.NumberColumn("return", format="percent"),
            "spy_return": st.column_config.NumberColumn("spy_return", format="percent"),
            "excess": st.column_config.NumberColumn("excess", format="percent"),
            "pnl": st.column_config.NumberColumn("pnl ($)", format="%.2f"),
        })
        st.download_button("Download CSV", all_m.to_csv(index=False).encode("utf-8"),
                           file_name="final_trades_mentions.csv", mime="text/csv")

st.divider()
st.info("Educational analysis, not investment advice.")
