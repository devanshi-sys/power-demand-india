# Power Demand India: Project Guide (STE summary)

Date: 1 December 2026. Project folder: `D:\whitenoise\ds`. Owner: Devanshi. Target roles: data analyst, data scientist, business analyst.

## 1. Purpose of this report

This report explains the Power Demand India project in simple words. It gives the objectives, the data sources, the cleaning decisions, the pipeline, the workflow, the tracking and the main terms. The report gives only facts that we examined.

## 2. Project summary

India uses more electricity each year. In hot months, the demand can be more than the supply. Then a state must cut the power for some customers.

This project forecasts the monthly peak electricity demand for each Indian state. Each forecast has a range that shows how certain it is. The project also shows where and when the demand was more than the supply.

The data comes from official monthly reports of the Central Electricity Authority (CEA). The reports cover January 2013 to October 2026. Weather data comes from Open-Meteo.

This project replaces the earlier Olist e-commerce project. The owner deleted that project on 1 December 2026.

## 3. Field and industry

The project is in the field of energy analytics. Analysts in this field help power companies and grid operators plan supply, buy power and prevent shortages.

| Organisation type | Examples | How they use this analysis |
|---|---|---|
| Grid operators | Grid-India, state load dispatch centres | Plan the supply for the peak hours |
| Distribution companies (DISCOMs) | Tata Power, BSES, state DISCOMs | Buy power in advance and plan for heat waves |
| Generation companies | NTPC, Adani Power, ReNew | Plan plant capacity and maintenance |
| Power exchanges | Indian Energy Exchange (IEX) | Expect high prices in shortage months |
| Policy and planning | CEA, Ministry of Power, NITI Aayog | Plan new capacity for each state |
| Consultancies | Energy and infrastructure advisers | Forecasts for clients |

The method is also useful outside energy. Forecasts with ranges help in retail stock, staff plans and finance.

## 4. Objectives

1. Collect a complete, official, monthly data set of peak demand for each state.
2. Turn the PDF reports into one clean table that people can trust.
3. Measure how the weather changes the demand in each state.
4. Forecast the monthly peak demand with ranges, and test the forecasts honestly.
5. Show which states had shortages and which states are at risk next summer.
6. Show the results in a dashboard and a short memo for a manager.

## 5. Data sources

We examined five sources. The table gives the result for each source.

| Source | What it has | Result |
|---|---|---|
| Dataful dataset 23505 | Clean table of state peak demand from 2006 | Not used. The dataset is not free. |
| AIKOSH (IndiaAI portal) | Monthly CEA datasets | Not used. A login is necessary, and it has only about 30 scattered months. |
| Grid-India daily reports | Daily state demand | Not used. No bulk download and no public interface. |
| CEA "Power Supply Position - Peak" | One PDF for each month, January 2013 to October 2026 | Used. It is free and official. 165 of 166 months have a file. |
| Open-Meteo historical weather | Daily temperature and rain for any place | Used. It is free and needs no key. |

The CEA archive has no file for September 2015. AIKOSH also has no file for that month.

## 6. The data

### CEA monthly reports

Each report has one row for each state, region and the national total. Each row has these numbers:

| Number | Meaning |
|---|---|
| Peak demand (MW) | The highest demand in the month |
| Peak met (MW) | The highest demand that the supply met |
| Surplus or deficit (MW and %) | The difference between the two |
| Financial year to date | The same four numbers from April to this month |

April reports have only the four numbers for the month. In April, the month and the financial year to date are the same.

| Item | Value |
|---|---|
| Months with a file | 165 of 166 (January 2013 to October 2026) |
| Rows that the parser read | 7,023 |
| Rows in the clean table | 6,911 |
| Entities | 42: 35 states and union territories, 5 regions, 1 national total, 1 utility (DVC) |

### Weather data

| Item | Value |
|---|---|
| Places | One main city for each of 35 states and union territories |
| Period | 1 January 2006 to 30 November 2026 |
| Rows | 267,365 daily rows |
| Values | Maximum, mean and minimum temperature, rainfall |
| Missing values | 0 |

