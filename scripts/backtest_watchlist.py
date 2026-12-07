"""Was the watch-list rule right in the past? Apply it as of October 2023, 2024 and 2025; compare with the next summer.

The rule (scripts/shortage.py), using only what was known at the cutoff (October of the year before the summer):
  needs_record = the highest 6-months-ahead forecast for April-June is above the most power ever supplied
                 (forecasts: reports/data/backtest_predictions.csv, horizon 6, typical weather, each fitted only on
                 data up to its own origin)
  ran_short    = the worst monthly shortfall in the 3 full financial years before the cutoff >= 1% of that record
  flagged      = needs_record AND ran_short
Outcome = a real shortfall that summer: the worst April-June monthly shortfall >= 1% of the old record.
shortcut: the backtest has no hot-year scenario, so "needs a record" uses the typical forecast only (stricter than the
2027 rule, which also counts a hot-year forecast); add a hot-year backtest to test that part.

Outputs: reports/data/watchlist_backtest.csv (state x summer), reports/data/watchlist_backtest_summary.csv
Run:     .venv/Scripts/python scripts/backtest_watchlist.py
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "data"
SUMMERS = [2024, 2025, 2026]


def one_summer(pm: pd.DataFrame, bp: pd.DataFrame, summer: int) -> pd.DataFrame:
    cutoff = pd.Timestamp(f"{summer - 1}-10-01")
    past = pm[pm.month <= cutoff]
    record = past.groupby("entity").met_mw.max().rename("record_mw")
    fys = past[past.fy.between(summer - 3, summer - 1)]
    worst = fys.groupby("entity").shortage_mw.max().rename("worst_shortfall_mw")
    in_summer = lambda d, col: d[(d[col].dt.year == summer) & d[col].dt.month.between(4, 6)]
    forecast = in_summer(bp, "target").groupby("entity").model.max().rename("forecast_mw")
    real = in_summer(pm, "month").groupby("entity").agg(real_peak_mw=("demand_mw", "max"),
                                                       real_shortfall_mw=("shortage_mw", "max"))
    t = pd.concat([record, worst, forecast, real], axis=1, join="inner").reset_index()
    t.insert(0, "summer", summer)
    t["needs_record"] = t.forecast_mw > t.record_mw
    t["ran_short"] = t.worst_shortfall_mw >= 0.01 * t.record_mw
    t["flagged"] = t.needs_record & t.ran_short
    t["real_shortfall"] = t.real_shortfall_mw >= 0.01 * t.record_mw
    t["real_new_record"] = t.real_peak_mw > t.record_mw
    assert past.month.max() <= cutoff and len(t) >= 30, (summer, past.month.max(), len(t))  # no look-ahead, full set
    return t


def score(t: pd.DataFrame, rule: str) -> dict:
    hit = int((t[rule] & t.real_shortfall).sum())
    flagged, actual = int(t[rule].sum()), int(t.real_shortfall.sum())
    return dict(rule=rule, states=len(t), flagged=flagged, real_shortfalls=actual, hits=hit,
                precision_pct=round(100 * hit / flagged, 1) if flagged else None,
                recall_pct=round(100 * hit / actual, 1) if actual else None,
                base_rate_pct=round(100 * actual / len(t), 1))


def main() -> None:
    pm = pd.read_parquet(ROOT / "data" / "processed" / "peak_monthly.parquet")
    pm = pm[pm.source_valid & (pm.entity_type == "state_ut")].copy()
    pm["month"] = pd.to_datetime(pm.month)
    pm["fy"] = pm.month.dt.year + (pm.month.dt.month >= 4)          # FY2024 = Apr 2023 - Mar 2024
    bp = pd.read_csv(OUT / "backtest_predictions.csv", parse_dates=["target"])
    bp = bp[(bp.horizon == 6) & (bp.weather == "typical")]

    t = pd.concat([one_summer(pm, bp, s) for s in SUMMERS], ignore_index=True)
    t.to_csv(OUT / "watchlist_backtest.csv", index=False)
    rows = []
    for s in [*SUMMERS, "all"]:
        part = t if s == "all" else t[t.summer == s]
        rows += [dict(summer=s, **score(part, r)) for r in ("flagged", "ran_short", "needs_record")]
    summary = pd.DataFrame(rows)
    summary.to_csv(OUT / "watchlist_backtest_summary.csv", index=False)

    pd.set_option("display.width", 200)
    print(summary.to_string(index=False))
    print("\nFlagged states and what happened:")
    print(t[t.flagged][["summer", "entity", "forecast_mw", "record_mw", "worst_shortfall_mw", "real_shortfall_mw",
                        "real_shortfall"]].to_string(index=False))


if __name__ == "__main__":
    main()
