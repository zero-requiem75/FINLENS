-- Each row reports a violation count. Incoming and calendar_input are temporary
-- views over the verified Parquet and the daily factor calendar, respectively.
WITH gaps AS (
 SELECT s.trade_date,i.code,w.code FROM trading_session s
 CROSS JOIN industry i CROSS JOIN weighting w
 EXCEPT SELECT trade_date,industry,weighting FROM daily_return
), stored AS (
 SELECT trade_date,industry,weighting,return_pct,return_decimal FROM daily_return
), source_diff AS (
 (SELECT * FROM stored EXCEPT ALL SELECT * FROM incoming)
 UNION ALL (SELECT * FROM incoming EXCEPT ALL SELECT * FROM stored)
), view_rows AS (
 SELECT trade_date,industry,'VW' AS weighting,return_pct,return_decimal FROM study_returns
 UNION ALL
 SELECT trade_date,industry,'EW',return_pct,return_decimal FROM reference_returns
), view_diff AS (
 (SELECT * FROM stored EXCEPT ALL SELECT * FROM view_rows)
 UNION ALL (SELECT * FROM view_rows EXCEPT ALL SELECT * FROM stored)
)
SELECT 'record_count' AS test_name,abs(count(*)-130780) AS violations FROM daily_return
UNION ALL SELECT 'duplicate_keys',count(*)-count(DISTINCT (trade_date,industry,weighting)) FROM daily_return
UNION ALL SELECT 'missing_combinations',count(*) FROM gaps
UNION ALL SELECT 'missing_sessions',count(*) FROM (SELECT * FROM calendar_input EXCEPT SELECT * FROM trading_session)
UNION ALL SELECT 'extra_sessions',count(*) FROM (SELECT * FROM trading_session EXCEPT SELECT * FROM calendar_input)
UNION ALL SELECT 'invalid_returns',count(*) FROM daily_return WHERE return_pct IS NULL OR return_decimal IS NULL
 OR NOT isfinite(return_pct) OR NOT isfinite(return_decimal) OR return_pct IN (-99.99,-999) OR return_pct < -100
UNION ALL SELECT 'unit_errors',count(*) FROM daily_return WHERE abs(return_pct-return_decimal*100)>1e-10
UNION ALL SELECT 'parquet_differences',count(*) FROM source_diff
UNION ALL SELECT 'view_differences',count(*) FROM view_diff
UNION ALL SELECT 'vw_size',abs(count(*)-65390) FROM study_returns
UNION ALL SELECT 'ew_size',abs(count(*)-65390) FROM reference_returns
UNION ALL SELECT 'dimension_sizes',abs((SELECT count(*) FROM industry)-10)+abs((SELECT count(*) FROM weighting)-2)
UNION ALL SELECT 'annual_coverage',count(*) FROM (
  (SELECT study_year,industry,weighting,sessions FROM annual_coverage)
  EXCEPT ALL
  (SELECT year(trade_date),i.code,w.code,count(*) FROM calendar_input CROSS JOIN industry i CROSS JOIN weighting w GROUP BY ALL)
)
UNION ALL SELECT 'annual_groups',abs(count(*)-520) FROM annual_coverage
ORDER BY 1;
