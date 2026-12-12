#!/usr/bin/env python3
"""Knightfall preset pages builder (v1.4.19, Dec 2026).

Run from the site root:   python3 presets-src/build_presets.py

Reads presets-src/presets.json + one NinjaTrader Trades-grid export per preset (presets-src/<csv>).
Writes:
  results.html          public results hub: one card per preset (replaces the old single-setup page)
  preset-<id>.html      one page per preset: month by month, year by year, equity curve, walk-forward, settings
  preset-<id>.csv       the NT export, public download (loads in the Trade Importer)
  presets-data.js       card data, read by results.html and presets.html (members download page)
Page chrome (head styles, nav, CTA, footer) and the month/year/curve renderer come from
presets-src/results-original.html (the Dec 2026 single-setup results page), so the look stays the same.
"""
import csv, json, os, re, shutil, sys
from collections import OrderedDict
from datetime import datetime, date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'presets-src')
MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']


def money(s):
    s = str(s).strip().replace('$', '').replace(',', '')
    neg = s.startswith('(') or s.startswith('-')
    s = s.strip('()-')
    return -float(s) if neg else float(s)


def ntdate(s):
    return datetime.strptime(s.strip(), '%m/%d/%Y %I:%M:%S %p')


def fmt_d(d):
    return MON[d.month - 1] + ' ' + str(d.day) + ', ' + str(d.year)


def dd_of(pnls):
    peak = cum = worst = 0.0
    for p in pnls:
        cum += p
        peak = max(peak, cum)
        worst = min(worst, cum - peak)
    return worst


def pf_of(pnls):
    w = sum(p for p in pnls if p > 0)
    l = -sum(p for p in pnls if p <= 0)
    return round(w / l, 2) if l > 0 else None


