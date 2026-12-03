# 3-minute pitch: Will each Indian state have enough power next summer?

About 440 words: 3 minutes at a calm 145 words per minute. Times in brackets are targets, not script.
Every number below comes from `reports/data/*.csv` (checked with `scripts/run_all.py --check-only --memo reports/pitch.md`).

---

**[0:00] Hook.**
In May 2026, India's peak power demand reached a record 270,832 megawatts, about twice its peak in 2013-14.
Every state has to plan for its summer peak months ahead. So the question I asked was simple: will each Indian state have enough power next summer?

**[0:20] The data.**
The answer is hidden in PDFs. Every month, the Central Electricity Authority publishes each state's peak demand
and how much of it was met. I parsed 165 of those reports, January 2013 to October 2026, into one clean table
of 35 states and union territories, and added daily weather for every state.

**[0:45] Making the data trustworthy.**
Before any model, the data had to earn trust. Eleven automated checks run on every rebuild, and I proved they
work by breaking the data on purpose: all 11 deliberate errors were caught. My national totals match the
officially reported records, 243,271 MW in September 2023 and 249,856 MW in May 2024. And when the April 2021
report turned out to be wrong at the source, I excluded it instead of patching it.

**[1:10] Finding one.**
India has largely closed its power gap. The national peak shortage fell from 4.96% in FY2014 to 0.03% in FY2025.

**[1:20] The forecast.**
But demand keeps climbing, so the question moves to next summer. I forecast every state six months ahead and
tested it the fair way: a rolling backtest that only uses typical weather, because nobody knows next summer's
weather in advance. The model's average error is 5.71% versus 6.69% for a simple growth baseline, and it wins
in 29 of 34 states. Weather really matters: in Delhi, the monthly demand pattern follows heat with a
correlation of 0.88.

**[1:55] Being honest about uncertainty.**
I also show where it falls short. My 80% ranges contain the real outcome 88.4% of the time, and my 95% ranges
98.0%. So the ranges are too wide, and the dashboard says so.

**[2:10] The decision.**
What a planner can act on is a watch list. 20 states need a new record peak next summer just to meet a typical
forecast. The watch list has 13 states: they need a record, in a typical or a hot summer, and they already fell
short by at least 1% of peak in the last three years. Uttar Pradesh needs 2,144 MW above its record, and
3,520 MW in a hot year. Haryana needs 763 MW above its record.

**[2:35] What I delivered.**
A dashboard with six pages, a one-page memo, a project guide, and a public 3D view. One command rebuilds
everything from the raw PDFs and checks that the 12 headline numbers in the memo and README still match the data.

**[2:50] Close.**
Real government data, a forecast that beats the baseline, uncertainty stated honestly, and a short list of
states to watch. I'd be happy to show you the dashboard.

---

## If they ask

- **Why not predict shortages directly?** There is no public state-level capacity data, so "needs a new record"
  is a warning sign, not a shortage forecast.
- **Why typical weather in the backtest?** With the real weather the error is 5.61%, but that weather is not known
  in advance. Without weather it is 5.87%, so weather adds a real, small gain.
- **What would you do next?** Calibrate the ranges (they are too wide), and add capacity data if it becomes available.
