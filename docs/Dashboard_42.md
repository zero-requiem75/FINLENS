# FINLENS 4.2 | Private comparison service

2 January 2027 · Data Analyst · Design revision 2 accepted

## Windows run

Extract into the existing FINLENS checkout. The three included 4.1 files are the approved revision 2 so either earlier package can be updated. Run from the root.

```powershell
uv run --locked --project api python -I tools/phase4_2.py
```

The first launch downloads an isolated environment under api/.venv. It leaves the root project and model group alone. Wait for FINLENS 4.2 / private / PASS / complete. The launcher opens a private browser tab and stays running. If the tab fails to open, use the local link printed in the terminal. That link contains the session key. Keep it private. A refresh clears access once the key has been removed from the address bar. Reopen the printed link to reconnect. Ctrl+C stops the service. Close the tab to discard the display.

Check for Private history, 253 returns and a starting close of 31 December 2019. Try Show this drop, change to Apr–Jun, then reset. The offline HTML remains a synthetic illustration. Share only reports/latest/RESULTS.zip. Do not send terminal images, links, page saves or API responses. A failed startup inside the runner also exports diagnostics. If uv itself fails or export fails, ignore any older archive and share the error with personal paths removed.

For automated checks add --check-only. For public testing use --synthetic --check-only. Synthetic mode uses an in-memory DuckDB fixture and never records a private pass. No browser test is implied by the runner's PASS.

## Analyst memo | Why the end date matters

Can an investor finish above the starting value and still be below a previous high? Select the mixed basket and compare the last point with its earlier peak in the linked charts. The upper plot compares with the initial 100. The lower plot compares each close with the highest close since the base. Changing the range restarts both measures. The portfolio keeps its existing holdings.

The previously verified February–April 2020 basket results illustrate why the recovery label needs a time limit. Bar length represents the magnitude of loss on a common 0–40% scale.

<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 540 92" width="540" role="img" aria-label="Closing loss 10.93 percent and worst decline 36.53 percent">
<rect width="540" height="92" fill="#10161c"/>
<g fill="#eef2f6" font-family="sans-serif" font-size="14">
<text x="12" y="30">Closing return</text><text x="12" y="70">Worst drawdown</text>
<rect x="148" y="16" width="82" height="16" fill="#54e1be"/>
<rect x="148" y="56" width="274" height="16" fill="#ffb56e"/>
<text x="450" y="30">−10.93%</text><text x="450" y="70">−36.53%</text></g></svg>

The basket ended down 10.93% and its worst decline was 36.53%. It had yet to regain the peak by 30 April. The separate stress replay followed later observations and found recovery on 17 August. Both results use the same history. The comparison API stops at the selected end. The October 2026 source vintage has 34 unresolved monthly discrepancies. The dates and amounts above come from Phase 3. They are regression targets, not a new Windows result.

## Interface and verification

- The launcher validates the frozen protocol and eight pinned files. It uses database.inputs and database.verify, checks all 14 SQL rules, verifies the database hash across loading and reads only study_returns in date order. No model refitting or source refresh takes place.
- baseline.series checks monthly drift independently over 6,539 sessions and 311 resets. The API checks the full study, 2008 and February–April 2020 against prior results. The three 2020 series are compared with performance.calculate. The original metrics function uses the last matching peak before the first deepest trough.
- GET /v1/status returns coverage, source vintage, build and verification timestamps and stale state. While running, changes in size or modification time of the database, Parquet or cleaning report trigger a sticky warning on the next 15-second poll. This lightweight monitor cannot detect every change. Restart for full verification. A failed initial load blocks service.
- GET /v1/compare accepts first and second industry codes, inclusive ISO start and end and basket=true or false. Defaults are HiTec, Utils and Basket for 2020. Other pairs and dates are available at API level. The approved browser view stays on the 2020 comparison until production controls are built.
- dates[0] is the preceding close or null at the study boundary. Each series contains aligned growth from 100, drawdown_pct, final, return_pct, max_drawdown_pct, volatility_pct, peak, trough, recovery, sessions_to_recover and status. A one-session range has null sample volatility. Missing sessions in a requested interval are skipped inward. Unknown parameters, invalid pairs and empty windows return 422.
- Startup uses a random loopback port and ephemeral session key. JSON requests require X-Finlens. Proxy headers, cross-origin access, directory routes, interactive API docs and access logging are disabled. Never expose or tunnel this server. The approved HTML is adapted in memory only. The browser derives successive growth ratios to rebase the two plots locally. No populated HTML is written.
- Private reports/api_42 and reports/latest contain summary diagnostics. The private log receives one entry on the first successful historical run. Git review after Windows verification covers the three 4.1 files plus api/bridge.js, api/checks.py, api/market.py, api/service.py, api/pyproject.toml, api/uv.lock, docs/Dashboard_42.md and tools/phase4_2.py. Review named files before staging. No push or deployment is implied.
