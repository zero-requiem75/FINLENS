-- These examples read the saved database without modifying it.
SELECT test_name, violations FROM quality_check ORDER BY test_name;

-- Each industry should have 6,539 dates in the main view.
SELECT industry, label, count(*) AS sessions
FROM study_returns GROUP BY industry,label ORDER BY industry;

-- Compare session coverage in a single year, without mixing weighting methods.
SELECT industry, sessions FROM annual_coverage
WHERE study_year = 2020 AND weighting = 'VW' ORDER BY industry;
