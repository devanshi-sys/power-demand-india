"""How strongly does each state's peak demand follow the weather?

Demand grows every year, so the trend is removed first: each month's demand is divided by the state's
centred 12-month moving average (a seasonal index, 1.00 = an average month for that year). The index is
then compared with cooling degree days (heat) and heating degree days (cold).

Per state:  r_cdd = correlation(seasonal index, cdd24),  r_hdd = correlation(seasonal index, hdd18),
            pct_per_100cdd = % change in demand for +100 cooling degree days (least-squares slope),
            peak season = summer if the heat link is stronger, else winter (season, not proven cause).
Only valid months (source_valid) with weather are used; Apr-2021 is excluded.

Output: reports/data/weather_effect.csv
Run:    .venv/Scripts/python scripts/weather_effect.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "data"
MIN_CDD_FOR_SLOPE = 60   # hottest month must reach >= 60 cooling degree days


def seasonal_index(g: pd.DataFrame) -> pd.DataFrame:
    """One entity's features_monthly rows, indexed by month -> columns index, cdd24, hdd18 (complete months only).

    index = demand / centred 13-month moving average (1.00 = an average month for that year).
    Also used by dashboard/app.py, so the chart and weather_effect.csv come from the same calculation.
    """
    # invalid months become gaps before smoothing, so they cannot distort the trend
    s = g.demand_mw.where(g.source_valid).asfreq("MS")
    trend = s.rolling(13, center=True, min_periods=10).mean()
    idx = (s / trend).rename("index")
    return pd.concat([idx, g.cdd24.asfreq("MS"), g.hdd18.asfreq("MS")], axis=1).dropna()


def main() -> None:
    f = pd.read_parquet(ROOT / "data" / "processed" / "features_monthly.parquet")
    rows = []
    for e, g in f.groupby("entity"):
        g = g.set_index("month").sort_index()
        d = seasonal_index(g)
        if len(d) < 36 or g.tmax_mean.isna().all():
            continue
        # a slope is only meaningful where the city regularly gets hot (else it divides by ~0)
        warm = d.cdd24.max() >= MIN_CDD_FOR_SLOPE
        slope = np.polyfit(d.cdd24, d["index"], 1)[0] if warm else np.nan
        r_cdd = d["index"].corr(d.cdd24) if d.cdd24.std() > 0 else np.nan
        r_hdd = d["index"].corr(d.hdd18) if d.hdd18.std() > 0 else np.nan
        rows.append(dict(entity=e, months=len(d), r_cdd=round(r_cdd, 2), r_hdd=round(r_hdd, 2),
                         pct_per_100cdd=round(100 * slope * 100, 1) if warm else np.nan,
                         # labelled by SEASON, not cause: winter peaks can be irrigation (rabi) as well as heating
                         peak_season=("weak weather link" if max(np.nan_to_num(r_cdd), np.nan_to_num(r_hdd)) < 0.3
                                      else "summer (heat)" if np.nan_to_num(r_cdd) >= np.nan_to_num(r_hdd) else "winter"),
                         peak_month=int(g.demand_mw.groupby(g.index.month).mean().idxmax()),
                         avg_demand_mw=round(g.demand_mw.tail(12).mean())))
    out = pd.DataFrame(rows).sort_values("r_cdd", ascending=False)
    OUT.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT / "weather_effect.csv", index=False)
    pd.set_option("display.width", 200)
    print(out.to_string(index=False))
    print(f"\nstates whose demand follows the heat closely (r_cdd > 0.5): {int((out.r_cdd > 0.5).sum())} of {len(out)}")
    print(f"weak weather link: {list(out[out.peak_season == 'weak weather link'].entity)}")
    print(f"winter-peaking states: {list(out[out.peak_season == 'winter'].entity)}")


if __name__ == "__main__":
    main()