## 7. Data problems and cleaning decisions

The data is real, so it has problems. The project records each problem and each decision.

| Problem | Decision |
|---|---|
| The sign of the deficit changed. In 2013 a shortage is negative. In 2026 it is positive. | Calculate the shortage as demand minus met. Use the printed value only as a check. |
| April reports have 4 numbers, not 8. | The parser reads both layouts. |
| Some names wrap onto two lines, for example "Dadra &" and "Nagar Haveli". | The parser joins the two lines. |
| The Hindi names in old reports use a legacy font and are not readable. | Use the English name after the "/". |
| Names change: Orissa and Odisha, Keralam and Kerala, a typo "Telenagana". | Map each name to one standard name. |
| Footnote marks appear in names, for example "Tripura (*)". | Remove the marks. |
| Jammu and Kashmir became "UT of J&K and Ladakh" in November 2019. | Use one name: Jammu & Kashmir and Ladakh. |
| Dadra & Nagar Haveli and Daman & Diu merged. CEA reports them together from June 2022. | Add the two parts for the earlier months. Mark these rows. |
| Telangana started in June 2014. Before that, Andhra Pradesh includes Telangana. | Keep the data. Record this break. |
| The CEA archive file names have mistakes. | Use the month that the archive page shows. |
| September 2015 has no file. | Record the gap. Do not invent the values. |
| The April 2021 report gives 117,496 MW for the nation. The officially reported peak for that month is 182.4 GW. Each state is low by a similar amount. | Keep the rows, but mark them as not valid. Do not use them in the analysis. |
| Andaman & Nicobar is not in the June and July 2015 reports. | Record the gap. |
| In March 2013, Madhya Pradesh shows peak met 3 MW above peak demand. | Accept a difference of 5 MW or less as rounding. |

CAUTION: Do not add the peak demands of two areas as an exact value. The two peaks can occur at different times. The summed Dadra and Daman rows are an approximation.

## 8. Validation

We did these checks on the clean table:

- The printed surplus or deficit agrees with demand minus met in all 6,911 rows (difference of 1 MW or less).
- No entity has two rows for the same month.
- Delhi and the national total have all 165 months.
- The national peak demand in September 2023 is 243,271 MW. The reported national record for that month is 243.27 GW.
- The national peak demand in 2024-05 is 249,856 MW. The reported national record for that month is about 250 GW.
- The highest national peak in the data is 270,832 MW in 2026-05.
- The April 2020 report gives 133,200 MW. The reported value is 132.2 GW, so the April 2020 data is correct. The April 2021 report is not correct.

### Automated data-quality checks

The script `scripts/check_data.py` runs 11 checks. All 11 checks pass.

| Check | Bad rows or months |
|---|---|
| One row for each entity and month | 0 |
| Demand and met are more than zero | 0 |
| Met is not more than demand (5 MW rounding allowed) | 0 |
| Shortage equals demand minus met | 0 |
| The printed gap agrees with the shortage | 0 |
| Each state has all months, except the recorded gaps | 0 |
| The national total has all months, except the source gap | 0 |
| The sum of state peaks is 0.95 to 1.25 times the national peak | 0 |
| The sum of region peaks is 0.98 to 1.15 times the national peak | 0 |
| Large monthly jumps occur only in known months | 0 |
| The known bad month has the flag "not valid" | 0 |

The script `scripts/mutation_test.py` puts one deliberate error into a copy of the data for each check. All 11 errors were caught.

The sum of state peaks is more than the national peak. The states do not reach their peaks at the same time.

## 9. Findings: weather and demand

We removed the growth trend from each state's demand. Then we compared the monthly ups and downs with the heat and the cold.

