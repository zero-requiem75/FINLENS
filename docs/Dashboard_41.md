# FINLENS | 4.1 design review

2 January 2027 · Data Analyst · Base ea07c5f576736cb579e967e8c039d9ca8daf1806

## Analyst memo

Can a higher finish hide a worse decline? [Open the linked growth and drawdown charts](../dashboard/FINLENS_4.1.html) locally and select Full year with all lines enabled.

| Synthetic example | Final index | Worst decline | Regained peak by year end |
|---|---:|---:|---|
| Technology | 132.43 | −32.98% | 5 October |
| Utilities | 99.70 | −29.65% | No |
| Monthly basket | 115.30 | −31.01% | No |

Technology finished first and fell furthest. Its worst decline exceeded Utilities by 3.34 percentage points using unrounded values. The basket finished above 100 but below its earlier peak. A positive return and an unrecovered loss can coexist because the two measurements start from different levels.

These are deterministic invented weekdays, including holidays. The example tests interpretation only. It gives no evidence about actual 2020 performance. The October 2026 historical vintage and 34 unresolved monthly exceptions remain separate.

## Design decision

The initial Windows run passed on 2 January 2027. All 12 Git probes passed with zero flagged paths and all eight frozen files matched. Revision 2 combines the dark workspace and serif typography chosen during review. A text wordmark replaces the logo. Month ranges, industry names and short explanations replace abbreviated labels.

Select Show this drop under Technology. Check whether the highlighted high and low explain why the biggest decline differs from the final return. Change the period to Apr–Jun and verify that the highlight clears. The mixed basket uses ten industries. Each small line has its own vertical scale. Compare magnitudes on the main chart. No formal participant study has taken place.

## Architecture and contract

The disposable 4.1 HTML uses inline JavaScript and SVG to test the interaction without installing Node or changing the frozen Python project. It has no network or file inputs. The selected design will inform a separately locked React, TypeScript, Vite and ECharts client. Keep one range, visibility set and cursor shared between the two plots, summary and narrative. Route future industry rankings, portfolio, stress, simulation and forecast views through separate analytical modules. Keep simulated scenarios distinct from observed results.

- Public build accepts only synthetic interactions plus individually approved static figures after a permissions review. Exclude private adapters at build time. Audit build assets, source maps and requests before release.
- Future private service uses an isolated FastAPI environment on loopback. Verify the database and source fingerprints first, then read study_returns in date and industry order with read-only DuckDB. Reuse the existing monthly basket calculations. Never expose arbitrary queries or mount reports. No API is started by this update.
- Request two distinct industry codes, inclusive ISO start and end dates and basket visibility. Resolve inward to valid sessions. Reject an empty interval, reversed dates, duplicate observations, missing pairs and invalid decimal returns.
- Return mode, vintage, last successful refresh, study coverage, prior close date, ordered aligned dates, growth and drawdown arrays by series, final index, worst decline, peak, low and nullable recovery. Recovery states are no decline, recovered within range and unrecovered by end. Future stress replay has separate follow-up through study end. Keep the last validated snapshot with a stale warning on refresh failure. Block charts if no validated snapshot exists.
- Index starts at 100 at the prior close. Multiply by one plus each decimal return once. Drawdown in percent equals 100 times the ratio to the running maximum less 100. A zoom selects returns after the left close through the right close. Reset the peak and index, retain continuous basket drift and monthly resets. Use first tied extremes, unrounded comparisons and the first post-low close reaching the peak. Keep signs visible and use distinct line patterns.

## Verification and workflow

From the existing Git root run `uv run --locked python -I tools/phase4_1.py`. Add `--check-only` to skip opening the browser. The runner verifies Git exclusions, frozen inputs, the Phase 3 runner and the prototype checksum. It appends once to the ignored log and replaces reports/latest/RESULTS.zip with checks.json and run.txt. A PASS covers integrity. Browser review is separate. If export fails do not upload an older ZIP.

After Windows review stage only dashboard/FINLENS_4.1.html, docs/Dashboard_41.md and tools/phase4_1.py. Inspect the staged diff before committing. Do not stage private evidence. No publication or final layout approval is assumed.
