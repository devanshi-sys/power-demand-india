"""Power Demand India dashboard.

Run locally:  .venv/Scripts/python -m streamlit run dashboard/app.py --server.port 4211
Reads data/processed/*.parquet and reports/data/*.csv (built by the scripts in scripts/).
Optional access gate: set DEMO_PIN in the environment (off when unset).
"""
import os
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "reports" / "data"
BLUE, RED, GREY, AMBER = "#2563eb", "#dc2626", "#94a3b8", "#d97706"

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
    csv = {n: pd.read_csv(DATA / f"{n}.csv") for n in
           ["shortage_national_fy", "shortage_state_fy", "weather_effect", "backtest_metrics",
            "backtest_by_state", "forecast_summer_2027", "risk_summer_2027"]}
    return pm, csv


pm, D = load()
valid = pm[pm.source_valid]
ai = valid[valid.entity == "All India"].sort_values("month")
states = sorted(valid[valid.entity_type == "state_ut"].entity.unique())

st.title("⚡ Power Demand India: will each state have enough power next summer?")
st.caption("Official CEA monthly 'Power Supply Position - Peak' reports (Jan 2013 - Oct 2026, 165 of 166 months) "
           "+ Open-Meteo weather. Peak demand, peak met and shortage by state; forecasts with honest ranges.")

tabs = st.tabs(["India overview", "State explorer", "Forecast accuracy", "Summer 2027 watch list"])

# ================================================================ 1. overview
with tabs[0]:
    nat = D["shortage_national_fy"]
    full = nat[nat.months >= 11].copy()          # FY2016 and FY2022 have 11 valid months (Sep-2015 missing, Apr-2021 invalid)
    full["label"] = full.apply(lambda x: f"FY{int(x.fy)}" + ("*" if x.months < 12 else ""), axis=1)
    last, first = full.iloc[-1], full.iloc[0]
    rec = ai.loc[ai.demand_mw.idxmax()]
    c = st.columns(4)
    c[0].metric("Record national peak", f"{rec.demand_mw / 1000:,.1f} GW", f"{rec.month:%b %Y}", delta_color="off")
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

# ================================================================ 2. state explorer
with tabs[1]:
    e = st.selectbox("State / UT", states, index=states.index("Uttar Pradesh"))
    s = valid[valid.entity == e].sort_values("month")
    w = D["weather_effect"].set_index("entity")
    fc = D["forecast_summer_2027"]
    f = fc[(fc.entity == e)]
    c = st.columns(4)
    c[0].metric("Highest peak met", f"{s.met_mw.max():,.0f} MW", f"{s.loc[s.met_mw.idxmax(), 'month']:%b %Y}",
                delta_color="off")
    c[1].metric("Worst shortfall since FY2024", f"{s[s.month >= '2023-04-01'].shortage_mw.max():,.0f} MW")
    if e in w.index:
        c[2].metric("Peak season", w.loc[e, "peak_season"], f"heat correlation {w.loc[e, 'r_cdd']:.2f}",
                    delta_color="off")
    typ = f[f.scenario != "hot (90th pct)"]
    if not typ.empty:
        top = typ.loc[typ.forecast_mw.idxmax()]
        c[3].metric(f"Forecast {top.month} (typical weather)", f"{top.forecast_mw:,.0f} MW",
                    f"80% range {top.lo80:,.0f}–{top.hi80:,.0f}", delta_color="off")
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

# ================================================================ 3. forecast accuracy
with tabs[2]:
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
    c[1].metric("80% range held", f"{t6.model_in80:.1f}%", "too wide: over-covers", delta_color="off")
    c[2].metric("95% range held", f"{t6.model_in95:.1f}%", delta_color="off")
    st.caption("Backtest: every month Jan 2024 - Oct 2026 forecast from earlier data only (refit each time), 34 "
               "states, 1,156 forecasts per horizon. Ranges: split conformal from 2019-2023 errors.")
    with st.expander("Per-state accuracy (6 months ahead)"):
        st.dataframe(b6[["entity", "mape_baseline", "mape_model", "model_wins"]].sort_values("mape_model"),
                     hide_index=True, width="stretch")

# ================================================================ 4. watch list
with tabs[3]:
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
    st.dataframe(wl[["entity", "forecast_mw", "max_peak_met_mw", "gap_typical_mw", "gap_hot_mw",
                     "worst_shortage_fy24_26_mw", "worst_shortage_pct_of_peak", "risk"]],
                 hide_index=True, width="stretch")
