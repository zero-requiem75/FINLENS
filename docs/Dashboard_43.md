# FINLENS 4.3 | Industry explorer

2 January 2027 · Base 164548f · Private local application

## Launch and verification

Extract at the FINLENS root. Accept replacements for api/checks.py, api/market.py, api/service.py and tools/phase4_2.py. These share the private service, synthetic test fixture and existing Windows export fix. The root model environment and separate API lock remain unchanged.

```powershell
uv run --locked --project api python -I tools/phase4_3.py
```

The prebuilt React application runs in the browser. Keep the terminal open. The URL contains a temporary key. If you reload, use the original terminal link again. Ctrl+C stops the server. Close the tab to discard the display. Never share the link, page source, browser captures or network responses.

The initial view should show Private history and 253 sessions. Choose Full study for 6,539. Pick two industries, hide the basket, drag a range and undo. Reset restores Technology, Utilities and the basket for 2020. A rejected date range keeps the previous comparison visible. When the browser loses connection it warns on the next status check. Restart to validate changed sources.

The private command checks 14 SQL rules, three historical reference windows, the 2020 comparison and ten API requests covering all industries. It records the run in the cumulative private log and places diagnostics in reports/explorer_43. Share only the fresh ZIP at the printed location. A pending log warning needs review. If export fails, ignore any earlier ZIP. A pass does not verify browser rendering or constitute participant testing.

## Analyst memo | What does zoom change?

Select Feb–Apr 2020 and use Show this drop for the mixed basket. Inspect the two aligned plots. Select 2020 to see how much the loss and recovery depend on the dates included.

| Previously verified Phase 3 basket evidence | Feb–Apr 2020 | Full study |
|---|---:|---:|
| Return | −10.93% | +876.44% |
| Worst decline | −36.53% | −52.76% |
| Back at the peak by the end | No | Yes |

The short view ends before the basket regained its February high on 17 August 2020. The separate stress replay can look beyond April. The explorer deliberately stops at the selected end. An investor can also finish far above the initial 100 despite a large intervening loss. These are descriptive comparisons from one October 2026 vintage. The 34 unresolved monthly discrepancies remain open.

Each range starts at 100 at the preceding close. The first study session has no verified prior date and uses an undated base. Zoom starts the new comparison after the left selected close and includes the right close. It resets the display peak while preserving monthly basket drift. The API supplies unrounded values. Small sidebar lines have individual scales. Use the shared plots to compare magnitude.

## Implementation and boundaries

React and TypeScript manage selections. ECharts draws both plots on a common trading-session axis. A newer request cancels the previous one. The production build contains code and styles only. The loopback API serves the compiled client in memory. Do not deploy this private server. Public interactions still use the synthetic 4.1 HTML. No deployment, forecasts or ranking screen is included here.

For a data-free smoke test append --synthetic --check-only to the command. Omit --check-only to explore generated weekdays. They include holidays so session counts differ. The old 4.2 launcher remains available.

The frontend folder includes source, dependencies locked with npm, the compiled script, third-party notices and a checksum manifest. The installed application needs no Node runtime. For development the build used Node 24 and npm 11. From frontend run npm ci and npm run build. Review changes before updating the manifest with LF-normalised SHA-256 digests. The launcher refuses a mismatched bundle. Keep node_modules out of Git. Review only the four replacements above, tools/phase4_3.py, docs/Dashboard_43.md and the supplied frontend files. No dashboard data belongs in Git.
