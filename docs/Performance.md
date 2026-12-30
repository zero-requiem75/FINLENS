# FINLENS 1.6 | Performance and recovery

From the FINLENS root in the VS Code PowerShell terminal run

```powershell
.\.venv\Scripts\python.exe -I .\src\performance.py
```

This uses your existing environment and database. No installation, network request, launcher or Windows policy change is required. Add --no-open to skip opening the report. The optional FINLENS.cmd menu uses option 7.

## Read the chart

The default comparison is HiTec, Utils and a constructed basket in 2020. Pick two industries or choose a preset. Hover anywhere in either chart to read both values at one session. Drag from one close to another to rebase at the first close. The next session supplies the first return. Double-click to undo the last date change or use Reset to restore the default comparison. From and To include trading dates within those limits. Select at least two sessions.

End labels describe the final close. A line ending near zero on the lower chart can still have experienced a substantial loss earlier. The table records the worst decline and recovery in the selected window. Dates without a trading session are skipped. The chart uses equal spacing per trading session. On long windows it retains the high, low and endpoints of each display column. The statistics and cursor use every observation.

## Definitions

- Start all series at 100 at the preceding close. For the first study date use a synthetic baseline. Compound each daily decimal return once. Total return is the final value divided by 100 minus one, shown in percent.
- Use the value-weighted daily series within each industry. Allocate ten units to each of the ten industries initially. Let positions drift, restoring equal weights at the last close of each month for the next trading session. The calendar-year 2020 calculation has 11 effective resets. No external market index, costs, taxes, leverage or currency conversion are used.
- Drawdown is value divided by the running high minus one. The deepest result uses the first worst trough and the most recent preceding matching peak. Recovery is the first subsequent close at or above that peak within the window. Count trading sessions after the trough. A dash indicates no drawdown or no known duration. Not by end means the window ended before a recovery was observed.
- Annualised volatility is the sample standard deviation of daily decimal returns times the square root of 252, expressed as a percentage. Lower volatility alone does not imply a smaller maximum drawdown.
- Rankings include ten industries and the basket. Results equal within 1e−9 percentage points share a rank. The comparison of smaller losses excludes ties.

## Reproduction and storage

src/performance.py rechecks the database, Parquet fingerprint and source calendar. Five synthetic checks cover drift and reset, tied peaks, a loss from baseline, sample volatility and an uninterrupted rise. A separate calculation averages cumulative industry growth factors within each month. DuckDB independently checks growth and volatility for each 2020 industry.

reports/performance_16/index.html embeds daily returns for offline recomputation. Keep this file and the data folder private. Use reports/performance_16/memo.html for the one-page interpretation. metrics.json contains the default and full-study summaries. Upload only reports/latest/RESULTS.zip, which excludes daily observations. Browser selections are temporary and do not change these fixed reports.

Source — Kenneth R. French Data Library, 10 Industry Portfolios (Daily), October 2026 vintage. The 34 previously identified industry-month gaps outside rounding bounds remain open. Daily data are used consistently. Historical results do not establish future performance.
