# Store layout + new nav + roll-up ticker (Dec 10 2026)

Upload these files to the site root. Nothing else changed.

New pages
- knightfall-nt8.html — Knightfall Pro for NinjaTrader 8: demo, buy box ($499.99 one-time / $129.99 monthly trial),
  What's included, the 5-step walkthrough, KF Panel, "Everything in one place", the method, receipts, reviews, FAQ.
- knightfall-tradingview.html — Knightfall Pro for TradingView: one-time, monthly, quarterly, annual.
- raven-nt8.html / raven-tradingview.html — Raven per platform.
- store.css — shared styles for the store and product pages.

Rebuilt
- index.html — now the store: filter pills (All / NinjaTrader 8 / TradingView / Tools), one card per product with its
  own What's included list (✓ / –), price and link. SALE tag shows on a card when admin has a live sale for it.
- copier.html, nightwing.html — same product-page layout; their tour, features, FAQ sections kept.

Shared
- nav-loader.js — top bar is now Start Here · Products · Results · Learn · Deals, plus Member Login and Join Discord.
  "See Pricing" is gone. Products lists every product by platform with prices. Ticker on desktop is now two roll-up lanes:
  sales on the left, everything else (updates, partners, giveaways, news) rolling up on the right, each row with its
  own tag. No sale running → one full-width lane. Phones keep the one-line rotator.
  Sale tags and the visitor-traffic allowlist point at the new pages.
- fsdx-search.js — search entries point at the new pages. fsdx-account.js — "upgrade" links go to the store.
- _redirects — suite, memberships, compare → / ; ninjatrader → knightfall-nt8 ; raven → raven-nt8 ; autotrader → knightfall-nt8#modes.
- sitemap.xml — retired pages out, new product pages in.

Not changed: results, track record, member pages, admin. Old suite.html / memberships.html / compare.html /
ninjatrader.html / raven.html can stay on the server; the redirects win.

Top-of-page fill (Dec 10, later)
- Knightfall NT8 / TradingView: the "Three ways to run it" cards now sit under the demo, beside the buy box.
  Raven, Copy Trader and Nightwing get four highlight cards there. Backtest card reads 1,177 trades.
- equity-curve-r.png regenerated from the v1.4.17 export (title now says 1,177 trades).

Admin (added after the worker files came in)
- admin.html Track Record quick update: files are matched to a record by entries + contract size, not exits,
  so a strategy update (like the V2 trail at 97%) no longer breaks auto-matching. Trail exits in a file mean V2,
  none mean V1; contract size picks $250 vs $400.
- admin-traffic.js + admin.html (version bump only): the Traffic tab's "Memberships" step is now "Product pages" —
  a visit counts when it reaches any product page (Knightfall NT8/TV, Raven NT8/TV, Copy Trader, Nightwing).
  Old /memberships visits still count for earlier days.

Worker (fsdx-nexus-cloudflare) — separate zip, deploy the worker first
- auth.js + index.js: ticker sale links go to each product's buy box (knightfall-nt8.html#buy etc.) instead of the
  retired memberships / ninjatrader / raven pages.
- nexus-traffic.js + index.js: the "reached pricing" count (m) is recorded for every product page, not just /memberships.

NinjaTrader affiliate (Dec 10, later)
- nt-partner-468x60.png — NinjaTrader's 468x60 partner banner (from the affiliate portal).
- Knightfall NT8, Raven NT8 and Copy Trader pages: "Don't have NinjaTrader 8 yet?" card with the banner at the top
  of the buy column, above the price box. Store page: "New to NinjaTrader?" strip. Affiliates page: platform partner banner above the
  filters. NinjaTrader hub copier requirements: "Get NinjaTrader 8" link. All use your pxf.io links,
  open in a new tab, rel="sponsored", and say "Affiliate link".
