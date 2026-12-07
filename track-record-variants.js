/* ==========================================================================
   FSD-X ORB Pro — live track record variants
   One entry per variant that is live as a product. Read by track-record.html
   (public page) and admin.html (Track Record importer).

   Order:           the first variant is the page default. Keep the one we run first.
   Add a variant:   copy an entry, give it a new id + files, set "since".
   Update a variant: add a line to its "versions" list. The last entry is what
                     the page shows as "Now running". The trade list keeps going.
   updated:         optional, on a version line (YYYY-MM-DD). Shown as "Build updated" in the banner.
   build:           optional, on a version line. Shown after the version label
                    ("MK2 v1.4.4"). Bump it on the latest version when a build ships.
   history:         optional, per variant. One line under the "Now running" banner.
   recent:          how many of the most recent trades the page lists.
                    Stats are always all-time for the variant.

   exits: [code, label, plain-English rule]
     codes: TP1 · TP2 · TRAIL · STOP · EOD  (EOD_EARLY is shown automatically)
   runner: true  -> the importer splits winning exits into TP2 vs Trailed stop
   ========================================================================== */
window.TR_VARIANTS = {
  recent: 50,
  variants: [
    {
      id: 'v2',
      label: 'Variant 2',
      tag: 'Runner · Current',
      desc: 'Holds past TP1 for TP2, trailing the stop once the trade gets near TP1 (97% of the way from v1.4.17). What we run, and the variant the results page backtests.',
      since: '2026-10-09',
      files: { '400': 'track-record-v2.json', '250': 'track-record-v2-250.json' },
      versions: [
        { label: 'MK2', start: '2026-10-09', note: 'Runner variant goes live.', build: 'v1.4.6' },
        { label: 'MK2', start: '2026-11-06', note: 'Take-profit fix. Trades through Nov 5 ran v1.4.6.', build: 'v1.4.7' },
        { label: 'MK2', start: '2026-12-03', note: 'Flag Sizing on from $250 risk.', build: 'v1.4.16' },
        { label: 'MK2', start: '2026-12-07', updated: '2026-12-06', note: 'Current build. Trail arms at 97% of TP1 (was 100%). Trades through Dec 4 ran earlier MK2 builds.', build: 'v1.4.17' }
      ],
      history: 'Knightfall is updated over time. Each trade is recorded on the version running that day, so older trades may not match a backtest of the current version.',
      runner: true,
      exits: [
        ['STOP',  'Stop',         'Stopped before TP1.'],
        ['TRAIL', 'Trailed stop', 'Got to the trail trigger near TP1, then the trailing stop closed it. Shows the points it locked in.'],
        ['TP2',   'TP2',          'Ran all the way to TP2.'],
        ['EOD',   'End of day',   'Still open at the session close.']
      ]
    },
    {
      id: 'v1',
      label: 'Variant 1',
      tag: 'Stock · Older',
      desc: 'Our earlier setup. One target, fixed stop. Still tracked every session, with the longest live history. We now run Variant 2, and the results page backtests V2.',
      since: '2025-12-16',
      files: { '400': 'track-record.json', '250': 'track-record-250.json' },
      versions: [
        { label: 'v5',  start: '2025-12-16', note: 'Indicator version.' },
        { label: 'MK2', start: '2026-05-01', note: 'Rebuilt as a strategy.', build: 'v1.4.6' },
        { label: 'MK2', start: '2026-11-06', note: 'Take-profit fix. Trades through Nov 5 ran v1.4.6.', build: 'v1.4.7' },
        { label: 'MK2', start: '2026-12-03', note: 'Flag Sizing change (V2 only). V1 trades unchanged.', build: 'v1.4.16' },
        { label: 'MK2', start: '2026-12-07', updated: '2026-12-06', note: 'Current build. V2 trail change only; V1 trades unchanged.', build: 'v1.4.17' }
      ],
      history: 'Knightfall is updated over time. Each trade is recorded on the version running that day, so older trades may not match a backtest of the current version.',
      runner: false,
      exits: [
        ['TP1',  'Target',     'Price reaches TP1.'],
        ['STOP', 'Stop',       'Price reaches the stop loss.'],
        ['EOD',  'End of day', 'Neither hit. Closed at the session close.']
      ]
    }
  ]
};
