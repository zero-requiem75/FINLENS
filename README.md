# FINLENS

**Portfolio risk analytics and five-session volatility forecasting** · Python 3.12 · DuckDB · pandas · NumPy

How much protection did diversification offer during a market shock? When did a simple risk forecast miss by the most? FINLENS investigates both questions using ten US industry portfolios across **6,539 trading sessions from 2000 to 2025**.

[Portfolio findings (PDF)](docs/Phase1_Review.pdf) · [Forecast methodology](docs/Baseline_21.md) · [Database diagram](docs/Database_ER.svg) · [Run the tests](#run-the-tests)

## When was risk hardest to forecast?

At each close, the baseline uses volatility over the last five trading sessions to estimate volatility over the next five. Across **1,253 validation forecasts**, the average absolute miss was **5.09 percentage points** of annualised volatility.

![Validation MAE in percentage points by forecast year. 2015 6.19, 2016 4.78, 2017 3.32, 2018 6.33 and 2019 4.81.](docs/baseline-validation.svg)

The average miss was **2.44 percentage points larger in turbulent conditions**. The classification used information available at the forecast date. Each January, the threshold was set to the median trailing 21-session volatility of eligible training rows. Forecasts above it were classified as turbulent.

| Validation sample | Forecasts | Mean absolute error |
|---|---:|---:|
| Calm | 863 | 4.33 pp |
| Turbulent | 390 | 6.77 pp |
| All forecasts | 1,253 | 5.09 pp |
| Every fifth forecast, as a sensitivity check | 251 | 4.93 pp |

Adjacent forecasts share four future returns. Sampling every fifth date removes that overlap, although errors may still be correlated. The five-session outcome is noisy and says nothing about the direction of returns.

## Did diversification soften the 2020 decline?

The basket lost less from peak to trough than five of the ten individual industries. The choice of comparison mattered. Its maximum drawdown was 1.64 percentage points shallower than utilities and 5.75 points deeper than technology.

| Holding | 2020 return | Worst drawdown | Recovery within 2020 |
|---|---:|---:|---|
| Technology | +45.43% | −30.78% | 8 June |
| Ten-industry basket | +22.61% | −36.53% | 17 August |
| Utilities | −3.29% | −38.17% | Unrecovered at year-end |

All three started at 100 at the final close of 2019. Each industry uses value-weighted returns. The basket resets to 10% per industry monthly and lets weights drift between resets. Calculations exclude fees, taxes, leverage and currency conversion. [See the growth and drawdown charts](docs/Phase1_Review.pdf).

## From source files to evidence

| Stage | What the code verifies |
|---|---|
| [Source audit](src/audit.py) | Checks archive fingerprints, units, missing codes and dates against the provider’s factor calendar. |
| [Transformation](src/transform.py) | Reshapes returns and verifies the saved Parquet data against the source. |
| [DuckDB validation](sql/validate.sql) | Runs 14 checks across 130,780 observations. The study uses 65,390 value-weighted rows and keeps the equal-weighted reference separate. |
| [Exploration](src/eda.py) and [portfolio analysis](src/performance.py) | Compares industries on common dates, calculates 45 pairwise correlations and checks monthly rebalancing independently. |
| [Forecast baseline](src/baseline.py) | Compares pandas results with [DuckDB window calculations](sql/baseline_21.sql) for forecast dates, predictions and outcomes. |

**Data limitation.** Of 3,120 industry-month comparisons, 34 daily compounds differed from published monthly returns beyond the assumed rounding bounds. The cause remains unresolved. FINLENS uses the daily series consistently and retains all valid observations. The calendar check uses the same provider, so shared omissions could go undetected.

## Forecast protocol and project status

- **Completed through milestone 2.1.** The continuous basket starts in 2000. The predictor uses sessions *t−4* through *t* and the outcome uses *t+1* through *t+5*. Both use sample standard deviation × √252 × 100.
- **Validation.** Start with 2000–2014 history and expand annually through 2015–2019. Exclude the five training origins whose outcomes cross each January cutoff. Require 63 sessions of history to keep the forecast dates comparable with future models. No validation outcome reaches 2020.
- **Next experiment.** Compare linear regression using trailing 5-, 21- and 63-session volatility against the same baseline. XGBoost and model explanations are planned. No trained model has yet demonstrated an improvement.
- **Final evaluation.** Freeze model choices before annual scoring on 2020–2025. Those years have already appeared in descriptive analysis. Forecast evaluation on them remains pending.

## Run the tests

With [uv](https://docs.astral.sh/uv/) installed, run these synthetic checks without downloading market data. The first run may download Python and the locked dependencies.

```sh
git clone https://github.com/zero-requiem75/FINLENS.git
cd FINLENS
uv run --locked python -I tests/performance_checks.py
uv run --locked python -I tests/baseline_checks.py
```

Look for `Performance tests passed.` and `Baseline tests passed.` The tests check portfolio arithmetic, calendar gaps, year boundaries and whether changing future observations alters an earlier prediction. Reproducing the historical scores requires the matching private snapshot.

<details>
<summary>Reproduce the historical analysis with authorised local data</summary>

### Existing installation

With the verified Phase 1 database, original archives, cleaning report and local progress log in place, run from the project root.

```sh
uv run --locked python -I tools/phase2_1.py
```

The validation memo is written to `reports/baseline_21/memo.html`. Each milestone run replaces `reports/latest/RESULTS.zip`. Check the milestone and status before using its results. The optional Phase 1 replay below also replaces this ZIP.

### Fresh setup

1. Run `uv sync --locked --inexact`. Create `docs/FINLENS_Progress.md` with a local heading if absent. Keep the progress log private.
2. Obtain permitted copies of the October 2026 archives from the [Kenneth R. French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html). Place `10_Industry_Portfolios_daily_CSV.zip`, `10_Industry_Portfolios_CSV.zip` and `F-F_Research_Data_Factors_daily_CSV.zip` in `data/raw/inbox/`.
3. Run the following commands in order. Stop on FAIL or REVIEW. A newer source vintage or changed Parquet fingerprint requires review before use.

| Task | Command |
|---|---|
| Check the environment | `uv run --locked python -I src/check.py` |
| Audit local archives | `uv run --locked python -I src/audit.py --local` |
| Build Parquet | `uv run --locked python -I src/pipeline.py 1` |
| Verify Parquet | `uv run --locked python -I src/pipeline.py 2` |
| Build DuckDB | `uv run --locked python -I src/database.py 4` |
| Verify DuckDB | `uv run --locked python -I src/database.py 5` |
| Test constraints in a disposable copy | `uv run --locked python -I tests/database_checks.py` |
| Explore industries | `uv run --locked python -I src/eda.py` |
| Compare holdings | `uv run --locked python -I src/performance.py` |
| Replay Phase 1 without housekeeping | `uv run --locked python -I tools/phase1.py --check-only` |
| Run baseline validation | `uv run --locked python -I tools/phase2_1.py` |

Open `reports/eda_15/index.html` and `reports/performance_16/index.html` locally. The performance explorer embeds daily observations. Keep these files, the database, source archives and generated reports out of Git.

</details>

## Data and scope

FINLENS uses the [Kenneth R. French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html), 10 Industry Portfolios and Fama/French daily factors, October 2026 vintage. The provider permits academic-style summary statistics and figures and prohibits redistribution of the underlying data. The repository contains code, synthetic checks and summary findings.

Individual B.Tech Computer Science and Engineering project in data analytics. Historical results are for educational use.
