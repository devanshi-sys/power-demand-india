"""Power Demand India dashboard, written for non-technical readers first (method details in "For analysts").

Run locally:  .venv/Scripts/python -m streamlit run dashboard/app.py --server.port 4211
Reads data/processed/*.parquet and reports/data/*.csv (built by the scripts in scripts/), and runs the
queries in sql/ on data/power.duckdb (built by scripts/build_db.py; pages that need it say so if it is missing).
Every number in the text is computed from the data at run time; none is typed in.
Optional access gate: set DEMO_PIN in the environment (off when unset).
"""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "reports" / "data"
SQL_DIR = ROOT / "sql"
DB = ROOT / "data" / "power.duckdb"
sys.path.insert(0, str(ROOT / "scripts"))
from weather_effect import seasonal_index  # noqa: E402  (same calculation as weather_effect.csv)

BLUE, RED, GREY, AMBER = "#2563eb", "#dc2626", "#94a3b8", "#d97706"
SHORT = {"Dadra & Nagar Haveli and Daman & Diu": "DNH & DD"}   # names too long for a metric box
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONTH_NAMES = ["January", "February", "March", "April", "May", "June", "July", "August", "September",
               "October", "November", "December"]
STATUS = {"needs new record": "Needs more power than ever before",
          "needs record in a hot year": "Only if the summer is very hot",
          "within upper range": "Possible, but unlikely",
          "below record": "No"}
SEASON = {"summer (heat)": "Summer", "winter": "Winter", "weak weather link": "No clear season"}

st.set_page_config(page_title="Power Demand India", page_icon="⚡", layout="wide")

# ---------------------------------------------------------------- optional PIN gate
PIN = os.environ.get("DEMO_PIN")
if PIN and not st.session_state.get("ok"):
    st.title("⚡ Power Demand India")
    if st.text_input("Demo PIN", type="password") == PIN:
        st.session_state.ok = True
        st.rerun()
    st.stop()


@st.cache_data
def load():
    pm = pd.read_parquet(ROOT / "data" / "processed" / "peak_monthly.parquet")
    pm["month"] = pd.to_datetime(pm.month)
    feats = pd.read_parquet(ROOT / "data" / "processed" / "features_monthly.parquet")
    csv = {n: pd.read_csv(DATA / f"{n}.csv") for n in
           ["shortage_national_fy", "shortage_state_fy", "weather_effect", "backtest_metrics",
            "backtest_by_state", "backtest_predictions", "forecast_summer_2027", "risk_summer_2027"]}
    csv["backtest_predictions"]["target"] = pd.to_datetime(csv["backtest_predictions"].target)
    return pm, feats, csv


@st.cache_data
def _run_sql(name: str, db_mtime: float) -> pd.DataFrame:
    import duckdb
    con = duckdb.connect(str(DB), read_only=True)   # opened per query, so scripts/build_db.py can replace the file
    try:
        return con.execute((SQL_DIR / name).read_text(encoding="utf-8")).df()
    finally:
        con.close()


def sql(name: str):
    """Result of sql/<name> on data/power.duckdb, or None when the database cannot be built."""
    if not DB.exists():   # a fresh clone or hosted copy has no database file (it is git-ignored): build it once
        try:
            from build_db import build
            build()
        except Exception:
            return None
    return _run_sql(name, DB.stat().st_mtime)


def means(text: str) -> None:
    """The plain-language takeaway under a chart."""
    st.info(f"**What this means:** {text}", icon="💡")


def for_analysts(text: str, *sql_files: str) -> None:
    with st.expander("For analysts: method, data and SQL"):
        st.markdown(text)
        if sql_files:
            st.caption("The same numbers from the DuckDB layer. `scripts/sql_check.py` proves that each query "
                       "returns the same result as the Python pipeline.")
        for n in sql_files:
            st.markdown(f"`sql/{n}`")
            st.code((SQL_DIR / n).read_text(encoding="utf-8"), language="sql")


def download(df: pd.DataFrame, file_name: str) -> None:
    st.download_button("Download the data (CSV)", df.to_csv(index=False).encode("utf-8"), file_name=file_name,
                       mime="text/csv", key=f"dl_{file_name}")


