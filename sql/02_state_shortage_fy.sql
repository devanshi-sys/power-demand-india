-- checks: shortage_state_fy.csv  keys: entity,fy
-- Every state/UT per financial year (the shared state_fy view).
SELECT entity, fy, peak_demand_mw, max_shortage_mw, avg_shortage_pct, months_with_shortage, months
FROM state_fy
ORDER BY entity, fy;
