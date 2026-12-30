# FINLENS 2.2 | Multiple linear regression

**Question.** Does a combination of short, medium and longer trailing volatility estimates improve the five-session forecast compared with using only the most recent five returns?

## Results on the frozen validation protocol

Mean absolute errors in annualised percentage points. Smaller values indicate closer forecasts. Each comparison uses identical dates, targets and weighting. All figures below are from the Linux reference run on 30 December 2026.

| Forecast year | Training rows | Forecasts | Baseline | Linear |
|---|---:|---:|---:|---:|
| 2015 | 3,706 | 252 | 6.1865 | 5.1778 |
| 2016 | 3,958 | 252 | 4.7782 | 4.4478 |
| 2017 | 4,210 | 251 | 3.3231 | 2.8414 |
| 2018 | 4,461 | 251 | 6.3331 | 5.3724 |
| 2019 | 4,712 | 247 | 4.8099 | 4.9519 |
| All dates | — | 1,253 | 5.0877 | 4.5574 |
| Calm | — | 863 | 4.3272 | 3.7809 |
| Turbulent | — | 390 | 6.7706 | 6.2757 |
| Every fifth | — | 251 | 4.9272 | 4.5124 |

The pooled error fell by **0.5303 percentage points**, or **10.42%** relative to the baseline, using unrounded errors. The baseline won in 2019. The larger absolute errors in turbulent conditions persisted. The comparison changes both the inputs and the fitted relationship, so it cannot isolate the value of a particular window.

## How the model learns

A single model combines three inputs to estimate one outcome. At the close of session t, compute the sample standard deviation of the last 5, 21 and 63 daily basket returns through t. Multiply each by 100 × √252. The target uses the same calculation over t+1 through t+5. The basket resets to equal industry weights monthly.

The forecast is the intercept plus the three trailing estimates multiplied by their fitted coefficients, floored at zero. Ordinary least squares chooses the intercept and coefficients that minimise the sum of squared training errors. Evaluation uses mean absolute error to retain the original comparison metric. No scaling, tuning or feature selection is performed.

For the 2015 fold the fitted equation, rounded for illustration, was

```text
forecast = max(0, 1.932 + 0.253 × risk5 + 0.515 × risk21 + 0.077 × risk63)
```

These coefficients are slopes. They need not sum to one, and the overlapping input windows make causal interpretations unreliable. Each year has a separate fit. No validation forecast required clipping.

## Time and data controls

- The [2.1 pipeline](../src/baseline.py) supplies the same daily basket and eligible dates. Its only code change returns the already verified objects to the caller. The development query ends in 2019. Full-period database integrity checks are separate.
- Each January from 2015 to 2019, refit once using expanding history starting in 2000. Exclude five origins whose labels cross the cutoff. Later forecasts within the year use newly observed returns with the same fitted coefficients. A December validation label may end in January of the following validation year. No outcome reaches 2020.
- The training median of trailing 21-session volatility defines calm and turbulent conditions as in [the baseline](Baseline_21.md). A value equal to the median counts as calm.
- Every fifth date is sampled continuously from the first forecast across all years. This prevents shared target returns. Residual dependence is possible, and no significance or generalisation claim follows from this check.
- The [implementation](../src/linear.py) verifies each input and target against direct slices and cross-checks scikit-learn predictions with a separate NumPy least-squares solve. The [tests](../tests/linear_checks.py) include known coefficients, clipping, a future shock, purged outcomes, a deliberately shifted input and a holdout violation.
- The 2020–2025 period appeared in descriptive analysis. It remains excluded from model fitting and forecast scoring pending the frozen comparison. The 34 unresolved daily versus monthly discrepancies remain a limitation.

## Run locally

Merge into the verified 2.1 root. The default uv models group adds scikit-learn and SciPy while keeping Phase 1 pins unchanged. The first run needs internet for new packages. No additional market data is needed on an existing verified installation.

```powershell
uv run --locked python -I tools/phase2_2.py
```

On PASS open reports/linear_22/memo.html. The runner appends one local progress entry and writes aggregate results and fold coefficients to reports/linear_22/checks.json. On failure use the current status file, since an older memo may remain. The latest diagnostics ZIP contains only checks.json, run.txt and, on success, memo.html. A uv error before Python starts cannot produce a new ZIP.

For a public checkout without market data, run the standalone synthetic regression tests.

```powershell
uv run --locked python -I tests/linear_checks.py
```

Source material comes from the [Kenneth R. French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html), October 2026 vintage. Keep observations and generated local reports outside Git.
