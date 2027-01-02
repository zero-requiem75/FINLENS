# Phase 3 reproducibility review

[Review PDF](FINLENS_Phase3_Review.pdf) · [Stress replay](Stress_31.md) · [Portfolio comparisons](Portfolio_32.md) · [Simulation](Simulation_33.md) · [Previous review](Phase2_Operations.md)

## Existing verified installation

Keep the existing Python 3.12 environment, model group, lockfile, private inputs and saved evidence. Close any application writing to DuckDB. Run from the project root with space for sequential temporary copies.

```powershell
uv run --locked python -I tools/phase3.py
```

The historical review can take several minutes. Progress appears at each stage. The review performs no download of market data. It uses the locked interpreter for child processes and runs them sequentially. It requires the original raw archives, verified Parquet and DuckDB, Phase 1 evidence, five Phase 2 summaries, private predictions and the three Phase 3 output folders. For a fresh installation see the [README](../README.md#run-the-tests). Public synthetic tests require no market data.

## What the runner checks

| Stage | Acceptance criteria |
|---|---|
| Source and Phase 1 | Verify lineage, all 14 SQL checks, 19 core stages, 22 earlier portfolio-window comparisons and 34 documented monthly exceptions. |
| Forecasts | Use the existing Phase 2 replay to reproduce validation and fixed evaluation. Compare 1,503 saved prediction rows, independently compute six annual MAE tables and check 3,006 explanations. No new test-based choices. |
| Stress | Rebuild the 22 recovery episodes. Compare peak and trough dates, first recovery, time from the low and losses with the portfolio analysis. |
| Portfolio | Check annual counts across 26 years, 33 series-window summaries and 135 correlation comparisons. |
| Simulation | Repeat both seed-42 schedules, check 4,000 paths and independently recompute 1,008,000 closes. Match the historical regression references. |
| Evidence | Compare analytical fields and code fingerprints. Check each child ZIP and compare local HTML and status text. Verify hashes for 18 earlier files in the Phase 2 replay and 12 Phase 3 evidence files across this review. |

The existing comparison function uses a relative tolerance of 1e−9 and absolute tolerance of 1e−7 for floating-point fields. The individual runners also apply their own stricter checks. Phase 3 comparisons exclude run timestamps, platform, Python patch, Git inventory and source run IDs. Source hashes must match. HTML and status text are compared after normalising line endings. Local paths and individual predictions stay out of the review ZIP.

## Outputs and failure handling

- On success expect `FINLENS 3.4 / PASS / complete`. The private cumulative log receives one entry. Repeating the review will not duplicate that heading.
- Read `reports/phase3/checks.json` and `reports/phase3/run.txt` locally. Only share the newly generated `reports/latest/RESULTS.zip`, which should contain these two summaries. No earlier milestone reports need to be replaced.
- On FAIL, retain the original evidence and inspect the stage and local terminal details. A changed fingerprint, missing result or mismatched report needs investigation before any rebuild. If the export fails, the previous ZIP may remain. Do not send it as the current run.
- Git inventory is diagnostic. Review flagged files and the staged diff separately before publication. Keep the progress log, private data, populated local explorers, predictions and generated report folders out of Git.

## Interpretation and next work

A matching replay establishes computational consistency on this vintage. It cannot resolve the 34 monthly discrepancies, remove historical revisions or establish future predictive performance. Distinguish annualised volatility, investment losses and forecast errors. Preserve the original scoring protocol and disclose prior descriptive exploration of 2020–2025.

The proposed dashboard will keep private historical exploration separate from public figures and synthetic interactions. Recheck source permissions before deployment. Developer tests should cover date boundaries, peak resets, chart readouts, responsive layout, keyboard navigation and missing data. User evaluation and deployment remain pending.
