-- Independent window check. Input has exactly one row per verified session.
SELECT trade_date,
       stddev_samp(ret) OVER (ORDER BY trade_date ROWS BETWEEN 4 PRECEDING AND CURRENT ROW) * sqrt(252) * 100 AS prediction,
       stddev_samp(ret) OVER (ORDER BY trade_date ROWS BETWEEN 1 FOLLOWING AND 5 FOLLOWING) * sqrt(252) * 100 AS target,
       lead(trade_date, 5) OVER (ORDER BY trade_date) AS outcome_end
FROM daily_basket
QUALIFY row_number() OVER (ORDER BY trade_date) >= 63 AND outcome_end IS NOT NULL
ORDER BY trade_date
