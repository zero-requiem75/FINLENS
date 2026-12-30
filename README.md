# FINLENS | Financial Market and Portfolio Risk Analytics with Explainable Machine Learning

Phase 1 delivers a reproducible data pipeline and private historical analysis of ten US industry portfolios. Forecasting and deployment are planned. The title and assessment dates await department confirmation.

## Existing FINLENS project

Use Python 3.12, uv and the project root. Keep the original data directory. The review needs no fresh market downloads. It reads the live database, then rebuilds from the three private source archives in temporary storage. Keep the laptop awake while it runs.

```powershell
uv run --locked python -I tools/phase1.py
```

Add `--check-only` to skip the housekeeping and log steps. Either mode replaces reports/latest/RESULTS.zip with aggregate checks and a status line. A failed stage leaves the live market data untouched. The versioned reports stay in their own folders.

| Task | Direct command |
|---|---|
| Environment and synthetic SQL test | `uv run --locked python -I src/check.py` |
| Source review using private originals in data/raw/inbox | `uv run --locked python -I src/audit.py --local` |
| Build clean Parquet | `uv run --locked python -I src/pipeline.py 1` |
| Verify Parquet | `uv run --locked python -I src/pipeline.py 2` |
| Build database | `uv run --locked python -I src/database.py 4` |
| Verify database | `uv run --locked python -I src/database.py 5` |
| Explore industries | `uv run --locked python -I src/eda.py` |
| Compare portfolios | `uv run --locked python -I src/performance.py` |
| Test database constraints in a disposable copy | `uv run --locked python -I tests/database_checks.py` |
| Synthetic portfolio tests | `uv run --locked python -I tests/performance_checks.py` |

Open reports/eda_15/index.html or reports/performance_16/index.html locally. The latter embeds all daily inputs. The earlier standalone audit writes to reports/audit_12. Use the latest ZIP only after running the intended milestone.

## Fresh checkout

1. Install uv. Use `uv sync --locked --inexact` to prepare the Python 3.12 environment. Windows configuration was originally tested with 3.12.7. Keep pyproject.toml and uv.lock together. src/analytics.txt is a compatibility input to the existing cleaner.
2. Create docs/FINLENS_Progress.md with a local heading if absent. The log and inputs remain private. Obtain permitted copies of 10_Industry_Portfolios_daily_CSV.zip, 10_Industry_Portfolios_CSV.zip and F-F_Research_Data_Factors_daily_CSV.zip from the [French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html). Keep their exact names in data/raw/inbox. The audit without --local can also fetch the provider's current release.
3. Run the table from top to bottom. Stop on FAIL or REVIEW. Only the verified October 2026 snapshot is accepted. A later vintage or different Parquet encoding requires explicit review, updated evidence and versioned references. Do not bypass fingerprint checks. A fresh clone without the matching private inputs cannot reproduce this frozen analysis.
4. Run the Phase 1 review. No public deployment or Git push is performed.

## Layout and evidence

- src and sql implement the pipeline. DuckDB stores six tables and three views. Use study_returns for the main panel. See docs/Database.md and docs/Database_ER.svg.
- data/raw retains source snapshots and data/processed holds the Parquet and database. Keep both local.
- reports contains private outputs and archived copies. docs/Phase1_Review.pdf summarises the findings. See docs/Phase1_Operations.md for the release checklist and next experiment.
- This project uses historical research returns. Daily and monthly comparisons disagree beyond rounding in 34 cases. No model performance, trading recommendation or general benefit of diversification is claimed.