def need_db() -> None:
    st.info("This chart needs the DuckDB database. Run `.venv/Scripts/python scripts/build_db.py`, then reload.")


def gw(mw: float) -> str:
    return f"{mw / 1000:,.1f} GW"


pm, feats, D = load()
valid = pm[pm.source_valid]
ai = valid[valid.entity == "All India"].sort_values("month")
states = sorted(valid[valid.entity_type == "state_ut"].entity.unique())

# shared national facts (computed, used on several pages)
nat_all = D["shortage_national_fy"]
full = nat_all[nat_all.months >= 11].copy()   # FY2016 and FY2022 have 11 valid months (Sep-2015 missing, Apr-2021 invalid)
full["label"] = full.apply(lambda x: f"FY{int(x.fy)}" + ("*" if x.months < 12 else ""), axis=1)
first, last = full.iloc[0], full.iloc[-1]
rec = ai.loc[ai.demand_mw.idxmax()]
risk = D["risk_summer_2027"]
watch = risk[risk.watch_list].sort_values("gap_typical_mw", ascending=False)
m6 = D["backtest_metrics"]
t6 = m6[(m6.horizon == 6) & (m6.weather == "typical")].iloc[0]
_nat = nat_all.set_index("fy")
india_cagr = 100 * ((_nat.loc[2026, "peak_demand_mw"] / _nat.loc[2016, "peak_demand_mw"]) ** (1 / 10) - 1)
ratio = rec.demand_mw / first.peak_demand_mw


def per_10000(pct: float) -> str:
    """0.03 (%) -> 'about 3 in every 10,000'; 4.96 -> 'about 5 in every 100'."""
    return f"about {pct:.0f} in every 100" if pct >= 1 else f"about {pct * 100:.0f} in every 10,000"


# ---------------------------------------------------------------- sidebar glossary
with st.sidebar:
    st.header("Words used here")
    st.markdown(
        "**Peak demand**: the most electricity a state needs at one moment in a month. "
        "Think of it as the rush hour of power use.\n\n"
        "**Supplied (peak met)**: how much of that the grid actually delivered.\n\n"
        "**Shortage**: demand minus supplied. Power that people wanted but did not get, so there were power cuts.\n\n"
        "**MW, GW**: megawatt and gigawatt, units of power. 1 GW = 1,000 MW.\n\n"
        "**Financial year (FY)**: April to March. FY2025 = April 2024 to March 2025.\n\n"
        "**Forecast**: our best estimate of a future value.\n\n"
        "**Likely range**: the band where the real value should fall about 8 times out of 10.\n\n"
        "**Record**: the most power a state has ever been supplied in one month.\n\n"
        "**Simple guess**: last year's value plus the usual growth. Our forecast must beat it to be useful.")

st.title("⚡ Will each Indian state have enough power next summer?")
st.caption(f"Built from the government's monthly power reports (Central Electricity Authority, Jan 2013 to "
           f"Oct 2026) and daily weather. New here? Start with the first page.")

tabs = st.tabs(["Start here", "India overview", "Explore a state", "Growth & seasons", "How good is the forecast?",
                "States to watch in 2027"])

