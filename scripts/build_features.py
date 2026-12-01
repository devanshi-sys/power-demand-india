"""Monthly weather features per state, joined to the clean demand table.

Features (from daily Open-Meteo data, one main city per state):
  tmax_hottest   hottest day of the month (max of daily max), C
  tmax_mean      mean of daily max temperature, C
  tmean_mean     mean of daily mean temperature, C
  cdd24          cooling degree days: sum over days of max(daily mean - 24 C, 0)
  hdd18          heating degree days: sum over days of max(18 C - daily mean, 0) (cold states peak in winter)
  rain_mm        total rainfall, mm
Calendar: month_of_year, fy (financial year, April-March).

Output: data/processed/features_monthly.parquet (state/UT rows only).
Run:    .venv/Scripts/python scripts/build_features.py
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed"

# weather-file state name -> CEA entity name (only where they differ)
WEATHER_TO_CEA = {
    "Jammu and Kashmir": "Jammu & Kashmir and Ladakh",
    "Dadra and Nagar Haveli and Daman and Diu": "Dadra & Nagar Haveli and Daman & Diu",
    "Andaman and Nicobar Islands": "Andaman & Nicobar",
}
# Ladakh has its own weather city (Leh) but CEA reports J&K and Ladakh together; the combined
# series uses Srinagar (J&K holds most of the load). Lakshadweep has no weather city.
DROP_WEATHER = {"Ladakh"}


def monthly_weather() -> pd.DataFrame:
    w = pd.read_parquet(ROOT / "data" / "raw" / "weather_daily.parquet")
    w = w[~w.state.isin(DROP_WEATHER)].copy()
    w["entity"] = w.state.map(lambda s: WEATHER_TO_CEA.get(s, s))
    w["month"] = pd.to_datetime(w.date).dt.to_period("M").dt.to_timestamp()
    w["cdd"] = (w.temperature_2m_mean - 24).clip(lower=0)
    w["hdd"] = (18 - w.temperature_2m_mean).clip(lower=0)
    return (w.groupby(["entity", "month"], as_index=False)
            .agg(tmax_hottest=("temperature_2m_max", "max"), tmax_mean=("temperature_2m_max", "mean"),
                 tmean_mean=("temperature_2m_mean", "mean"), cdd24=("cdd", "sum"), hdd18=("hdd", "sum"),
                 rain_mm=("precipitation_sum", "sum"), weather_days=("date", "count")))


def main() -> None:
    d = pd.read_parquet(P / "peak_monthly.parquet")
    d = d[d.entity_type == "state_ut"].copy()
    d["month"] = pd.to_datetime(d.month)
    wm = monthly_weather()
    f = d.merge(wm, on=["entity", "month"], how="left")
    f["month_of_year"] = f.month.dt.month
    f["fy"] = f.month.dt.year + (f.month.dt.month >= 4)          # FY2027 = Apr 2026 - Mar 2027
    f["has_weather"] = f.tmax_mean.notna()
    f.to_parquet(P / "features_monthly.parquet", index=False)

    no_w = f[~f.has_weather].entity.value_counts()
    print(f"{len(f):,} state-months; with weather: {int(f.has_weather.sum()):,}; without: {int((~f.has_weather).sum())}")
    print("entities without weather:", no_w.to_dict())
    weather_entities = set(wm.entity)
    lost = f[f.entity.isin(weather_entities) & ~f.has_weather]
    print("state-months lost although the state has weather:", len(lost))
    print("incomplete weather months (<28 days):", int((f.weather_days < 28).sum()))


if __name__ == "__main__":
    main()
