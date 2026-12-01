-- checks: risk_summer_2027.csv  keys: entity
-- Summer 2027: compare each state's forecast with the highest peak it has ever met.
-- Needing a new record is a warning sign, not a shortage forecast (there is no capacity data).
-- Watch list = needs a record (typical or hot year) AND worst FY2024-26 month fell short by >= 1% of peak.
WITH best AS (
    SELECT entity, max(met_mw) AS max_peak_met_mw
    FROM valid_peak WHERE entity_type = 'state_ut' GROUP BY entity
), typical AS (
    SELECT entity, max(forecast_mw) AS forecast_mw, max(hi80) AS hi80
    FROM forecast_summer_2027 WHERE scenario <> 'hot (90th pct)' GROUP BY entity
), hot AS (
    SELECT entity, max(forecast_mw) AS hot_forecast_mw
    FROM forecast_summer_2027 WHERE scenario = 'hot (90th pct)' GROUP BY entity
), worst AS (
    SELECT entity, max(max_shortage_mw) AS worst_shortage_fy24_26_mw
    FROM state_fy WHERE fy BETWEEN 2024 AND 2026 GROUP BY entity
), gaps AS (
    SELECT t.entity, t.forecast_mw, t.hi80, h.hot_forecast_mw, b.max_peak_met_mw,
           round(t.forecast_mw - b.max_peak_met_mw)     AS gap_typical_mw,
           round(h.hot_forecast_mw - b.max_peak_met_mw) AS gap_hot_mw,
           round(t.hi80 - b.max_peak_met_mw)            AS gap_upper80_mw
    FROM typical t
    LEFT JOIN hot  h USING (entity)
    LEFT JOIN best b USING (entity)
)
SELECT g.*,
       CASE WHEN gap_typical_mw > 0 THEN 'needs new record'
            WHEN gap_hot_mw     > 0 THEN 'needs record in a hot year'
            WHEN gap_upper80_mw > 0 THEN 'within upper range'
            ELSE 'below record' END                                     AS risk,
       w.worst_shortage_fy24_26_mw,
       round(100 * w.worst_shortage_fy24_26_mw / g.max_peak_met_mw, 2) AS worst_shortage_pct_of_peak,
       coalesce(risk IN ('needs new record', 'needs record in a hot year')
                AND worst_shortage_pct_of_peak >= 1, false)             AS watch_list
FROM gaps g
LEFT JOIN worst w USING (entity)
ORDER BY watch_list DESC, gap_typical_mw DESC;