def stats(path, today):
    rows = []
    with open(path, newline='', encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            if not r.get('Entry time'):
                continue
            rows.append((ntdate(r['Entry time']), money(r['Profit'])))
    rows.sort(key=lambda x: x[0])
    pn = [p for _, p in rows]
    n = len(rows)
    start, end = rows[0][0].date(), rows[-1][0].date()
    weeks = max(1.0, (end - start).days / 7.0)
    months = OrderedDict()
    for t, p in rows:
        months.setdefault(t.strftime('%Y-%m'), []).append(p)
    cur_month = today.strftime('%Y-%m')
    mlist = []
    for m, ps in months.items():
        e = {'m': m, 'n': len(ps), 'net': round(sum(ps)), 'win': round(100.0 * sum(1 for p in ps if p > 0) / len(ps))}
        if m == cur_month:
            e['partial'] = True
        mlist.append(e)
    full = [e for e in mlist if not e.get('partial')]
    green = sum(1 for e in full if e['net'] > 0)
    red = len(full) - green
    years = []
    for y in sorted(set(t.year for t, _ in rows)):
        ps = [p for t, p in rows if t.year == y]
        ym = [e for e in full if e['m'].startswith(str(y))]
        years.append({'y': y, 'n': len(ps), 'win': round(100.0 * sum(1 for p in ps if p > 0) / len(ps), 1), 'pf': pf_of(ps),
                      'net': round(sum(ps)), 'dd': round(dd_of(ps)), 'green': sum(1 for e in ym if e['net'] > 0),
                      'red': sum(1 for e in ym if e['net'] <= 0)})
    ls = best = 0
    for p in pn:
        ls = ls + 1 if p <= 0 else 0
        best = max(best, ls)
    rs = rbest = 0
    for e in full:
        rs = rs + 1 if e['net'] <= 0 else 0
        rbest = max(rbest, rs)
    # equity curve: end of each week
    curve, cum, lastwk = [], 0.0, None
    for t, p in rows:
        cum += p
        wk = t.isocalendar()[:2]
        if curve and wk == lastwk:
            curve[-1] = [t.strftime('%Y-%m-%d'), round(cum)]
        else:
            curve.append([t.strftime('%Y-%m-%d'), round(cum)])
        lastwk = wk
    wins = [e['win'] for e in full]
    return {'n': n, 'win': round(100.0 * sum(1 for p in pn if p > 0) / n, 1), 'pf': pf_of(pn), 'net': round(sum(pn)), 'dd': round(dd_of(pn)),
            'perweek': round(n / weeks, 1), 'permonth': round(n / weeks * 52 / 12, 1), 'first': fmt_d(start), 'last': fmt_d(end),
            'start': start.isoformat(), 'end': end.isoformat(), 'green': green, 'red': red, 'fullmonths': len(full), 'months': mlist,
            'years': years, 'lossstreak': best, 'redstreak': rbest, 'monthwin_min': min(wins), 'monthwin_max': max(wins),
            'under50': sum(1 for w in wins if w < 50), 'curve': curve}


def usd(v):
    return ('−$' if v < 0 else '$') + '{:,}'.format(abs(int(round(v))))


def esc(s):
    return str(s).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')


def main():
    cfg = json.load(open(os.path.join(SRC, 'presets.json'), encoding='utf-8'))
    tpl = open(os.path.join(SRC, 'results-original.html'), encoding='utf-8').read()
    today = date.today()

    # ---- pieces of the original page ----
    head_css = tpl[tpl.index('<link rel="stylesheet" href="tailwind.css">'):tpl.index('<link rel="canonical"')]
    body_open = tpl[tpl.index('<body'):tpl.index('<div class="kfr">')]
    cta_footer = tpl[tpl.index('    <footer'):tpl.index('  </main>')]
    m = re.search(r'<div class="kfr-callout"><b>Run it yourself\.</b>.*?</div>', tpl, re.S)
    RUN_CALLOUT = m.group(0)
    i = tpl.index('function render(k)')
    render_js = tpl[i:tpl.index('function chrome()')]
    render_js = render_js.replace("document.querySelectorAll('.kfr-tog button').forEach(function (b) { b.setAttribute('aria-selected', b.dataset.k === k ? 'true' : 'false'); });", '')
    render_js = render_js.replace("try { localStorage.setItem(KEY, k); } catch (err) {}", '')
    render_js = re.sub(r"\$\('kfr-setup'\)\.textContent = [^\n]*\n", '', render_js)
    render_js = render_js.replace("'Hypothetical backtest, Knightfall V2 Runner on MNQ", "'Hypothetical backtest, Knightfall ' + d.name + ' preset (V2 Runner engine) on MNQ")
    render_js = render_js.replace("', after commission ($1.90 per contract, round trip) and 1-tick slippage on every fill, Flag Sizing on, daily loss limit $' + d.dll + '. ",
                                  "', after commission ($1.90 per contract, round trip) and 1-tick slippage on every fill, $' + d.risk + ' risk profile, daily loss limit $' + d.dll + '. ")
    extra_css = """
  <style>
    .kfr-hero{display:grid;grid-template-columns:1fr;gap:20px;align-items:start;margin-bottom:18px}
    @media (min-width:1024px){.kfr-hero{grid-template-columns:minmax(0,1fr) 300px;gap:28px}}
    .pz-grid{display:grid;gap:14px;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));margin-top:26px}
    .pz-card{display:flex;flex-direction:column;gap:10px;padding:20px;text-decoration:none;color:inherit;transition:border-color .15s}
    .pz-card:hover{border-color:rgba(255,107,31,.6)}
    .pz-card.feat{border-color:rgba(255,107,31,.45)}
    .pz-tag{font-size:10px;text-transform:uppercase;letter-spacing:.14em;color:var(--kl);font-weight:800}
    .pz-name{font-size:20px;font-weight:900;color:#fff}
    .pz-job{color:var(--ks);font-size:13.5px;line-height:1.55}
    .pz-pills{display:flex;flex-wrap:wrap;gap:6px}
    .pz-pill{font-size:11px;font-weight:800;color:#e4e4e7;border:1px solid var(--kline);border-radius:999px;padding:3px 9px}
    .pz-pill.o{color:var(--ka);border-color:rgba(255,107,31,.4)}
    .pz-st{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;border-top:1px solid var(--kline);padding-top:12px}
    .pz-st div{font-size:10px;color:var(--kl);text-transform:uppercase;letter-spacing:.08em;font-weight:800}
    .pz-st b{display:block;color:#fff;font-size:15px;letter-spacing:0;text-transform:none;margin-top:3px}
    .pz-go{font-size:13px;font-weight:800;color:var(--ka)}
    .pz-spark{position:relative;margin:auto -4px 0;height:92px;padding-bottom:16px}
    .pz-spark svg{width:100%;height:100%;display:block;overflow:visible}
    .pz-spark .yr{position:absolute;bottom:-2px;font-size:10px;font-weight:700;color:var(--kl)}
    .pz-spark .net{position:absolute;top:0;right:4px;font-size:12px;font-weight:800;color:var(--kp)}
    .pz-meta{display:flex;justify-content:space-between;font-size:11.5px;color:var(--km);margin-top:-2px}
    .pz-card:hover .pz-line{stroke-width:2.4}
    .pz-ways{display:grid;gap:12px;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));margin-top:22px}
    .pz-way{padding:18px}
    .pz-way b{display:block;color:#fff;font-size:15px;margin-bottom:6px}
    .pz-way span{color:var(--ks);font-size:13px;line-height:1.55}
    .pz-tbl{width:100%;border-collapse:collapse;font-size:14px}
    .pz-tbl th{font-size:10.5px;color:var(--kl);text-transform:uppercase;letter-spacing:.14em;font-weight:800;text-align:left;padding:12px 14px;border-bottom:1px solid var(--kline)}
    .pz-tbl td{padding:12px 14px;border-bottom:1px solid rgba(255,255,255,.06)}
    .pz-tbl td.o{color:var(--ka);font-weight:800}
    .pz-btn{display:inline-block;padding:12px 18px;border-radius:12px;font-weight:900;font-size:14px;text-decoration:none}
    .pz-btn.a{background:var(--ka);color:#000 !important}
    .pz-btn.b{border:1px solid var(--kline);color:#fff !important}
    .pz-back{font-size:13px;font-weight:700;color:var(--km) !important;text-decoration:none}
  </style>"""

    def page(title, desc, canon, body, scripts):
        return ('<!DOCTYPE html>\n<html lang="en" data-fx="a">\n<head>\n  <meta charset="UTF-8" />\n  <link rel="icon" type="image/png" href="logo.png" />\n'
                '  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>\n  <title>' + esc(title) + '</title>\n'
                '  <meta name="description" content="' + esc(desc) + '" />\n  <meta property="og:type" content="website" />\n'
                '  <meta property="og:title" content="' + esc(title) + '" />\n  <meta property="og:description" content="' + esc(desc) + '" />\n'
                '  <meta property="og:image" content="https://www.fsdxtrading.com/og-image-v3.png" />\n  <meta name="twitter:card" content="summary_large_image" />\n'
                '  ' + head_css + '<link rel="canonical" href="https://www.fsdxtrading.com/' + canon + '" />\n'
                '  <meta property="og:url" content="https://www.fsdxtrading.com/' + canon + '" />\n  <script src="analytics.js"></script>\n' + extra_css + '\n</head>\n'
                + body_open + '<div class="kfr">\n' + body + '\n      </div>\n    </div>\n' + cta + cta_footer + '  </main>\n' + scripts + '\n</body>\n</html>\n')

    cta = """      <section class="py-12 px-6 md:px-12 border-t border-white/10 bg-gradient-to-b from-zinc-950/40 to-black">
        <div class="max-w-3xl mx-auto text-center">
          <h2 class="text-2xl md:text-3xl font-black text-white leading-tight">Pick a preset. Load it in one click.</h2>
          <p class="text-zinc-400 text-sm mt-3 leading-relaxed max-w-xl mx-auto">Knightfall on NinjaTrader&nbsp;8 comes with every preset. Run one as is, change it, or build your own.</p>
          <div class="mt-7 flex flex-col sm:flex-row gap-3 justify-center">
            <a href="knightfall-nt8.html" class="bg-green-500 hover:bg-green-400 transition text-black font-extrabold px-8 py-4 rounded-2xl shadow-lg shadow-green-500/10">See Knightfall for NinjaTrader 8 &rarr;</a>
            <a href="presets.html" class="border border-white/20 hover:bg-white/10 transition px-6 py-4 rounded-2xl font-medium text-white">Members: download presets</a>
          </div>
          <p class="text-[11px] text-zinc-400 mt-5 max-w-xl mx-auto leading-relaxed">Trading futures involves substantial risk of loss and is not suitable for every investor. Past performance is not necessarily indicative of future results.</p>
        </div>
      </section>
"""
    scripts_common = """  <script>
    function toggleMobileMenu() { document.getElementById('sidebar-panel').classList.toggle('-translate-x-full'); }
  </script>
  <script src="nav-loader.js?v=20261126a"></script>"""

    cards = []
    for p in cfg['presets']:
        s = stats(os.path.join(SRC, p['csv']), today)
        out_csv = 'preset-' + p['id'] + '.csv'
        shutil.copyfile(os.path.join(SRC, p['csv']), os.path.join(ROOT, out_csv))
        pills = ['$' + '{:,}'.format(p['risk']) + ' risk', '$' + '{:,}'.format(p['dll']) + ' DLL', str(p['trades']) + (' trade' if p['trades'] == 1 else ' trades'),
                 'until ' + p['cutoff'], 'close ≤' + str(p['close'])]
        o = []
        if p['trades'] != 2: o.append(pills[2])
        if p['cutoff'] != '1:00 PM': o.append(pills[3])
        if p['close'] != 60: o.append(pills[4])
        card = {'id': p['id'], 'name': p['name'], 'file': p['file'], 'job': p['job'], 'feat': bool(p.get('feat')), 'pills': pills, 'o': o,
                'n': s['n'], 'net': s['net'], 'pf': s['pf'], 'dd': s['dd'], 'win': s['win'], 'first': s['first'], 'last': s['last'],
                'green': s['green'], 'fullmonths': s['fullmonths'], 'y0': s['start'][:4], 'y1': s['end'][:4],
                'spark': [v for v in __import__('itertools').accumulate(e['net'] for e in s['months'])]}
        cards.append(card)

        # ---- preset page ----
        data = dict(s); data.update({'name': p['name'], 'risk': p['risk'], 'dll': p['dll'], 'csv': out_csv})
        w = p['wf']
        diff = [['Risk profile', '$400', '$' + '{:,}'.format(p['risk'])], ['Daily loss limit', '$700', '$' + '{:,}'.format(p['dll'])]] + p['diff']
        diff_rows = ''.join('<tr><td>' + esc(a) + '</td><td>' + esc(b) + '</td><td class="' + ('o' if b != c else '') + '">' + esc(c) + '</td></tr>' for a, b, c in diff)
        body = f"""
      <section class="kfr-sec" style="padding-top:56px">
        <div class="kfr-wrap">
          <a class="pz-back" href="results.html">&larr; All presets</a>
          <div class="kfr-hero" style="margin-top:14px">
          <div>
          <div class="kfr-eb">Knightfall preset · {esc(cfg['market'])} · NinjaTrader 8 backtest</div>
          <h1>{esc(p['name'])}.<br><em>{esc(p['job'].split('.')[0])}.</em></h1>
          <p class="kfr-lead">{esc(p['who'])}</p>
          <p class="kfr-small" style="margin:10px 0 0;color:var(--kp);font-weight:600">Knightfall {esc(cfg['version'])} · backtest updated {esc(cfg['updated'])} · <span id="kfr-n">—</span> trades</p>
          <div class="kfr-net-badge">Every figure is net of commission ($1.90 per contract, round trip) and 1 tick of slippage on every fill.</div>
          <div style="margin-top:18px;display:flex;gap:10px;flex-wrap:wrap"><a class="pz-btn a" href="presets.html">Members: download this preset</a><a class="pz-btn b" href="#data">Download the trades (CSV)</a></div>
          </div>
          <aside class="kfr-card" style="padding:18px 20px">
            <div style="color:var(--kp);text-transform:uppercase;letter-spacing:.2em;font-size:10px;font-weight:700;margin-bottom:10px">// Settings that differ from V2 Runner</div>
            <table class="pz-tbl" style="font-size:13px"><tr><th></th><th>V2</th><th>This</th></tr>{diff_rows}</table>
            <p style="color:var(--km);font-size:11.5px;line-height:1.6;margin:10px 0 0">Everything else is the V2 Runner engine: same grading, stops, targets and trail.</p>
          </aside>
          </div>
          <div class="kfr-facts">
            <div class="kfr-card kfr-fact"><div class="k">Win rate</div><div class="v" style="color:var(--kp)" id="kfr-win"></div><div class="s" id="kfr-win-s"></div></div>
            <div class="kfr-card kfr-fact"><div class="k">Trades</div><div class="v" id="kfr-pw"></div><div class="s" id="kfr-pw-s"></div></div>
            <div class="kfr-card kfr-fact"><div class="k">Green months</div><div class="v" id="kfr-gm"></div><div class="s" id="kfr-gm-s"></div></div>
            <div class="kfr-card kfr-fact"><div class="k">Net · max drawdown</div><div class="v" id="kfr-net"></div><div class="s" id="kfr-net-s"></div></div>
          </div>
        </div>
      </section>
""" + tpl[tpl.index('      <section class="kfr-sec" id="months">'):tpl.index('      <section class="kfr-sec" id="data">')].replace(RUN_CALLOUT, '<div class="kfr-callout"><b>Run it yourself.</b> In NinjaTrader&nbsp;8, open the Strategy Analyzer, pick KnightfallORB and set <b>Preset File</b> to ' + esc(p['name']) + '. You get this same backtest. Change a setting and the numbers change with it.</div>') + f"""
      <section class="kfr-sec" id="tested">
        <div class="kfr-wrap">
          <h2><span class="kfr-num">04</span>Tested on data it never saw</h2>
          <p class="kfr-lead">Before a preset makes the list, we test it two ways on out-of-sample data: periods the settings were never tuned on.</p>
          <div class="kfr-facts" style="grid-template-columns:repeat(auto-fill,minmax(240px,1fr))">
            <div class="kfr-card kfr-fact"><div class="k">Rolling walk-forward</div><div class="v">{esc(w['win6'])}</div><div class="s">6-month unseen windows positive, May 2021 to Dec 2026 (2 years in, 6 months out, rolled forward). Unseen total {usd(w['roll_net'])} · max drawdown {usd(w['roll_dd'])} · PF {w['roll_pf']:.2f}.</div></div>
            <div class="kfr-card kfr-fact"><div class="k">70 / 30 split</div><div class="v">{usd(w['te_yr'])}<span style="font-size:14px;color:var(--km)"> / yr</span></div><div class="s">Unseen last 30% (Aug 2024 to Dec 2026): PF {w['te_pf']:.2f}, max drawdown {usd(w['te_dd'])}. First 70%: {usd(w['tr_yr'])} / yr, PF {w['tr_pf']:.2f}, max drawdown {usd(w['tr_dd'])}.</div></div>
            <div class="kfr-card kfr-fact"><div class="k">Other splits</div><div class="v">6 of 6</div><div class="s">Profitable in the unseen part of every split we ran: 60/40, 65/35, 70/30, 75/25, 80/20, and reversed (newest data in, oldest data out).</div></div>
          </div>
          <p class="kfr-small" style="margin-top:12px">Out-of-sample tests run on our research engine, which matches NinjaTrader's Strategy Analyzer on this preset within 0.4% of net profit. Out-of-sample testing lowers the risk of curve fitting; it does not remove it. The presets were chosen with the full history in view.</p>
        </div>
      </section>

      <section class="kfr-sec" id="data">
        <div class="kfr-wrap">
          <h2>Check the numbers yourself</h2>
          <p class="kfr-lead">Every trade from this preset, exported straight from NinjaTrader's Strategy Analyzer. Load the file into the <a href="converter.html">Trade Importer</a> or any spreadsheet, or run the same backtest yourself: Strategy Analyzer &rarr; KnightfallORB &rarr; Preset File &rarr; {esc(p['name'])}.</p>
          <div class="kfr-dl"><a href="{out_csv}" download>{esc(p['name'])} · all trades (CSV)</a></div>
          <p class="kfr-small" style="margin-top:14px">The <a href="track-record.html">live track record</a> follows the All-Around preset only. Other presets take mostly the same trades at different sizes, so their results differ. Updated {esc(cfg['updated'])} · Knightfall {esc(cfg['version'])}.</p>
        </div>
      </section>

      <div class="kfr-wrap kfr-disc" id="kfr-disc"></div>"""
        js = scripts_common + """
  <script>
  (function () {
    var D = { p: """ + json.dumps(data, separators=(',', ':')) + """ };
    var $ = function (id) { return document.getElementById(id); };
    var usd = function (v) { return (v < 0 ? '−$' : '$') + Math.abs(Math.round(v)).toLocaleString(); };
    var MON = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
    var md = function (iso) { var p = iso.split('-'); return (+p[1]) + '/' + (+p[2]) + '/' + p[0]; };
    """ + render_js + """
    render('p');
  })();
  </script>"""
        html = page('Knightfall ' + p['name'].replace(' · ', ' ') + ' preset — backtest | FSD-X',
                    'Knightfall ' + p['name'] + ' preset backtest on MNQ, NinjaTrader 8, ' + s['first'] + ' to ' + s['last'] + ', net of commission and slippage: '
                    + '{:,}'.format(s['n']) + ' trades, ' + str(round(s['win'])) + '% win rate, profit factor ' + '{:.2f}'.format(s['pf']) + '. Hypothetical results.',
                    'preset-' + p['id'] + '.html', body, js)
        open(os.path.join(ROOT, 'preset-' + p['id'] + '.html'), 'w', encoding='utf-8').write(html)
        print('preset-' + p['id'] + '.html', s['n'], s['net'], s['dd'], s['pf'], s['first'], '->', s['last'])

    # ---- presets-data.js ----
    js_data = ('/* Generated by presets-src/build_presets.py. Do not edit by hand. */\nwindow.FSDX_PRESETS = '
               + json.dumps({'updated': cfg['updated'], 'version': cfg['version'], 'market': cfg['market'], 'presets': cards}, ensure_ascii=False, indent=1) + ';\n')
    open(os.path.join(ROOT, 'presets-data.js'), 'w', encoding='utf-8').write(js_data)

    # ---- results.html hub ----
    first = min(c['first'] for c in cards)  # display only
    hub = """
      <section class="kfr-sec" style="padding-top:64px">
        <div class="kfr-wrap">
          <div class="kfr-eb">Knightfall · NinjaTrader 8 · MNQ backtests</div>
          <h1>Pick a preset.<br><em>See exactly how it trades.</em></h1>
          <p class="kfr-lead">A preset is a full set of Knightfall settings built for one job: account size, pace, and how much drawdown you can handle. Every preset runs the same V2 Runner engine. Open one to see it month by month, year by year, and on data it was never tuned on.</p>
          <div class="kfr-net-badge">Every figure is a NinjaTrader 8 backtest, net of commission ($1.90 per contract, round trip) and 1 tick of slippage on every fill. Updated """ + esc(cfg['updated']) + """.</div>
          <div class="pz-grid" id="pz-grid"></div>
          <p class="kfr-small" style="margin-top:14px">Max DD = deepest closed-trade drawdown in the backtest. It is not a ceiling; plan for worse. Hypothetical results.</p>
        </div>
      </section>

      <section class="kfr-sec">
        <div class="kfr-wrap">
          <h2><span class="kfr-num">01</span>Run it your way</h2>
          <div class="pz-ways">
            <div class="kfr-card pz-way"><b>Use a preset</b><span>Pick the one built for your account. Load it in the Knightfall window in one click.</span></div>
            <div class="kfr-card pz-way"><b>Build your own</b><span>Every setting stays editable. Save your version as a preset and share the file.</span></div>
            <div class="kfr-card pz-way"><b>Check it yourself</b><span>Run any preset in NinjaTrader's Strategy Analyzer, or see this year's stats right on your chart.</span></div>
            <div class="kfr-card pz-way"><b>Auto or hands-on</b><span>Let it run, or take trades yourself with ARM and TAKE. Same levels either way.</span></div>
          </div>
        </div>
      </section>

      <section class="kfr-sec">
        <div class="kfr-wrap">
          <h2><span class="kfr-num">02</span>How we test a preset</h2>
          <p class="kfr-lead">A preset only makes the list if it holds up on data its settings never saw.</p>
          <div class="pz-ways">
            <div class="kfr-card pz-way"><b>Rolling walk-forward</b><span>2 years in, the next 6 months unseen, rolled forward from 2021 to now. Every full 6-month window was positive for every preset.</span></div>
            <div class="kfr-card pz-way"><b>70 / 30 split</b><span>The first 70% of the data in, the last 30% unseen. Every preset was profitable in the unseen 30%.</span></div>
            <div class="kfr-card pz-way"><b>Every other split</b><span>60/40, 65/35, 75/25, 80/20 and a reversed split. Profitable in the unseen part of every one.</span></div>
            <div class="kfr-card pz-way"><b>Matched in NinjaTrader</b><span>Every preset re-run in NinjaTrader's Strategy Analyzer. The numbers on these pages come from those runs.</span></div>
          </div>
          <p class="kfr-small" style="margin-top:12px">Out-of-sample testing lowers the risk of curve fitting; it does not remove it. The presets were chosen with the full history in view. The <a href="track-record.html">live track record</a> follows the All-Around preset.</p>
        </div>
      </section>

      <div class="kfr-wrap kfr-disc">Hypothetical backtest results, Knightfall presets on MNQ, NinjaTrader 8 Strategy Analyzer, after commission ($1.90 per contract, round trip) and 1-tick slippage on every fill. Hypothetical or simulated performance results have certain limitations. Unlike an actual performance record, simulated results do not represent actual trading, and may have under- or over-compensated for the impact of certain market factors such as liquidity. Simulated trading programs are designed with the benefit of hindsight. No representation is being made that any account will or is likely to achieve profits or losses similar to those shown. Futures trading involves substantial risk of loss and is not suitable for every investor.</div>"""
    hub_js = scripts_common + """
  <script src="presets-data.js"></script>
  <script>
  (function () {
    var P = window.FSDX_PRESETS; if (!P) return;
    var usd = function (v) { return (v < 0 ? '−$' : '$') + Math.abs(Math.round(v)).toLocaleString(); };
    var gid = 0;
    function spark(p) {
      var v = [0].concat(p.spark), W = 300, H = 74, lo = Math.min.apply(null, v), hi = Math.max.apply(null, v);
      var x = function (i) { return (i / (v.length - 1) * W).toFixed(1); };
      var y = function (val) { return (4 + (hi - val) / ((hi - lo) || 1) * (H - 8)).toFixed(1); };
      var pts = v.map(function (val, i) { return x(i) + ',' + y(val); }).join(' ');
      var c = p.feat ? '#FF6B1F' : '#34D399', id = 'pzg' + (gid++);
      // running peak = shows drawdowns as the gap under the high-water line
      var pk = -1e12, peak = v.map(function (val, i) { pk = Math.max(pk, val); return x(i) + ',' + y(pk); }).join(' ');
      return '<div class="pz-spark"><svg viewBox="0 0 ' + W + ' ' + H + '" preserveAspectRatio="none">'
        + '<defs><linearGradient id="' + id + '" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="' + c + '" stop-opacity=".35"/><stop offset="1" stop-color="' + c + '" stop-opacity="0"/></linearGradient></defs>'
        + '<line x1="0" x2="' + W + '" y1="' + y(0) + '" y2="' + y(0) + '" stroke="rgba(255,255,255,.08)" stroke-dasharray="3 3"/>'
        + '<polygon fill="url(#' + id + ')" points="0,' + y(0) + ' ' + pts + ' ' + W + ',' + y(0) + '"/>'
        + '<polyline fill="none" stroke="rgba(255,255,255,.18)" stroke-width="1" points="' + peak + '"/>'
        + '<polyline class="pz-line" fill="none" stroke="' + c + '" stroke-width="1.8" stroke-linejoin="round" points="' + pts + '"/>'
        + '<circle cx="' + W + '" cy="' + y(v[v.length - 1]) + '" r="3" fill="' + c + '"/></svg>'
        + '<span class="yr" style="left:4px">' + p.y0 + '</span><span class="yr" style="right:4px">' + p.y1 + '</span></div>';
    }
    document.getElementById('pz-grid').innerHTML = P.presets.map(function (p) {
      return '<a class="kfr-card pz-card' + (p.feat ? ' feat' : '') + '" href="preset-' + p.id + '.html">'
        + '<div class="pz-tag">' + P.market + (p.feat ? ' · <span style="color:#FF6B1F">most used</span>' : '') + '</div>'
        + '<div class="pz-name">' + p.name.replace('&', '&amp;') + '</div>'
        + '<div class="pz-job">' + p.job + '</div>'
        + '<div class="pz-pills">' + p.pills.map(function (x) { return '<span class="pz-pill' + (p.o.indexOf(x) >= 0 ? ' o' : '') + '">' + x + '</span>'; }).join('') + '</div>'
        + spark(p)
        + '<div class="pz-meta"><span>' + p.green + ' of ' + p.fullmonths + ' months green</span><span>' + p.n.toLocaleString() + ' trades</span></div>'
        + '<div class="pz-st"><div>Net<b>' + usd(p.net) + '</b></div><div>PF<b>' + p.pf.toFixed(2) + '</b></div><div>Max DD<b>' + usd(p.dd) + '</b></div><div>Win<b>' + Math.round(p.win) + '%</b></div></div>'
        + '<div class="pz-go">See the full backtest &rarr;</div></a>';
    }).join('');
  })();
  </script>"""
    html = page('Knightfall Presets — Backtest Results | FSD-X',
                'Knightfall presets for NinjaTrader 8: All-Around, Slow & Grow, Sprinter, 100K, 150K and Live. NinjaTrader 8 backtests on MNQ, net of commission and slippage, each tested out of sample. Hypothetical results.',
                'results.html', hub, hub_js)
    open(os.path.join(ROOT, 'results.html'), 'w', encoding='utf-8').write(html)
    print('results.html + presets-data.js written')


if __name__ == '__main__':
    main()
