# FINLENS · 1.3 | Clean daily returns

Run FINLENS.cmd from the existing project. Option 1 builds, 2 verifies the saved file and 3 checks the Python and SQL setup. Each selection replaces reports/latest/RESULTS.zip. Send it after option 1. The first build installs packages into the existing environment. Market data stays local.

## Output

DuckDB writes data/processed/industry_daily.parquet using Zstandard compression. The primary key is (trade_date, industry, weighting). For main analysis filter weighting = 'VW'. Never add the two methods together.

| Field | Type | Meaning |
|---|---|---|
| trade_date | DATE | US trading session between 3 January 2000 and 31 December 2025 |
| industry | VARCHAR | French portfolio code, one of NoDur, Durbl, Manuf, Enrgy, HiTec, Telcm, Shops, Hlth, Utils or Other |
| weighting | VARCHAR | VW gives larger firms more weight. EW weights firms equally within the industry. Neither represents the future ten-industry basket. |
| return_pct | DOUBLE | Source percentage. A synthetic 1.25 means 1.25%. |
| return_decimal | DOUBLE | Source percentage divided by 100 once. The example becomes 0.0125. |

## Reproduce and inspect

The audit pointer selects the verified private snapshot. Three SHA-256 fingerprints must match the October 2026 reference and the local manifest. If verification fails, leave raw files alone and share the diagnostics. The two daily industry blocks supply all observations. Factor dates check coverage. The monthly archive is checked for identity only.

In src/transform.py, melt turns columns into rows. Pivot reverses the operation so the original values can be checked by date and industry. DuckDB reads the candidate back from disk. EXCEPT ALL in both directions checks for changed, extra and missing records including duplicates. Only a passing candidate replaces the active file. No dates are interpolated. Sentinel values and malformed rows stop the build.

## Housekeeping

Matched old launchers, audit instructions, numbered progress copies and recognised upload ZIPs move to reports/archive/pre_13. Restore an old launcher to the project root before using it. The old setup and audit scripts remain available. Unrecognised files stay in place. The working log is docs/FINLENS_Progress.md. Reports for the last successful clean run are in reports/cleaning_13. A failed run replaces only the upload diagnostics. Avoid simultaneous runs.

Source: Kenneth R. French Data Library, 10 Industry Portfolios (Daily) and daily Fama/French factors. Keep raw and processed data private. The original audit found 34 gaps exceeding the rounding intervals. Use the daily series consistently.
