-- checks: ref:seasonal_profile  keys: entity,moy
-- Each state's average demand in each calendar month, as % above or below its own average month.
-- One row per state per month: the data behind the dashboard's season heatmap.
WITH by_moy AS (
    SELECT entity, month(month) AS moy, avg(demand_mw) AS avg_demand_mw
    FROM valid_peak
    WHERE entity_type = 'state_ut'
    GROUP BY entity, moy
)
SELECT entity,
       moy,
       round(avg_demand_mw, 1)                                                     AS avg_demand_mw,
       round(100 * (avg_demand_mw / avg(avg_demand_mw) OVER (PARTITION BY entity) - 1), 2) AS vs_avg_pct
FROM by_moy
ORDER BY entity, moy;
