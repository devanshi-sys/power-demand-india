-- Shared views, created by scripts/build_db.py after the tables load.

-- Valid months only (the Apr-2021 CEA report is wrong at source), with financial year and shortage %.
-- FY2026 = Apr 2025 - Mar 2026.
CREATE OR REPLACE VIEW valid_peak AS
SELECT *,
       year(month) + CASE WHEN month(month) >= 4 THEN 1 ELSE 0 END AS fy,
       100.0 * shortage_mw / demand_mw                               AS short_pct
FROM peak_monthly
WHERE source_valid;

-- One row per state/UT per financial year, rounded like reports/data/shortage_state_fy.csv
-- (later windows average these rounded values, as scripts/shortage.py does).
CREATE OR REPLACE VIEW state_fy AS
SELECT entity,
       fy,
       max(demand_mw)                             AS peak_demand_mw,
       max(shortage_mw)                           AS max_shortage_mw,
       round(avg(short_pct), 2)                   AS avg_shortage_pct,
       count(*) FILTER (WHERE shortage_mw > 0)    AS months_with_shortage,
       count(*)                                   AS months
FROM valid_peak
WHERE entity_type = 'state_ut'
GROUP BY entity, fy;
