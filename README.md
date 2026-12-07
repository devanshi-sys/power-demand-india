# Power Demand India: will your state have enough power next summer?

Forecast each Indian state's **monthly peak electricity demand** with honest uncertainty ranges, and
show where demand has exceeded supply. Built on official CEA monthly reports (Jan 2013 – Oct 2026)
and Open-Meteo weather.

> Status: analysis complete. Dashboard (`dashboard/app.py`, local port 4211), one-page memo
> (`reports/memo.md`), number reconciliation (`scripts/run_all.py`) and a public-facing page
> (`betadoc/index.html`) are built; publishing awaits the owner's go-ahead. Live progress: phasedoc cockpit
> (local) http://127.0.0.1:6804.

## Data sources: what was tried and why

| Source                                                     | What it has                                                                               | Decision                                                                                                        |
| ---------------------------------------------------------- | ----------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------- |
| **CEA "Power Supply Position – Peak"** (Ministry of Power) | One PDF per month, Jan 2013 – Oct 2026: state-wise peak demand, peak met, surplus/deficit | **Used.** Free, official, continuous. 165 of 166 months have a file.                                            |
| **Open-Meteo historical weather**                          | Daily temperature and rainfall for any location                                           | **Used.** Free, no key (CC BY 4.0). One main city per state.                                                    |
| Dataful dataset 23505                                      | The same CEA data as a clean table, from 2006                                             | Not used: paid.                                                                                                 |
| AIKOSH (IndiaAI portal)                                    | CEA monthly datasets                                                                      | Not used: needs a government login and holds only ~30 scattered months (2015–16, a few 2017–18, 2023–Jan 2024). |
| Grid-India daily PSP reports                               | Daily state demand                                                                        | Not used: no bulk download or public API.                                                                       |

Licences: CEA data is Government of India open data (GODL); weather © Open-Meteo, CC BY 4.0.

## Known gaps and structural breaks