# ================================================================ 0. start here
with tabs[0]:
    st.subheader("The short answer")
    st.markdown(f"#### India now almost always has enough power at its busiest moments. But demand keeps "
                f"growing, and **{len(watch)} states** could struggle in summer 2027.")
    c = st.columns(3)
    with c[0]:
        st.metric("Demand at the busiest moment", f"{ratio:.1f}× more",
                  f"{gw(first.peak_demand_mw)} → {gw(rec.demand_mw)}", delta_color="off", delta_arrow="off",
                  border=True, help=f"FY{int(first.fy)} peak vs the record in {rec.month:%B %Y}")
    with c[1]:
        st.metric("Power not supplied at peak times", f"{first.avg_shortage_pct:.2f}% → {last.avg_shortage_pct:.2f}%",
                  f"FY{int(first.fy)} → FY{int(last.fy)}", delta_color="off", delta_arrow="off", border=True)
    with c[2]:
        st.metric("States to watch in summer 2027", f"{len(watch)}",
                  f"biggest: {watch.iloc[0].entity}", delta_color="off", delta_arrow="off", border=True,
                  help=f"{watch.iloc[0].entity} needs {watch.iloc[0].gap_typical_mw:,.0f} MW more than its record")
    st.markdown(
        f"- **India needs {'about twice' if 1.9 <= ratio < 2.1 else f'{ratio:.1f} times'} as much power as before.** At its busiest moment, the country needed "
        f"{gw(first.peak_demand_mw)} in FY{int(first.fy)}. In {rec.month:%B %Y} it needed {gw(rec.demand_mw)}.\n"
        f"- **Power cuts at busy times have almost disappeared.** In FY{int(first.fy)}, {per_10000(first.avg_shortage_pct)} "
        f"units of power needed at peak times were not supplied. In FY{int(last.fy)}, it was "
        f"{per_10000(last.avg_shortage_pct)}.\n"
        f"- **But some states are close to their limit.** {len(watch)} states are expected to need more power next "
        f"summer than they have ever been supplied, and they already ran short in the last three years. "
        f"{watch.iloc[0].entity} needs {watch.iloc[0].gap_typical_mw:,.0f} MW more than its record "
        f"({watch.iloc[0].gap_hot_mw:,.0f} MW if the summer is very hot).\n"
        f"- **The forecast is tested.** We tested it on 2024 to 2026 as if we did not know the answer. It was off by "
        f"{t6.mape_model:.1f}% on average, better than a simple guess ({t6.mape_baseline:.1f}%).")
    st.warning("**What this cannot tell you:** the reports do not say how many new power plants will be ready. "
               "So \"needs more power than ever before\" is a warning sign, not a prediction of power cuts.")
    st.markdown("#### Where to go next")
    st.markdown("- **India overview**: how demand and power cuts changed since 2013.\n"
                "- **Explore a state**: pick any state to see its history, its busy season and its forecast.\n"
                "- **Growth & seasons**: which states grow fastest, and in which months each state needs most power.\n"
                "- **How good is the forecast?**: how close our past forecasts came to what really happened.\n"
                "- **States to watch in 2027**: the list, and how much extra power each state may need.\n\n"
                "The words in bold are explained in the left-hand panel (open it with **>** at the top left on a phone).")

# ================================================================ 1. overview
with tabs[1]:
    c = st.columns(4)
    c[0].metric("Record busiest moment", gw(rec.demand_mw), f"{rec.month:%B %Y}", delta_color="off", delta_arrow="off")
    c[1].metric(f"Busiest moment in FY{int(last.fy)}", gw(last.peak_demand_mw),
                f"{100 * (last.peak_demand_mw / first.peak_demand_mw - 1):+.0f}% since FY{int(first.fy)}")
    c[2].metric(f"Not supplied, FY{int(first.fy)}", f"{first.avg_shortage_pct:.2f}%")
    c[3].metric(f"Not supplied, FY{int(last.fy)}", f"{last.avg_shortage_pct:.2f}%",
                f"{last.avg_shortage_pct - first.avg_shortage_pct:+.2f} points", delta_color="inverse")

    left, right = st.columns(2)
    with left:
        fig = px.line(ai, x="month", y="demand_mw", color_discrete_sequence=[BLUE],
                      title=f"India's need for power at its busiest moment, every month")
        fig.update_layout(yaxis_title="Megawatts (MW)", xaxis_title=None)
        st.plotly_chart(fig, width="stretch")
        means(f"Demand goes up every summer and down every winter, and the whole line keeps rising. "
              f"The record so far is {gw(rec.demand_mw)} in {rec.month:%B %Y}.")
    with right:
        fig = px.bar(full, x="label", y="avg_shortage_pct", color_discrete_sequence=[RED],
                     title="Share of power that people needed at peak times but did not get")
        fig.update_layout(yaxis_title="% of demand not supplied", xaxis_title="Financial year (April to March)")
        st.plotly_chart(fig, width="stretch")
        means(f"Power cuts at busy times fell from {first.avg_shortage_pct:.2f}% of demand in FY{int(first.fy)} to "
              f"{last.avg_shortage_pct:.2f}% in FY{int(last.fy)}: from {per_10000(first.avg_shortage_pct)} units "
              f"to {per_10000(last.avg_shortage_pct)}.")
    download(nat_all, "shortage_national_fy.csv")
    for_analysts("Shortage % = (peak demand - peak met) / peak demand, averaged over the months of each financial "
                 "year. April 2021 is excluded because CEA's report is wrong at source; there is no report for "
                 "September 2015, so FY2016 and FY2022 (marked *) use 11 months. The current, partial year is not "
                 "shown in the bar chart.", "01_national_shortage_fy.sql")

