"""Clean the parsed CEA rows into one tidy table: one row per entity per month.

- Standard names: footnote markers removed, truncations/typos/renamings mapped (see NAME_MAP).
- Entity type: state_ut, region, national, utility (DVC = Damodar Valley Corporation).
- shortage_mw = demand_mw - met_mw (recomputed; CEA's printed sign changed over the years).
  check: |printed gap| must equal shortage_mw (within 1 MW of rounding).
- Dadra & Nagar Haveli and Daman & Diu merged in 2020; CEA reports them together from Jun 2022.
  For one consistent series, earlier months are summed into the merged entity (peak demands of two
  areas don't strictly add, so this is an approximation, flagged in `is_summed`).

Output: data/processed/peak_monthly.parquet
Run:    .venv/Scripts/python scripts/clean_cea.py
"""
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed"

NAME_MAP = {
    "Telenagana": "Telangana",
    "Keralam": "Kerala",
    "Arunachal": "Arunachal Pradesh",
    "Andaman- Nicobar": "Andaman & Nicobar",
    "Jammu & Kashmir": "Jammu & Kashmir and Ladakh",
    "UT of J&K and Ladakh": "Jammu & Kashmir and Ladakh",
    "Dadra & Nag": "Dadra & Nagar Haveli",
    "Dadra & Nagar Havel": "Dadra & Nagar Haveli",
    "Dadra & Nagar": "Dadra & Nagar Haveli",
    "Dadra & Nagar Haveli and Daman &": "Dadra & Nagar Haveli and Daman & Diu",
    "DNH": "Dadra & Nagar Haveli",
    "Orissa": "Odisha",
    "UT of J &K and Ladakh": "Jammu & Kashmir and Ladakh",
    "North-Eastern R i": "North-Eastern Region",
}
INVALID_MONTHS = {
    # CEA's Apr-2021 PDF (header "April, 2021") gives All India 117,496 MW; the reported April 2021 peak was
    # 182.37-182.55 GW (Ministry of Power figures in the press, e.g. Business Today 1 May 2021) and every
    # state is low by a similar factor. The Apr-2020 report (133,200 MW vs reported 132.2 GW) is fine.
    "2021-04-01": "CEA report values ~36% below the officially reported national peak (182.4 GW)",
}
REGIONS = {"Northern Region", "Western Region", "Southern Region", "Eastern Region", "North-Eastern Region"}
MERGED = "Dadra & Nagar Haveli and Daman & Diu"


def standard_name(raw: str) -> str:
    n = raw.lstrip("/ ").strip()
    n = re.sub(r"\((?:#+|\*+|\$+|\*\*)\)|[#*$]", "", n)      # footnote markers: (#) (##) (*) ($) # * $
    n = re.sub(r"\s+", " ", n).strip()
    return NAME_MAP.get(n, n)


def main() -> None:
    df = pd.read_parquet(P / "cea_peak_rows.parquet")
    df["entity"] = df.name_raw.map(standard_name)
    df["entity_type"] = df.entity.map(lambda e: "national" if e == "All India" else "region" if e in REGIONS
                                      else "utility" if e == "DVC" else "state_ut")
    df["shortage_mw"] = df.demand_mw - df.met_mw
    df["gap_check_ok"] = (df.printed_gap_mw.abs() - df.shortage_mw.abs()).abs() <= 1
    keep = ["month", "entity", "entity_type", "demand_mw", "met_mw", "shortage_mw", "printed_gap_mw",
            "gap_check_ok", "fy_demand_mw", "fy_met_mw", "layout", "name_raw", "file"]
    df = df[keep]

    # one consistent series for the merged UT: before the merger, add the two parts
    parts = df[df.entity.isin(["Dadra & Nagar Haveli", "Daman & Diu"])]
    summed = (parts.groupby("month", as_index=False)
              .agg(demand_mw=("demand_mw", "sum"), met_mw=("met_mw", "sum"), fy_demand_mw=("fy_demand_mw", "sum"),
                   fy_met_mw=("fy_met_mw", "sum"), n_parts=("entity", "nunique"), file=("file", "first")))
    summed = summed[summed.n_parts == 2].drop(columns="n_parts")
    summed = summed.assign(entity=MERGED, entity_type="state_ut", shortage_mw=summed.demand_mw - summed.met_mw,
                           printed_gap_mw=None, gap_check_ok=True, layout=None, name_raw="(sum of 2 parts)")
    df = pd.concat([df[~df.entity.isin(["Dadra & Nagar Haveli", "Daman & Diu"])], summed[keep]], ignore_index=True)
    df["is_summed"] = df.name_raw == "(sum of 2 parts)"
    # Months whose published report is wrong at the source: kept, but excluded from analysis.
    df["source_valid"] = True
    df["invalid_reason"] = ""
    for month, reason in INVALID_MONTHS.items():
        hit = pd.to_datetime(df.month) == pd.Timestamp(month)
        df.loc[hit, "source_valid"] = False
        df.loc[hit, "invalid_reason"] = reason
    df = df.sort_values(["entity", "month"]).reset_index(drop=True)
    df.to_parquet(P / "peak_monthly.parquet", index=False)

    print(f"{len(df):,} rows, {df.entity.nunique()} entities, months {df.month.min()} .. {df.month.max()}")
    print(df.groupby("entity_type").entity.nunique().to_dict())
    print("printed-gap check failures:", int((~df.gap_check_ok).sum()))
    cov = df[df.entity_type == "state_ut"].groupby("entity").month.nunique().sort_values()
    print("state/UT months covered (fewest first):", cov.head(8).to_dict())


if __name__ == "__main__":
    main()
