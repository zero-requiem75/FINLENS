# FINLENS 2.1 | Validation baseline

Merge this update into the existing Phase 1 root containing uv.lock. No dependency changes or downloads of market data are needed. Run in PowerShell from that root.

```powershell
uv run --locked python -I tools/phase2_1.py
```

The command inventories Git, runs synthetic checks, verifies Phase 1 and computes validation scores. PASS should show 5.0877 pp. Open reports/baseline_21/memo.html after PASS. The existing docs/FINLENS_Progress.md receives one entry. Send only reports/latest/RESULTS.zip after PASS or FAIL. A previous memo can remain after a failure. Use checks.json to identify the current run. If the report write itself fails, share the status line instead.

## Git review

Phase 1 reported no root repository on Windows. The 2.1 inventory reads local Git settings and tests 12 exclusions in a disposable directory. To run it separately use `uv run --locked python -I tools/git_readiness.py`. No credentials, names or URLs are exported. A remote count alone cannot confirm GitHub access. No network operation is performed by this check.

If Git reports not_detected and 12/12 exclusions match, a separate optional local checkpoint can start with `git init -b main`. If the repository already exists, keep it. If a parent repository, an inventory error, missing exclusions or flagged files appear, resolve those before staging. For an existing repository review history too. Ignore rules cannot remove previously committed files.

Suggested local review after initialization, with Phase 1 and 2.1 split into separate commits if desired. Review the diff before each commit. Keep the history honest about when the code was imported. Exclude generated reports and private inputs. Confirm author identity locally and check the HTML templates contain placeholders only.

```powershell
git status --short
git add -- .gitignore README.md pyproject.toml uv.lock src/analytics.txt src/audit.py src/check.py src/database.py src/eda.py src/explorer.html src/performance.html src/performance.py src/pipeline.py src/transform.py sql/audit.sql sql/eda.sql sql/example.sql sql/explore.sql sql/schema.sql sql/validate.sql tests/database_checks.py tests/performance_checks.py tools/phase1.py tools/private.ignore tools/README.template docs/Phase1_Operations.md docs/Database.md docs/Database_ER.svg
git diff --cached --stat
git diff --cached
```

Only after reviewing, use `git commit -m "Import verified FINLENS Phase 1 pipeline and portfolio analysis"`. The cleaner can use the local progress log in place of the legacy progress seed as described in the README. Then review the second group.

```powershell
git add -- src/baseline.py sql/baseline_21.sql tests/baseline_checks.py tools/git_readiness.py tools/phase2_1.py docs/Baseline_21.md
git diff --cached
```

After review use `git commit -m "Validate the five-session volatility baseline with purged annual splits"`. Keep GitHub separate until account access, history, contents and publication terms are reviewed.

## Reproducible protocol

1. Verify the Phase 1 Parquet and calendar fingerprints and all 14 SQL checks. Read only value-weighted decimal returns through 2019 for forecasting. Reuse performance.basket with equal monthly allocations drifting within each month. Check daily returns against independently compounded industry sleeves.
2. Use 5,031 sessions from 2000 through 2019, with 239 resets. Reserve 62 initial sessions so the first forecast has 63 observations, matching the later models. Drop five incomplete outcomes. There are 4,964 eligible origins. The forecast uses only the last five returns including today. The outcome uses the next five, excluding today. Both are sample standard deviations multiplied by √252 and 100. DuckDB independently checks dates and values.
3. Group by forecast year. Each January exclude the five prior origins whose labels were incomplete at the previous December close. An earlier validation outcome can cross into the next validation year, but cannot enter that January's history. No outcome enters 2020. The baseline has no fitted coefficients. Prior history determines the median trailing 21-session volatility used to classify conditions. Values equal to the median count as calm.
4. Average absolute forecast errors across dates. Take every fifth origin continuously across validation years for the sensitivity check. This removes shared target returns. It does not establish independent errors. Neither this result nor descriptive Phase 1 charts justify tuning on 2020–2025.

| Forecast year | Eligible history | Forecasts | MAE (pp) |
|---|---:|---:|---:|
| 2015 | 3,706 | 252 | 6.1865 |
| 2016 | 3,958 | 252 | 4.7782 |
| 2017 | 4,210 | 251 | 3.3231 |
| 2018 | 4,461 | 251 | 6.3331 |
| 2019 | 4,712 | 247 | 4.8099 |

Linux reference, 30 December 2026. Pooled MAE 5.0877 pp. Every fifth 4.9272 pp across 251 forecasts. Calm 4.3272 pp across 863, turbulent 6.7706 pp across 390. The baseline is a comparison for future models. No claim of predictive improvement. The 34 monthly discrepancies remain unresolved.

Standalone synthetic test with no market data required

```powershell
uv run --locked python -I tests/baseline_checks.py
```

The hand check uses five trailing percentage returns of 0, 0, 0, 0, 5 and five future returns of 1, 2, 3, 4, 5. Their sample variances are 5 and 2.5 in squared percentage points. Replacing future returns with zero must change the outcome while preserving the prediction.
