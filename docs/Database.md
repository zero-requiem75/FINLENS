# FINLENS · 1.4 | Database guide and data dictionary

Choose 4 in FINLENS.cmd once. This builds data/processed/finlens.duckdb from the verified 1.3 Parquet file and checks the calendar against the original daily factor archive. The inputs must match the October 2026 reference. No downloads or added dependencies are required. Close any app using the database before rebuilding. The file is generated and a successful rebuild replaces it. Store your queries separately.

Option 5 verifies an existing database in read-only mode. The build already includes that check. Both options write reports/latest/RESULTS.zip. The last successful report and chart remain in reports/database_14. Keep the database and data folder private.

## Relationships

![Six-table database with daily_return as the central table](Database_ER.svg)

The short bar marks one parent and the fork marks many related rows. PK means primary key. Fields marked PK together identify a row. FK means foreign key, which requires an existing parent record. A session can appear 20 times in daily_return because each of ten industries has two weighting methods. Deleting the weighting field from the key would create collisions.

## Field dictionary

All fields are required. DATE is a calendar date, VARCHAR is text, DOUBLE stores a floating-point number, TIMESTAMPTZ represents an instant, and BIGINT is a whole number.

| Table | Column | SQL type | Meaning and rule |
|---|---|---|---|
| source_run | run_id | VARCHAR | Primary key. UTC identifier from the verified 1.2 source folder. One snapshot per build. |
| source_run | vintage | VARCHAR | Provider month in YYYYMM form. |
| source_run | parquet_sha256 | VARCHAR | Fingerprint of the exact 1.3 input file. |
| source_run | calendar_sha256 | VARCHAR | Fingerprint of the factor archive used to check dates. |
| source_run | built_utc | TIMESTAMPTZ | Build timestamp recorded in UTC. |
| trading_session | trade_date | DATE | Primary key. Session in the factor calendar, 2000–2025. |
| industry | code | VARCHAR | Primary key. One of ten source codes. |
| industry | label | VARCHAR | Unique short description. See sql/schema.sql for the mapping. |
| weighting | code | VARCHAR | Primary key. VW or EW for weighting companies within one industry. |
| weighting | label | VARCHAR | Unique weighting method name. |
| daily_return | trade_date | DATE | Key part 1, references trading_session.trade_date. |
| daily_return | industry | VARCHAR | Key part 2, references industry.code. |
| daily_return | weighting | VARCHAR | Key part 3, references weighting.code. |
| daily_return | return_pct | DOUBLE | Original percentage, finite and at least −100. Excludes −99.99 and −999 missing codes. |
| daily_return | return_decimal | DOUBLE | Percentage divided by 100. Conversion tolerance is 1e−10 percentage points. |
| daily_return | run_id | VARCHAR | References source_run.run_id. |
| quality_check | run_id | VARCHAR | Key part 1, references source_run.run_id. |
| quality_check | test_name | VARCHAR | Key part 2, one of the 14 tests in sql/validate.sql. |
| quality_check | violations | BIGINT | Zero indicates a pass. Counts can overlap across tests. Failed attempts are recorded in the latest ZIP. |

## Views and queries

A view is a named query. The two returns views share the columns trade_date, industry, label, return_pct and return_decimal. study_returns selects VW for the main study. reference_returns selects EW for comparison. annual_coverage counts sessions for each study_year, industry and weighting. Its 520 rows represent 26 years × 10 industries × 2 methods.

Read sql/explore.sql for three example queries. From PowerShell in the project root this example reads the saved database without modifying it.

```powershell
.\.venv\Scripts\python.exe -c "import duckdb; db=duckdb.connect('data/processed/finlens.duckdb',read_only=True); print(db.sql('SELECT industry, count(*) AS sessions FROM study_returns GROUP BY industry ORDER BY industry'))"
```

Expected output is ten industry codes with 6,539 sessions each. GROUP BY makes a separate group for each industry and count(*) counts rows within each group.

## Reproducibility and limits

The build loads a temporary candidate using a transaction. After closing it, the program opens it read-only and compares it with the input in both directions. Only then can it replace the active file. Temporary views named incoming and calendar_input are provided by src/database.py for sql/validate.sql. Run the checks through the launcher. The optional tests/database_checks.py script tests isolated copies, including a removed observation and a modified input. It requires the existing source snapshot and 1.3 report.

The matching factor calendar cannot rule out omissions shared by both provider files. The daily returns remain the main source. The 34 industry-month discrepancies outside rounding intervals remain open. No investment performance has been evaluated here.

[French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html) · [Industry definitions ZIP](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/Siccodes10.zip)
