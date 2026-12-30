# FINLENS 2.5 | Explaining the frozen forecasts

Which volatility window contributed most to the forecasts, and what did the models miss during a shock?

![The 21-session window had the largest mean absolute contribution in both models.](contributions.svg)

## What the explanations measure

The forecast is annualised volatility over the next five sessions. Each model starts from a reference value and adds three signed changes in percentage points (pp). Positive contributions raise the estimate and negative contributions lower it. Annual fits reuse the [frozen evaluation protocol](../protocols/final_24.json) without tuning.

- **Linear regression.** For a slope b and an input x, the contribution is b × (x − training mean of x). The reference is the intercept plus the three slopes multiplied by their respective training means and summed. With this centring, the reference equals the average fitted forecast on eligible training rows. Slopes describe a one-point increase holding the other inputs fixed. The three windows overlap, so such isolated changes need not occur naturally.
- **XGBoost.** The [native prediction API](https://xgboost.readthedocs.io/en/release_3.0.0/python/python_api.html#xgboost.Booster.predict) with `pred_contribs=True` and `approx_contribs=False` computes TreeSHAP contributions. The last column is the tree model's bias. Its reference uses the fitted tree paths and training cover. The terms sum to the raw prediction. The squared-error model uses an identity link, and no final prediction required flooring at zero.
- **Interpretation.** The two references can differ. Absolute values are averaged over forecast dates, giving each date equal weight. A larger contribution describes how far an input moved the prediction under this attribution rule. It does not identify the cause of a market move, the value of adding the feature, or a component of the forecast error. Correlated windows can share credit.

## Forecast error review

| Model | Mean absolute error | 95th percentile | Maximum absolute error | Underestimates |
|---|---:|---:|---:|---:|
| Trailing baseline | 7.14 | 20.98 | 73.26 | 736 / 1,503 |
| Linear regression | 6.10 | 17.56 | 93.95 | 627 / 1,503 |
| XGBoost | 6.11 | 19.49 | 99.85 | 634 / 1,503 |

Errors are in annualised pp. The percentile describes the observed distribution of absolute errors. The [paired uncertainty analysis](Final_24.md) found no clear separation between the trained models.

### February–April 2020

Both fitted models had their largest absolute miss at the 11 March close. All three inputs raised each forecast above its annual reference, yet the next five sessions were more volatile than either model anticipated. The short-window baseline responded more strongly and was closer on that date. Inspect the inputs, precise outcome window and signed contributions in the local explorer.

| Model | Mean signed error (pp) | MAE (pp) | Underestimates |
|---|---:|---:|---:|
| Baseline | −1.42 | 21.66 | 30 / 62 |
| Linear regression | −8.75 | 23.06 | 29 / 62 |
| XGBoost | −6.49 | 25.80 | 29 / 62 |

Signed error equals forecast minus realised volatility. Both fitted models underestimated on fewer than half of these dates, but the underestimates were large enough to dominate the average. This is retrospective case selection. Adjacent outcomes overlap and no settings were changed after inspecting these errors.

## Audit trail

1. Check the 2.4 status, protocol digest and frozen implementation hashes. Verify the original database and calendar. Recreate the continuous basket and validate every saved date, outcome window, input, target and regime.
2. Refit once per model per year with exactly the earlier training rows whose outcomes had finished before January. Only the three contemporaneous inputs enter the explanation calculation. Compare each forecast with the private 2.4 table to within 0.000001 pp.
3. Reconstruct 3,006 forecasts. The maximum allowed discrepancy is 0.00000001 pp for linear regression and 0.0001 pp for XGBoost. Reconcile pooled, yearly, regime and shock-window MAEs. Confirm the saved prediction file has not changed.
4. For separate windows, order misses by descending absolute error with earlier dates first for ties. Keep the next candidate only if its five outcome dates share no sessions with those already selected. This reduces duplication without implying independence.

## Run

The existing locked Python environment is sufficient. For the full local report retain the original Phase 1 inputs, reports/final_24/checks.json and reports/final_24/predictions.parquet.

```powershell
uv run --locked python -I tools/phase2_5.py
```

After PASS open reports/explain_25/index.html locally. Select a forecast using the chart, date selector, arrows or ranked table. The lower table changes its sample independently. Keep the populated page and Parquet table private. The shareable diagnostic ZIP contains checks.json, run.txt and, on success, a one-page aggregate memo. A previous report may remain after failure. Verify the status and milestone before reading it.

For synthetic tests without market data run `uv run --locked python -I tests/explain_checks.py`. These exercise signed effects, later-feature isolation, overlap handling, training cutoffs and deliberate prediction and contribution corruption.

Source · [Kenneth R. French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html), October 2026 vintage. The single vintage, retrospective exploration and 34 unresolved monthly discrepancies remain limitations.
