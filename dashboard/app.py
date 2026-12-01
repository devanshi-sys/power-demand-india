"""Power Demand India dashboard.

Run locally:  .venv/Scripts/python -m streamlit run dashboard/app.py --server.port 4211
Reads data/processed/*.parquet and reports/data/*.csv (built by the scripts in scripts/), and runs the
queries in sql/ on data/power.duckdb (built by scripts/build_db.py; pages that need it say so if it is missing).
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
    """Result of sql/<name> on data/power.duckdb, or None when the database has not been built."""
    return _run_sql(name, DB.stat().st_mtime) if DB.exists() else None


def show_sql(*names: str) -> None:
    with st.expander("Show SQL"):
        st.caption("The same numbers from the DuckDB layer. `scripts/sql_check.py` proves that each query "
                   "returns the same result as the Python pipeline.")
        for n in names:
            st.markdown(f"`sql/{n}`")
            st.code((SQL_DIR / n).read_text(encoding="utf-8"), language="sql")


def download(df: pd.DataFrame, file_name: str) -> None:
    st.download_button("Download CSV", df.to_csv(index=False).encode("utf-8"), file_name=file_name,
                       mime="text/csv", key=f"dl_{file_name}")


def need_db() -> None:
    st.info("This chart needs the DuckDB database. Run `.venv/Scripts/python scripts/build_db.py`, then reload.")


pm, feats, D = load()
valid = pm[pm.source_valid]
ai = valid[valid.entity == "All India"].sort_values("month")
states = sorted(valid[valid.entity_type == "state_ut"].entity.unique())

st.title("⚡ Power Demand India: will each state have enough power next summer?")
st.caption("Official CEA monthly 'Power Supply Position - Peak' reports (Jan 2013 - Oct 2026, 165 of 166 months) "
           "+ Open-Meteo weather. Peak demand, peak met and shortage by state; forecasts with honest ranges.")

tabs = st.tabs(["India overview", "State explorer", "Growth & seasonality", "Forecast accuracy",
                "Summer 2027 watch list"])

# ================================================================ 1. overview
with tabs[0]:
    nat = D["shortage_national_fy"]
    full = nat[nat.months >= 11].copy()          # FY2016 and FY2022 have 11 valid months (Sep-2015 missing, Apr-2021 invalid)
    full["label"] = full.apply(lambda x: f"FY{int(x.fy)}" + ("*" if x.months < 12 else ""), axis=1)
    last, first = full.iloc[-1], full.iloc[0]
    rec = ai.loc[ai.demand_mw.idxmax()]
    c = st.columns(4)
    c[0].metric("Record national peak", f"{rec.demand_mw / 1000:,.1f} GW", f"{rec.month:%b %Y}", delta_color="off", delta_arrow="off")
    c[1].metric(f"Peak demand FY{int(last.fy)}", f"{last.peak_demand_mw / 1000:,.1f} GW",
                f"{100 * (last.peak_demand_mw / first.peak_demand_mw - 1):+.0f}% since FY{int(first.fy)}")
    c[2].metric(f"Avg shortage FY{int(first.fy)}", f"{first.avg_shortage_pct:.2f}%")
    c[3].metric(f"Avg shortage FY{int(last.fy)}", f"{last.avg_shortage_pct:.2f}%",
                f"{last.avg_shortage_pct - first.avg_shortage_pct:+.2f} pts", delta_color="inverse")

    left, right = st.columns(2)
    fig = px.line(ai, x="month", y="demand_mw", color_discrete_sequence=[BLUE],
                  title=f"National peak demand nearly doubled: {ai.demand_mw.iloc[0] / 1000:.0f} GW to "
                        f"{rec.demand_mw / 1000:.0f} GW")
    fig.update_layout(yaxis_title="MW", xaxis_title=None)
    left.plotly_chart(fig, width="stretch")
    fig = px.bar(full, x="label", y="avg_shortage_pct", color_discrete_sequence=[RED],
                 title=f"…while the average shortage fell from {first.avg_shortage_pct:.1f}% to "
                       f"{last.avg_shortage_pct:.2f}%")
    fig.update_layout(yaxis_title="% of demand not met", xaxis_title="Financial year (* = 11 valid months)")
    right.plotly_chart(fig, width="stretch")
    st.caption("Apr 2021 is excluded (CEA's report is wrong at source); Sep 2015 has no report, so FY2016 and "
               "FY2022 use 11 months. Financial years run April to March; the current, partial year is not shown.")
    download(nat, "shortage_national_fy.csv")
    show_sql("01_national_shortage_fy.sql")

# ================================================================ 2. state explorer
with tabs[1]:
    e = st.selectbox("State / UT", states, index=states.index("Uttar Pradesh"))
    s = valid[valid.entity == e].sort_values("month")
    w = D["weather_effect"].set_index("entity")
    fc = D["forecast_summer_2027"]
    f = fc[(fc.entity == e)]
    c = st.columns(4)
    c[0].metric("Highest peak met", f"{s.met_mw.max():,.0f} MW", f"{s.loc[s.met_mw.idxmax(), 'month']:%b %Y}",
                delta_color="off", delta_arrow="off")
    c[1].metric("Worst shortfall since FY2024", f"{s[s.month >= '2023-04-01'].shortage_mw.max():,.0f} MW")
    if e in w.index:
        c[2].metric("Peak season", w.loc[e, "peak_season"], f"heat correlation {w.loc[e, 'r_cdd']:.2f}",
                    delta_color="off", delta_arrow="off")
    typ = f[f.scenario != "hot (90th pct)"]
    if not typ.empty:
        top = typ.loc[typ.forecast_mw.idxmax()]
        c[3].metric(f"Forecast {top.month} (typical weather)", f"{top.forecast_mw:,.0f} MW",
                    f"80% range {top.lo80:,.0f}–{top.hi80:,.0f}", delta_color="off", delta_arrow="off")
    fig = go.Figure()
    fig.add_scatter(x=s.month, y=s.demand_mw, name="Peak demand", line=dict(color=BLUE))
    fig.add_scatter(x=s.month, y=s.met_mw, name="Peak met", line=dict(color=GREY, dash="dot"))
    fmon = pd.to_datetime(typ.month)
    fig.add_scatter(x=fmon, y=typ.forecast_mw, name="Forecast 2027", mode="markers+lines", line=dict(color=AMBER))
    fig.add_scatter(x=list(fmon) + list(fmon[::-1]), y=list(typ.hi80) + list(typ.lo80[::-1]), fill="toself",
                    mode="lines", fillcolor="rgba(217,119,6,0.18)", line=dict(width=0), name="80% range",
                    hoverinfo="skip")
    fig.update_layout(title=f"{e}: peak demand vs peak met, with the summer 2027 forecast",
                      yaxis_title="MW", legend=dict(orientation="h", y=-0.15))
    st.plotly_chart(fig, width="stretch")
    if e in ("Andhra Pradesh", "Telangana"):
        st.info("Before June 2014, Andhra Pradesh includes Telangana (state created 2 June 2014).")

    st.markdown("#### Season and weather")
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
                         title=f"{e} peaks in {MONTHS[int(pk.moy) - 1]}: {pk.vs_avg_pct:+.1f}% vs its average month")
            fig.update_layout(showlegend=False, xaxis_title=None, yaxis_title="% vs average month",
                              xaxis=dict(categoryorder="array", categoryarray=MONTHS))
            st.plotly_chart(fig, width="stretch")
            st.caption("Average peak demand in each calendar month, Jan 2013 - Oct 2026 (valid months).")
    with right:
        fe = feats[feats.entity == e].set_index("month").sort_index()
        d = seasonal_index(fe) if fe.cdd24.notna().any() else pd.DataFrame()
        if len(d) < 36:
            st.info("Not enough months with weather data for this state/UT.")
        else:
            r = d["index"].corr(d.cdd24) if d.cdd24.std() > 0 else np.nan
            d = d.reset_index()
            heat = (f"Demand vs heat: correlation {r:.2f}" if pd.notna(r)
                    else "Demand vs heat: no hot days (the daily mean never passes 24 °C)")
            fig = px.scatter(d, x="cdd24", y="index", color_discrete_sequence=[BLUE], opacity=0.6,
                             hover_data={"month": "|%b %Y", "cdd24": ":.0f", "index": ":.2f"},
                             title=heat + (f" · {w.loc[e, 'peak_season']}" if e in w.index else ""))
            if d.cdd24.std() > 0:
                k, b0 = np.polyfit(d.cdd24, d["index"], 1)
                xs = np.array([d.cdd24.min(), d.cdd24.max()])
                fig.add_scatter(x=xs, y=k * xs + b0, mode="lines", line=dict(color=AMBER), name="straight-line fit")
            fig.update_layout(showlegend=False, xaxis_title="Cooling degree days in the month (above 24 °C)",
                              yaxis_title="Demand index (1.00 = average month)")
            st.plotly_chart(fig, width="stretch")
            st.caption("Each dot is one month. Demand is divided by the state's centred 12-month average, so growth "
                       "is removed. Cooling degree days add up how far each day's mean temperature is above 24 °C.")

    st.markdown("#### How well did the forecast do here?")
    bp = D["backtest_predictions"]
    b = bp[(bp.entity == e) & (bp.horizon == 6) & (bp.weather == "typical")].sort_values("target")
    bs = D["backtest_by_state"]
    acc = bs[(bs.entity == e) & (bs.horizon == 6)]
    if b.empty or acc.empty:
        st.info("This state/UT is not in the backtest (too little history for the model).")
    else:
        a = acc.iloc[0]
        fig = go.Figure()
        fig.add_scatter(x=list(b.target) + list(b.target[::-1]), y=list(b.model_hi80) + list(b.model_lo80[::-1]),
                        fill="toself", mode="lines", fillcolor="rgba(217,119,6,0.15)", line=dict(width=0),
                        name="Model 80% range", hoverinfo="skip")
        fig.add_scatter(x=b.target, y=b.actual, name="Actual", line=dict(color=BLUE, width=3))
        fig.add_scatter(x=b.target, y=b.model, name="Model forecast", line=dict(color=AMBER))
        fig.add_scatter(x=b.target, y=b.baseline, name="Baseline forecast", line=dict(color=GREY, dash="dash"))
        fig.update_layout(title=f"6 months ahead in {e}: model error {a.mape_model:.2f}% vs baseline "
                                f"{a.mape_baseline:.2f}% ({'model wins' if a.model_wins else 'baseline wins'})",
                          yaxis_title="MW", legend=dict(orientation="h", y=-0.15))
        st.plotly_chart(fig, width="stretch")
        st.caption("Each point was forecast 6 months earlier, from the data available then, with typical weather "
                   f"(rolling backtest, {int(a.n)} months).")
        download(b[["entity", "target", "actual", "model", "baseline", "model_lo80", "model_hi80", "model_in80"]],
                 f"backtest_{e.replace(' ', '_').replace('&', 'and')}.csv")

# ================================================================ 3. growth & seasonality
with tabs[2]:
    g, pkm, prof = sql("08_state_peak_growth.sql"), sql("09_seasonal_peak_month.sql"), sql("10_seasonal_profile.sql")
    if g is None:
        need_db()
    else:
        nat = D["shortage_national_fy"].set_index("fy")
        india_cagr = 100 * ((nat.loc[2026, "peak_demand_mw"] / nat.loc[2016, "peak_demand_mw"]) ** (1 / 10) - 1)
        fast, sharp, flat = g.iloc[0], pkm.iloc[0], pkm.iloc[-1]
        c = st.columns(4)
        c[0].metric("Fastest-growing peak", fast.entity, f"{fast.cagr_fy2016_26_pct:.2f}% a year since FY2016",
                    delta_color="off", delta_arrow="off")
        c[1].metric("All-India peak growth", f"{india_cagr:.2f}% a year", "FY2016 → FY2026", delta_color="off", delta_arrow="off")
        c[2].metric("Sharpest seasonal peak", sharp.entity,
                    f"{MONTHS[int(sharp.peak_moy) - 1]}: {sharp.peak_above_avg_pct:+.1f}% vs average month",
                    delta_color="off", delta_arrow="off")
        c[3].metric("Flattest year", SHORT.get(flat.entity, flat.entity),
                    f"{MONTHS[int(flat.peak_moy) - 1]}: {flat.peak_above_avg_pct:+.1f}% vs average month",
                    delta_color="off", delta_arrow="off", help=flat.entity)

        left, right = st.columns([3, 2])
        with left:
            order = pkm.sort_values(["peak_moy", "peak_above_avg_pct"], ascending=[True, False]).entity.tolist()
            hm = prof.pivot(index="entity", columns="moy", values="vs_avg_pct").reindex(order)
            hm.columns = MONTHS
            lim = float(np.nanmax(np.abs(hm.values)))
            fig = px.imshow(hm, color_continuous_scale="RdBu_r", zmin=-lim, zmax=lim, aspect="auto",
                            labels=dict(color="% vs avg month", x="", y=""),
                            title="When each state peaks: demand in each month vs its own average month")
            fig.update_layout(height=900)
            fig.update_traces(hovertemplate="%{y}, %{x}: %{z:+.1f}%<extra></extra>")
            st.plotly_chart(fig, width="stretch")
            st.caption("Red = above the state's average month, blue = below. States are sorted by peak month. "
                       "Small UTs swing more because a few large loads move their demand.")
        with right:
            gg = g.sort_values("cagr_fy2016_26_pct")
            fig = px.bar(gg, x="cagr_fy2016_26_pct", y="entity", orientation="h",
                         color=np.where(gg.cagr_fy2016_26_pct >= 0, "growing", "shrinking"),
                         color_discrete_map={"growing": BLUE, "shrinking": RED},
                         hover_data={"peak_fy2026_mw": ":,.0f", "growth_fy2026_pct": ":.2f"},
                         title=f"{fast.entity} grows fastest: peak +{fast.cagr_fy2016_26_pct:.1f}% a year")
            fig.add_vline(x=india_cagr, line_dash="dot", line_color=GREY,
                          annotation_text=f"India {india_cagr:.1f}%", annotation_position="top")
            fig.update_layout(height=900, showlegend=False, yaxis_title=None,
                              xaxis_title="Peak demand growth, % a year (FY2016 → FY2026)")
            st.plotly_chart(fig, width="stretch")
            st.caption("Growth of each financial year's highest month. FY2016 has 11 valid months "
                       "(there is no Sep 2015 report).")
        d1, d2 = st.columns(2)
        with d1:
            download(g, "state_peak_growth.csv")
        with d2:
            download(prof, "seasonal_profile.csv")
        show_sql("08_state_peak_growth.sql", "09_seasonal_peak_month.sql", "10_seasonal_profile.sql")

# ================================================================ 4. forecast accuracy
with tabs[3]:
    m = D["backtest_metrics"]
    t6 = m[(m.horizon == 6) & (m.weather == "typical")].iloc[0]
    o6 = m[(m.horizon == 6) & (m.weather == "actual")].iloc[0]
    st.subheader(f"6 months ahead, the model cuts the average error from {t6.mape_baseline:.2f}% to {t6.mape_model:.2f}%")
    abl = pd.DataFrame({"forecast": ["Baseline (last year × recent growth)", "Model without weather",
                                     "Model with typical weather", "Oracle: actual weather (not possible)"],
                        "MAPE %": [t6.mape_baseline, t6.mape_model_no_weather, t6.mape_model, o6.mape_model]})
    fig = px.bar(abl, x="MAPE %", y="forecast", orientation="h", text="MAPE %",
                 color="forecast", color_discrete_sequence=[GREY, "#60a5fa", BLUE, "#cbd5e1"],
                 title="Most of the gain is the growth correction; weather adds a smaller, real gain")
    fig.update_layout(showlegend=False, yaxis_title=None)
    st.plotly_chart(fig, width="stretch")
    bs = D["backtest_by_state"]
    b6 = bs[bs.horizon == 6]
    c = st.columns(3)
    c[0].metric("States where the model wins", f"{int(b6.model_wins.sum())} of {len(b6)}")
    c[1].metric("80% range held", f"{t6.model_in80:.1f}%", "too wide: over-covers", delta_color="off", delta_arrow="off")
    c[2].metric("95% range held", f"{t6.model_in95:.1f}%", delta_color="off", delta_arrow="off")
    st.caption("Backtest: every month Jan 2024 - Oct 2026 forecast from earlier data only (refit each time), 34 "
               "states, 1,156 forecasts per horizon. Ranges: split conformal from 2019-2023 errors.")
    with st.expander("Per-state accuracy (6 months ahead)"):
        t = (b6[["entity", "n", "mape_baseline", "mape_model", "mape_model_no_weather", "model_wins"]]
             .sort_values("mape_model")
             .rename(columns={"entity": "State / UT", "n": "Months tested", "mape_baseline": "Baseline error %",
                              "mape_model": "Model error %", "mape_model_no_weather": "Model without weather %",
                              "model_wins": "Model wins"}))
        st.dataframe(t.style.format({"Baseline error %": "{:.2f}", "Model error %": "{:.2f}",
                                     "Model without weather %": "{:.2f}"}), hide_index=True, width="stretch")
        download(b6, "backtest_by_state_h6.csv")
    show_sql("06_backtest_metrics.sql", "07_backtest_by_state.sql")

# ================================================================ 5. watch list
WATCH_COLS = {"entity": "State / UT", "forecast_mw": "Forecast 2027 (MW)", "max_peak_met_mw": "Record peak met (MW)",
              "gap_typical_mw": "Above record, typical (MW)", "gap_hot_mw": "Above record, hot year (MW)",
              "worst_shortage_fy24_26_mw": "Worst shortfall FY24-26 (MW)",
              "worst_shortage_pct_of_peak": "Worst shortfall (% of peak)", "risk": "Status"}
WATCH_FMT = {v: "{:,.0f}" for k, v in WATCH_COLS.items() if k.endswith("_mw")} | {"Worst shortfall (% of peak)": "{:.2f}"}


def watch_table(df: pd.DataFrame) -> None:
    t = df[list(WATCH_COLS)].rename(columns=WATCH_COLS)
    st.dataframe(t.style.format(WATCH_FMT, na_rep="–"), hide_index=True, width="stretch")


with tabs[4]:
    r = D["risk_summer_2027"]
    wl = r[r.watch_list].sort_values("gap_typical_mw", ascending=False)
    st.subheader(f"{int(r.watch_list.sum())} states must beat their record peak AND recently fell short")
    st.warning("Demand grows ~4% a year, so most states need a new record every summer. That alone is not a "
               "shortage forecast: the data has no information on new power plants. The watch list adds a "
               "second signal: a real shortfall of at least 1% of peak in FY2024-26.")
    big = wl[wl.max_peak_met_mw > 1000].copy()
    big["gap"] = big[["gap_typical_mw", "gap_hot_mw"]].max(axis=1)
    fig = go.Figure()
    fig.add_bar(y=big.entity, x=big.gap_typical_mw.clip(lower=0), name="Typical weather", orientation="h",
                marker_color=AMBER)
    fig.add_bar(y=big.entity, x=big.gap_hot_mw, name="Hot year", orientation="h", marker_color=RED)
    fig.update_layout(barmode="group", xaxis_title="MW above the highest peak ever met",
                      title=f"{big.iloc[0].entity} must find {big.iloc[0].gap_typical_mw:,.0f} MW above its record "
                            f"({big.iloc[0].gap_hot_mw:,.0f} in a hot year)",
                      legend=dict(orientation="h", y=-0.2), height=420)
    st.plotly_chart(fig, width="stretch")
    watch_table(wl)
    download(wl, "watch_list_summer_2027.csv")
    with st.expander(f"All {len(r)} states and UTs"):
        watch_table(r)
        download(r, "risk_summer_2027.csv")
    show_sql("05_risk_summer_2027.sql")
