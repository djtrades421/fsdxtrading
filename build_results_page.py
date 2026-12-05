#!/usr/bin/env python3
"""
FSD-X results page builder (Dec 2026 layout).

Feeds results.html from two NinjaTrader Strategy Analyzer Trades-grid exports:
  Steady   = V2 Runner, $250 risk, Flag Sizing on, daily loss limit $500
  Standard = V2 Runner, $400 risk, Flag Sizing on, daily loss limit $700

Every number on the page comes straight from those two files. Nothing is rebuilt or resized.

Run from the site root:
  python3 build_results_page.py --steady STEADY.csv --standard STANDARD.csv [--version "v1.4.16"]

It copies the exports to knightfall-steady.csv / knightfall-standard.csv (the page's downloads)
and rewrites the gen blocks in results.html: data, meta, JSON-LD and the no-script summary.
"""
import argparse, csv, json, re, shutil, datetime, collections, html

SETUPS = {
    'steady':   dict(name='Steady',   risk=250, dll=500, file='knightfall-steady.csv'),
    'standard': dict(name='Standard', risk=400, dll=700, file='knightfall-standard.csv'),
}


def money(s):
    s = (s or '').strip().replace('$', '').replace(',', '')
    neg = s.startswith('(') or s.startswith('-')
    v = float(s.strip('()-') or 0)
    return -v if neg else v


