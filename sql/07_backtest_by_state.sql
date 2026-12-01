-- checks: backtest_by_state.csv  keys: horizon,weather,entity
-- Per-state accuracy with typical weather, and whether the model beats the growth baseline.
WITH m AS (
    SELECT horizon, weather, entity,
           count(*)                                                  AS n,
           round(100 * avg(abs(baseline / actual - 1)), 2)           AS mape_baseline,
           round(100 * avg(abs(model / actual - 1)), 2)              AS mape_model,
           round(100 * sum(abs(baseline - actual)) / sum(actual), 2) AS wmape_baseline,
           round(100 * sum(abs(model - actual)) / sum(actual), 2)    AS wmape_model,
           round(100 * avg(abs(model_no_weather / actual - 1)), 2)   AS mape_model_no_weather
    FROM backtest_predictions
    WHERE weather = 'typical'
    GROUP BY horizon, weather, entity
)
SELECT *, mape_model < mape_baseline AS model_wins
FROM m
ORDER BY horizon, entity;