| Pattern | Number of states | Examples |
|---|---|---|
| Summer peak that follows the heat | 20 | Delhi, West Bengal, Punjab, Haryana, Uttar Pradesh |
| Winter peak | 8 | Himachal Pradesh, Jammu & Kashmir and Ladakh, Rajasthan, Madhya Pradesh |
| Weak link to the weather | 6 | Maharashtra, Telangana |

- In Delhi, the correlation with heat is 0.88. Each 100 more cooling degree days go with about 19% more demand.
- In Delhi, the peak of 8,656 MW in June 2024 came in a month with a hottest day of 46 °C.
- In 14 of 34 states, the correlation with heat is more than 0.5.
- Rajasthan and Madhya Pradesh have their peak in December. Farm pumps for the winter crop (rabi) can cause this peak. Cold weather can also cause it. The data cannot show which cause is correct.

CAUTION: Do not present these results as proof of a cause. They are correlations on monthly data with one city for each state.

## 10. Forecasting results

### Method

The models forecast the change against the same month last year.

- For the baseline, we use last year's value and the growth of the last 12 months.
- The model corrects the growth for each state. It also uses the weather difference against last year.
- We do not know the weather of a future month. Thus the test gives the model the typical weather for that month.
- We forecast each month from January 2024 to October 2026 with only earlier data. We did this 1 month and 6 months ahead.
- The test has 34 states and 1,156 forecasts for each horizon.

### Results, 6 months ahead

| Forecast | Average error (MAPE) |
|---|---|
| Baseline | 6.69% |
| Model without weather | 5.87% |
| Model with typical weather | 5.71% |
| Model with the real weather (not possible in practice) | 5.61% |

- The model is better than the baseline in 29 of 34 states.
- One month ahead, the error is 5.56% for the model and 6.11% for the baseline.
- The growth correction gives most of the improvement. The growth in the baseline is too high.
- The weather gives a smaller improvement.

### Forecast ranges

We made the ranges from the forecast errors of 2019 to 2023. Then we tested them on 2024 to 2026.

| Range | Target | Real value inside the range |
|---|---|---|
| 80% range | 80% | 88.4% |
| 95% range | 95% | 98.0% |

The ranges are too wide by 6 to 8 points. The years 2021 and 2022 had a large recovery after COVID-19. These years are in the calibration period. We did not change the ranges to make them look correct.

### Forecast for summer 2027

- The forecast covers 2027-04, 2027-05 and 2027-06 for all 35 states and union territories.
- It has two cases: typical weather and a hot year (the 90th percentile).
- The median growth against 2026 is 4.4%.
- For 2027-05, the forecast for Uttar Pradesh is 34,474 MW. The 80% range is 30,766 to 38,629 MW. The highest peak that Uttar Pradesh met before is 32,673 MW.
- Lakshadweep has no weather data. It gets only the baseline forecast.

## 11. Shortage results

### History, 2013 to 2026

| Item | Value |
|---|---|
| National average shortage, financial year 2014 | 4.96% |
| National average shortage, financial years 2025 and 2026 | 0.03% |
| National peak demand, financial year 2014 | 135,918 MW |
| National peak demand, financial year 2025 | 249,856 MW |
| Uttar Pradesh average shortage, 2014 to 2016 | 11.8% |
| Uttar Pradesh average shortage, 2024 to 2026 | 0.18% |

India almost removed its peak shortages. In the same period, the peak demand increased by more than 80%.

The largest recent shortfalls (financial years 2024 to 2026) were in Maharashtra (3,506 MW), Haryana (1,450 MW), Bihar (629 MW) and Uttar Pradesh (620 MW).

### Summer 2027

The demand increases by about 4% each year. Thus most states must meet a new record peak in 2027. A new record is not a shortage. A shortage occurs only if the supply does not increase. The data has no information about new power plants.

The watch list has the states that must meet a new record and also had a shortfall of 1% or more in 2024 to 2026.

