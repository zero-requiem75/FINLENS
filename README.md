# FINLENS

**Portfolio risk analytics and five-session volatility forecasting** · Python 3.12 · DuckDB · pandas · NumPy · scikit-learn · XGBoost

How much protection did diversification offer during a market shock? When did a simple risk forecast miss by the most? FINLENS investigates both questions using ten US industry portfolios across **6,539 trading sessions from 2000 to 2025**.

[Forecast review (PDF)](docs/FINLENS_Phase2_Review.pdf) · [Portfolio findings (PDF)](docs/Phase1_Review.pdf) · [Forecast methodology](docs/Final_24.md) · [Database diagram](docs/Database_ER.svg) · [Run the tests](#run-the-tests)

## Did trained models improve on recent volatility?

**Linear regression reduced mean absolute error by 14.58%** relative to the five-session baseline across 1,503 forecast dates in 2020–2025. XGBoost reduced it by 14.32%. The two trained models were too close to distinguish reliably.

![Annual forecast errors. Linear regression led in 2020 and 2025. XGBoost led in 2021 through 2024.](docs/final-comparison.svg)

Mean absolute error in annualised percentage points. Lower is better.

| Forecast origins | Count | Baseline | Linear | XGBoost |
|---|---:|---:|---:|---:|
| 2020–2025 pooled | 1,503 | 7.136 | **6.096** | 6.115 |
| Calm | 698 | 5.035 | 4.147 | **4.020** |
| Turbulent | 805 | 8.958 | **7.786** | 7.930 |
| Every fifth date | 301 | 7.434 | 6.134 | **6.090** |
| Feb–Apr 2020 | 62 | **21.664** | 23.057 | 25.801 |
| 2021–2025 | 1,250 | 6.121 | 5.115 | **5.014** |

The baseline beat both trained models during February–April 2020. Even the lowest average miss in this window exceeded 21 points. That matters for anyone relying on a risk estimate during a shock.

The approximate 95% interval for XGBoost error minus regression error ran from −0.19 to +0.29 points. The ranking also reversed when using every fifth forecast to remove overlap. We retain linear regression as the simpler reference model selected during validation. [See the yearly scores, uncertainty checks and limitations](docs/Final_24.md).

## What moved the forecasts?

The 21-session volatility input had the largest average absolute contribution in both models. Linear regression measures each effect relative to the training mean. XGBoost uses native TreeSHAP. These effects explain how the models arrived at a forecast. They cannot establish why markets moved.

![Mean absolute contribution in percentage points by window and model](docs/contributions.svg)

**Average accuracy hid large misses.** Both trained models had their worst miss on 11 March 2020. Across February–April, each underestimated volatility on 29 of 62 dates. The size of those misses outweighed the more frequent overestimates. [Read the error analysis and explanation checks](docs/Explain_25.md).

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

- **Completed through milestone 2.5.** The continuous basket starts in 2000. The baseline uses sessions *t−4* through *t* and the outcome uses *t+1* through *t+5*. Both use sample standard deviation × √252 × 100.
- **Validation.** Start with 2000–2014 history and expand annually through 2015–2019. Exclude the five training origins whose outcomes cross each January cutoff. Require 63 sessions of history to keep the forecast dates comparable with future models. No validation outcome reaches 2020.
- **Model comparison.** [Linear regression](docs/Linear_22.md) and [XGBoost](docs/Final_24.md) use trailing 5-, 21- and 63-session volatility. The initial tree configuration was fixed. Later choices used only earlier completed validation outcomes.
- **Final evaluation.** [The frozen protocol](protocols/final_24.json) uses annual refits with completed labels and a fixed depth-two, 120-tree XGBoost configuration. The 2020–2025 years were seen descriptively before predictive evaluation. No test outcomes were used to tune settings. [Validation results](docs/Boost_23.md) are reported separately.

## Reproducibility review

The [Phase 2 replay](docs/Phase2_Operations.md) compares all five analytical milestones with the saved results, checks each prediction row and independently recalculates yearly errors in DuckDB. The public tests below need no private snapshots. The next planned analysis follows portfolio losses through recovery after historical shocks.

## Run the tests

With [uv](https://docs.astral.sh/uv/) installed, run these synthetic checks without downloading market data. The first run may download Python and the locked dependencies.

```sh
git clone https://github.com/zero-requiem75/FINLENS.git
cd FINLENS
uv run --locked python -I tests/performance_checks.py
uv run --locked python -I tests/baseline_checks.py
uv run --locked python -I tests/linear_checks.py
uv run --locked python -I tests/boost_checks.py
uv run --locked python -I tests/final_checks.py
uv run --locked python -I tests/explain_checks.py
```

Each of the six scripts prints a success message. The tests check portfolio arithmetic, calendar gaps, year boundaries and whether changing future observations alters an earlier prediction. Reproducing the historical scores requires the matching private snapshot.

<details>
<summary>Reproduce the historical analysis with authorised local data</summary>

### Existing installation

With the verified Phase 1 database, original archives, cleaning report and local progress log in place, run from the project root.

```sh
uv run --locked python -I tools/phase2_4.py
uv run --locked python -I tools/phase2_5.py
```

The test memo is written to `reports/final_24/memo.html`. Open `reports/explain_25/index.html` for the private interactive forecast review. Keep both the dated predictions and populated explorer local. Each milestone run replaces `reports/latest/RESULTS.zip`. Check the milestone and status before using its results. The optional Phase 1 replay below also replaces this ZIP.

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
| Validate linear regression | `uv run --locked python -I tools/phase2_2.py` |
| Compare all three models | `uv run --locked python -I tools/phase2_3.py` |
| Replay final evaluation | `uv run --locked python -I tools/phase2_4.py` |
| Explain the saved predictions | `uv run --locked python -I tools/phase2_5.py` |
| Review existing results in an isolated copy | `uv run --locked python -I tools/phase2.py` |

Open `reports/eda_15/index.html` and `reports/performance_16/index.html` locally. The performance explorer embeds daily observations. Keep these files, the database, source archives and generated reports out of Git.

</details>

## Data and scope

FINLENS uses the [Kenneth R. French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html), 10 Industry Portfolios and Fama/French daily factors, October 2026 vintage. The provider permits academic-style summary statistics and figures and prohibits redistribution of the underlying data. The repository contains code, synthetic checks and summary findings.

Individual B.Tech Computer Science and Engineering project in data analytics. Historical results are for educational use.
