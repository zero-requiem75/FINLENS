# FINLENS 2.6 | Reproducibility and next steps

[Read the five-page forecast review](FINLENS_Phase2_Review.pdf) · [Frozen protocol](../protocols/final_24.json) · [Final results](Final_24.md) · [Forecast explanations](Explain_25.md)

## Review an existing installation

From the verified 2.5 project root, keep reports/latest/RESULTS.zip closed and run

```powershell
uv run --locked python -I tools/phase2.py
```

This runs the earlier scripts automatically in temporary storage. Keep the usual private inputs, 1.3 cleaning checks, five 1.5 EDA tables, 1.6 metrics, 2.1–2.5 checks and the 2.4 prediction table. A fresh public checkout supports the synthetic tests in the README. Historical replay additionally requires the matching private source vintage and earlier reports.

| Check | Evidence |
|---|---|
| Source and SQL integrity | Verify original fingerprints and all 14 SQL checks. Copy inputs and replay 19 Phase 1 stages including fault injection. |
| Model reproducibility | Repeat the 2.1–2.5 runners and compare recorded metrics, annual fits, selection and uncertainty with earlier reports. No new tuning decisions. |
| Forecast alignment | Check the dated 2.4 table against all 1,503 replay rows and independently recalculate six annual MAE tables in DuckDB. |
| Explanations | Compare both models on each test date, including all 3,006 additivity checks. |
| File protection | Compare 18 watched file digests before and after. Test each child ZIP against its expected filenames. |
| Git inventory | Report counts, exclusions and flagged paths without remote URLs or identity values. A Git warning is separate from a numerical PASS. Review it before committing. |

The runner permits small floating-point differences (relative tolerance 1e-9 and absolute tolerance 1e-7 for saved summary comparisons). Child stages also apply their own checks. The 2.4 dates have already been scored. Repeat runs test reproducibility and provide no additional independent evidence.

The local review goes to reports/phase2. The runner appends one progress entry on success and replaces reports/latest/RESULTS.zip with checks.json and run.txt. Check that the status identifies 2.6. If uv stops before execution or the ZIP cannot be written, the previous ZIP may remain. Keep it private and report the terminal error. On a child failure the console may contain local paths. The upload contains the failed stage and a short error code.

## Repository review

The public 2.5 snapshot at commit 0860899 included the five forecast milestones, locked dependencies, synthetic tests, diagrams, summary figures and explanation templates. Its 64-file snapshot contained no identified raw archives, populated explorers, local database or private progress log. The inventory covers that snapshot, not future commits or a forensic audit of Git history. Check each staged change and recheck provider terms before deployment.

## Proposed Phase 3 | Portfolio risk and scenarios

| Milestone | Analyst question | Evidence for completion |
|---|---|---|
| 3.1 · Historical stress replay | How much of each drawdown did diversification avoid, and when did recovery occur? | Compare calendar 2008 and February–April 2020 on matched dates. Plot growth and drawdown for a monthly-reset basket and industries. Follow recovery through 2025. |
| 3.2 · Portfolio comparison | Which industries moved together and how did risk change across windows? | Compare single holdings and the basket, starting weights, correlations, annualised volatility, return, drawdown, recovery and counts of smaller losses and ties. |
| 3.3 · Scenario simulation | How sensitive are simulated outcomes to the length of sampled blocks? | Use 2,000 joint paths of 252 sessions, seed 42, five-day blocks, 21-session resets and a 21-day block sensitivity run. Plot the median and 5th–95th percentiles, with the share ending below 100. |
| 3.4 · Review | Are the assumptions, arithmetic, reproducibility and release boundaries clear? | Verify path arithmetic, recovery flags, group sampling, reproducibility and allowed aggregates. Prepare the handoff for dashboard development. |

For 3.1 use the previous close as 100 and the first in-window return once. Start the basket at 10% per industry, allow drift and reset monthly. Identify the deepest in-window fall relative to the running peak since the base. If the peak repeats, use the last occurrence before the trough. Track the same portfolio after the trough until it first regains the peak, without resetting it at the window end. Distinguish recovery inside the window, later recovery, no recovery by study end and no decline. Report durations in trading sessions with clear start and end points.

For 3.3 draw the same contiguous return blocks across all industries with replacement. Truncate the last block to the horizon. The 21-session simulation reset is an approximation separate from calendar-month rebalancing. Keep simulated paths out of empirical forecasts and present them as conditional scenarios. This simulation answers a different question from the Phase 2 bootstrap of paired errors.

The remaining product scope includes a distinct chart-led frontend, local analytics API, usability checks and deployment of approved figures or synthetic interactions. Public source code is separate from deployment. Academic submission, disclosure and Git release work stay outside the deployment Gantt chart.