| State | Increase above its record | Worst recent shortfall |
|---|---|---|
| Uttar Pradesh | 2,144 MW (3,520 MW in a hot year) | 620 MW |
| Haryana | 763 MW (1,800 MW in a hot year) | 1,450 MW |
| Maharashtra | Only in a hot year: 268 MW | 3,506 MW |
| Bihar, Jharkhand, Uttarakhand, Kerala, Chhattisgarh | 52 to 301 MW | 1% to 8% of the peak |

The watch list has 13 states in total. The other states are small union territories and states in the north-east.

CAUTION: Do not call a state on the watch list a certain shortage. The list shows where the supply must grow. It does not show the plans for new capacity.

## 12. Outputs for people

| Output | Place | Purpose |
|---|---|---|
| Dashboard | http://127.0.0.1:4211 | Six pages: start here, India overview, state explorer, growth and seasons, forecast accuracy, summer 2027 watch list |
| Memo | `reports/memo.md` | One page for a manager in SCQA form, with an action table |
| Number check | `scripts/run_all.py` | Rebuilds all and compares 12 numbers in the memo and the README with the data |
| Betadoc site | https://power-demand-betadoc.vercel.app | A public page that tells the story of the project |
| 3D view | https://power-demand-betadoc.vercel.app/power-3d.html | A 3D scene. The 8 largest states are wind turbines. The 5 regions are trucks. The color shows the shortage. A panel tells how to read the scene. |
| Plain summary | `reports/plain_explainer.pdf` | One page for readers without technical knowledge |
| SQL queries | `sql/` | Ten analyses in SQL on a DuckDB database |
| Pitch | `reports/pitch.md` | A 3-minute talk about the project, with answers to likely questions |
| README | `README.md` | Sources, gaps, results and the steps to repeat the work |

### Dashboard checks

- The Streamlit test tool shows 0 errors on all six pages.
- The first page, "Start here", gives the short answer in simple words. A word list on the left explains the terms.
- Each chart has a note "What this means". The method and the SQL are in a box "For analysts".
- `scripts/test_dashboard.py` opens the state page for each of the 35 states. It compares the numbers in the chart titles with their sources. The peak month must agree with SQL query 09. The heat correlation must agree with `weather_effect.csv`. The forecast errors must agree with `backtest_by_state.csv`. All 35 states pass.
- The state page shows the season of the state and the link between demand and heat. It also shows the forecast and the real demand.
- The page "Growth and seasons" shows a heat map of the demand in each month. It also shows the growth of each state.
- Each table has a button that downloads the data as a CSV file. Each page can show the SQL query for its numbers.
- A browser test at 1400 pixels shows 0 console errors and no cut numbers.
- PM2 keeps the dashboard on after a restart. It uses the windowless Python program.
- The dashboard has an optional PIN. The PIN is off on this computer. It must be on before a public release.

### Number check

The script compares each number with the value from the data files. It also finds each copy of a key number in its usual words. Each copy must agree.

- With the real memo and README, all 12 numbers agree.
- A test copy of the memo had one wrong number in the summary and the correct number in the table. The script found the error.
- A test copy of the README had a wrong range value. The script found the error.

### Betadoc site

- The site is one HTML file with the CSS inside. It uses no outside files except three screenshots of the real dashboard.
- It has a light theme and a dark theme.
- Its status table comes from the phasedoc. It shows 7 items as built, 2 as partly built and 1 for later.
- A browser test shows 0 console errors. On a phone width (390 pixels), the page does not move to the side.

CAUTION: Do not publish the betadoc site or the dashboard without the owner's approval. Publication makes the project public.

The owner approved the publication of the betadoc site and the 3D view. The dashboard stays on this computer.

## 13. Pipeline

The pipeline moves the data through seven stages. All seven stages are complete.

