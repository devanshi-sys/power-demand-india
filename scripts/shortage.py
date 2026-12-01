"""Shortage analysis: where and when demand exceeded supply, and who is at risk in summer 2027.

Shortage = peak demand - peak met (MW) for the month; % = shortage / demand. Valid months only.
Years are financial years (FY2026 = Apr 2025 - Mar 2026); FY2027 is partial (Apr-Oct 2026).

Summer 2027 view (Apr-Jun): compare each state's forecast with the HIGHEST peak it has ever met.
Demand grows ~4%/year, so most growing states will need a new record; that alone is NOT a shortage
prediction (the data has no information on new capacity). Categories:
  needs new record          : the point forecast (typical weather) is above the highest peak met
  needs record in a hot year: only the hot-year forecast is above it
  within upper range        : only the upper 80% bound is above it
  below record              : even the upper 80% bound is below it
Watch list = needs a new record (typical or hot year) AND had a real recent shortfall (worst month in
FY2024-26 >= 1% of its highest peak met): supply has already struggled to keep up.

Outputs (reports/data/): shortage_national_fy.csv, shortage_state_fy.csv, shortage_by_month_of_year.csv,
                         shortage_top_states.csv, risk_summer_2027.csv
Run:  .venv/Scripts/python scripts/shortage.py
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "data"


def main() -> None:
    d = pd.read_parquet(ROOT / "data" / "processed" / "peak_monthly.parquet")
    d = d[d.source_valid].copy()
    d["month"] = pd.to_datetime(d.month)
    d["fy"] = d.month.dt.year + (d.month.dt.month >= 4)
    d["short_pct"] = 100 * d.shortage_mw / d.demand_mw

    nat = (d[d.entity == "All India"].groupby("fy")
           .agg(months=("month", "size"), peak_demand_mw=("demand_mw", "max"), max_shortage_mw=("shortage_mw", "max"),
                avg_shortage_pct=("short_pct", "mean"), months_with_shortage=("shortage_mw", lambda s: int((s > 0).sum())))
           .round(2).reset_index())
    nat.to_csv(OUT / "shortage_national_fy.csv", index=False)

    st = d[d.entity_type == "state_ut"]
    sfy = (st.groupby(["entity", "fy"])
           .agg(peak_demand_mw=("demand_mw", "max"), max_shortage_mw=("shortage_mw", "max"),
                avg_shortage_pct=("short_pct", "mean"), months_with_shortage=("shortage_mw", lambda s: int((s > 0).sum())),
                months=("month", "size"))
           .round(2).reset_index())
    sfy.to_csv(OUT / "shortage_state_fy.csv", index=False)

    moy = (st.assign(moy=st.month.dt.month).groupby("moy")
           .agg(total_shortage_mw=("shortage_mw", "sum"), state_months_with_shortage=("shortage_mw", lambda s: int((s > 0).sum())))
           .reset_index())
    moy["share_of_all_shortage_pct"] = (100 * moy.total_shortage_mw / moy.total_shortage_mw.sum()).round(1)
    moy.to_csv(OUT / "shortage_by_month_of_year.csv", index=False)

    # top states: early period (FY2014-FY2016) vs recent (FY2024-FY2026)
    def window(a, b):
        w = sfy[(sfy.fy >= a) & (sfy.fy <= b)]
        return w.groupby("entity").agg(max_shortage_mw=("max_shortage_mw", "max"), avg_shortage_pct=("avg_shortage_pct", "mean"))
    top = window(2014, 2016).add_suffix("_fy14_16").join(window(2024, 2026).add_suffix("_fy24_26")).round(2)
    top = top.sort_values("max_shortage_mw_fy24_26", ascending=False).reset_index()
    top.to_csv(OUT / "shortage_top_states.csv", index=False)

    # risk view for summer 2027
    fc = pd.read_csv(OUT / "forecast_summer_2027.csv")
    best = st.groupby("entity").met_mw.max()
    typ = fc[fc.scenario != "hot (90th pct)"].groupby("entity").agg(forecast_mw=("forecast_mw", "max"), hi80=("hi80", "max"))
    hot = fc[fc.scenario == "hot (90th pct)"].groupby("entity").forecast_mw.max().rename("hot_forecast_mw")
    r = typ.join(hot).join(best.rename("max_peak_met_mw"))
    r["gap_typical_mw"] = (r.forecast_mw - r.max_peak_met_mw).round()
    r["gap_hot_mw"] = (r.hot_forecast_mw - r.max_peak_met_mw).round()
    r["gap_upper80_mw"] = (r.hi80 - r.max_peak_met_mw).round()

    def level(x):
        if x.gap_typical_mw > 0:
            return "needs new record"
        if pd.notna(x.gap_hot_mw) and x.gap_hot_mw > 0:
            return "needs record in a hot year"
        if x.gap_upper80_mw > 0:
            return "within upper range"
        return "below record"
    r["risk"] = r.apply(level, axis=1)
    recent = sfy[(sfy.fy >= 2024) & (sfy.fy <= 2026)]
    worst = recent.loc[recent.groupby("entity").max_shortage_mw.idxmax()].set_index("entity")
    r = r.join(worst.max_shortage_mw.rename("worst_shortage_fy24_26_mw"))
    r["worst_shortage_pct_of_peak"] = (100 * r.worst_shortage_fy24_26_mw / r.max_peak_met_mw).round(2)
    r["watch_list"] = r.risk.isin(["needs new record", "needs record in a hot year"]) & (r.worst_shortage_pct_of_peak >= 1)
    order = {"needs new record": 0, "needs record in a hot year": 1, "within upper range": 2, "below record": 3}
    r = r.reset_index().sort_values(["risk", "gap_typical_mw"], key=lambda s: s.map(order) if s.name == "risk" else -s)
    r.to_csv(OUT / "risk_summer_2027.csv", index=False)

    pd.set_option("display.width", 220)
    print("All-India by FY:\n", nat.to_string(index=False))
    print("\nShare of all state shortage MW by month of year:\n", moy[["moy", "share_of_all_shortage_pct"]].T.to_string(header=False))
    print("\nTop states FY24-26 vs FY14-16:\n", top.head(8).to_string(index=False))
    print("\nSummer 2027:", r.risk.value_counts().to_dict())
    print("WATCH LIST (needs a new record AND worst recent shortfall >= 1% of peak):")
    print(r[r.watch_list][["entity", "forecast_mw", "max_peak_met_mw", "gap_typical_mw", "gap_hot_mw",
                           "worst_shortage_fy24_26_mw", "worst_shortage_pct_of_peak", "risk"]].to_string(index=False))


if __name__ == "__main__":
    main()
