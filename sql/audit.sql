-- Every session needs 10 industries in each weighting scheme.
-- Each (session, industry, weighting) must occur once.
SELECT count(*), count(DISTINCT (session_id, industry, weighting)),
       count(DISTINCT session_id),
       count(*) FILTER (WHERE pct IS NULL OR NOT isfinite(pct)
          OR pct IN (-99.99, -999) OR pct < -100
          OR abs(decimal_return * 100 - pct) > 1e-10)
FROM observations;
