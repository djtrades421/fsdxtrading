# Knightfall v1.4.17 site update (Dec 6 2026)

Upload all files in this folder to the site root.

- results.html: backtest swapped to v1.4.17 (Steady $250 / DLL $500 and Standard $400 / DLL $700, through Dec 2 2026).
  Month-by-month, year-by-year, curve, meta and JSON-LD all rebuilt by build_results_page.py. New line under the
  headline: "Now running Knightfall MK2 v1.4.17 · backtest updated Dec 6, 2026".
- knightfall-steady.csv / knightfall-standard.csv: the page's downloads, now the v1.4.17 exports.
- v2-250-flagson-dll500-v1417.csv / v2-400-flagson-dll700-v1417.csv: archived exports (same as the two above).
- knightfall-nt-v2-base.csv, results-config.json, results-data.js: Playbook eval simulator rebuilt from the v1.4.17
  $400 export (end 2026-12-02).
- track-record-variants.js: V2 and V1 get a v1.4.17 version line (live trades from Dec 7). Banner reads
  "Now running ... MK2 v1.4.17". V2 description and Trailed-stop exit text mention the 97% trigger.
- track-record.html: banner shows "Build updated" (Dec 6, 2026) next to "Tracking since".
- variant-settings.html: header v1.4.17, V2 Trail Trigger 97 (all three tables), exit strip "Stop: trail 97%/60",
  rebuild notes say earlier V2s used Trail Trigger 100.
- releases.json: NT8 and TradingView v1.4.17 entries.
- ninjatrader-members.html, course.html, auto-trader-guide.html: version numbers and "trail starts at 97% of TP1".
- index.html, suite.html, ninjatrader.html: version number removed from screenshot alt text (images still show v1.4.16).
