"""Load the clean tables into DuckDB so the analyses can be written, run and checked in SQL.

Tables (rebuilt from scratch every run):
  peak_monthly          data/processed/peak_monthly.parquet   one row per entity per month (CEA reports)
  features_monthly      data/processed/features_monthly.parquet  peak_monthly + monthly weather features
  backtest_predictions  reports/data/backtest_predictions.csv  model output of scripts/forecast.py
  forecast_summer_2027  reports/data/forecast_summer_2027.csv  model output of scripts/forecast.py
The forecasts stay in Python (per-state regression + conformal ranges); SQL reads their outputs.
Then sql/00_views.sql creates the shared views (valid_peak, state_fy).

Output: data/power.duckdb
Run:    .venv/Scripts/python scripts/build_db.py
"""
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "power.duckdb"
PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports" / "data"

TABLES = {
    "peak_monthly": f"SELECT * REPLACE (CAST(month AS DATE) AS month) FROM read_parquet('{PROCESSED / 'peak_monthly.parquet'}')",
    "features_monthly": f"SELECT * REPLACE (CAST(month AS DATE) AS month) FROM read_parquet('{PROCESSED / 'features_monthly.parquet'}')",
    "backtest_predictions": f"SELECT * REPLACE (CAST(target AS DATE) AS target) FROM read_csv_auto('{REPORTS / 'backtest_predictions.csv'}')",
    "forecast_summer_2027": f"SELECT * FROM read_csv_auto('{REPORTS / 'forecast_summer_2027.csv'}')",
}


def build(path: Path = DB) -> None:
    path.unlink(missing_ok=True)
    con = duckdb.connect(str(path))
    for name, query in TABLES.items():
        con.execute(f"CREATE TABLE {name} AS {query.replace(chr(92), '/')}")
        print(f"{name:22s} {con.execute(f'SELECT count(*) FROM {name}').fetchall()[0][0]:>6,} rows")
    con.execute((ROOT / "sql" / "00_views.sql").read_text(encoding="utf-8"))
    print("views: " + ", ".join(r[0] for r in con.execute(
        "SELECT view_name FROM duckdb_views() WHERE NOT internal ORDER BY 1").fetchall()))
    con.close()


if __name__ == "__main__":
    build()
    print(f"wrote {DB.relative_to(ROOT)}")
