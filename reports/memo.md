# Memo: where India's power supply must grow before summer 2027

**To:** State power planning team · **From:** Data Analytics · **Date:** 1 December 2026 · **Data:** CEA monthly Power Supply Position reports, Jan 2013 – Oct 2026; Open-Meteo weather

## The answer in 15 seconds

**Situation.** India nearly eliminated peak power shortages: the national average shortage fell from **4.96%** in FY2014 to **0.03%** in FY2025, while peak demand rose from 136 GW to 250 GW.

**Complication.** Demand keeps growing about 4% a year and follows the heat closely in most northern and eastern states. A few states still fell short recently, and they must serve a higher peak than ever before in summer 2027.

**Question.** Which states need the most attention before next summer, and how far ahead can we trust a forecast?

**Answer.** **Prioritise the 13 watch-list states, led by Uttar Pradesh (+2,144 MW above its record, +3,520 MW in a hot year), Haryana and Maharashtra.** Plan with ranges, not single numbers: our forecast is off by about 5.7% on average six months ahead.

## 1. Shortages are now rare, but concentrated

- National average shortage: 4.96% (FY2014) → 0.03% (FY2025 and FY2026).
- Uttar Pradesh: 11.8% average shortage in FY2014–16 → 0.18% in FY2024–26.
- The largest recent shortfalls (FY2024–26): Maharashtra 3,506 MW, Haryana 1,450 MW, Bihar 629 MW, Uttar Pradesh 620 MW.

## 2. Heat drives demand in most of the north and east

- In 20 states demand peaks in summer and follows the heat. In Delhi the correlation is 0.88, and each extra 100 cooling degree days goes with about 19% more demand.
- Rajasthan and Madhya Pradesh peak in December, which matches rabi-season irrigation pumping as much as cold weather; the data cannot separate the two.

## 3. A forecast you can plan with

- Tested on every month from Jan 2024 to Oct 2026 using only earlier data, 6 months ahead: average error **5.71%** versus **6.69%** for a simple baseline. Most of the gain comes from correcting the baseline's over-projected growth; weather adds a smaller part.
- 80% ranges contained the real value 88.4% of the time and 95% ranges 98.0%: the ranges are on the safe (wide) side.

## 4. Summer 2027: the watch list

20 states need a new record peak in summer 2027. That is normal growth, not a shortage forecast: the data contains no plans for new capacity. The **watch list** adds a second signal: a shortfall of at least 1% of peak in FY2024–26.

| State | Must serve above its record | Worst recent shortfall |
|---|---|---|
| Uttar Pradesh | +2,144 MW (+3,520 MW in a hot year) | 620 MW |
| Haryana | +763 MW (+1,800 MW hot) | 1,450 MW |
| Maharashtra | only in a hot year: +268 MW | 3,506 MW |
| Bihar, Jharkhand, Uttarakhand, Kerala, Chhattisgarh | +52 to +301 MW | 1–8% of peak |

## Implementation matrix

| # | Action | Owner | Expected impact | Key caveat | How we validate |
|---|---|---|---|---|---|
| 1 | Secure capacity or power purchases for the watch-list states, sized to the hot-year case | State utilities / DISCOMs | Fewer summer shortfalls in UP, Haryana, Maharashtra | No capacity data in this analysis | Compare monthly peak met with the forecast range from April 2027 |
| 2 | Plan with the 80% range, not the point forecast | Planning team | Fewer surprises | Ranges are on the wide side | Track coverage each month |
| 3 | Add heat-wave scenarios to summer planning in heat-led states | Grid / load dispatch | Earlier warning in hot years | Monthly data, one city per state | Re-run with daily data where available |
| 4 | Investigate winter peaks in Rajasthan and MP (irrigation vs heating) | Planning + agriculture departments | Better winter planning | Correlation only | Add pumping-hour data |

## Method and limits

CEA reports parsed from 165 monthly PDFs (Sep 2015 has no report; Apr 2021 is wrong at source and excluded), cleaned and guarded by 11 automated data-quality checks. Weather from one main city per state. Forecasts predict the change against the same month last year; ranges from split conformal prediction. Full code and data log: README.
