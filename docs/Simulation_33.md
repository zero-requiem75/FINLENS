# Joint historical block simulation · Milestone 3.3

[Analyst memo and percentile fan](FINLENS_Simulation_33.pdf) · [Historical portfolio comparison](Portfolio_32.md) · [Source construction](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/det_10_ind_port.html)

## How often did simulated wealth end below 100?

| Block length | Paths below 100 | Final P05 | Median | Final P95 | Median maximum drawdown | Paths falling at least 20% from a peak |
|---|---:|---:|---:|---:|---:|---:|
| 5 sessions, primary | 577 / 2,000 (28.85%) | 82.33 | 109.88 | 145.12 | −14.26% | 450 |
| 21 sessions, sensitivity | 550 / 2,000 (27.50%) | 82.33 | 110.82 | 140.62 | −13.24% | 459 |

Starting from 100, the main simulation had a median gain of 9.88%. A 5th percentile of 82.33 means about one path in twenty ended at or below that value. More severe losses remain possible. At each session the shaded band uses the cross-sectional 5th and 95th percentiles with linear interpolation. Different paths can occupy those ranks on different days. The band gives no coverage guarantee for a complete path.

An end loss means final wealth strictly below 100. A drawdown compares each close with the running peak, including the initial 100. Compute the most negative percentage drawdown per path before taking its median. The supplementary 20% screen uses a tolerance of 1e−10 percentage points. Of the 450 paths crossing that threshold in the main run, 109 still ended at or above 100. In the longer-block run this count was 124 of 459. A return to starting wealth can leave a previous peak unrecovered.

## Reproduction protocol

1. Verify the October 2026 source vintage, frozen model protocol and database checks. Use only 6,539 matched sessions from 3 January 2000 to 31 December 2025 in the value-weighted industry view. The historical panel has ten columns in the Phase 1 order. No forecast, target or simulated observations enter any model.
2. Draw uniformly with replacement from all overlapping complete blocks. One start selects every industry in its original daily order. No circular wrap. Five-session blocks have 6,535 eligible starts. Draw 51 blocks and use the first two days of the last block. For 21-session blocks, draw 12 complete blocks from 6,519 starts. Each path spans 252 simulated trading sessions.
3. Use NumPy 2.2.6 PCG64 with `SeedSequence(42, spawn_key=(block,))` for separate streams. Generate a path-by-block array of int64 starts in one call per scenario. The schedule fingerprint hashes the expanded, truncated, little-endian int64 index matrix in row-major order. Retain only the digest in diagnostics.
4. Start each sleeve at 10 units. Multiply by one plus its own decimal return each day. Restore equal weights after every 21 simulated sessions for the next session, giving 11 effective resets. A sampled block boundary alone triggers no trade. This fixed interval approximates the historical calendar-month rule. Nominal returns exclude costs, leverage and taxes.
5. Verify every close by independently compounding sleeve growth factors within each 21-session allocation period. Check schedule boundaries, terminal percentiles and drawdown counts. Regression fingerprints come from the original pinned Linux run. No parameter was selected using the final model test.

## Sensitivity and limits

The longer-block loss share minus the primary share was −1.35 percentage points. For each fraction p over 2,000 independently sampled paths, the estimated Monte Carlo standard error in percentage points is 100 × √(p(1−p)/2000). The two estimates are 1.01 and 1.00 points. Combining their variances gives a standard error of 1.42 points for the difference. The observed gap is too small to establish a reliable ordering. This calculation measures random simulation noise conditional on the historical panel. It excludes uncertainty about future market behaviour and source revisions.

Blocks keep simultaneous industry moves and within-block time dependence. Joining independently sampled blocks can interrupt long crises and create artificial transitions. With 21-session blocks the seams also align with allocation resets. Non-circular sampling gives the first and last observations fewer opportunities to appear. Rare or unprecedented shocks may be underrepresented. The 34 monthly reconciliation exceptions remain unresolved. These scenario frequencies are educational historical summaries. They are separate from the Phase 2 paired forecast-error bootstrap.

## Run and inspect

- Public synthetic tests use `uv run --locked python -I tests/simulation_checks.py`.
- Verified private installations use `uv run --locked python -I tools/phase3_3.py`.
- After PASS, open `reports/simulation_33/index.html` locally and drag the session slider to compare both charts. The report embeds only percentile curves. The standalone memo is in the same folder.
- Share only the newly produced `reports/latest/RESULTS.zip`. A failed analysis exports diagnostics without the memo. Earlier HTML may remain. If export itself fails, do not share an old ZIP. Keep reports, private data and the cumulative log outside Git.
