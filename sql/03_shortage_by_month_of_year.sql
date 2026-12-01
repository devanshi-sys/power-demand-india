-- checks: shortage_by_month_of_year.csv  keys: moy
-- When in the year do states fall short? Share of all state shortage MW by calendar month.
WITH by_month AS (
    SELECT month(month)                            AS moy,
           sum(shortage_mw)                        AS total_shortage_mw,
           count(*) FILTER (WHERE shortage_mw > 0) AS state_months_with_shortage
    FROM valid_peak
    WHERE entity_type = 'state_ut'
    GROUP BY moy
)
SELECT moy,
       total_shortage_mw,
       state_months_with_shortage,
       round(100 * total_shortage_mw / sum(total_shortage_mw) OVER (), 1) AS share_of_all_shortage_pct
FROM by_month
ORDER BY moy;