| Stage | Input | Action | Output | Status |
|---|---|---|---|---|
| 1. Get | CEA archive, Open-Meteo | Download the PDFs and the weather | Raw files | Done |
| 2. Parse | 165 PDFs | Read the state table from each PDF | 7,023 rows | Done |
| 3. Clean | Parsed rows | Standard names, entity types, shortage check | 6,911 clean rows | Done |
| 4. Check | Clean table | Run the data-quality checks | 11 of 11 pass | Done |
| 5. Features | Weather data | Make monthly weather values for each state | 5,591 state-months with weather | Done |
| 6. Forecast | Clean table and features | Train models, test them, add ranges | Backtest and summer 2027 forecast | Done |
| 7. Present | Results | Dashboard and memo | Dashboard, memo, betadoc site | Done |

### SQL layer

The SQL layer gives the same analyses in SQL. SQL is the usual language for data in companies.

- `scripts/build_db.py` puts the clean tables into one DuckDB file, `data/power.duckdb`.
- The database has 4 tables: `peak_monthly`, `features_monthly`, `backtest_predictions` and `forecast_summer_2027`.
- It has 2 views. `valid_peak` keeps the valid months and adds the financial year and the shortage percent. `state_fy` has one row for each state in each financial year.
- The folder `sql/` has 10 queries. Queries 01 to 07 give the shortage tables, the summer 2027 watch list and the forecast errors.
- Query 08 gives the growth of the peak demand of each state. Telangana has the fastest growth: 10.47% each year from FY2016 to FY2026.
- Query 09 gives the peak month of each state. The peak month of Punjab is July. Its demand in July is 39.38% more than in its average month.
- Query 10 gives the demand of each state in each month. The dashboard uses it for the heat map.
- The forecasts stay in Python. SQL reads the forecast results.

`scripts/sql_check.py` compares the result of each query with the result from Python.

- All 10 queries agree with Python. The difference is not more than one unit in the last decimal place.
- The script then changes the data in a copy of the database two times. It must find each change.
- Change 1: one shortage value of Uttar Pradesh gets 500 MW more. Three queries find the change.
- Change 2: the forecast of Haryana gets 3,000 MW less. The watch-list query finds the change.

## 14. Workflow

### Procedure: build the data from the start

1. Make a Python virtual environment in the project folder.
2. Install the packages with `pip install -r requirements.txt`.
3. Run `scripts/fetch_cea.py` to download the CEA PDFs.
4. Make sure that the script shows "165/166 files ok".
5. Run `scripts/fetch_weather.py` to download the weather.
6. If the weather service shows error 429, let the script wait. It tries again.
7. Run `scripts/parse_cea.py` to read the PDFs.
8. Run `scripts/clean_cea.py` to make the clean table.
9. Make sure that the script shows "printed-gap check failures: 0".
10. Run `scripts/check_data.py`. Make sure that the script shows "11/11 checks passed".
11. If a check fails, stop. Examine the data before you continue.

The file `requirements.txt` has the 9 packages that the code uses. Each package has a fixed version.
A test on 3 December 2026 used a new, empty environment. The installation from `requirements.txt` was correct. `scripts/sql_check.py` then showed 10 of 10 queries correct.

### Procedure: rebuild the 3D view

The repository has the finished 3D page. You need this procedure only to make the page again.

1. Get the third-party skill data-world-3d. The repository does not include it.
2. Put the skill in the folder `data-world-3d/data-world-3d/`.
3. Run `scripts/build_world_data.py`. The script writes `world/power_rows.csv`.
4. Run `scripts/build_world_page.py`. The script writes `world/power-3d.html` and a copy in `betadoc/`.
5. Open the page in a browser. Make sure that the panel "How to read this scene" is on the page.

CAUTION: Do not click a cookie choice for the owner on a website. The owner makes that choice.

### Procedure: the work cycle for each question

1. Write the question in one sentence.
2. Write the code in a new script.
3. Run the code and read the result.
4. Compare the result with a second source or a known fact.
5. Write the finding with one number.
6. Write one recommendation for one owner.

## 15. Tracking (phasedoc)

The phasedoc is the tracking page of the project at http://127.0.0.1:6804. Each task has an acceptance test. We mark a task as done only after its test runs and passes.

