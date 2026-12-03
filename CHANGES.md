# Copy Trader page + top menu (Dec 2 2026)

Upload all files in this folder to the site root. Site only, no worker change.

New
- copier.html: the Copy Trader page (hero, screen tour, features, Toolbar, how you get it, pricing, FAQ, risk notes)
- copier-1-overview.webp … copier-6-safety.webp, copier-toolbar-row.webp, copier-og.jpg: page images and link preview

Changed
- nav-loader.js:
  - New "Copy Trader" menu between TradingView and Results.
  - Menu spacing tightened so the bar fits at 1100–1440px. Under 1200px the top-bar "Start Here" link hides; it's still in the phone menu.
  - A copier-only account sees "Included · NinjaTrader Hub" instead of a buy button.
  - Already includes the earlier copier access changes. This replaces the nav-loader.js from copier-release.zip.
- checkout-gate.js: "FSD-X Copy Trader — Terms of Service" box before checkout (data-gate="copier")
- fsdx-search.js: Copy Trader and Toolbar search entries
- ninjatrader-members.html: "See the Copy Trader" now opens copier.html (so the terms box shows) instead of going straight to checkout
- releases.json: the Copy Trader release links to copier.html
- sitemap.xml: copier.html added
