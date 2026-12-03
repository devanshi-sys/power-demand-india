"""Flat row-level file for the Data World 3D page: one row per state/UT per valid month.

Columns: State, Region, Period, Summer 2027 status, month, demand_mw, met_mw, shortage_mw.
- Region: taken from CEA's own PDFs (each state is listed above its region's total row), not typed in.
- Period: financial-year buckets 2013-16, 2017-20, 2021-23, 2024-27 (FY2027 partial: Apr-Oct 2026).
- Summer 2027 status: from reports/data/risk_summer_2027.csv, in plain words for non-technical viewers:
  On the watch list / Needs more power than ever / Might need more than ever (hot year or upper range) /
  No new record needed / No forecast.
Output: world/power_rows.csv
Run:    .venv/Scripts/python scripts/build_world_data.py
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from clean_cea import REGIONS, standard_name  # noqa: E402

MERGED_PARTS = {"Dadra & Nagar Haveli", "Daman & Diu"}


def region_map() -> dict:
    rows = pd.read_parquet(ROOT / "data" / "processed" / "cea_peak_rows.parquet")
    rows["entity"] = rows.name_raw.map(standard_name)
    votes = {}
    for _, g in rows.groupby("file", sort=False):
        pending = []
        for e in g.entity:  # PDF order: states, then their region total
            if e in REGIONS:
                for s in pending:
                    votes.setdefault(s, {}).setdefault(e, 0)
                    votes[s][e] += 1
                pending = []
            elif e not in ("All India", "DVC"):
                pending.append(e)
    amb = {s: v for s, v in votes.items() if len(v) > 1}
    if amb:
        raise SystemExit(f"ambiguous regions: {amb}")
    return {s: max(v, key=v.get).replace(" Region", "") for s, v in votes.items()}


def period(fy: int) -> str:
    return "2013-16" if fy <= 2016 else "2017-20" if fy <= 2020 else "2021-23" if fy <= 2023 else "2024-27"


def main() -> None:
    pm = pd.read_parquet(ROOT / "data" / "processed" / "peak_monthly.parquet")
    pm = pm[pm.source_valid & (pm.entity_type == "state_ut") & ~pm.entity.isin(MERGED_PARTS)].copy()
    pm["month"] = pd.to_datetime(pm.month)
    fy = pm.month.dt.year + (pm.month.dt.month >= 4)
    reg = region_map()
    risk = pd.read_csv(ROOT / "reports" / "data" / "risk_summer_2027.csv").set_index("entity")

    def status(e):
        if e not in risk.index:
            return "No forecast"
        r = risk.loc[e]
        if bool(r.watch_list):
            return "On the watch list"
        if r.risk == "needs new record":
            return "Needs more power than ever"
        if r.risk in ("needs record in a hot year", "within upper range"):
            return "Might need more than ever"
        return "No new record needed"

    out = pd.DataFrame({
        "State": pm.entity, "Region": pm.entity.map(reg), "Period": fy.map(period),
        "Summer 2027 status": pm.entity.map(status), "month": pm.month.dt.strftime("%Y-%m"),
        "demand_mw": pm.demand_mw, "met_mw": pm.met_mw, "shortage_mw": pm.shortage_mw,
    })
    if out.Region.isna().any():
        raise SystemExit(f"no region for: {sorted(out[out.Region.isna()].State.unique())}")
    (ROOT / "world").mkdir(exist_ok=True)
    out.to_csv(ROOT / "world" / "power_rows.csv", index=False)
    print(f"{len(out):,} rows, {out.State.nunique()} states/UTs")
    print(out.groupby("Region").State.nunique().to_dict())
    print(out.groupby("Summer 2027 status").State.nunique().to_dict())
    print(out.groupby("Period").month.nunique().to_dict())


if __name__ == "__main__":
    main()
