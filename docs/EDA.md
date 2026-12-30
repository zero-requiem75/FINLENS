# FINLENS · 1.5 | Industry exploration

Run FINLENS.cmd option 6 from the existing project. The launcher opens reports/eda_15/index.html in your default browser after success. The report works offline. If the browser blocks automatic opening, open the file directly. The one-page memo is in reports/eda_15/memo.html. Only send reports/latest/RESULTS.zip. Keep all CSV files and the database private.

## Reading the report

- Daily distributions — select a portfolio. Histogram axes stay fixed so the shapes are comparable. The two outer bins pool the tails. Standard deviation uses the sample formula.
- Annual returns — select a year or click a year in the heatmap. Bars are rescaled to that year. Each result compounds daily returns and excludes trading costs. The 34 cases outside the monthly rounding intervals are still open.
- Correlations — choose a cell to see the two industries and their Pearson correlation. The 45 distinct pairs use common trading sessions. A correlation describes a linear association over this period.
- Extreme moves — one screen counts gains or losses of at least 5%. The second flags observations below Q1 − 1.5 × IQR or above Q3 + 1.5 × IQR. IQR is the difference between the 75th and 25th percentiles. A flagged return can be genuine. Both screens retain every row. Avoid adding their counts together because they overlap.

## Implementation

src/eda.py rechecks the original calendar, Parquet fingerprint and saved DuckDB database before analysis. pandas pivot aligns every industry by trading date. SQL GROUP BY produces one summary per industry. A self-join on trade_date pairs industries, and the code ordering excludes duplicate and self-pairs. The three independent SQL queries in sql/eda.sql check the Python calculations. Each histogram must contain all 6,539 days.

The main view contains 65,390 VW rows. Full-sample distributions, flags and rankings are retrospective. Never feed these statistics into forecasts or select models based on held-out years. Future training transformations must be fitted on training data only.

## Local evidence

summary.csv contains one row per industry. annual.csv holds compounded calendar returns. correlations.csv is the full matrix. broad_days.csv lists dates with five or more industries meeting the 5% screen. flagged_observations.csv retains dates and both flag indicators for local investigation. Do not upload these files. The upload bundle uses only summary statistics, the memo, diagnostic checks and a short status line. The next successful run refreshes the same folder.

Source — Kenneth R. French Data Library, daily 10 Industry Portfolios, October 2026 vintage. Recheck usage terms before public release.