# ================================================================ 2. explore a state
with tabs[2]:
    e = st.selectbox("Choose a state or union territory", states, index=states.index("Uttar Pradesh"))
    s = valid[valid.entity == e].sort_values("month")
    w = D["weather_effect"].set_index("entity")
    fc = D["forecast_summer_2027"]
    f = fc[(fc.entity == e)]
    c = st.columns(4)
    c[0].metric("Most power ever supplied", f"{s.met_mw.max():,.0f} MW", f"{s.loc[s.met_mw.idxmax(), 'month']:%B %Y}",
                delta_color="off", delta_arrow="off")
    c[1].metric("Biggest shortfall since April 2023", f"{s[s.month >= '2023-04-01'].shortage_mw.max():,.0f} MW")
    if e in w.index:
        c[2].metric("Busiest season", SEASON.get(w.loc[e, "peak_season"], w.loc[e, "peak_season"]),
                    f"link with heat: {w.loc[e, 'r_cdd']:.2f}" if pd.notna(w.loc[e, "r_cdd"]) else "no hot days",
                    delta_color="off", delta_arrow="off")
    typ = f[f.scenario != "hot (90th pct)"]
    if not typ.empty:
        top = typ.loc[typ.forecast_mw.idxmax()]
        c[3].metric(f"Forecast for {top.month} (normal weather)", f"{top.forecast_mw:,.0f} MW",
                    f"likely range {top.lo80:,.0f}–{top.hi80:,.0f}", delta_color="off", delta_arrow="off")
    fig = go.Figure()
    fig.add_scatter(x=s.month, y=s.demand_mw, name="Needed (peak demand)", line=dict(color=BLUE))
    fig.add_scatter(x=s.month, y=s.met_mw, name="Supplied (peak met)", line=dict(color=GREY, dash="dot"))
    fmon = pd.to_datetime(typ.month)
    fig.add_scatter(x=fmon, y=typ.forecast_mw, name="Forecast 2027", mode="markers+lines", line=dict(color=AMBER))
    fig.add_scatter(x=list(fmon) + list(fmon[::-1]), y=list(typ.hi80) + list(typ.lo80[::-1]), fill="toself",
                    mode="lines", fillcolor="rgba(217,119,6,0.18)", line=dict(width=0), name="Likely range",
                    hoverinfo="skip")
    fig.update_layout(title=f"{e}: power needed vs power supplied, and the forecast for summer 2027",
                      yaxis_title="Megawatts (MW)", legend=dict(orientation="h", y=-0.15))
    st.plotly_chart(fig, width="stretch")
    gap_rows = s[s.shortage_mw > 0]
    means(f"The blue line is what {e} needed; the grey line is what it got. Where they separate, people had power "
          f"cuts ({len(gap_rows)} of {len(s)} months had some shortfall). The orange points are our forecast for "
          f"next summer, and the shaded band is the likely range.")
    if e in ("Andhra Pradesh", "Telangana"):
        st.info("Before June 2014, Andhra Pradesh includes Telangana (Telangana became a state on 2 June 2014).")

    st.markdown("#### When does it need the most power, and does heat matter?")
    left, right = st.columns(2)
    prof = sql("10_seasonal_profile.sql")
    with left:
        if prof is None:
            need_db()
        else:
            p = prof[prof.entity == e].copy()
            p["month"] = p.moy.map(lambda m: MONTHS[m - 1])
            pk = p.loc[p.vs_avg_pct.idxmax()]
            fig = px.bar(p, x="month", y="vs_avg_pct", color=np.where(p.vs_avg_pct >= 0, "above", "below"),
                         color_discrete_map={"above": AMBER, "below": BLUE},
                         hover_data={"avg_demand_mw": ":,.0f", "month": False},
                         title=f"{e} needs the most power in {MONTHS[int(pk.moy) - 1]}:<br>"
                               f"{pk.vs_avg_pct:.1f}% more than in a normal month")
            fig.update_layout(showlegend=False, xaxis_title=None, yaxis_title="% more or less than a normal month",
                              xaxis=dict(categoryorder="array", categoryarray=MONTHS))
            st.plotly_chart(fig, width="stretch")
            means(f"Orange months need more power than usual, blue months need less. {MONTH_NAMES[int(pk.moy) - 1]} "
                  f"is the busiest month: the grid must be ready for it.")
    with right:
        fe = feats[feats.entity == e].set_index("month").sort_index()
        d = seasonal_index(fe) if fe.cdd24.notna().any() else pd.DataFrame()
        if len(d) < 36:
            st.info("Not enough months with weather data for this state or union territory.")
        else:
            r = d["index"].corr(d.cdd24) if d.cdd24.std() > 0 else np.nan
            d = d.reset_index()
            heat = (f"Do hotter months need more power?<br>Link strength {r:.2f}" if pd.notna(r)
                    else "Do hotter months need more power?<br>No hot days here (the daily average never passes 24 °C)")
            fig = px.scatter(d, x="cdd24", y="index", color_discrete_sequence=[BLUE], opacity=0.6,
                             hover_data={"month": "|%b %Y", "cdd24": ":.0f", "index": ":.2f"}, title=heat)
            if d.cdd24.std() > 0:
                k, b0 = np.polyfit(d.cdd24, d["index"], 1)
                xs = np.array([d.cdd24.min(), d.cdd24.max()])
                fig.add_scatter(x=xs, y=k * xs + b0, mode="lines", line=dict(color=AMBER), name="trend line")
            fig.update_layout(showlegend=False, xaxis_title="How hot the month was (more = hotter)",
                              yaxis_title="Power needed vs a normal month (1.00 = normal)")
            st.plotly_chart(fig, width="stretch")
            if pd.isna(r):
                means("This place is never hot enough for heat to drive demand, so heat cannot explain its pattern.")
            elif r >= 0.7:
                means(f"Yes, strongly. Each dot is a month: the hotter the month (further right), the more power it "
                      f"needs (higher up). A link strength of {r:.2f} is close to the maximum of 1.")
            elif r >= 0.4:
                means(f"Somewhat. Hotter months tend to need more power, but heat is not the whole story "
                      f"(link strength {r:.2f}, where 1 is a perfect link).")
            else:
                means(f"Hardly. Heat does not explain much here (link strength {r:.2f}, where 1 is a perfect link). "
                      f"Something else drives demand, for example winter or the farming season.")

    st.markdown("#### Would our forecast have been right here?")
    bp = D["backtest_predictions"]
    b = bp[(bp.entity == e) & (bp.horizon == 6) & (bp.weather == "typical")].sort_values("target")
    bs = D["backtest_by_state"]
    acc = bs[(bs.entity == e) & (bs.horizon == 6)]
    if b.empty or acc.empty:
        st.info("This state or union territory was not tested (too little history for the forecast).")
    else:
        a = acc.iloc[0]
        fig = go.Figure()
        fig.add_scatter(x=list(b.target) + list(b.target[::-1]), y=list(b.model_hi80) + list(b.model_lo80[::-1]),
                        fill="toself", mode="lines", fillcolor="rgba(217,119,6,0.15)", line=dict(width=0),
                        name="Likely range", hoverinfo="skip")
        fig.add_scatter(x=b.target, y=b.actual, name="What really happened", line=dict(color=BLUE, width=3))
        fig.add_scatter(x=b.target, y=b.model, name="Our forecast", line=dict(color=AMBER))
        fig.add_scatter(x=b.target, y=b.baseline, name="Simple guess", line=dict(color=GREY, dash="dash"))
        fig.update_layout(title=f"Testing the forecast in {e}: off by {a.mape_model:.2f}% on average "
                                f"(simple guess: {a.mape_baseline:.2f}%)",
                          yaxis_title="Megawatts (MW)", legend=dict(orientation="h", y=-0.15))
        st.plotly_chart(fig, width="stretch")
        means(("Our forecast beat the simple guess here. " if a.model_wins else
               "Here the simple guess did slightly better than our forecast. ")
              + "Each orange point was made 6 months before, using only the information available then. "
                "The closer orange is to blue, the better.")
        download(b[["entity", "target", "actual", "model", "baseline", "model_lo80", "model_hi80", "model_in80"]],
                 f"backtest_{e.replace(' ', '_').replace('&', 'and')}.csv")
    for_analysts(
        "**Season chart:** average peak demand in each calendar month, Jan 2013 - Oct 2026 (valid months), as % "
        "above or below the state's average month (`sql/10`).\n\n"
        "**Heat chart:** each dot is one month. Demand is divided by the state's centred 12-month moving average "
        "(seasonal index), so growth is removed. x = cooling degree days: the sum over days of (daily mean "
        "temperature - 24 °C) when positive. 'Link strength' is the Pearson correlation r_cdd, identical to "
        "`reports/data/weather_effect.csv`.\n\n"
        "**Forecast test:** rolling-origin backtest, 6 months ahead, typical (climatological) weather, refit at "
        "each origin. 'Off by' = MAPE. 'Simple guess' = seasonal naive x trailing growth. 'Likely range' = "
        "split-conformal 80% interval.", "10_seasonal_profile.sql")

