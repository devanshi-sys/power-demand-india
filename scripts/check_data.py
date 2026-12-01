"""Data-quality checks on data/processed/peak_monthly.parquet.

Each check counts BAD rows (or months). Known, documented exceptions are listed explicitly, so any
NEW problem fails the run. Exit code 0 = all pass, 1 = something failed.

Run:  .venv/Scripts/python scripts/check_data.py
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed" / "peak_monthly.parquet"

SOURCE_GAP = {"2015-09"}                                  # no file at CEA or AIKOSH
LATE_START = {"Telangana": "2014-06"}                     # state created 2 Jun 2014
KNOWN_MISSING = {("Andaman & Nicobar", "2015-06"), ("Andaman & Nicobar", "2015-07")}  # absent from those PDFs
KNOWN_JUMPS = {"2020-04": "COVID-19 lockdown (real)", "2021-03": "neighbour of the bad Apr-2021 report",
               "2021-04": "CEA report wrong at source (flagged source_valid=False)"}
MW_TOLERANCE = 5                                          # CEA rounding (e.g. MP Mar-2013: met 3 MW above demand)


def checks(df: pd.DataFrame) -> list[tuple[str, int]]:
    df = df.copy()
    df["ym"] = pd.to_datetime(df.month).dt.strftime("%Y-%m")
    st = df[df.entity_type == "state_ut"]
    # first() keeps the other checks working even when duplicates exist (the duplicate check reports them)
    ai = df[df.entity == "All India"].groupby("ym").demand_mw.first()
    out = []

    out.append(("one row per (entity, month)", int(df.duplicated(["entity", "month"]).sum())))
    out.append(("demand and met are positive", int(((df.demand_mw <= 0) | (df.met_mw <= 0)).sum())))
    out.append((f"met never above demand (+{MW_TOLERANCE} MW rounding)", int((df.met_mw > df.demand_mw + MW_TOLERANCE).sum())))
    out.append(("shortage = demand - met", int(((df.demand_mw - df.met_mw) - df.shortage_mw).abs().gt(0.5).sum())))
    out.append(("printed gap agrees with shortage", int((~df.gap_check_ok).sum())))

    months = pd.date_range("2013-01-01", "2026-10-01", freq="MS").strftime("%Y-%m")
    present = set(zip(st.entity, st.ym))
    unexpected = 0
    for e in st.entity.unique():
        for m in months:
            if m in SOURCE_GAP or m < LATE_START.get(e, "0000") or (e, m) in KNOWN_MISSING:
                continue
            unexpected += (e, m) not in present
    out.append(("every state/UT present every month (documented gaps excepted)", unexpected))
    out.append(("All India present every month except the source gap",
                sum(m not in ai.index for m in months if m not in SOURCE_GAP)))

    valid = df[df.source_valid]
    s = valid[valid.entity_type.isin(["state_ut", "utility"])].groupby("ym").demand_mw.sum()
    ratio = (s / ai).dropna()
    out.append(("sum of state peaks is 0.95-1.25 x All-India peak", int(((ratio < 0.95) | (ratio > 1.25)).sum())))
    r = valid[valid.entity_type == "region"].groupby("ym").demand_mw.sum()
    rr = (r / ai).dropna()
    out.append(("sum of region peaks is 0.98-1.15 x All-India peak", int(((rr < 0.98) | (rr > 1.15)).sum())))

    series = ai.reindex(months)
    dev = series / ((series.shift(1) + series.shift(-1)) / 2) - 1
    jumps = [m for m, v in dev.items() if abs(v) > 0.12 and m not in KNOWN_JUMPS]
    out.append(("All-India month breaks >12% from neighbours only in known months", len(jumps)))
    out.append(("known-bad source months flagged source_valid=False",
                int(df[(df.ym == "2021-04") & df.source_valid].shape[0])))
    return out


def main(df: pd.DataFrame | None = None) -> int:
    df = pd.read_parquet(DATA) if df is None else df
    results = checks(df)
    for name, bad in results:
        print(f"[{'PASS' if bad == 0 else 'FAIL'}] {name}" + ("" if bad == 0 else f": {bad} bad"))
    failed = sum(bad > 0 for _, bad in results)
    print(f"\n{len(results) - failed}/{len(results)} checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
