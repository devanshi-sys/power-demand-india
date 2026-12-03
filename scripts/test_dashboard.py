"""AppTest every state in the State explorer and check chart-title numbers against their sources.

Checks: seasonal peak month = sql/09, heat 'link strength' = reports/data/weather_effect.csv (r_cdd),
backtest errors = reports/data/backtest_by_state.csv (6 months ahead), growth title = sql/08.
Needs data/power.duckdb (scripts/build_db.py). Exit 0 = every state passes.
Run:  .venv/Scripts/python scripts/test_dashboard.py
"""
import json, re, sys
from pathlib import Path
import duckdb, pandas as pd
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
w = pd.read_csv(ROOT / "reports/data/weather_effect.csv").set_index("entity")
bs = pd.read_csv(ROOT / "reports/data/backtest_by_state.csv"); bs = bs[bs.horizon == 6].set_index("entity")
con = duckdb.connect(str(ROOT / "data/power.duckdb"), read_only=True)
pk = con.execute((ROOT / "sql/09_seasonal_peak_month.sql").read_text()).df().set_index("entity")
g = con.execute((ROOT / "sql/08_state_peak_growth.sql").read_text()).df()
con.close()


def titles(at):
    out = []
    for el in at.get("plotly_chart"):
        spec = json.loads(el.proto.spec)
        t = spec.get("layout", {}).get("title", {})
        out.append((t.get("text", "") if isinstance(t, dict) else str(t)).replace("<br>", " "))
    return out


at = AppTest.from_file(str(ROOT / "dashboard/app.py"), default_timeout=120).run()
assert not at.exception, at.exception
tabs = [t.label for t in at.tabs]
print("tabs:", tabs)
T = titles(at)
print(f"charts on first run: {len(T)}; analyst expanders: {sum(1 for x in at.expander if x.label.startswith('For analysts'))}; "
      f"downloads: {len(at.get('download_button'))}")
growth_title = [t for t in T if "grows fastest" in t][0]
assert f"+{g.iloc[0].cagr_fy2016_26_pct:.1f}%" in growth_title and g.iloc[0].entity in growth_title, growth_title
print("growth title OK:", growth_title)

fails, states = [], at.selectbox[0].options
for e in states:
    at.selectbox[0].select(e).run()
    if at.exception:
        fails.append(f"{e}: exception {at.exception}"); continue
    T = titles(at)
    # seasonal peak month = query 09
    st_t = [t for t in T if " needs the most power in " in t]
    exp = f"{e} needs the most power in {MONTHS[int(pk.loc[e, 'peak_moy']) - 1]}: {pk.loc[e, 'peak_above_avg_pct']:.1f}% more"
    if not st_t or not st_t[0].startswith(exp):
        fails.append(f"{e}: season title {st_t} expected {exp}")
    # heat correlation = weather_effect.csv
    hc = [t for t in T if t.startswith("Do hotter months need more power?")]
    if e in w.index and pd.isna(w.loc[e, "r_cdd"]):
        if not hc or "No hot days" not in hc[0]:
            fails.append(f"{e}: heat title {hc} expected the 'no hot days' text (r_cdd is NaN)")
    elif e in w.index:
        m = re.search(r"Link strength (-?\d\.\d\d)", hc[0]) if hc else None
        if not m or abs(float(m.group(1)) - w.loc[e, "r_cdd"]) > 0.005:
            fails.append(f"{e}: heat title {hc} expected r={w.loc[e, 'r_cdd']}")
    # backtest = backtest_by_state.csv
    bt = [t for t in T if t.startswith("Testing the forecast in")]
    if e in bs.index:
        a = bs.loc[e]
        exp = f"off by {a.mape_model:.2f}% on average (simple guess: {a.mape_baseline:.2f}%)"
        if not bt or exp not in bt[0]:
            fails.append(f"{e}: backtest title {bt} expected {exp}")
    elif bt:
        fails.append(f"{e}: backtest chart shown but state not in backtest")
print(f"states tested: {len(states)}; heat r checked: {sum(e in w.index for e in states)}; "
      f"backtest checked: {sum(e in bs.index for e in states)}")
print("FAILS:", *fails, sep="\n  ") if fails else print("all state checks passed")
sys.exit(1 if fails else 0)
