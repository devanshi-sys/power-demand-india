# Will India have enough electricity next summer?

## The question

Every state in India must have enough electricity at its **busiest moment**, the "rush hour" of power use.
A road must be wide enough for rush hour, not for an average day. The power
grid is the same: if the busiest moment needs more power than the grid can deliver, people get power cuts.
So I asked: **will each state have enough power at its busiest moment next summer (2027)?**

## What I used

- **165 monthly government reports** (Central Electricity Authority, January 2013 to October 2026). For every
  state they show how much power was needed at the busiest moment, and how much was actually delivered.
- **Daily weather** for each state, because hot weather means more air conditioners and fans.

I wrote programs that read every PDF table, clean it and check it: my totals for India match the official
records of 2023 and 2024. One report (April 2021) was wrong at the source, so I left it out instead of guessing.

## What I found

1. **India needs about twice as much power as before.** At its busiest moment the country needed 135.9 GW in
   2013-14, and a record 270.8 GW in May 2026 (1 GW = 1,000 MW).
2. **Power cuts at busy times have almost disappeared.** In 2013-14, about 5 in every 100 units of power needed at
   peak times were not delivered. In 2024-25, it was about 3 in every 10,000.
3. **Heat matters, but not everywhere.** In Delhi, hotter months clearly need more power (a link strength of 0.88,
   where 1 is a perfect link). Punjab needs 39% more power in July than in a normal month. Some hill states
   need the most power in winter instead.
4. **Some states grow very fast.** Telangana's need at its busiest moment grew by about 10.5% every year since
   2015-16, about twice as fast as India as a whole.

## The forecast, and how I know it works

I built a forecast for every state, then **tested it on 2024 to 2026 as if I did not know the answer**. Six
months ahead, it was off by 5.7% on average. A simple guess (last year plus the usual growth) was off by 6.7%.
My forecast did better in 29 of 34 states. I also give a likely range for each forecast, and I say openly that
these ranges are a little too wide.

## States to watch in summer 2027

**13 states** are on my watch list. Next summer they are expected to need more power than they have ever been
supplied, **and** they already ran short in the last three years. The biggest is **Uttar Pradesh**: it may need
2,144 MW more than its record (3,520 MW if the summer is very hot).

**What this cannot tell you:** the reports do not show new power plants. So "needs more power than ever" is a
warning sign for planners, not a prediction of power cuts.

**See it yourself:** project page https://power-demand-betadoc.vercel.app and the 3D view (click the turbines and
trucks) https://power-demand-betadoc.vercel.app/power-3d.html