| Issue                                                                                                                                                            | Handling                                                                                                                                         |
| ---------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Sep 2015**: listed in the CEA archive with no file (AIKOSH's entry has none either)                                                                            | Gap kept; never filled with invented values.                                                                                                     |
| **Apr 2021**: CEA's report says All India 117,496 MW, but the officially reported April 2021 peak was 182.4–182.6 GW, and every state is low by a similar factor | Kept, flagged `source_valid = False`, excluded from analysis. (Apr 2020 = 133,200 MW matches the reported 132.2 GW, so it is not a units issue.) |
| **Andaman & Nicobar**: absent from the Jun and Jul 2015 reports                                                                                                  | Gap kept.                                                                                                                                        |
| **Telangana** created Jun 2014; before that **Andhra Pradesh** includes Telangana                                                                                | Kept; break documented, models must not treat AP before/after as one series without care.                                                        |
| **Jammu & Kashmir** → "UT of J&K and Ladakh" (Nov 2019)                                                                                                          | One series, "Jammu & Kashmir and Ladakh".                                                                                                        |
| **Dadra & Nagar Haveli** and **Daman & Diu** merged; CEA reports them together from Jun 2022                                                                     | Earlier months summed into the merged entity (`is_summed`); an approximation, since two areas' peaks need not coincide.                          |
| Shortage sign flipped (2013: deficit negative; 2026: positive)                                                                                                   | `shortage_mw = demand − met` recomputed; printed value used only as a check (0 disagreements in 6,911 rows).                                     |
| Footnote marks, typos ("Telenagana"), renamings (Orissa→Odisha, Keralam→Kerala), names wrapped across lines                                                      | Standardised in `scripts/clean_cea.py` (`NAME_MAP`).                                                                                             |
| CEA archive file names contain mistakes (e.g. the Nov 2025 file is named "OCTOBER2025")                                                                          | Month taken from the archive page, not the file name.                                                                                            |

## Validation

- CEA's printed surplus/deficit equals demand − met in all 6,911 rows (±1 MW).
- All-India peak: 243,271 MW in Sep 2023 and 249,856 MW in May 2024, matching the reported national records (243.27 GW; ~250 GW).
- `scripts/check_data.py`: 11 automated checks (duplicates, met ≤ demand, coverage with documented exceptions, states/regions vs All-India totals, unexplained month-to-month breaks, invalid-month flag). All pass.
- `scripts/mutation_test.py`: one deliberate error per check; all 11 are caught.

## Findings so far: how demand follows the weather

Each state's demand was detrended (divided by its centred 12-month average) and compared with
cooling degree days (CDD, base 24 °C) and heating degree days (HDD, base 18 °C)
(`scripts/weather_effect.py` → `reports/data/weather_effect.csv`).

| Pattern                            | States                                                                                           | Example                                                                                                                                                  |
| ---------------------------------- | ------------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Summer peak, follows heat** (20) | Delhi, West Bengal, Punjab, Haryana, Uttar Pradesh, Kerala, Bihar, Odisha, …                     | Delhi r = 0.88; +100 CDD ≈ +19% demand. Delhi's June 2024 peak (8,656 MW) came with a 46 °C hottest day.                                                 |
| **Winter peak** (8)                | Himachal Pradesh, J&K and Ladakh, Rajasthan, Madhya Pradesh, Meghalaya, Mizoram, Manipur, Sikkim | Hill states: heating. Rajasthan and MP peak in December, which also matches **rabi-season irrigation pumping**; the data cannot separate the two causes. |
| **Weak weather link** (6)          | Maharashtra, Telangana, Arunachal Pradesh, Nagaland, Andaman & Nicobar, DNH and DD               | Telangana peaks in March, likely irrigation and industry rather than weather.                                                                            |

These are correlations on monthly data with one city per state, labelled by season, not proven causes.

## Forecasting: honest backtest

`scripts/forecast.py` predicts each state's change versus the same month last year.
**Baseline:** last year × the trailing 12-month growth. **Model:** baseline growth corrected per state,
plus the weather difference versus last year. Each month from Jan 2024 to Oct 2026 was forecast using only
earlier data, 1 and 6 months ahead, for 34 states (1,156 forecasts per horizon).

Because the weather of a future month is unknown, the model is tested with **typical weather** for that
month; results with the actual weather are shown only as an unreachable upper bound.

| 6 months ahead                 | MAPE      | Demand-weighted MAPE |
| ------------------------------ | --------- | -------------------- |
| Baseline                       | 6.69%     | 6.74%                |
| Model without weather          | 5.87%     |                      |
| **Model with typical weather** | **5.71%** | **5.86%**            |
| (Oracle: actual weather)       | 5.61%     | 5.62%                |

- The model beats the baseline in **29 of 34 states**. One month ahead: 5.56% vs 6.11%.
- **Most of the gain is the learned growth correction** (the baseline over-projects growth); weather adds a smaller, real gain.
- **Prediction intervals** (split conformal, calibrated on 2019–2023): 80% intervals contained the actual value **88.4%** of the time and 95% intervals **98.0%**. They are **too wide** (over-cover by 6–8 points), likely because the calibration years include the post-COVID rebound. Reported as is, not tuned.

**Summer 2027** (`reports/data/forecast_summer_2027.csv`): Apr–Jun 2027 for all 35 states/UTs, under
typical and hot (90th-percentile) weather, with 80% and 95% intervals. Median growth vs 2026: +4.4%.
Example: Uttar Pradesh May 2027 = 34,474 MW (80%: 30,766–38,629), above the highest peak it has ever met
(32,673 MW). Lakshadweep (no weather city) uses the baseline only.

## Shortages: past and summer 2027

`scripts/shortage.py` (shortage = peak demand − peak met, valid months only, financial years).

- **India nearly eliminated peak shortages:** All-India average shortage fell from **4.96% (FY2014)** to
  **0.03% (FY2025 and FY2026)** while peak demand rose from 136 GW to 250 GW.
- **Uttar Pradesh:** 11.8% average shortage in FY2014–16 → 0.18% in FY2024–26.
- **Largest recent shortfalls (FY2024–26):** Maharashtra 3,506 MW, Haryana 1,450 MW (was 260 MW in FY2014–16),
  Bihar 629 MW, Uttar Pradesh 620 MW.

**Summer 2027.** Demand grows ~4% a year, so 20 states will need a **new peak record**; that alone is not a
shortage prediction (the data has no information on new power plants). The useful signal is the **watch
list**: states that need a new record **and** already failed to meet demand by ≥1% of peak in FY2024–26.

| Watch list (13)                                           | Needs above its record              | Worst recent shortfall |
| --------------------------------------------------------- | ----------------------------------- | ---------------------- |
| Uttar Pradesh                                             | +2,144 MW (+3,520 MW in a hot year) | 620 MW                 |
| Haryana                                                   | +763 MW (+1,800 hot)                | 1,450 MW (9% of peak)  |
| Maharashtra                                               | only in a hot year (+268 MW)        | 3,506 MW (10.6%)       |
| Bihar, Jharkhand, Uttarakhand, Kerala, Chhattisgarh       | +52 to +301 MW                      | 1–8% of peak           |
| Puducherry, Manipur, Nagaland, Andaman & Nicobar, Tripura | small UTs and NE states             |                        |

## Does the watch-list rule work? (backtest)

`scripts/backtest_watchlist.py` applies the watch-list rule as of October 2023, 2024 and 2025, using only data known
then (6-months-ahead forecasts from the rolling backtest, typical weather), and compares it with the real April-June
shortfalls (worst month >= 1% of the old record). 102 state-summers, 15 real shortfalls, base rate 14.7%:

| Rule | Flagged | Hits | Precision | Recall |
|---|---|---|---|---|
| Watch list (needs a record AND ran short) | 40 | 8 | 20.0% | 53.3% |
| Ran short in the last 3 years, alone | 69 | 13 | 18.8% | 86.7% |
| Needs a new record, alone | 58 | 10 | 17.2% | 66.7% |

The watch list is only a little better than chance (20.0% vs 14.7%) and misses about half the real shortfalls; a state
that ran short recently is the stronger warning sign. 15 events is a small sample, and the backtest has no hot-year
forecast, so it tests a stricter version of the 2027 rule. Outputs: `reports/data/watchlist_backtest*.csv`.

## SQL layer (DuckDB)

`scripts/build_db.py` loads the clean tables into `data/power.duckdb`: `peak_monthly`, `features_monthly`,
`backtest_predictions` and `forecast_summer_2027`. `sql/00_views.sql` adds two shared views: `valid_peak`
(valid months with financial year and shortage %) and `state_fy` (one row per state per year).
The forecasts themselves stay in Python; SQL reads their outputs.

| Query                                  | Question it answers                                                        | SQL used                           |
| -------------------------------------- | -------------------------------------------------------------------------- | ---------------------------------- |
| `sql/01_national_shortage_fy.sql`      | How fast did the national power gap close?                                 | `GROUP BY`, `FILTER`               |
| `sql/02_state_shortage_fy.sql`         | Each state's peak and shortage per year                                    | view                               |
| `sql/03_shortage_by_month_of_year.sql` | In which months do states fall short?                                      | window `SUM() OVER ()`             |
| `sql/04_top_states_then_vs_now.sql`    | Who improved since FY2014-16, who got worse?                               | CTEs, `LEFT JOIN`                  |
| `sql/05_risk_summer_2027.sql`          | Which states need a new record next summer (watch list)?                   | CTEs, `CASE`, joins                |
| `sql/06_backtest_metrics.sql`          | How accurate is the forecast, and how good are its ranges?                 | aggregates                         |
| `sql/07_backtest_by_state.sql`         | In which states does the model beat the baseline?                          | aggregates                         |
| `sql/08_state_peak_growth.sql`         | Which states' peaks grow fastest?                                          | `LAG`, `RANK`, `pow`               |
| `sql/09_seasonal_peak_month.sql`       | Which month is each state's peak, and how sharp is it?                     | `arg_max`                          |
| `sql/10_seasonal_profile.sql`          | Each state's demand in each month vs its average month (dashboard heatmap) | window `AVG() OVER (PARTITION BY)` |

New findings from the SQL (queries 08 and 09):

- Telangana's yearly peak grew fastest: 10.47% a year from FY2016 to FY2026 (Bihar 8.69%, Jharkhand 7.39%).
  Meghalaya is the only state whose peak shrank (-0.67% a year).
- Punjab has the sharpest peak: its July demand is 39.38% above its average month (Chandigarh 31.17%, Delhi 29.59%).
  Maharashtra's demand is flat across the year: its peak month (April) is only 5.02% above average.

**Checked, not trusted:** `scripts/sql_check.py` runs every query and compares it with the pandas output
(01-07 against the CSVs in `reports/data/`, 08-10 against a pandas reference). All 10 match, to within one unit
of the last published decimal. It then corrupts a copy of the database twice (one state-month shortage
+500 MW; one state's forecast -3,000 MW) and requires the check to fail; both corruptions are caught.

## Pipeline

```
scripts/fetch_cea.py      download 166 monthly PDFs (link list read from the CEA archive page)
scripts/fetch_weather.py  daily weather, 35 states, 2006-01-01 .. 2026-11-30 (retries on rate limits)
scripts/parse_cea.py      PDF text -> rows (8-number and April 4-number layouts, wrapped names)
scripts/clean_cea.py      standard names, entity types, shortage, source_valid flag
scripts/check_data.py     11 data-quality checks
scripts/mutation_test.py  proves each check can fail
scripts/build_features.py monthly weather features (CDD, HDD, temperatures, rain) joined to demand
scripts/weather_effect.py how strongly each state's demand follows heat or cold
scripts/forecast.py       baseline vs model backtest, intervals, summer 2027 forecast
scripts/shortage.py       shortage history by state/FY and the summer 2027 watch list
scripts/build_db.py       load the clean tables into DuckDB (data/power.duckdb) + shared views
scripts/sql_check.py      every sql/*.sql query = its pandas result; corruptions must be caught
sql/                      the analyses in SQL (see "SQL layer")
scripts/run_all.py        rebuild everything + check every headline number in memo/README
dashboard/app.py          Streamlit dashboard, plain language first (6 pages incl. 'Start here', word list,
                          'What this means' notes, CSV downloads, method + SQL in 'For analysts'; optional DEMO_PIN)
scripts/build_world_data.py + scripts/build_world_page.py   3D view (world/power-3d.html, copied to betadoc/)
                          with a 'How to read this scene' panel; needs the data-world-3d skill (not in git)
reports/plain_explainer.md one-page summary for non-technical readers (PDF via scripts/make_guide_pdf.py)
scripts/test_dashboard.py AppTest of every state page; chart-title numbers checked against their sources
betadoc/index.html        public-facing story page with real dashboard screenshots
scripts/make_guide_pdf.py renders reports/project_guide_ste.md to PDF
```

## Reproduce

```bash
python -m venv .venv && .venv/Scripts/pip install -r requirements.txt
.venv/Scripts/python scripts/fetch_cea.py
.venv/Scripts/python scripts/fetch_weather.py     # slow on the free tier: waits on HTTP 429
.venv/Scripts/python scripts/parse_cea.py
.venv/Scripts/python scripts/clean_cea.py
.venv/Scripts/python scripts/check_data.py
.venv/Scripts/python scripts/mutation_test.py
.venv/Scripts/python scripts/run_all.py           # full rebuild from the PDFs, incl. build_db.py + sql_check.py, then reconcile
```

### 3D view

The 3D page is already built and included in this repo: `world/power-3d.html`
(the public copy is `betadoc/power-3d.html`), so it works without any setup.
Rebuilding it needs the third-party data-world-3d skill, which is not part of
this repo; place it at `data-world-3d/data-world-3d/` and run:

```bash
.venv/Scripts/python scripts/build_world_page.py
```

## Limitations

- One city represents each state's weather; large states have several climates.
- Monthly peaks only: the data does not show the hour of the peak or daily patterns.
- Recorded demand is what the grid served or tried to serve; unconnected or suppressed demand is invisible.
