"""Forecast monthly peak demand per state, backtest honestly, add prediction intervals, forecast summer 2027.

Target: r = log(demand_t) - log(demand_{t-12})   (change vs the same month last year)
  Baseline : r_hat = g, the log growth of the trailing 12 months as known at the forecast origin.
  Model    : r_hat = a + b*g + c*dCDD + d*dHDD, fitted per state by least squares on earlier data only,
             where dCDD/dHDD = (weather of month t) - (weather of month t-12), in 100s of degree days.
Forecasting mode (the honest test): the weather of month t is unknown at the origin, so the model gets the
typical weather for that month (mean of all years before the origin). 'oracle' mode (actual weather) is
reported separately as an upper bound only.

Backtest: every target month Jan 2024 - Oct 2026, horizons h = 1 and h = 6 months; models refit at each
origin on targets <= origin only. Training excludes abnormal months: COVID lockdown and second wave
(2020-03..2020-08, 2021-04..2021-05) and invalid source months, as targets or as their t-12 base.
Intervals: split conformal on log errors from a calibration backtest (targets 2019-01..2023-12, same
procedure), pooled across states per horizon and model: 80% and 95% quantiles of |log error|.

Outputs (reports/data/): backtest_predictions.csv, backtest_metrics.csv, backtest_by_state.csv,
                         forecast_summer_2027.csv
Run:  .venv/Scripts/python scripts/forecast.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "data"
ABNORMAL = (set(pd.date_range("2020-03-01", "2020-08-01", freq="MS"))
            | set(pd.date_range("2021-04-01", "2021-05-01", freq="MS")))
TEST = pd.date_range("2024-01-01", "2026-10-01", freq="MS")
CALIB = pd.date_range("2019-01-01", "2023-12-01", freq="MS")
HORIZONS = (1, 6)
LEVELS = (0.80, 0.95)


def load():
    f = pd.read_parquet(ROOT / "data" / "processed" / "features_monthly.parquet")
    f = f[f.has_weather].copy()
    y = f.pivot(index="month", columns="entity", values="demand_mw").asfreq("MS")
    valid = f.pivot(index="month", columns="entity", values="source_valid").asfreq("MS").fillna(False).astype(bool)
    y = y.where(valid)                                       # invalid source months -> missing
    cdd = f.pivot(index="month", columns="entity", values="cdd24").asfreq("MS")
    hdd = f.pivot(index="month", columns="entity", values="hdd18").asfreq("MS")
    # full weather history (2006+) for typical-weather climatology and the hot scenario
    w = pd.read_parquet(ROOT / "data" / "raw" / "weather_daily.parquet")
    return y, cdd, hdd, w


def weather_history():
    """Monthly CDD/HDD per entity from 2006 (weather file), keyed like the features table."""
    import build_features  # noqa: E402  (same folder)
    wm = build_features.monthly_weather()
    return (wm.pivot(index="month", columns="entity", values="cdd24").asfreq("MS"),
            wm.pivot(index="month", columns="entity", values="hdd18").asfreq("MS"))


def growth_at(y: pd.Series, origin: pd.Timestamp) -> float:
    """Log growth: mean of the 12 months to origin vs the 12 months before (gaps ignored)."""
    last = y.loc[origin - pd.DateOffset(months=11):origin].dropna()
    prev = y.loc[origin - pd.DateOffset(months=23):origin - pd.DateOffset(months=12)].dropna()
    if len(last) < 9 or len(prev) < 9:
        return np.nan
    return float(np.log(last.mean() / prev.mean()))


def typical(series: pd.Series, month: pd.Timestamp, before: pd.Timestamp, q: float | None = None) -> float:
    s = series[(series.index.month == month.month) & (series.index < before)].dropna()
    return float(s.quantile(q) if q is not None else s.mean())


def rows_for(e, y, cdd_h, hdd_h, targets, h, weather_mode, origin_cut=None):
    """Feature rows for state e: one per target month t, with origin = t - h."""
    out = []
    for t in targets:
        base = t - pd.DateOffset(months=12)
        origin = t - pd.DateOffset(months=h)
        if origin_cut is not None and origin > origin_cut:
            continue
        yt, yb = y.get(t, np.nan), y.get(base, np.nan)
        if np.isnan(yb):
            continue
        g = growth_at(y, origin)
        if np.isnan(g):
            continue
        if weather_mode == "actual":
            ct, ht = cdd_h[e].get(t, np.nan), hdd_h[e].get(t, np.nan)
        else:  # typical weather for month t, from years before the origin
            ct, ht = typical(cdd_h[e], t, origin), typical(hdd_h[e], t, origin)
        out.append(dict(target=t, base=base, origin=origin, y=yt, y_base=yb, g=g,
                        dcdd=(ct - cdd_h[e].get(base, np.nan)) / 100, dhdd=(ht - hdd_h[e].get(base, np.nan)) / 100))
    return pd.DataFrame(out)


def fit(train: pd.DataFrame):
    X = np.column_stack([np.ones(len(train)), train.g, train.dcdd, train.dhdd])
    r = np.log(train.y / train.y_base)
    coef, *_ = np.linalg.lstsq(X, r, rcond=None)
    return coef


def backtest(y, cdd_h, hdd_h, targets, h, weather_mode):
    all_months = y.index
    res = []
    for e in y.columns:
        ys = y[e]
        # training pool: every target with actual weather (the true relationship)
        pool = rows_for(e, ys, cdd_h, hdd_h, all_months, h, "actual")
        pool = pool[pool.y.notna() & ~pool.target.isin(ABNORMAL) & ~pool.base.isin(ABNORMAL)]
        test = rows_for(e, ys, cdd_h, hdd_h, targets, h, weather_mode)
        test = test[test.y.notna()]
        for _, row in test.iterrows():
            tr = pool[pool.target <= row.origin]
            if len(tr) < 24:
                continue
            a, b, c, d = fit(tr)
            r_model = a + b * row.g + c * row.dcdd + d * row.dhdd
            # ablation: same model without the weather terms (is the gain from weather or bias correction?)
            a0, b0 = np.linalg.lstsq(np.column_stack([np.ones(len(tr)), tr.g]), np.log(tr.y / tr.y_base), rcond=None)[0]
            res.append(dict(entity=e, target=row.target, horizon=h, weather=weather_mode, actual=row.y,
                            baseline=row.y_base * np.exp(row.g), model=row.y_base * np.exp(r_model),
                            model_no_weather=row.y_base * np.exp(a0 + b0 * row.g)))
    return pd.DataFrame(res)


def metrics(df: pd.DataFrame, by=None):
    d = df.assign(ape_base=(df.baseline / df.actual - 1).abs(), ape_model=(df.model / df.actual - 1).abs())
    keys = ["horizon", "weather"] + ([by] if by else [])
    g = d.groupby(keys)
    m = g.agg(n=("actual", "size"), mape_baseline=("ape_base", "mean"), mape_model=("ape_model", "mean"))
    # demand-weighted MAPE: big states count more
    m["wmape_baseline"] = g.apply(lambda x: (x.baseline - x.actual).abs().sum() / x.actual.sum(), include_groups=False)
    m["wmape_model"] = g.apply(lambda x: (x.model - x.actual).abs().sum() / x.actual.sum(), include_groups=False)
    m["mape_model_no_weather"] = g.apply(lambda x: (x.model_no_weather / x.actual - 1).abs().mean(), include_groups=False)
    return (m * [1, 100, 100, 100, 100, 100]).round(2).reset_index()


def main() -> None:
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    y, _, _, _ = load()
    cdd_h, hdd_h = weather_history()
    cdd_h, hdd_h = cdd_h[y.columns], hdd_h[y.columns]
    OUT.mkdir(parents=True, exist_ok=True)

    test_parts, calib_parts = [], []
    for h in HORIZONS:
        for mode in ("typical", "actual"):
            test_parts.append(backtest(y, cdd_h, hdd_h, TEST, h, mode))
        calib_parts.append(backtest(y, cdd_h, hdd_h, [t for t in CALIB if t not in ABNORMAL], h, "typical"))
    test, calib = pd.concat(test_parts), pd.concat(calib_parts)

    # split-conformal widths from the calibration period (forecasting mode only)
    q = {}
    for h in HORIZONS:
        c = calib[calib.horizon == h]
        for col in ("baseline", "model"):
            err = np.abs(np.log(c[col] / c.actual))
            for lv in LEVELS:
                q[(h, col, lv)] = float(np.quantile(err, lv))
    for col in ("baseline", "model"):
        for lv in LEVELS:
            k = int(lv * 100)
            width = test.horizon.map(lambda h: q[(h, col, lv)])
            test[f"{col}_lo{k}"] = test[col] * np.exp(-width)
            test[f"{col}_hi{k}"] = test[col] * np.exp(width)
            test[f"{col}_in{k}"] = (test.actual >= test[f"{col}_lo{k}"]) & (test.actual <= test[f"{col}_hi{k}"])
    test.to_csv(OUT / "backtest_predictions.csv", index=False)

    m = metrics(test)
    cov = test.groupby(["horizon", "weather"])[[c for c in test.columns if "_in" in c]].mean().mul(100).round(1).reset_index()
    m = m.merge(cov, on=["horizon", "weather"])
    m.to_csv(OUT / "backtest_metrics.csv", index=False)
    st = metrics(test[test.weather == "typical"], by="entity")
    st["model_wins"] = st.mape_model < st.mape_baseline
    st.to_csv(OUT / "backtest_by_state.csv", index=False)

    # ---- summer 2027 forecast from the last data month (Oct 2026), typical + hot weather
    origin = y.index.max()
    fc = []
    for e in y.columns:
        ys = y[e]
        pool = rows_for(e, ys, cdd_h, hdd_h, y.index, 6, "actual")
        pool = pool[pool.y.notna() & ~pool.target.isin(ABNORMAL) & ~pool.base.isin(ABNORMAL)]
        if len(pool) < 24:
            continue
        a, b, c, d = fit(pool)
        g = growth_at(ys, origin)
        for t in pd.date_range("2027-04-01", "2027-06-01", freq="MS"):
            base = t - pd.DateOffset(months=12)
            yb = ys.get(base, np.nan)
            if np.isnan(yb) or np.isnan(g):
                continue
            for scen, qq in (("typical", None), ("hot (90th pct)", 0.9)):
                ct = typical(cdd_h[e], t, origin + pd.DateOffset(days=1), qq)
                ht = typical(hdd_h[e], t, origin + pd.DateOffset(days=1), None if qq is None else 0.1)
                r = a + b * g + c * (ct - cdd_h[e].get(base)) / 100 + d * (ht - hdd_h[e].get(base)) / 100
                pt = yb * np.exp(r)
                w80, w95 = q[(6, "model", 0.80)], q[(6, "model", 0.95)]
                fc.append(dict(entity=e, month=t.strftime("%Y-%m"), scenario=scen, forecast_mw=round(pt),
                               lo80=round(pt * np.exp(-w80)), hi80=round(pt * np.exp(w80)),
                               lo95=round(pt * np.exp(-w95)), hi95=round(pt * np.exp(w95)),
                               same_month_2026_mw=round(yb), max_peak_met_so_far_mw=None))
    # states/UTs without a weather city (Lakshadweep): baseline forecast only, labelled as such
    pm = pd.read_parquet(ROOT / "data" / "processed" / "peak_monthly.parquet")
    pm["month"] = pd.to_datetime(pm.month)
    for e in sorted(set(pm[pm.entity_type == "state_ut"].entity) - set(y.columns)):
        ys = pm[(pm.entity == e) & pm.source_valid].set_index("month").demand_mw.asfreq("MS")
        g = growth_at(ys, origin)
        for t in pd.date_range("2027-04-01", "2027-06-01", freq="MS"):
            yb = ys.get(t - pd.DateOffset(months=12), np.nan)
            if np.isnan(yb) or np.isnan(g):
                continue
            pt = yb * np.exp(g)
            w80, w95 = q[(6, "baseline", 0.80)], q[(6, "baseline", 0.95)]
            fc.append(dict(entity=e, month=t.strftime("%Y-%m"), scenario="baseline (no weather data)", forecast_mw=round(pt),
                           lo80=round(pt * np.exp(-w80)), hi80=round(pt * np.exp(w80)),
                           lo95=round(pt * np.exp(-w95)), hi95=round(pt * np.exp(w95)),
                           same_month_2026_mw=round(yb), max_peak_met_so_far_mw=None))
    fc = pd.DataFrame(fc)
    best = pm[pm.source_valid].groupby("entity").met_mw.max()
    fc["max_peak_met_so_far_mw"] = fc.entity.map(best).round()
    fc.to_csv(OUT / "forecast_summer_2027.csv", index=False)

    pd.set_option("display.width", 220)
    print(m.to_string(index=False))
    t6 = st[st.horizon == 6]
    print(f"\nper state, h=6, typical weather: model beats baseline in {int(t6.model_wins.sum())} of {len(t6)} states")
    print("interval half-widths (log):", {f"h{h}-{c}-{int(lv*100)}": round(v, 3) for (h, c, lv), v in q.items()})
    print(f"summer 2027 forecast rows: {len(fc)} ({fc.entity.nunique()} states)")


if __name__ == "__main__":
    main()
