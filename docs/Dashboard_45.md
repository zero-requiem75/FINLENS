# FINLENS 4.5 | Portfolio Lab

2 January 2027 · Data Analyst · Base commit 798512a · Local analysis only

## Run on Windows

Extract into the existing 4.4 checkout. Accept replacements for api/service.py, tools/phase4_2.py and the supplied frontend files. Keep the previous launchers. The compiled client needs no local Node installation.

```powershell
uv run --locked --project api python -I tools/phase4_5.py
```

Keep the session URL private. Open Portfolio Lab, select Full study and check the three counts below. Try Monthly weights, then Correlation map. Select a square to open the pair on Chart explorer. Ctrl+C stops the server. Share only the fresh ZIP at the printed path. No browser review is implied by a passing runner.

## Analyst memo | Did an equal split reduce risk?

Start with 100. The basket puts 10 in each industry at the start of each month. A single-industry comparison puts all 100 in one industry. In Risk comparison, the ten marks in each row count the industries the basket beat on that measure. A tie is separate. The bars for each pair show magnitude on a common scale within that row. Read the signs to distinguish gains from losses.

Prior Phase 3 results provide the historical checks for this view.

| Window | Higher return | Lower volatility | Smaller worst drop | Average correlation |
|---|---:|---:|---:|---:|
| 2000–2025 | 6 of 10 | 8 of 10 | 6 of 10 | 0.654 |
| 2008 | 4 of 10 | 7 of 10 | 6 of 10 | 0.844 |
| February–April 2020 | 5 of 10 | 6 of 10 | 5 of 10 | 0.875 |

The basket fluctuated less than most industries in all three windows. During the 2020 shock only half had a deeper fall. A smoother path need not protect against the largest loss. These periods overlap. Changes in correlation alone cannot explain why results differ.

## Reading the displays

- A 10% holding can grow to 11% of the total when it outpaces the other holdings. The monthly view displays the opening and closing shares for the visible part of the month. The centre line is the 10% target. Bar lengths rescale per month. Each closing share precedes the next reset. Rounding can make the displayed total differ slightly from 100%.
- The matrix shows Pearson correlations of same-day decimal returns. A positive number indicates a tendency to move together. A negative number indicates an opposing relationship. Zero describes a weak linear link. The diagonal is omitted. Each pair counts once in the mean. Short windows are noisy. Fewer than two observations or no variation makes a correlation unavailable.
- Annualised volatility uses the daily sample standard deviation times the square root of 252. Worst drop uses the largest percentage fall from a running high since the selected base. A 30% fall versus a 20% fall differs by 10 percentage points.
- The fixed basket uses nominal US returns without costs or taxes. It represents ten research industries. The October 2026 vintage retains 34 unresolved monthly exceptions. No forecasting settings changed.

## Reproduction and privacy

GET /v1/portfolio accepts start and end only, behind the same local session checks. It reads the verified in-memory panel and sends summaries, the matrix and monthly weight snapshots to the private client. No response data is written into the frontend. The standalone 4.1 demonstration remains synthetic.

The launcher repeats the 4.4 checks. Five multi-day windows are audited with DuckDB against 55 series and 225 distinct pair-window observations. A sixth window checks a single session. A second implementation iterates through holdings and verifies all 343 monthly snapshots, including overlapping periods and a mid-month start. Three historical references are checked only in private mode. Add --synthetic --check-only for a public fixture run. Synthetic weekdays include holidays. A successful private run updates the existing private log once and writes summary diagnostics to reports/portfolio_45. Keep reports, data, environment folders and node_modules outside Git.
