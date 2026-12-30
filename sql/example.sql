-- Each change applies to the value after the previous step.
WITH example(step, pct) AS (VALUES (1, 10), (2, -10))
SELECT 100 * product(1 + pct / 100.0) OVER (ORDER BY step) AS growth
FROM example ORDER BY step;
