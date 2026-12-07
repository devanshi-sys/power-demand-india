"""Rebuild everything from the raw files, then prove the published numbers still match the data.

Steps: parse -> clean -> checks -> mutation test -> features -> weather effect -> forecast -> shortage
       -> DuckDB build -> SQL check (SQL answers = pandas answers, and corruptions are caught) -> reconcile.
Reconcile derives each headline number from reports/data/*.csv and asserts that the memo and the README
quote exactly that number, and that every occurrence of a key number in its usual phrasing agrees
(a presence-only check passes a document holding one right and one wrong copy).
Exit 0 = all good, 1 = a step failed or a number drifted.

Run:  .venv/Scripts/python scripts/run_all.py              (full rebuild + reconcile)
      .venv/Scripts/python scripts/run_all.py --check-only (reconcile only)
      ... --memo PATH --readme PATH                         (reconcile other copies)
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "reports" / "data"
STEPS = ["parse_cea.py", "clean_cea.py", "check_data.py", "mutation_test.py", "build_features.py",
         "weather_effect.py", "forecast.py", "shortage.py", "backtest_watchlist.py", "build_db.py", "sql_check.py"]


def facts() -> list[tuple[str, str]]:
    n = pd.read_csv(DATA / "shortage_national_fy.csv").set_index("fy")
    m = pd.read_csv(DATA / "backtest_metrics.csv")
    t6 = m[(m.horizon == 6) & (m.weather == "typical")].iloc[0]
    r = pd.read_csv(DATA / "risk_summer_2027.csv").set_index("entity")
    w = pd.read_csv(DATA / "weather_effect.csv").set_index("entity")
    return [
        ("national shortage FY2014", f"{n.loc[2014, 'avg_shortage_pct']:.2f}%"),
        ("national shortage FY2025", f"{n.loc[2025, 'avg_shortage_pct']:.2f}%"),
        ("6-month model MAPE", f"{t6.mape_model:.2f}%"),
        ("6-month baseline MAPE", f"{t6.mape_baseline:.2f}%"),
        ("80% range coverage", f"{t6.model_in80:.1f}%"),
        ("95% range coverage", f"{t6.model_in95:.1f}%"),
        ("watch-list size", f"{int(r.watch_list.sum())}"),
        ("states needing a new record", f"{int((r.risk == 'needs new record').sum())} states"),
        ("UP gap above record", f"{r.loc['Uttar Pradesh', 'gap_typical_mw']:,.0f} MW"),
        ("UP hot-year gap", f"{r.loc['Uttar Pradesh', 'gap_hot_mw']:,.0f} MW"),
        ("Haryana gap above record", f"{r.loc['Haryana', 'gap_typical_mw']:,.0f} MW"),
        ("Delhi heat correlation", f"{w.loc['Delhi', 'r_cdd']:.2f}"),
    ]


# every occurrence of these phrasings must carry the fact's number
EVERY_OCCURRENCE = {
    "6-month model MAPE": [r"(?:model|average error)\D{0,30}?\*{0,2}(\d\.\d\d)%\*{0,2} vers", r"(\d\.\d\d)% vs baseline"],
    "watch-list size": [r"(\d+) watch-list states", r"watch list (?:has|of) (\d+)", r"(\d+) states must beat"],
    "UP gap above record": [r"Uttar Pradesh[^|\n]{0,25}\(?\+?(\d,\d{3}) MW above"],
    "80% range coverage": [r"80% (?:ranges|intervals)[^.\n]{0,40}?(\d\d\.\d)%"],
}


def reconcile(docs: dict[str, Path]) -> int:
    texts = {k: v.read_text(encoding="utf-8") for k, v in docs.items()}
    failed = 0
    for label, needle in facts():
        problems = [f"missing in {k}" for k, t in texts.items() if needle not in t]
        value = re.sub(r"[^\d.,]", "", needle).strip(".,")
        for pat in EVERY_OCCURRENCE.get(label, []):
            for k, t in texts.items():
                problems += [f"{k} says '{v}'" for v in re.findall(pat, t) if v != value]
        failed += bool(problems)
        print(f"[{'FAIL' if problems else 'PASS'}] {label}: '{needle}'" + (f"  {problems}" if problems else ""))
    print(f"\nreconcile: {'all numbers match' if not failed else f'{failed} number(s) drifted'}")
    return failed


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check-only", action="store_true")
    ap.add_argument("--memo", type=Path, default=ROOT / "reports" / "memo.md")
    ap.add_argument("--readme", type=Path, default=ROOT / "README.md")
    a = ap.parse_args()
    if not a.check_only:
        for step in STEPS:
            print(f"== {step}", flush=True)
            if subprocess.run([sys.executable, str(ROOT / "scripts" / step)], cwd=ROOT).returncode:
                print(f"STOP: {step} failed")
                return 1
    print("== reconcile")
    return 1 if reconcile({"memo": a.memo, "README": a.readme}) else 0


if __name__ == "__main__":
    sys.exit(main())
