-- checks: ref:seasonal_peak_month  keys: entity
-- Which calendar month is each state's typical peak (highest average demand), and how far
-- above its average month that peak month sits. Separates summer-peak from winter-peak states.
WITH by_moy AS (
    SELECT entity, month(month) AS moy, avg(demand_mw) AS avg_demand_mw
    FROM valid_peak
    WHERE entity_type = 'state_ut'
    GROUP BY entity, moy
)
SELECT entity,
       arg_max(moy, avg_demand_mw)                                   AS peak_moy,
       round(100 * (max(avg_demand_mw) / avg(avg_demand_mw) - 1), 2) AS peak_above_avg_pct
FROM by_moy
GROUP BY entity
ORDER BY peak_above_avg_pct DESC;
