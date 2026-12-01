"""Prove every data-quality check can fail: apply one deliberate error per check to a copy of the
clean table and confirm that exactly that check (at least) reports FAIL.

Run:  .venv/Scripts/python scripts/mutation_test.py   (exit 0 = every mutation was caught)
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_data  # noqa: E402

BASE = pd.read_parquet(check_data.DATA)
M = pd.to_datetime(BASE.month)


def where(entity, ym):
    return (BASE.entity == entity) & (M.dt.strftime("%Y-%m") == ym)


def mutate(fn):
    d = BASE.copy()
    return fn(d)


MUTATIONS = {
    "one row per (entity, month)": lambda d: pd.concat([d, d.iloc[[0]]]),
    "demand and met are positive": lambda d: d.assign(demand_mw=d.demand_mw.where(~where("Delhi", "2020-01"), 0)),
    "met never above demand (+5 MW rounding)": lambda d: d.assign(met_mw=d.met_mw.where(~where("Goa", "2019-05"), d.demand_mw + 50)),
    "shortage = demand - met": lambda d: d.assign(shortage_mw=d.shortage_mw.where(~where("Punjab", "2018-06"), 999)),
    "printed gap agrees with shortage": lambda d: d.assign(gap_check_ok=d.gap_check_ok.where(~where("Bihar", "2017-07"), False)),
    "every state/UT present every month (documented gaps excepted)": lambda d: d[~where("Kerala", "2022-02")],
    "All India present every month except the source gap": lambda d: d[~where("All India", "2016-03")],
    "sum of state peaks is 0.95-1.25 x All-India peak": lambda d: d.assign(demand_mw=d.demand_mw.where(~where("Maharashtra", "2024-01"), d.demand_mw * 3)),
    "sum of region peaks is 0.98-1.15 x All-India peak": lambda d: d.assign(demand_mw=d.demand_mw.where(~where("Western Region", "2023-01"), d.demand_mw * 2)),
    "All-India month breaks >12% from neighbours only in known months": lambda d: d.assign(demand_mw=d.demand_mw.where(~where("All India", "2019-08"), d.demand_mw * 0.7)),
    "known-bad source months flagged source_valid=False": lambda d: d.assign(source_valid=True),
}


def main() -> int:
    missed = 0
    for name, fn in MUTATIONS.items():
        res = dict(check_data.checks(mutate(fn)))
        caught = res[name] > 0
        missed += not caught
        others = [n for n, b in res.items() if b and n != name]
        print(f"[{'CAUGHT' if caught else 'MISSED'}] {name}: {res[name]} bad" + (f"  (also tripped: {len(others)})" if others else ""))
    print(f"\n{len(MUTATIONS) - missed}/{len(MUTATIONS)} mutations caught")
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main())
