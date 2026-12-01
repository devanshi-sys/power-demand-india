"""Prove the SQL layer gives the same answers as the pandas pipeline.

Every file in sql/ (except 00_views.sql) starts with a header line:
  -- checks: <file in reports/data>  keys: a,b      compare with a CSV the pipeline wrote
  -- checks: ref:<name>              keys: a        compare with a pandas reference computed here
The query must return the same rows (same keys) and the same columns, and every value must agree:
text and booleans exactly, numbers within one unit of the last decimal the CSV publishes
(pandas rounds half-to-even, DuckDB half-away-from-zero, so a value ending in exactly 5 may differ by one unit).

Then a self-test copies the database, corrupts it in two places, and requires the check to FAIL
(a check that cannot fail proves nothing).

Exit 0 = every query matches AND both corruptions are caught.
Run:  .venv/Scripts/python scripts/sql_check.py
"""
import re
import shutil
import sys
import tempfile
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SQL = ROOT / "sql"
DATA = ROOT / "reports" / "data"
DB = ROOT / "data" / "power.duckdb"
HEADER = re.compile(r"--\s*checks:\s*(\S+)\s+keys:\s*(\S+)")


def ref_state_peak_growth() -> pd.DataFrame:
    s = pd.read_csv(DATA / "shortage_state_fy.csv").pivot(index="entity", columns="fy", values="peak_demand_mw")
    r = pd.DataFrame({"peak_fy2026_mw": s[2026],
                      "growth_fy2026_pct": (100 * (s[2026] / s[2025] - 1)).round(2),
                      "cagr_fy2016_26_pct": (100 * ((s[2026] / s[2016]) ** (1 / 10) - 1)).round(2)})
    r = r.dropna(subset=["cagr_fy2016_26_pct"])
    r["growth_rank"] = r.cagr_fy2016_26_pct.rank(ascending=False, method="min").astype(int)
    return r.reset_index()


def ref_seasonal_peak_month() -> pd.DataFrame:
    d = pd.read_parquet(ROOT / "data" / "processed" / "peak_monthly.parquet")
    d = d[d.source_valid & (d.entity_type == "state_ut")].copy()
    d["moy"] = pd.to_datetime(d.month).dt.month
    m = d.groupby(["entity", "moy"]).demand_mw.mean()
    g = m.groupby("entity")
    return pd.DataFrame({"peak_moy": g.idxmax().str[1],
                         "peak_above_avg_pct": (100 * (g.max() / g.mean() - 1)).round(2)}).reset_index()


def ref_seasonal_profile() -> pd.DataFrame:
    d = pd.read_parquet(ROOT / "data" / "processed" / "peak_monthly.parquet")
    d = d[d.source_valid & (d.entity_type == "state_ut")].copy()
    d["moy"] = pd.to_datetime(d.month).dt.month
    m = d.groupby(["entity", "moy"]).demand_mw.mean().rename("avg").reset_index()
    m["vs_avg_pct"] = (100 * (m.avg / m.groupby("entity").avg.transform("mean") - 1)).round(2)
    m["avg_demand_mw"] = m.avg.round(1)
    return m[["entity", "moy", "avg_demand_mw", "vs_avg_pct"]]


REFS = {"state_peak_growth": ref_state_peak_growth, "seasonal_peak_month": ref_seasonal_peak_month,
        "seasonal_profile": ref_seasonal_profile}


def expected(source: str) -> tuple[pd.DataFrame, dict]:
    """Expected table and, per numeric column, the tolerance (one unit of its last published decimal)."""
    if source.startswith("ref:"):
        df = REFS[source[4:]]()
        raw = df.astype(str)
    else:
        df = pd.read_csv(DATA / source)
        raw = pd.read_csv(DATA / source, dtype=str)
    tol = {}
    for c in df.columns:
        if pd.api.types.is_numeric_dtype(df[c]) and not pd.api.types.is_bool_dtype(df[c]):
            dec = raw[c].dropna().map(lambda v: len(v.split(".")[1].rstrip("0")) if "." in v else 0).max()
            tol[c] = 10.0 ** -(dec or 0) + 1e-9
    return df, tol