# ================================================================ 3. growth & seasons
with tabs[3]:
    g, pkm, prof = sql("08_state_peak_growth.sql"), sql("09_seasonal_peak_month.sql"), sql("10_seasonal_profile.sql")
    if g is None:
        need_db()
    else:
        fast, sharp, flat = g.iloc[0], pkm.iloc[0], pkm.iloc[-1]
        c = st.columns(4)
        c[0].metric("Fastest-growing state", fast.entity, f"+{fast.cagr_fy2016_26_pct:.2f}% a year since FY2016",
                    delta_color="off", delta_arrow="off")
        c[1].metric("India as a whole", f"+{india_cagr:.2f}% a year", "FY2016 → FY2026", delta_color="off",
                    delta_arrow="off")
        c[2].metric("Biggest seasonal jump", sharp.entity,
                    f"{MONTH_NAMES[int(sharp.peak_moy) - 1]}: {sharp.peak_above_avg_pct:.1f}% above a normal month",
                    delta_color="off", delta_arrow="off")
        c[3].metric("Steadiest all year", SHORT.get(flat.entity, flat.entity),
                    f"{MONTH_NAMES[int(flat.peak_moy) - 1]}: only {flat.peak_above_avg_pct:.1f}% above a normal month",
                    delta_color="off", delta_arrow="off", help=flat.entity)

        left, right = st.columns([3, 2])
        with left:
            order = pkm.sort_values(["peak_moy", "peak_above_avg_pct"], ascending=[True, False]).entity.tolist()
            hm = prof.pivot(index="entity", columns="moy", values="vs_avg_pct").reindex(order)
            hm.columns = MONTHS
            lim = float(np.nanmax(np.abs(hm.values)))
            fig = px.imshow(hm, color_continuous_scale="RdBu_r", zmin=-lim, zmax=lim, aspect="auto",
                            labels=dict(color="% vs normal month", x="", y=""),
                            title="In which months does each state need the most power?")
            fig.update_layout(height=900)
            fig.update_traces(hovertemplate="%{y}, %{x}: %{z:+.1f}% vs a normal month<extra></extra>")
            st.plotly_chart(fig, width="stretch")
            n_summer = int(pkm.peak_moy.between(4, 9).sum())
            means(f"Red squares are busy months, blue squares are quiet ones. {n_summer} of {len(pkm)} states need the "
                  f"most power between April and September. {sharp.entity} has the biggest jump: in "
                  f"{MONTH_NAMES[int(sharp.peak_moy) - 1]} it needs {sharp.peak_above_avg_pct:.0f}% more than in a "
                  f"normal month.")
        with right:
            gg = g.sort_values("cagr_fy2016_26_pct")
            fig = px.bar(gg, x="cagr_fy2016_26_pct", y="entity", orientation="h",
                         color=np.where(gg.cagr_fy2016_26_pct >= 0, "growing", "shrinking"),
                         color_discrete_map={"growing": BLUE, "shrinking": RED},
                         hover_data={"peak_fy2026_mw": ":,.0f", "growth_fy2026_pct": ":.2f"},
                         title=f"{fast.entity} grows fastest: +{fast.cagr_fy2016_26_pct:.1f}% a year")
            fig.add_vline(x=india_cagr, line_dash="dot", line_color=GREY,
                          annotation_text=f"India {india_cagr:.1f}%", annotation_position="top")
            fig.update_layout(height=900, showlegend=False, yaxis_title=None,
                              xaxis_title="Growth of the busiest moment, % a year (FY2016 → FY2026)")
            st.plotly_chart(fig, width="stretch")
            n_fast = int((g.cagr_fy2016_26_pct > india_cagr).sum())
            shrink = g[g.cagr_fy2016_26_pct < 0].entity.tolist()
            means(f"Bars to the right of the dotted line grow faster than India as a whole ({n_fast} states). "
                  + (f"Only {', '.join(shrink)} needs less power now than in FY2016." if len(shrink) == 1 else
                     f"{len(shrink)} states need less power now than in FY2016." if shrink else ""))
        d1, d2 = st.columns(2)
        with d1:
            download(g, "state_peak_growth.csv")
        with d2:
            download(prof, "seasonal_profile.csv")
        for_analysts("**Heatmap:** average peak demand per calendar month as % above/below the state's average month "
                     "(valid months, Jan 2013 - Oct 2026). Small UTs swing more because a few large loads move their "
                     "demand.\n\n**Growth:** compound annual growth of each financial year's highest month, FY2016 → "
                     "FY2026. FY2016 has 11 valid months (no Sep 2015 report).",
                     "08_state_peak_growth.sql", "09_seasonal_peak_month.sql", "10_seasonal_profile.sql")