| Phase | Content | Done |
|---|---|---|
| P0 Setup and tracking | Cockpit and hub note | 2 of 2 |
| P1 Data acquisition | CEA PDFs, weather, source log | 3 of 3 |
| P2 Extraction and cleaning | Parse, names, shortage check, known facts | 4 of 4 |
| P3 Data quality | Automated checks, gaps and breaks | 2 of 2 |
| P4 Features | Weather features, weather effect | 2 of 2 |
| P5 Forecasting | Baseline, model, ranges, next summer | 4 of 4 |
| P6 Shortage analysis | Shortage by state, risk next summer, SQL layer, test of the watch list | 4 of 4 |
| P7 Presentation | Dashboard, guide, memo, 3D view, dashboard update, simple-language pages | 6 of 6 |
| P8 Publish and pitch | GitHub, pitch, betadoc site, publication | 2 of 4 |

Total: 29 of 31 tasks done (94%). Two tasks have only partial completion. The owner did not practise the pitch yet. The dashboard is not public.

## 16. Open tasks

1. Practise the 3-minute pitch. Make sure that it takes less than 3 minutes 30 seconds (owner).
2. The GitHub repository is public since 3 December 2026: https://github.com/devanshi-sys/power-demand-india.
3. Decide if the dashboard becomes public with a PIN (owner).

The full rebuild with `scripts/run_all.py` passed on 1 December 2026. All 12 checked numbers agree. The rebuild also makes the DuckDB database and runs the SQL check.

CAUTION: Close data files in Excel before you run the rebuild. Excel locks an open file, and the script cannot write it.

### Gap analysis and improvement plan

A gap analysis on 3 December 2026 compared the project with the needs of data jobs. It found 14 gaps.
The owner does the improvement work. Claude gives the steps and examines each result.

| Step | Gap | Why it is important | Status |
|---|---|---|---|
| 1 | Changes not in GitHub | The live site was newer than the repository | Done: commit `37ac3a6` |
| 2 | No fixed package versions | A new package version can stop the code | Done: `requirements.txt`, commit `6504cbd` |
| 3 | 3D build needs a skill that is not in the repository | A reader cannot make the 3D page again | Done: README note, commit `57bcd91` |
| 4 | No test of the watch-list rule on past summers | The rule is the main business result | Done: `scripts/backtest_watchlist.py` |
| 5 | Forecast ranges are too wide | 88.4% of values are in the 80% range | Open |
| 6 | Only one type of forecast model | Data science jobs expect a standard model for comparison | Open |
| 7 | No business cost of the gaps | Business analyst jobs expect business results | Open |
| 8 | No automatic tests on each change | Errors can go into the repository | Open |
| 9 | Repository and dashboard are private | Recruiters cannot see the work | Repository: done, public on 3 December 2026. Dashboard: open |
| 10 | No data on power plant capacity | The project cannot forecast real shortages | Open, large |
| 11 | Monthly data only | The data does not show the hour of the peak | Open, large |
| 12 | No monthly data update | The data stops at October 2026 | Open |
| 13 | No Power BI or Tableau version | Many analyst jobs ask for these tools | Open |
| 14 | Pitch not practised | The pitch is not ready for an interview | Owner |

Step 4 applies the watch-list rule as of October 2023, 2024 and 2025. It uses only the data from before each date. It then compares the result with the real shortfalls in the next April to June.

The test has 102 results for a state in a summer. 15 of them had a real shortfall. The watch list marked 40 and found 8 of the 15. Only 20.0% of its marks were correct. The rule "short in the last 3 years" found 13 of the 15. Thus a recent shortfall is the better warning sign. The sample is small.

## 17. Main terms (glossary)

### Power terms

