# FINLENS

**Portfolio risk analytics and five-session volatility forecasting** · Python 3.12 · DuckDB · pandas · NumPy · scikit-learn · XGBoost

How much protection did diversification offer during a market shock? When did a simple risk forecast miss by the most? FINLENS investigates both questions using ten US industry portfolios across **6,539 trading sessions from 2000 to 2025**.

[Portfolio findings (PDF)](docs/Phase1_Review.pdf) · [Forecast methodology](docs/Boost_23.md) · [Database diagram](docs/Database_ER.svg) · [Run the tests](#run-the-tests)

## Which model estimated risk most accurately?

**Linear regression had the lowest average error across 1,253 validation dates.** It reduced mean absolute error by 10.42% relative to using the previous five sessions alone. Boosted trees also beat the baseline overall, but fell behind regression in four of five years.

![Mean absolute error by forecast year. XGBoost led in 2015, linear regression in 2016 through 2018, and the baseline in 2019.](docs/forecast-comparison.svg)

At each close, the models estimate volatility over the next five sessions. Errors are measured in percentage points of annualised volatility. Lower is better.

| Validation sample | Forecasts | Baseline | Linear | XGBoost |
|---|---:|---:|---:|---:|
| 2015–2019 pooled | 1,253 | 5.09 | **4.56** | 4.90 |
| Calm | 863 | 4.33 | **3.78** | 4.29 |
| Turbulent | 390 | 6.77 | 6.28 | **6.25** |
| Every fifth forecast | 251 | 4.93 | **4.51** | 4.87 |

XGBoost edged regression by just 0.027 points on turbulent dates. Its disadvantage on calm dates was 0.506 points. Each January, the median trailing 21-session volatility in eligible training history set the threshold. The small subgroup advantage does not establish a reliable benefit.

Adjacent outcomes share four returns. Taking every fifth forecast removes this overlap, although errors may still be correlated. The target is noisy and says nothing about the direction of returns.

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

- **Completed through milestone 2.3.** The continuous basket starts in 2000. The baseline uses sessions *t−4* through *t* and the outcome uses *t+1* through *t+5*. Both use sample standard deviation × √252 × 100.
- **Validation.** Start with 2000–2014 history and expand annually through 2015–2019. Exclude the five training origins whose outcomes cross each January cutoff. Require 63 sessions of history to keep the forecast dates comparable with future models. No validation outcome reaches 2020.
- **Model comparison.** [Linear regression](docs/Linear_22.md) and [XGBoost](docs/Boost_23.md) use trailing 5-, 21- and 63-session volatility. The initial tree configuration was fixed. Later choices used only earlier completed validation outcomes.
- **Final evaluation.** Freeze model choices before annual scoring on 2020–2025. Those years have already appeared in descriptive analysis. Forecast evaluation on them remains pending.

## Run the tests

With [uv](https://docs.astral.sh/uv/) installed, run these synthetic checks without downloading market data. The first run may download Python and the locked dependencies.

```sh
git clone https://github.com/zero-requiem75/FINLENS.git
cd FINLENS
uv run --locked python -I tests/performance_checks.py
uv run --locked python -I tests/baseline_checks.py
uv run --locked python -I tests/linear_checks.py
uv run --locked python -I tests/boost_checks.py
```

Each of the four scripts prints a success message. The tests check portfolio arithmetic, calendar gaps, year boundaries and whether changing future observations alters an earlier prediction. Reproducing the historical scores requires the matching private snapshot.

<details>
<summary>Reproduce the historical analysis with authorised local data</summary>

### Existing installation

With the verified Phase 1 database, original archives, cleaning report and local progress log in place, run from the project root.

```sh
uv run --locked python -I tools/phase2_3.py
```

The validation memo is written to `reports/boost_23/memo.html`. Each milestone run replaces `reports/latest/RESULTS.zip`. Check the milestone and status before using its results. The optional Phase 1 replay below also replaces this ZIP.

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

Open `reports/eda_15/index.html` and `reports/performance_16/index.html` locally. The performance explorer embeds daily observations. Keep these files, the database, source archives and generated reports out of Git.

</details>

## Data and scope

FINLENS uses the [Kenneth R. French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html), 10 Industry Portfolios and Fama/French daily factors, October 2026 vintage. The provider permits academic-style summary statistics and figures and prohibits redistribution of the underlying data. The repository contains code, synthetic checks and summary findings.

Individual B.Tech Computer Science and Engineering project in data analytics. Historical results are for educational use.
