# Phase 1 | Review and handoff

## What the review changes

The review uses the Python interpreter selected by uv. It checks installed direct dependencies against both project metadata and the existing cleaning pins. It verifies the live Parquet fingerprint, factor calendar and database through a read-only connection. It then copies three private source ZIPs and the analysis code to local temporary storage. A fresh audit, cleaning, database build, constraint tests, exploration, portfolio tests and performance comparison run there. The test deliberately damages a temporary source and checks that the last good table survives. Temporary files are removed after the run.

A successful normal run archives only the originally shipped setup_local.py and requirements.txt when unchanged and the old START.cmd is absent. A matching old README is backed up before replacement. Edited instructions are retained. The reference guide is always available in tools/README.template. An existing .gitignore is extended with local exclusions. Any original is backed up first. Backups are under reports/archive/pre_17. To undo housekeeping, restore the relevant original files from there. Keep src/analytics.txt because the cleaning code reads it. Leave the optional launcher, uv configuration and .venv intact.

The run appends the local milestone record once, updates reports/phase1/checks.json and replaces reports/latest/RESULTS.zip. The upload contains checks.json and run.txt only. A run with --check-only skips housekeeping and log changes. Git inventory is informational. Missing Git does not invalidate calculations. No repository is created or published by the review.

## Git preparation

The ignore rules cover raw and processed inputs, generated reports, private progress, environments, keys, ZIPs and local editor settings. Files already tracked remain tracked. The path inventory does not certify the absence of secrets or scan commit history. Before publishing, inspect staged contents, earlier commits and provider terms. Keep the repo private during review.

Optional local steps after review, if starting a new repository and Git is installed:

```powershell
git init -b main
git check-ignore -v data/raw/example.zip reports/performance_16/index.html .venv/pyvenv.cfg
git status --short
git add -- .gitignore README.md pyproject.toml uv.lock src sql tests tools docs/Phase1_Operations.md docs/Database.md docs/Database_ER.svg
git diff --cached --stat
git diff --cached
```

Review any additional files in those directories first. Do not stage data, reports, personal paths, raw source archives, populated charts, credentials or local notes. No automatic commit, remote or upload is included.

## Blueprint review

| Original question | Evidence | Remaining boundary |
|---|---|---|
| Can we trust the data? | Source hashes, missing codes, aligned calendars, 14 SQL checks, independent reconstruction | Same-provider calendar and 34 unexplained monthly gaps |
| How do industries differ? | 260 annual returns, 45 distinct correlations, daily distributions, extremes and rankings | Full-period findings remain descriptive |
| Did diversification reduce losses? | Matched-date comparisons for 2020 and 2000–2025 with monthly resets | Costs excluded and no causal inference |
| When are risk estimates least reliable? | Design specified only | Baseline, model evaluation and explanations are pending |

The local comparison tool includes 2008 and 2020 presets. Dedicated 2008 and February–April 2020 stress reports with recovery tracked through 2025 remain open. The current recovery measure ends at the chosen window. An interactive HTML prototype exists. React, FastAPI, public-release filtering, deployment, three-person user testing, simulations and model work remain open.

## Recommended Phase 2 sequence

1. Construct one continuous ten-industry basket with monthly resets from the frozen daily panel. At the close of day t, use only data up to t. Predict annualised sample volatility of returns t+1 to t+5 in percent. A hand-checkable fixture must confirm five future returns, exclusion of t and no accidental alignment across gaps.
2. Establish the trailing five-session baseline. Use 2000–2014 as initial history and expanding annual validation for 2015–2019. Purge training labels that cross a boundary. Exclude incomplete histories and future windows. Report valid row counts, annual MAE in percentage points and a non-overlapping sensitivity check.
3. Compare linear regression and a small XGBoost model using 5-, 21- and 63-session trailing volatility. Freeze features, tuning, refit dates and the calm/turbulent threshold rule before scoring 2020–2025. Refit annually using completed labels. Separate descriptive EDA from training. The later years have been seen in descriptive charts and cannot be called wholly unseen. Avoid using those findings to choose models.
4. Analyse errors and SHAP contributions after testing. Accept a winning baseline. Keep simulated observations outside training. Treat this sequence as a proposal pending the review.

## Academic record

Maintain genuine dates, software versions, inputs, tests and deviations. The student should be able to explain the composite key, how the monthly rounding bounds work, why portfolios drift and how a five-session label could leak across years. Keep the two-paper guide in the Phase 0 blueprint. Department title approval, current rubric, assessment dates and AI disclosure rules are unconfirmed. Record AI assistance accurately under the applicable college rules.