def load(path):
    T = []
    with open(path, newline='', encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            if not (r.get('Trade number') or '').strip().isdigit():
                continue
            T.append(dict(pnl=money(r['Profit']),
                          xt=datetime.datetime.strptime(r['Exit time'].strip(), '%m/%d/%Y %I:%M:%S %p'),
                          et=datetime.datetime.strptime(r['Entry time'].strip(), '%m/%d/%Y %I:%M:%S %p')))
    if not T:
        raise SystemExit(f'{path}: no trades found — is this a Trades-grid export?')
    return sorted(T, key=lambda t: t['xt'])


def maxdd(P):
    eq = pk = d = 0.0
    for p in P:
        eq += p; pk = max(pk, eq); d = min(d, eq - pk)
    return d


def stats(T, s):
    P = [t['pnl'] for t in T]
    gp = sum(p for p in P if p > 0); gl = -sum(p for p in P if p < 0)
    M = collections.OrderedDict()
    for t in T:
        M.setdefault(t['xt'].strftime('%Y-%m'), []).append(t['pnl'])
    months = [dict(m=k, n=len(v), net=round(sum(v)), win=round(100 * sum(p > 0 for p in v) / len(v))) for k, v in M.items()]
    # The export usually ends mid-month. That last month is shown, but kept out of the month counts and streaks
    # until it's complete, so one or two trades don't read as a full month.
    end = T[-1]['xt']
    if end.day < 25:
        months[-1]['partial'] = True
    full = [m for m in months if not m.get('partial')]
    Y = collections.OrderedDict()
    for t in T:
        Y.setdefault(t['xt'].year, []).append(t['pnl'])
    years = []
    for y, v in Y.items():
        g = sum(p for p in v if p > 0); l = -sum(p for p in v if p < 0)
        ms = [m for m in full if m['m'].startswith(str(y))]
        years.append(dict(y=y, n=len(v), win=round(100 * sum(p > 0 for p in v) / len(v), 1), pf=round(g / l, 2) if l else None,
                          net=round(sum(v)), dd=round(maxdd(v)), green=sum(m['net'] > 0 for m in ms), red=sum(m['net'] < 0 for m in ms)))
    run = streak = 0
    for p in P:
        run = run + 1 if p <= 0 else 0; streak = max(streak, run)
    rrun = rstreak = 0
    for m in full:
        rrun = rrun + 1 if m['net'] < 0 else 0; rstreak = max(rstreak, rrun)
    weeks = (T[-1]['xt'] - T[0]['et']).days / 7
    span = len(months)
    eq = 0; curve = []
    for t in T:
        eq += t['pnl']; curve.append([t['xt'].strftime('%Y-%m-%d'), round(eq)])
    curve = curve[::3] + ([curve[-1]] if len(curve) % 3 != 1 else [])
    return dict(name=s['name'], risk=s['risk'], dll=s['dll'], csv=s['file'], n=len(T),
                win=round(100 * sum(p > 0 for p in P) / len(P), 1), pf=round(gp / gl, 2), net=round(sum(P)), dd=round(maxdd(P)),
                perweek=round(len(T) / weeks, 1), permonth=round(len(T) / span, 1),
                first=T[0]['et'].strftime('%b %-d, %Y'), last=T[-1]['xt'].strftime('%b %-d, %Y'),
                start=T[0]['et'].strftime('%Y-%m-%d'), end=T[-1]['xt'].strftime('%Y-%m-%d'),
                green=sum(m['net'] > 0 for m in full), red=sum(m['net'] < 0 for m in full), fullmonths=len(full),
                months=months, years=years, lossstreak=streak, redstreak=rstreak,
                monthwin_min=min(m['win'] for m in full), monthwin_max=max(m['win'] for m in full),
                under50=sum(m['win'] < 50 for m in full), curve=curve)


def usd(v):
    return ('−$' if v < 0 else '$') + f'{abs(round(v)):,}'


def put(page, name, body):
    pat = re.compile(r'<!--gen:' + name + r'-->.*?<!--/gen:' + name + r'-->', re.S)
    if not pat.search(page):
        raise SystemExit(f'results.html: gen block "{name}" not found')
    return pat.sub(lambda m: f'<!--gen:{name}-->' + body + f'<!--/gen:{name}-->', page)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--steady', required=True)
    ap.add_argument('--standard', required=True)
    ap.add_argument('--version', default='')
    ap.add_argument('--page', default='results.html')
    a = ap.parse_args()

    D = {}
    for key, path in (('steady', a.steady), ('standard', a.standard)):
        T = load(path)
        D[key] = stats(T, SETUPS[key])
        shutil.copyfile(path, SETUPS[key]['file'])
        d = D[key]
        print(f"{d['name']:9} {d['n']} trades · win {d['win']}% · PF {d['pf']} · net {usd(d['net'])} · "
              f"DD {usd(d['dd'])} · {d['green']}/{d['fullmonths']} green months · {d['first']} – {d['last']}")
    if D['steady']['n'] != D['standard']['n']:
        print('WARNING: the two exports have different trade counts — the daily loss limit skipped trades in one of them.')
    D['updated'] = datetime.date.today().strftime('%b %-d, %Y')
    D['version'] = a.version

    s, st = D['steady'], D['standard']
    rng = f"{s['first']} to {s['last']}"
    desc = (f"Knightfall V2 Runner backtest on MNQ, NinjaTrader 8, {rng}, net of commission and 1-tick slippage: "
            f"{s['n']:,} trades, {round(s['win'])}% win rate, about {round(s['perweek'])} trades a week, "
            f"{s['green']} of {s['fullmonths']} complete months green at $250 risk. Hypothetical results.")
    e = html.escape(desc, quote=True)

    page = open(a.page, encoding='utf-8').read()
    page = put(page, 'kf-data', '<script>window.FSDX_RESULTS_PAGE=' + json.dumps(D, separators=(',', ':')) + ';</script>')
    page = put(page, 'kf-meta', f'<meta name="description" content="{e}" />\n  <meta property="og:description" content="{e}" />\n'
                                f'  <meta name="twitter:description" content="{e}" />')
    ld = collections.OrderedDict([
        ('@context', 'https://schema.org'), ('@type', 'Dataset'),
        ('name', 'Knightfall V2 Runner backtest — MNQ, NinjaTrader 8'),
        ('description', desc), ('url', 'https://www.fsdxtrading.com/results.html'),
        ('temporalCoverage', f"{datetime.datetime.strptime(s['first'], '%b %d, %Y').date()}/{datetime.datetime.strptime(s['last'], '%b %d, %Y').date()}"),
        ('creator', {'@id': 'https://www.fsdxtrading.com/#organization'}),
        ('isAccessibleForFree', True),
        ('distribution', [{'@type': 'DataDownload', 'encodingFormat': 'text/csv', 'contentUrl': f"https://www.fsdxtrading.com/{x['csv']}",
                           'name': f"{x['name']} · ${x['risk']} risk"} for x in (s, st)]),
    ])
    page = put(page, 'kf-jsonld', '<script type="application/ld+json">' + json.dumps(ld, indent=1) + '</script>')
    rows = ''.join(f"<tr><td>{x['name']} · ${x['risk']}</td><td>{x['n']:,}</td><td>{x['win']}%</td><td>{x['pf']}</td>"
                   f"<td>{usd(x['net'])}</td><td>{usd(x['dd'])}</td><td>{x['green']} of {x['fullmonths']}</td></tr>" for x in (s, st))
    page = put(page, 'kf-noscript', f'<noscript><section class="kfr-wrap"><h2>Knightfall backtest — summary</h2><p>{html.escape(desc)}</p>'
                                    f'<table><tr><th>Setup</th><th>Trades</th><th>Win</th><th>Profit factor</th><th>Net</th><th>Max drawdown</th><th>Green months</th></tr>{rows}</table></section></noscript>')
    open(a.page, 'w', encoding='utf-8').write(page)
    print('results.html updated ·', rng)


if __name__ == '__main__':
    main()