| Term | Meaning |
|---|---|
| MW | Megawatt. A unit of electrical power. 1,000 MW is 1 GW. |
| Peak demand | The highest power that customers need in a period. |
| Peak met | The highest demand that the supply met in the same period. |
| Shortage | Peak demand minus peak met. A shortage means that some customers had no power. |
| CEA | Central Electricity Authority. A government body under the Ministry of Power. |
| Grid-India | The national grid operator. Its old name is POSOCO. |
| DISCOM | Distribution company. It sells electricity to homes and businesses. |
| DVC | Damodar Valley Corporation. A power utility in the east of India. |
| Region | A group of states, for example the Northern Region. |
| Financial year (FY) | April to March. |
| Load shedding | A planned cut of power when the supply is too small. |
| Shortfall | The same as shortage. Demand that the supply did not meet. |
| Record peak | The highest peak demand that a state met before. |
| Watch list | States that must meet a new record and had a recent shortfall. |

### Data and method terms

| Term | Meaning |
|---|---|
| PDF parsing | Reading tables from PDF files with a program. |
| Clean table | Data after the fixes, ready for analysis. |
| Entity | One row type in the table: a state, a region, the nation or a utility. |
| Structural break | A change in what a number means, for example when a state splits. |
| Mutation test | A deliberate error that shows that a check can fail. |
| Diversity | States reach their peaks at different times. Thus the national peak is less than the sum of the state peaks. |
| Parquet | A compact file format for tables. |
| Cooling degree days | How much hotter than 24 °C each day was, added for the month. It shows the need for cooling. |
| Heating degree days | How much colder than 18 °C each day was, added for the month. It shows the need for heating. |
| Correlation | A number from -1 to 1. It shows how closely two values go up and down together. |
| Rabi | The winter crop season in India. Farms use electric pumps to water these crops. |
| Seasonality | A pattern that comes back each year, for example high demand in May. |
| Trend | The long-term increase or decrease. |
| Baseline | A simple forecast. A good model must be better than the baseline. |
| Backtest | A test that forecasts past months with only earlier data, then compares with the real values. |
| MAPE | Mean absolute percentage error. The average forecast error in percent. |
| Prediction interval | A range that likely holds the real value, for example 80% or 95%. |
| Coverage | How often the real value was inside the range. |
| Conformal prediction | A method that makes ranges from the errors of past forecasts. |
| Horizon | How far ahead a forecast looks, for example 6 months. |
| Typical weather | The average weather for a month over many years. |
| Ablation | A test that removes one part of a model to see what that part adds. |
| Oracle | A test that uses information that is not available in practice. It shows the best possible result. |

### Tool terms

| Term | Meaning |
|---|---|
| Python, pandas | A programming language and its table library. |
| PyMuPDF | A Python library that reads PDF files. |
| Open-Meteo | A free weather data service. |
| PM2 | A process manager. It keeps the tracking page on after a restart. |
| Phasedoc | A tracking page with tasks, tests and a live status. |
| STE | Simplified Technical English. Short sentences and simple words. |
| Streamlit | A Python tool that makes web dashboards. |
| Betadoc | A public web page that tells the story of a project and links to the live demo. |
| SCQA | Situation, Complication, Question, Answer. A structure for a memo. |
| Reconcile | Compare the numbers in a document with the numbers in the data. |
| requirements.txt | A file with the list of packages and their versions. pip installs the packages from it. |
| Gap analysis | A comparison of the current state with the necessary state. It shows what is missing. |
| SQL | Structured Query Language. A language that gets and calculates data from tables. |
| DuckDB | A database in one file. It runs SQL on this computer, without a server. |
| View | A saved SQL query. You can use it as a table. |
| Window function | A SQL function that uses near rows, for example the value of the previous year (`LAG`). |

## 18. Limitations

- One city gives the weather for each state. Large states have many climates.
- The data is monthly. It does not show the exact hour of the peak.
- September 2015 has no data. The April 2021 data is not valid.
- Before June 2014, Andhra Pradesh includes Telangana.
- The summed Dadra and Daman values before June 2022 are an approximation.
- The data shows the demand that the grid saw. It does not show demand that was never connected.
- The forecast ranges are too wide. They contain the real value more often than the target.
- The 2027 forecast uses typical weather and one hot case. A real summer can be different.