def compare(got: pd.DataFrame, want: pd.DataFrame, keys: list, tol: dict) -> list:
    problems = []
    if set(got.columns) != set(want.columns):
        return [f"columns differ: sql-only {sorted(set(got.columns) - set(want.columns))}, "
                f"expected-only {sorted(set(want.columns) - set(got.columns))}"]
    if len(got) != len(want):
        problems.append(f"{len(got)} rows vs {len(want)} expected")
    m = got.merge(want, on=keys, how="outer", suffixes=("_sql", "_exp"), indicator=True)
    for side, label in (("left_only", "only in SQL"), ("right_only", "missing from SQL")):
        rows = m[m._merge == side]
        if len(rows):
            problems.append(f"{len(rows)} rows {label}, e.g. {rows[keys].iloc[0].to_dict()}")
    m = m[m._merge == "both"]
    for c in (c for c in want.columns if c not in keys):
        a, b = m[f"{c}_sql"], m[f"{c}_exp"]
        if c in tol:
            a, b = pd.to_numeric(a), pd.to_numeric(b)
            bad = ~(((a - b).abs() <= tol[c]) | (a.isna() & b.isna()))
        else:
            bad = ~((a.astype(str) == b.astype(str)) | (a.isna() & b.isna()))
        if bad.any():
            i = bad.idxmax()
            problems.append(f"{c}: {int(bad.sum())} differ, e.g. {m.loc[i, keys].to_dict()} sql={a[i]} expected={b[i]}")
    return problems


def run_checks(db: Path, quiet: bool = False) -> int:
    con = duckdb.connect(str(db), read_only=True)
    failed = 0
    for f in sorted(SQL.glob("*.sql")):
        if f.name == "00_views.sql":
            continue
        text = f.read_text(encoding="utf-8")
        h = HEADER.search(text)
        if not h:
            print(f"[FAIL] {f.name}: no '-- checks:' header")
            failed += 1
            continue
        source, keys = h.group(1), h.group(2).split(",")
        got = con.execute(text).df()
        want, tol = expected(source)
        problems = compare(got, want, keys, tol)
        failed += bool(problems)
        if not quiet or problems:
            print(f"[{'FAIL' if problems else 'PASS'}] {f.name} vs {source}: {len(got)} rows"
                  + "".join(f"\n       {p}" for p in problems))
    con.close()
    return failed


MUTATIONS = [
    ("one state-month shortage +500 MW (Uttar Pradesh, Jun 2025)",
     "UPDATE peak_monthly SET shortage_mw = shortage_mw + 500 "
     "WHERE entity = 'Uttar Pradesh' AND month = DATE '2025-06-01'"),
    ("Haryana summer 2027 forecast -3,000 MW",
     "UPDATE forecast_summer_2027 SET forecast_mw = forecast_mw - 3000 WHERE entity = 'Haryana'"),
]


def self_test() -> int:
    """Each corruption must make at least one query fail."""
    missed = 0
    with tempfile.TemporaryDirectory() as tmp:
        for label, stmt in MUTATIONS:
            copy = Path(tmp) / "mutant.duckdb"
            shutil.copy(DB, copy)
            con = duckdb.connect(str(copy))
            changed = con.execute(stmt).fetchall()[0][0]
            con.close()
            if not changed:
                print(f"[FAIL] mutation '{label}' changed 0 rows; the self-test is broken")
                missed += 1
                continue
            print(f"-- mutation: {label} ({changed} row{'s' if changed > 1 else ''})")
            caught = run_checks(copy, quiet=True)
            print(f"[{'PASS' if caught else 'FAIL'}] mutation caught by {caught} quer{'ies' if caught != 1 else 'y'}")
            missed += not caught
    return missed


def main() -> int:
    if not DB.exists():
        print("data/power.duckdb missing: run scripts/build_db.py first")
        return 1
    failed = run_checks(DB)
    print(f"\nsql_check: {'all queries match pandas' if not failed else f'{failed} quer(ies) differ'}\n")
    missed = self_test()
    print(f"\nself-test: {'both corruptions caught' if not missed else f'{missed} corruption(s) NOT caught'}")
    return 1 if failed or missed else 0


if __name__ == "__main__":
    sys.exit(main())