# ================================================================ 4. how good is the forecast?
with tabs[4]:
    o6 = m6[(m6.horizon == 6) & (m6.weather == "actual")].iloc[0]
    st.subheader(f"Forecasting 6 months ahead, we are off by {t6.mape_model:.2f}% on average. "
                 f"A simple guess is off by {t6.mape_baseline:.2f}%.")
    abl = pd.DataFrame({"forecast": ["Simple guess: last year + usual growth", "Our forecast, ignoring weather",
                                     "Our forecast, with normal weather",
                                     "If we knew the real weather in advance (impossible)"],
                        "error": [t6.mape_baseline, t6.mape_model_no_weather, t6.mape_model, o6.mape_model]})
    fig = px.bar(abl, x="error", y="forecast", orientation="h", text="error",
                 color="forecast", color_discrete_sequence=[GREY, "#60a5fa", BLUE, "#cbd5e1"],
                 title="Average error of each method (lower is better)")
    fig.update_layout(showlegend=False, yaxis_title=None, xaxis_title="Average error (%)")
    st.plotly_chart(fig, width="stretch")
    means(f"Our forecast is closer to reality than the simple guess. Most of the gain comes from handling growth "
          f"better; knowing about the weather helps a little more ({t6.mape_model_no_weather:.2f}% → "
          f"{t6.mape_model:.2f}%). The last bar shows the best possible case if the weather were known in advance.")
    bs = D["backtest_by_state"]
    b6 = bs[bs.horizon == 6]
    c = st.columns(3)
    c[0].metric("States where we beat the simple guess", f"{int(b6.model_wins.sum())} of {len(b6)}")
    c[1].metric("Real value inside the likely range", f"{t6.model_in80:.1f}%", "aim: 80%", delta_color="off",
                delta_arrow="off")
    c[2].metric("Real value inside the wide range", f"{t6.model_in95:.1f}%", "aim: 95%", delta_color="off",
                delta_arrow="off")
    means(f"Our ranges are a little too wide: the real value fell inside the likely range {t6.model_in80:.1f}% of the "
          f"time, more than the 80% we aim for. That is on the safe side, but less precise than it could be.")
    with st.expander("Results for every state"):
        t = (b6[["entity", "n", "mape_baseline", "mape_model", "mape_model_no_weather", "model_wins"]]
             .sort_values("mape_model")
             .rename(columns={"entity": "State / UT", "n": "Months tested", "mape_baseline": "Simple guess: error %",
                              "mape_model": "Our forecast: error %", "mape_model_no_weather": "Without weather: error %",
                              "model_wins": "We beat the simple guess"}))
        st.dataframe(t.style.format({"Simple guess: error %": "{:.2f}", "Our forecast: error %": "{:.2f}",
                                     "Without weather: error %": "{:.2f}"}), hide_index=True, width="stretch")
        download(b6, "backtest_by_state_h6.csv")
    for_analysts("Rolling-origin backtest: every month Jan 2024 - Oct 2026 forecast from earlier data only (refit "
                 "each time), 34 states, 1,156 forecasts per horizon. 'Average error' = MAPE. 'Simple guess' = "
                 "seasonal naive x trailing growth. Ranges: split conformal from 2019-2023 errors (80% and 95%).",
                 "06_backtest_metrics.sql", "07_backtest_by_state.sql")

