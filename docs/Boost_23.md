# FINLENS 2.3 | Comparing boosted trees with linear regression

**Question.** Can shallow decision trees capture useful relationships between recent volatility and the next five sessions that a linear combination misses?

The 2015–2019 validation results favour linear regression overall. The XGBoost result below measures a policy that selects settings from earlier completed outcomes. The final test period remains closed.

![Annual MAE by model. XGBoost won 2015, linear regression won 2016 through 2018 and the baseline won 2019.](forecast-comparison.svg)

## Validation results

Mean absolute error (MAE) in annualised percentage points. Lower is better. The last two columns give the XGBoost choice used for each year and the number of earlier validation outcomes available for selection.

| Year | Forecasts | Baseline | Linear | XGBoost | Depth / trees | Tuning rows |
|---|---:|---:|---:|---:|---|---:|
| 2015 | 252 | 6.1865 | 5.1778 | **4.9235** | 2 / 60 | 0 |
| 2016 | 252 | 4.7782 | **4.4478** | 4.6719 | 2 / 60 | 247 |
| 2017 | 251 | 3.3231 | **2.8414** | 4.1879 | 2 / 120 | 499 |
| 2018 | 251 | 6.3331 | **5.3724** | 5.5745 | 2 / 120 | 750 |
| 2019 | 247 | **4.8099** | 4.9519 | 5.1359 | 2 / 120 | 1,001 |
| Pooled | 1,253 | 5.0877 | **4.5574** | 4.8978 | | |
| Calm | 863 | 4.3272 | **3.7809** | 4.2871 | | |
| Turbulent | 390 | 6.7706 | 6.2757 | **6.2491** | | |
| Every fifth | 251 | 4.9272 | **4.5124** | 4.8677 | | |

The largest separation occurred in 2017, when XGBoost missed by 1.35 points more than linear regression. Its 0.027-point advantage on turbulent dates is descriptive. These scores provide no evidence of statistical significance and do not justify switching models by regime.

## Design and leakage controls

1. Reuse the [verified basket](Baseline_21.md) and [linear features](Linear_22.md). From daily returns through close t, calculate trailing 5-, 21- and 63-session sample standard deviations multiplied by √252 × 100. Forecast the same statistic over t+1 through t+5. The SQL development panel ends on 31 December 2019. Database integrity checks cover the entire frozen snapshot.
2. Each January refit all candidates with expanding history from 2000. Drop the five earlier origins whose labels cross the cutoff. Features update daily but models remain unchanged within each year. Earlier validation rows may enter later training once their outcomes are complete.
3. Start 2015 with depth 2 and 60 trees. Before each subsequent year, choose the lowest pooled MAE from earlier out-of-fold predictions with outcomes completed before January. Break ties within 1e-9 points by shallower depth, then fewer trees. For example, only 247 of the 252 forecasts from 2015 were available at the 2016 cutoff. The current year's labels cannot choose that year's model.
4. Evaluate all models on identical dates. Clip negative predictions at zero. Classify a date as turbulent if trailing 21-session risk exceeds the training median for that year. Taking every fifth forecast from the first gives disjoint targets, although errors may remain correlated.
5. Report annual training and validation errors for all four candidates. A tree learns corrections to earlier trees' predictions. Restricting depth, tree count and minimum child weight limits flexibility. No early stopping, random split or additional tuning after seeing these results.

## Configuration search

XGBoost 3.0.4 uses CPU histogram trees, squared error, learning rate 0.05, minimum child weight 20, L2 penalty 1, L1 penalty 0, 256 bins, full row and column sampling, one thread and seed 42. Four choices × five annual fits give 20 candidate fits.

| Depth | Trees | Pooled validation MAE if held fixed |
|---:|---:|---:|
| 2 | 60 | 5.0054 |
| 2 | 120 | 4.8881 |
| 3 | 60 | 4.8973 |
| 3 | 120 | 4.9423 |

**Why are there two XGBoost scores?** The earlier-year selection policy achieved 4.8978. After comparing all five years, depth 2 with 120 trees gave the lowest tuning score of 4.8881. That configuration is provisional for the next protocol review. Its tuning score is not an independent estimate of future performance.

In 2018 the chosen model's training MAE was 4.79 and validation MAE was 5.57. This gap warrants attention but does not isolate overfitting because the periods differ. The validation error was below the training error in 2015–2017. The 2020–2025 period has been explored descriptively and remains excluded from predictive fitting, scoring and selection. The 34 unresolved monthly reconciliation exceptions still apply.

## Reproduce

Run from the verified 2.2 project with the original private inputs. The first run downloads XGBoost through the locked models dependency group. Windows x64 uses xgboost and Linux x86-64 uses xgboost-cpu. Both run on CPU.

```powershell
uv run --locked python -I tools/phase2_3.py
```

On success open reports/boost_23/memo.html. The checks.json file includes every candidate's training and validation error, score gaps, tuning counts, choices, previous model results, settings, code fingerprints and package versions. The runner appends one private progress entry. Share only the newly generated reports/latest/RESULTS.zip. A failed comparison retains diagnostic metrics for review. If uv fails before Python starts, the previous ZIP may still be present.

Standalone [synthetic tests](../tests/boost_checks.py) require no market data.

```sh
uv run --locked python -I tests/boost_checks.py
```

Linux reference · 30 December 2026 · [Implementation](../src/boost.py) · [Kenneth R. French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html), October 2026 vintage.
