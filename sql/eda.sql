-- Compare these independently with pandas results. Units are percentage points.
WITH quartiles AS (
 SELECT industry, quantile_cont(return_pct,0.25) AS q1, quantile_cont(return_pct,0.75) AS q3
 FROM study_returns GROUP BY industry
)
SELECT industry, count(*) AS sessions, avg(return_pct) AS mean_pct,
 median(return_pct) AS median_pct, stddev_samp(return_pct) AS sd_pct,
 min(return_pct) AS min_pct, max(return_pct) AS max_pct,
 count(*) FILTER(WHERE abs(return_pct)>=5) AS large_moves,
 count(*) FILTER(WHERE return_pct<q1-1.5*(q3-q1) OR return_pct>q3+1.5*(q3-q1)) AS iqr_flags
FROM study_returns JOIN quartiles USING(industry)
GROUP BY industry ORDER BY industry;

-- Compound the daily observations for each calendar year.
SELECT year(trade_date) AS yr, industry, 100*(product(1+return_decimal ORDER BY trade_date)-1) AS gain
FROM study_returns GROUP BY yr,industry ORDER BY yr,industry;

-- Same-date, pairwise Pearson correlations. Exclude self-pairs and duplicates.
SELECT a.industry,b.industry,corr(a.return_pct,b.return_pct)
FROM study_returns a JOIN study_returns b USING(trade_date)
WHERE a.industry<b.industry GROUP BY a.industry,b.industry;
