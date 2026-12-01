-- checks: shortage_top_states.csv  keys: entity
-- Each state's shortfall in FY2014-16 vs FY2024-26: who improved, who got worse.
WITH early AS (
    SELECT entity, max(max_shortage_mw) AS max_mw, avg(avg_shortage_pct) AS avg_pct
    FROM state_fy WHERE fy BETWEEN 2014 AND 2016 GROUP BY entity
), recent AS (
    SELECT entity, max(max_shortage_mw) AS max_mw, avg(avg_shortage_pct) AS avg_pct
    FROM state_fy WHERE fy BETWEEN 2024 AND 2026 GROUP BY entity
)
SELECT e.entity,
       e.max_mw            AS max_shortage_mw_fy14_16,
       round(e.avg_pct, 2) AS avg_shortage_pct_fy14_16,
       r.max_mw            AS max_shortage_mw_fy24_26,
       round(r.avg_pct, 2) AS avg_shortage_pct_fy24_26
FROM early e
LEFT JOIN recent r USING (entity)
ORDER BY max_shortage_mw_fy24_26 DESC NULLS LAST;
