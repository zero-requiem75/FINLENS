# FINLENS 2.4 | Final walk-forward evaluation

**Decision.** Retain linear regression as the validation-selected reference. Both fitted approaches improved on the trailing baseline. The measured gap between them is small and sensitive to the period.

## What was fixed

The [internal protocol](../protocols/final_24.json) was written on 30 December 2026 before generating these forecast scores. It records model settings, comparisons and line-ending-normalised SHA-256 fingerprints from the 2.3 implementation. Its digest is checked in [the evaluator](../src/final_eval.py). This is an internal record published with the results, without an independent preregistration timestamp.

The [validation procedure](Boost_23.md) selected linear regression as the reference and depth 2 with 120 trees as the fixed XGBoost configuration. The prior 4.8978 XGBoost score came from sequential settings. The 4.8881 score for that fixed configuration was used in selection. Neither was a final test score.

| Period and method | Baseline | Linear regression | XGBoost |
|---|---:|---:|---:|
| 2015–2019 validation, sequential tree settings | 5.0877 | 4.5574 | 4.8978 |
| 2020–2025 final, fixed tree settings | 7.1362 | 6.0957 | 6.1146 |

The higher errors in the later period include an unusually volatile 2020. The two periods cover different market conditions, so the change alone cannot establish overfitting.

## Forecast construction

1. Start with the continuous monthly-reset basket and the frozen 6,539-session calendar. The first 62 sessions establish input history. Each forecast uses trailing 5-, 21- and 63-session annualised sample volatility through the close. The baseline repeats the five-session value. Outcomes use the next five trading returns, excluding today. All volatility values equal sample standard deviation of decimal returns × √252 × 100.
2. Refit both trained models each January starting with 2000–2019 history. Purge the five origins with unfinished outcomes at each cutoff. Completed earlier test outcomes enter later training under this fixed rule. The training counts were 4,964, 5,217, 5,469, 5,720, 5,970 and 6,222. No model settings were retuned.
3. Assign errors to the forecast date. The 1,508 study sessions in 2020–2025 yield 1,503 complete forecasts from 2 January 2020 through 23 December 2025. The last outcome ends 31 December 2025. Year-end outcomes may cross into the following year. The February–April window also uses forecast dates, so some outcomes end in May.
4. Calculate pooled MAE with equal weight per origin. Calm means the trailing 21-session estimate was at or below the median of eligible training rows that January. Every fifth starts at the first eligible test date and continues across year boundaries.

## Results

Annualised MAE in percentage points. Lower is better. The subgroup rows overlap with the pooled sample.

| Forecast origins | Count | Baseline | Linear | XGBoost |
|---|---:|---:|---:|---:|
| 2020 | 253 | 12.152 | **10.941** | 11.550 |
| 2021 | 252 | 6.320 | 5.189 | **5.027** |
| 2022 | 251 | 7.947 | 6.435 | **6.070** |
| 2023 | 250 | 4.730 | 3.810 | **3.749** |
| 2024 | 252 | 4.988 | 4.209 | **4.018** |
| 2025 | 245 | 6.631 | **5.951** | 6.237 |
| 2020–2025 pooled | 1,503 | 7.136 | **6.096** | 6.115 |
| Calm | 698 | 5.035 | 4.147 | **4.020** |
| Turbulent | 805 | 8.958 | **7.786** | 7.930 |
| Every fifth date | 301 | 7.434 | 6.134 | **6.090** |
| Feb–Apr 2020 | 62 | **21.664** | 23.057 | 25.801 |
| 2021–2025 | 1,250 | 6.121 | 5.115 | **5.014** |

Linear regression had the lower pooled error despite XGBoost leading in four years. Regression's larger advantage in 2020 outweighed several smaller deficits. The baseline led in the February–April 2020 shock window. These subgroup comparisons are descriptive and cannot justify switching models after seeing the results.

### Direction of error

Mean forecast minus realised volatility, in percentage points. Negative values mean underestimation on average. Opposite errors can cancel, so a small signed error can coexist with high MAE.

| Group | Baseline | Linear | XGBoost |
|---|---:|---:|---:|
| 2020–2025 pooled | +0.005 | -0.020 | -0.118 |
| Calm | -1.135 | -0.295 | -0.121 |
| Turbulent | +0.994 | +0.218 | -0.116 |
| Every fifth date | -0.001 | -0.087 | -0.209 |
| Feb–Apr 2020 | -1.423 | -8.748 | -6.494 |
| 2021–2025 | +0.037 | +0.240 | -0.031 |

## How robust is the apparent advantage?

The primary comparison is linear minus baseline. Each difference uses the same dates for both methods. Negative values favour the first model. The other two comparisons are exploratory. The ranges are approximate 95% percentile intervals in percentage points.

| Error difference | Estimate | 21-session blocks (primary) | 5-session blocks | 63-session blocks |
|---|---:|---:|---:|---:|
| Linear minus baseline | -1.040 | [-1.388, -0.672] | [-1.434, -0.659] | [-1.391, -0.668] |
| XGBoost minus baseline | -1.022 | [-1.476, -0.547] | [-1.459, -0.589] | [-1.508, -0.461] |
| XGBoost minus linear | +0.019 | [-0.188, +0.295] | [-0.154, +0.222] | [-0.210, +0.316] |

Adjacent outcomes share four returns. For each block length, sample consecutive blocks of paired absolute error differences with replacement, wrapping at the end of the series. Truncate each of 5,000 resamples to 1,503 dates, compute the mean, then take percentiles 2.5 and 97.5. Seed 42. The synthetic tests compare the fast implementation with direct sampling.

All lengths favour regression over the baseline. All three XGBoost versus regression intervals include zero. This does not prove equivalence. The intervals condition on the fitted forecasts, assume local dependence is adequately represented by the blocks and cannot fully account for changing regimes, selection uncertainty or structural breaks. They are not prediction intervals for individual forecasts.

## Reproduction and limits

The [runner](../tools/phase2_4.py) uses the existing locked environment and private Phase 1 inputs. No model, dependency or database changes are required.

```powershell
uv run --locked python -I tools/phase2_4.py
```

For a data-free check run `uv run --locked python -I tests/final_checks.py`. The runner checks the frozen inputs and synthetic tests first. It records annual sample counts, thresholds, error summaries, interval estimates, versions and code fingerprints. Replay tolerances were added after scoring and do not enter prediction. A mismatch requires investigation of the run environment. Keep model settings fixed.

On PASS open reports/final_24/memo.html. Keep reports/final_24/predictions.parquet local for later explanation and analysis. Only the aggregate reports/latest/RESULTS.zip is intended for diagnostic review. A failed run can leave an older memo and private table. Check the current status. If uv itself fails, no new ZIP is produced.

Source data come from the [Kenneth R. French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html). A single October 2026 vintage may incorporate revisions, and 34 monthly reconciliation exceptions remain unresolved. The later years were previously explored descriptively. These results describe a historical simulation with annual updates. The period has now been scored and cannot serve as fresh evidence for subsequent tuning.
