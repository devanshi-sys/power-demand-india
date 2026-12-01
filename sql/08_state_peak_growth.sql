-- checks: ref:state_peak_growth  keys: entity
-- Growth of each state's yearly peak demand: last full year (FY2026 vs FY2025, with LAG) and
-- 10-year compound growth (FY2016 -> FY2026), ranked fastest first.
WITH peaks AS (
    SELECT entity, fy, peak_demand_mw,
           lag(peak_demand_mw) OVER (PARTITION BY entity ORDER BY fy) AS prev_peak_mw
    FROM state_fy
    WHERE fy BETWEEN 2016 AND 2026
), growth AS (
    SELECT entity,
           max(peak_demand_mw) FILTER (WHERE fy = 2026)                                     AS peak_fy2026_mw,
           round(100 * max(peak_demand_mw / prev_peak_mw - 1) FILTER (WHERE fy = 2026), 2)  AS growth_fy2026_pct,
           round(100 * (pow(max(peak_demand_mw) FILTER (WHERE fy = 2026)
                            / max(peak_demand_mw) FILTER (WHERE fy = 2016), 1 / 10) - 1), 2) AS cagr_fy2016_26_pct
    FROM peaks
    GROUP BY entity
)
SELECT *, rank() OVER (ORDER BY cagr_fy2016_26_pct DESC) AS growth_rank
FROM growth
WHERE cagr_fy2016_26_pct IS NOT NULL
ORDER BY growth_rank;
