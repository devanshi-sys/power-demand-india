-- checks: backtest_metrics.csv  keys: horizon,weather
-- Forecast accuracy from the rolling backtest: MAPE, demand-weighted MAPE, and range coverage.
SELECT horizon,
       weather,
       count(*)                                                  AS n,
       round(100 * avg(abs(baseline / actual - 1)), 2)           AS mape_baseline,
       round(100 * avg(abs(model / actual - 1)), 2)              AS mape_model,
       round(100 * sum(abs(baseline - actual)) / sum(actual), 2) AS wmape_baseline,
       round(100 * sum(abs(model - actual)) / sum(actual), 2)    AS wmape_model,
       round(100 * avg(abs(model_no_weather / actual - 1)), 2)   AS mape_model_no_weather,
       round(100 * avg(baseline_in80::INT), 1)                   AS baseline_in80,
       round(100 * avg(baseline_in95::INT), 1)                   AS baseline_in95,
       round(100 * avg(model_in80::INT), 1)                      AS model_in80,
       round(100 * avg(model_in95::INT), 1)                      AS model_in95
FROM backtest_predictions
GROUP BY horizon, weather
ORDER BY horizon, weather;
