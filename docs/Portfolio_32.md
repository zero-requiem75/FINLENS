# Portfolio comparison and diversification · 3.2

[One-page analyst memo](FINLENS_Portfolio_32.pdf) · [Stress methodology](Stress_31.md) · [Industry definitions](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/det_10_ind_port.html)

## Did a monthly basket reduce risk?

Each count gives the number of single industries out of ten against which the basket did better. The same dates apply to all holdings in each row. No ties occurred in these three comparisons.

| Period | Higher return | Lower volatility | Smaller worst fall | Mean correlation across 45 pairs |
|---|---:|---:|---:|---:|
| 2000–2025 | 6 | 8 | 6 | 0.654 |
| 2008 | 4 | 7 | 6 | 0.844 |
| February–April 2020 | 5 | 6 | 5 | 0.875 |

Over 6,539 sessions the basket grew from 100 to 976.44. Its annualised volatility was 18.39%. Healthcare and consumer nondurables both fluctuated less. The worst fall was 52.76% from 12 October 2007 to 9 March 2009. It took 467 trading sessions from that low to regain the peak on 12 January 2011. The 46.57% loss in the 2008 replay uses a later starting peak and an earlier ending date.

A separate check restarts the comparison in each of 26 calendar years. The basket beat at least six industries on volatility in 23 years, on drawdown in 20 and on return in nine. Comparing yearly winners differs from comparing compounded outcomes over the entire study. These are descriptive counts. The portfolios share assets and the stress windows overlap the full period. They do not provide independent trials or causal evidence.

## Conventions

- Use only value-weighted daily US industry returns from the October 2026 Kenneth R. French snapshot. Invest 100% in one industry or start ten sleeves at 10% each. Let holdings drift and reset after each month for the next session. Weight ranges use closes before resetting. Opening weights earn the current return. Assume nominal US returns without fees, taxes, leverage or currency conversion.
- Start wealth and its peak at 100 before the first return. Full-study Start is a synthetic base. Within each period report compounded total return, daily sample standard deviation times √252 expressed in percent, and minimum signed decline from the running peak. Each holding has its own peak. Follow the selected low through 31 December 2025 for recovery. Annual breadth uses only within-year outcomes.
- Positive percentage-point gaps favour the basket. Subtract industry from basket for return and signed drawdown. Reverse the subtraction for volatility. Treat differences within 1e−9 points as ties.
- Each matrix shows Pearson correlations of aligned daily returns. Average only the 45 distinct off-diagonal pairs with equal weight. Each stress window uses its own sample. Short windows and extreme moves can influence correlations. The 34 unresolved monthly discrepancies remain a limitation.
- No Phase 2 estimates enter the analysis. Reference values check reproducibility on the pinned vintage.

## Verification

Public synthetic tests run with `uv run --locked python -I tests/diversification_checks.py`. The historical runner requires the verified private installation and the 3.1 update. Run `uv run --locked python -I tools/phase3_2.py` from the project root.

The runner checks the frozen protocol, 14 database rules, drift and opening-weight arithmetic, the 3.1 stress windows and calendar alignment. DuckDB independently recomputes the three core metrics from aligned returns for 33 series-window combinations and checks 135 pairwise correlations. These are calculation checks using the same source.

After PASS, open `reports/portfolio_32/index.html` for the comparison tables, weights, heatmaps and annual counts. The memo is in the same directory. Only share the newly generated `reports/latest/RESULTS.zip`. On failure the archive contains diagnostics only. Prior HTML may still exist. Keep reports, the cumulative log and input data outside Git.
