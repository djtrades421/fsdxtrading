# Knightfall v1.4.16: Flag Sizing Auto on for V2 from $250 (Dec 3 2026)

Upload all files in this folder to the site root (keep the nt-checks folder). Site only, no worker change.

Code (NT8 + TradingView v1.4.16): Flag Sizing Auto now turns on in V2 from $250 risk (was $400). V1 unchanged ($400+),
V3 / Custom unchanged. Nothing else changed.

- results-nt.json: Steady ($250) setup now Flag Sizing on; version 1.4.16; new check file.
- nt-checks/v2-250-flagson-dll500-v1415.csv: NinjaTrader $250 run with Flag Sizing on, matches the rebuild trade for trade.
- Rebuilt: kf-data.js, results.html, knightfall-steady.csv. Steady now $57,878 / DD -$1,758 (was $63,235 / -$2,051).
- variant-settings.html: header v1.4.16; Flag Sizing row and Custom note say V2 $250+, V1 $400+.
- faq.html: "Flag Sizing on (V2 turns it on from $250 risk up)" and the $250 setup has Flag Sizing on.
- releases.json: NT8 and TradingView v1.4.16 entries.
- Playbook eval data (results-data.js) is engine only (Flag Sizing off) by design, so it does not change.
