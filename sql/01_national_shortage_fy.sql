-- checks: shortage_national_fy.csv  keys: fy
-- All-India peak shortage per financial year: how fast the national power gap closed.
SELECT fy,
       count(*)                                AS months,
       max(demand_mw)                          AS peak_demand_mw,
       max(shortage_mw)                        AS max_shortage_mw,
       round(avg(short_pct), 2)                AS avg_shortage_pct,
       count(*) FILTER (WHERE shortage_mw > 0) AS months_with_shortage
FROM valid_peak
WHERE entity = 'All India'
GROUP BY fy
ORDER BY fy;
