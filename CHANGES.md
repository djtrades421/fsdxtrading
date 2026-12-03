# Knightfall NT8 v1.4.15: V2 settings update + backtest refresh (Dec 2 2026)

Upload all files in this folder to the site root (keep the nt-checks folder). Site only, no worker change.

V2 Runner on NinjaTrader changed three values: Fast EMA 32 -> 48, ORB Tolerance 10% -> 9%, Maximum SL 175 -> 165.
V1, V3 and Custom unchanged. TradingView v1.4.15 has the same preset change.

Backtest data (V2)
- knightfall-nt-v2-base.csv: new v1.4.15 NinjaTrader export ($400, Flag Sizing on, DLL $700, commission + 1-tick slippage),
  trades through Nov 30, 2026 (1,175 trades). The Dec 2 trade is left out until the month closes.
- Rebuilt with build_kf.py and build_results.py: kf-data.js, results-data.js, knightfall-steady.csv,
  knightfall-standard.csv, knightfall-baseline.csv, equity-curve-r.png, results.html (SEO / no-JS blocks).
  Rebuild matches the NinjaTrader run trade for trade ($85,296.50).
- V1 data unchanged (still through Oct 13, 2026).
- nt-checks/v2-400-flagson-dll700-v1415.csv and v2-250-flagsauto-dll500-v1415.csv: NinjaTrader check runs ($400 and $250), both match the rebuild trade for trade. results-nt.json lists only these two checks
  (the old v1.4.7 / V1 check files were not in the repo).
- build_results.py: reads the new entry names (v1.4.15 adds -ORB<pts>-AVG<pts> after the stop tag).
- results-nt.json, results-config.json: dates, version, V2 description, data end Nov 30.

Pages
- releases.json: "Knightfall NT8 v1.4.15" and "Knightfall v1.4.15" (TradingView) release entries.
- variant-settings.html: NinjaTrader V2 column (Fast EMA 48, ORB Tolerance 9, Max SL 165), header v1.4.15,
  TradingView V2 column updated the same way, header v1.4.15 on both, how to rebuild the old V2 in Custom.
- results.html: backtest date range now from the data (V2 Nov 30, V1 Oct 13), Dec 2 update on the live card,
  note on the walk-forward section that it was run for the Oct 19 retune, entry-name note for the new -ORB/-AVG tags.
- ninjatrader-members.html: V2 description (EMA 48 / 200, ORB tolerance 9%, max stop 165).
- playbook.html: "Data updated Dec 2, 2026".
- index.html: equity-curve-r.png cache tag bumped.