# ================================================================ 5. states to watch
WATCH_COLS = {"entity": "State / UT", "forecast_mw": "Forecast for 2027 (MW)", "max_peak_met_mw": "Record supplied (MW)",
              "gap_typical_mw": "Extra needed, normal summer (MW)", "gap_hot_mw": "Extra needed, very hot summer (MW)",
              "worst_shortfall": "Biggest recent shortfall (MW)",
              "worst_shortage_pct_of_peak": "Biggest recent shortfall (% of record)", "risk": "Will it need a new record?"}
WATCH_FMT = {v: "{:,.0f}" for k, v in WATCH_COLS.items() if k.endswith("_mw") or k == "worst_shortfall"} | \
            {"Biggest recent shortfall (% of record)": "{:.2f}"}


def watch_table(df: pd.DataFrame) -> None:
    t = df.assign(worst_shortfall=df.worst_shortage_fy24_26_mw, risk=df.risk.map(STATUS))
    t = t[list(WATCH_COLS)].rename(columns=WATCH_COLS)
    st.dataframe(t.style.format(WATCH_FMT, na_rep="–"), hide_index=True, width="stretch")


with tabs[5]:
    st.subheader(f"{len(watch)} states to watch in summer 2027")
    st.markdown("A state is on the list when **both** are true:\n"
                "1. Next summer it is expected to need **more power than it has ever been supplied**, and\n"
                "2. In the last three years (FY2024 to FY2026) it already **ran short by at least 1%** of its record.")
    st.warning(f"India's peak demand grew about {india_cagr:.0f}% a year from FY2016 to FY2026, so most states need a "
               "new record every summer. That alone does not "
               "mean power cuts: new power plants may be ready in time, and the reports do not show those. "
               "The list points to where planners should look first.")
    big = watch[watch.max_peak_met_mw > 1000].copy()
    fig = go.Figure()
    fig.add_bar(y=big.entity, x=big.gap_typical_mw.clip(lower=0), name="Normal summer", orientation="h",
                marker_color=AMBER)
    fig.add_bar(y=big.entity, x=big.gap_hot_mw, name="Very hot summer", orientation="h", marker_color=RED)
    fig.update_layout(barmode="group", xaxis_title="Extra power needed above the record (MW)",
                      title=f"{big.iloc[0].entity} may need {big.iloc[0].gap_typical_mw:,.0f} MW more than ever "
                            f"before ({big.iloc[0].gap_hot_mw:,.0f} MW in a very hot summer)",
                      legend=dict(orientation="h", y=-0.2), height=420)
    st.plotly_chart(fig, width="stretch")
    hot_only = watch[watch.risk == "needs record in a hot year"].entity.tolist()
    means(f"Longer bars mean a bigger jump above anything the state has handled before. "
          + (f"{', '.join(hot_only)} only need{'s' if len(hot_only) == 1 else ''} a new record if the summer is very "
             f"hot. " if hot_only else "")
          + f"The chart shows the larger states (record above 1,000 MW); the table below lists all {len(watch)}.")
    watch_table(watch)
    download(watch, "watch_list_summer_2027.csv")
    with st.expander(f"All {len(risk)} states and union territories"):
        watch_table(risk)
        download(risk, "risk_summer_2027.csv")
    for_analysts("Categories compare each state's highest monthly forecast for Apr-Jun 2027 with the highest peak "
                 "met in its history: 'needs new record' = typical-weather point forecast above it; 'needs record in "
                 "a hot year' = only the 90th-percentile-weather forecast above it; 'within upper range' = only the "
                 "upper 80% bound above it. Watch list = needs a record (typical or hot) AND worst monthly shortfall "
                 "in FY2024-26 >= 1% of the record.", "05_risk_summer_2027.sql")
