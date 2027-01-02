# Historical stress and recovery · Milestone 3.1

[One-page analyst memo](FINLENS_Stress_31.pdf) · [Source and construction](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/det_10_ind_port.html)

How often did a monthly equal allocation across ten US industries experience a smaller peak loss than a single industry? Each industry uses daily value-weighted returns from the October 2026 Kenneth R. French vintage.

| Window | Sessions | Basket return | Worst drawdown | Peak | Low | Peak regained | Sessions from low | Smaller / larger / tied |
|---|---:|---:|---:|---|---|---|---:|---|
| Calendar 2008 | 253 | −35.18% | −46.57% | 31 Dec 2007 | 20 Nov 2008 | 2 Dec 2010 | 511 | 6 / 4 / 0 |
| Feb–Apr 2020 | 62 | −10.93% | −36.53% | 19 Feb 2020 | 23 Mar 2020 | 17 Aug 2020 | 102 | 5 / 5 / 0 |

The basket took 737 and 125 sessions respectively from peak to recovery. All 22 series-window combinations regained their peaks after the window and by 31 December 2025. Energy lost 19.57 percentage points more than the basket in the COVID window. Retail and services lost 10.08 points less. Different industries peaked on different dates.

## Measurement

- Set wealth and the initial peak to 100 at the prior close, 31 December 2007 or 31 January 2020. Apply each decimal return once, beginning 2 January 2008 or 3 February 2020. End on 31 December or 30 April respectively.
- Start each sleeve at 10%, allow drift and restore equal weights before each new month's first return. Both windows start at a scheduled reset. Check against the continuous 2000–2025 basket. No special reset at the window boundary.
- Window return in percent equals closing wealth minus 100. Drawdown equals 100 times wealth divided by its running peak, minus 100. Take the earliest deepest fall within the window and the most recent associated peak. Tolerances are 1e−12 in fractional drawdown and 1e−10 wealth units. A positive basket gap equals the basket's signed drawdown minus the industry's. Count ties within 1e−9 percentage points.
- Find the first subsequent close at or above that peak. Count trading sessions excluding the starting close and including the recovery close. Report inside, later, unrecovered or no decline. Missing durations stay null. Unrecovered observations are right-censored at study end. Subsequent deeper losses cannot redefine the selected trough.
- Calendar 2008 omits parts of the wider crisis. Both windows are descriptive, nominal and cost-free. There are 34 unresolved monthly discrepancies. Phase 2 forecast errors measure annualised volatility estimation error. No forecasts, training or model selection enter this replay.

## Reproduction

Run from the repository root with the existing lock and models group.

- Public synthetic checks run with `uv run --locked python -I tests/stress_checks.py`.
- On a verified installation run `uv run --locked python -I tools/phase3_1.py`. The runner verifies the protocol and private input fingerprints, checks 14 SQL rules, compares Phase 1 metrics and rebuilds wealth independently in DuckDB. It enumerates every in-window peak/low pair for each historical case. Basket reference values are regression checks measured on this snapshot.
- Open `reports/stress_31/memo.html` and `reports/stress_31/index.html` after PASS. Use only the latest run's status. A failure can leave earlier HTML in place. The replaceable `reports/latest/RESULTS.zip` contains checks and run status, plus a summary memo on success. Keep private inputs and reports outside Git.
