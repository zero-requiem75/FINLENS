# FINLENS 4.4 | Industry rankings

2 January 2027 · Data Analyst · Private study · Requires installed 4.3

## Launch

Extract into the existing project. Replace the five updated frontend files, api/service.py and tools/phase4_2.py. Keep the remaining 4.3 files. No Node installation is needed.

```powershell
uv run --locked --project api python -I tools/phase4_4.py
```

Select Industry rankings. Choose a period, then Highest return, Least fluctuation or Smallest drop. Select any industry to inspect its high, low and recovery. Pick another industry and use Compare on chart. The dates stay the same. The basket is available separately in Chart explorer. Ctrl+C stops the server. Keep the session link and historical page private. Send only the new ZIP named by the launcher. Confirm the line says 4.4 and private. If export fails, ignore earlier ZIPs.

## Analyst memo | Can an investment gain overall and still have a large fall?

Yes. The lines use different starting points. The upper chart tracks a starting value of 100. The lower chart tracks how far that value has fallen from its highest level so far.

| Illustrative close | Upper chart | Lower chart |
|---|---:|---:|
| Start | 100 | 0% |
| A new high | 120 | 0% |
| After a decline | 108 | −10% |

At 108 the investment is still up 8% from the start. It lost 12 of the 120 it had reached. That is a 10% drawdown. The lower line returns to zero when the earlier high is regained.

The previously verified full-study figures show why a ranking needs a question. Healthcare gained 801.13% and consumer nondurables gained 762.86%. The latter had the smaller worst decline, 38.20% compared with 43.96%, and lower annualised volatility, 15.14% compared with 18.06%. In the full-study rankings switch between the three measures and compare these two rows. The relative order changes. These are historical comparisons from Phase 3, using the October 2026 vintage. The 34 monthly exceptions remain unresolved. The results cannot establish how the industries will rank in future.

## Method and verification

The private /v1/rankings endpoint returns ten summary rows. All use the same trading dates. No daily values are returned by this endpoint. Total return compounds daily returns. Annualised volatility is the sample standard deviation of daily returns multiplied by the square root of 252, expressed as a percentage. It is unavailable for one observation. The smallest drop is the negative drawdown closest to zero. Rankings use unrounded values and exact ties share a position. Reverse order flips the selected measure. The vertical reference line on each bar is zero.

The first deepest fall uses the last matching high before that low. Recovery is the first subsequent close at or above that high within the window, with the existing numerical tolerance. No decline and no recovery are separate states. Start denotes an undated initial value at the study boundary. The stress replay can follow recovery beyond the end date.

The runner repeats 4.3 checks. For six matched windows it verifies 60 rows against DuckDB products and sample deviations plus a separate peak and recovery scan. It checks invalid and unauthorised requests. The synthetic command adds --synthetic --check-only. For private runs, inspect reports/rankings_44 locally. The cumulative log is updated once on success. The runner cannot certify what a person understood. Participant testing and deployment remain pending.

For Git review include the uncommitted 4.3 files if still pending. Inspect both updates before staging. Exclude node_modules, environments, the progress log, data and reports.
