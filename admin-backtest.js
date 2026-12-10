/* ==========================================================================
   admin-backtest.js — Admin → Track Record → Backtest Results
   Drop in the NinjaTrader Strategy Analyzer Trades-grid export for each setup
   (Steady / Standard), check the numbers, publish. results.html reads the
   published data live from the worker (/api/backtest-results) and serves the
   CSV downloads from /api/backtest-csv. Same math as build_results_page.py.
   Publishing keeps the previous version, so "Revert" puts it back.
   ========================================================================== */
(function () {
  'use strict';
  var API = 'https://nexus-validator.dfuentes4211.workers.dev';
  var KEYS = ['steady', 'standard'];
  var DEFAULTS = {
    steady:   { name: 'Steady',   risk: 250, dll: 500 },
    standard: { name: 'Standard', risk: 400, dll: 700 }
  };
  var LIVE = null, PREV = null, LOG = [];
  var NEW = { steady: null, standard: null };   // { csv, T, stats, check }

  function $(id) { return document.getElementById(id); }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
    return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function usd(v) { return (v < 0 ? '−$' : '$') + Math.abs(Math.round(v)).toLocaleString('en-US'); }
  function token() { try { return localStorage.getItem('fsdx_token') || ''; } catch (e) { return ''; } }

  // Python round(): half to even, so figures match build_results_page.py.
  function pyRound(x, nd) {
    var f = Math.pow(10, nd || 0), m = x * f, r = Math.round(m);
    if (Math.abs(m - Math.trunc(m)) === 0.5) r = 2 * Math.round(m / 2);
    return r / f;
  }

  // ── CSV ──────────────────────────────────────────────────────────────────
  function splitLine(line) {
    var out = [], cur = '', q = false;
    for (var i = 0; i < line.length; i++) {
      var c = line[i];
      if (q) { if (c === '"') { if (line[i + 1] === '"') { cur += '"'; i++; } else q = false; } else cur += c; }
      else if (c === '"') q = true;
      else if (c === ',') { out.push(cur); cur = ''; }
      else cur += c;
    }
    out.push(cur);
    return out;
  }
  function money(s) {
    s = String(s || '').trim().replace(/\$/g, '').replace(/,/g, '');
    var neg = /^[(-]/.test(s);
    var v = parseFloat(s.replace(/[()-]/g, '')) || 0;
    return neg ? -v : v;
  }
  // "6/26/2019 12:35:00 PM" → { y, mo, d, h, mi, ms } with ms as a UTC stamp of the wall-clock time.
  function ntTime(s) {
    var m = String(s || '').trim().match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})\s+(\d{1,2}):(\d{2}):(\d{2})\s*(AM|PM)$/i);
    if (!m) return null;
    var h = +m[4] % 12; if (/pm/i.test(m[7])) h += 12;
    var o = { y: +m[3], mo: +m[1], d: +m[2], h: h, mi: +m[5] };
    o.ms = Date.UTC(o.y, o.mo - 1, o.d, h, o.mi, +m[6]);
    return o;
  }
  function pad(n) { return (n < 10 ? '0' : '') + n; }
  function iso(t) { return t.y + '-' + pad(t.mo) + '-' + pad(t.d); }
  var MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  function nice(t) { return MON[t.mo - 1] + ' ' + t.d + ', ' + t.y; }

  function parse(text) {
    text = text.replace(/^﻿/, '');
    var lines = text.split(/\r?\n/).filter(function (l) { return l.trim(); });
    if (!lines.length) throw new Error('Empty file.');
    var H = splitLine(lines[0]).map(function (h) { return h.trim(); });
    var ix = function (n) { return H.indexOf(n); };
    var need = ['Trade number', 'Profit', 'Entry time', 'Exit time'];
    need.forEach(function (n) { if (ix(n) < 0) throw new Error('Missing "' + n + '" column. Export the Trades grid from the Strategy Analyzer.'); });
    var T = [], comm = 0, inst = {}, strat = {};
    for (var i = 1; i < lines.length; i++) {
      var r = splitLine(lines[i]);
      if (!/^\d+$/.test((r[ix('Trade number')] || '').trim())) continue;
      var et = ntTime(r[ix('Entry time')]), xt = ntTime(r[ix('Exit time')]);
      if (!et || !xt) throw new Error('Row ' + (i + 1) + ': unreadable entry/exit time.');
      T.push({ pnl: money(r[ix('Profit')]), et: et, xt: xt });
      if (ix('Commission') >= 0) comm += Math.abs(money(r[ix('Commission')]));
      if (ix('Instrument') >= 0) inst[r[ix('Instrument')]] = 1;
      if (ix('Strategy') >= 0) strat[r[ix('Strategy')]] = 1;
    }
    if (!T.length) throw new Error('No trades found. Is this a Trades-grid export?');
    T.sort(function (a, b) { return a.xt.ms - b.xt.ms; });
    return { T: T, check: { commission: comm, instrument: Object.keys(inst).join(', '), strategy: Object.keys(strat).join(', ') } };
  }

  // ── Stats (port of build_results_page.stats) ─────────────────────────────
  function maxdd(P) { var eq = 0, pk = 0, d = 0; P.forEach(function (p) { eq += p; pk = Math.max(pk, eq); d = Math.min(d, eq - pk); }); return d; }
  // Neumaier-compensated, like Python 3.12+ sum(), so half-dollar months round the same way.
  function sum(a) {
    var s = 0, c = 0;
    for (var i = 0; i < a.length; i++) { var v = a[i], t = s + v; c += Math.abs(s) >= Math.abs(v) ? (s - t) + v : (v - t) + s; s = t; }
    return s + c;
  }
  function wins(a) { return a.filter(function (p) { return p > 0; }).length; }

  function stats(T, s, key) {
    var P = T.map(function (t) { return t.pnl; });
    var gp = sum(P.filter(function (p) { return p > 0; })), gl = -sum(P.filter(function (p) { return p < 0; }));
    var M = {}, mo = [];
    T.forEach(function (t) { var k = t.xt.y + '-' + pad(t.xt.mo); if (!M[k]) { M[k] = []; mo.push(k); } M[k].push(t.pnl); });
    var months = mo.map(function (k) { var v = M[k]; return { m: k, n: v.length, net: pyRound(sum(v)), win: pyRound(100 * wins(v) / v.length) }; });
    var end = T[T.length - 1].xt;
    if (end.d < 25) months[months.length - 1].partial = true;
    var full = months.filter(function (m) { return !m.partial; });
    var Y = {}, yo = [];
    T.forEach(function (t) { if (!Y[t.xt.y]) { Y[t.xt.y] = []; yo.push(t.xt.y); } Y[t.xt.y].push(t.pnl); });
    var years = yo.map(function (y) {
      var v = Y[y], g = sum(v.filter(function (p) { return p > 0; })), l = -sum(v.filter(function (p) { return p < 0; }));
      var ms = full.filter(function (m) { return m.m.indexOf(String(y)) === 0; });
      return { y: y, n: v.length, win: pyRound(100 * wins(v) / v.length, 1), pf: l ? pyRound(g / l, 2) : null, net: pyRound(sum(v)),
               dd: pyRound(maxdd(v)), green: ms.filter(function (m) { return m.net > 0; }).length, red: ms.filter(function (m) { return m.net < 0; }).length };
    });
    var run = 0, streak = 0; P.forEach(function (p) { run = p <= 0 ? run + 1 : 0; streak = Math.max(streak, run); });
    var rrun = 0, rstreak = 0; full.forEach(function (m) { rrun = m.net < 0 ? rrun + 1 : 0; rstreak = Math.max(rstreak, rrun); });
    var days = Math.floor((T[T.length - 1].xt.ms - T[0].et.ms) / 86400000);
    var weeks = days / 7, span = months.length;
    var eq = 0, curve = T.map(function (t) { eq += t.pnl; return [iso(t.xt), pyRound(eq)]; });
    var c3 = curve.filter(function (_, i) { return i % 3 === 0; });
    if (curve.length % 3 !== 1) c3.push(curve[curve.length - 1]);
    return {
      name: s.name, risk: s.risk, dll: s.dll, csv: 'knightfall-' + key + '.csv', n: T.length,
      win: pyRound(100 * wins(P) / P.length, 1), pf: pyRound(gp / gl, 2), net: pyRound(sum(P)), dd: pyRound(maxdd(P)),
      perweek: pyRound(T.length / weeks, 1), permonth: pyRound(T.length / span, 1),
      first: nice(T[0].et), last: nice(end), start: iso(T[0].et), end: iso(end),
      green: full.filter(function (m) { return m.net > 0; }).length, red: full.filter(function (m) { return m.net < 0; }).length, fullmonths: full.length,
      months: months, years: years, lossstreak: streak, redstreak: rstreak,
      monthwin_min: Math.min.apply(null, full.map(function (m) { return m.win; })),
      monthwin_max: Math.max.apply(null, full.map(function (m) { return m.win; })),
      under50: full.filter(function (m) { return m.win < 50; }).length, curve: c3
    };
  }

  // ── UI ───────────────────────────────────────────────────────────────────
  var CSS = '#btr{background:#09090b;border:1px solid rgba(96,165,250,.25);border-radius:16px;padding:18px 20px;margin-bottom:24px}' +
    '#btr .eb{font-size:10px;letter-spacing:.14em;text-transform:uppercase;color:rgba(96,165,250,.8);font-weight:700}' +
    '#btr .sub{font-size:11px;color:#71717a;margin-top:2px}' +
    '#btr .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:14px;margin-top:14px}' +
    '#btr .slot{border:1px solid rgba(255,255,255,.08);border-radius:14px;padding:14px;background:rgba(255,255,255,.02)}' +
    '#btr .slot h4{font-size:13px;font-weight:900;color:#fff;margin:0 0 10px}' +
    '#btr .row{display:flex;gap:8px;margin-bottom:10px}#btr .row label{flex:1;min-width:0;font-size:10px;color:#71717a;text-transform:uppercase;letter-spacing:.08em;font-weight:700}' +
    '#btr input[type=text],#btr input[type=number]{box-sizing:border-box;width:100%;margin-top:4px;background:#000;border:1px solid rgba(255,255,255,.1);color:#fff;font-size:12px;padding:7px 9px;border-radius:8px}' +
    '#btr .drop{display:block;border:2px dashed rgba(255,255,255,.1);border-radius:12px;padding:14px;text-align:center;cursor:pointer;font-size:11.5px;color:#a1a1aa}' +
    '#btr .drop:hover{border-color:rgba(96,165,250,.5)}#btr .drop.on{border-color:rgba(74,222,128,.45);color:#d4d4d8}' +
    '#btr .kv{display:grid;grid-template-columns:auto 1fr;gap:3px 12px;font-size:11.5px;margin-top:10px}#btr .kv span{color:#71717a}#btr .kv b{color:#e4e4e7;font-weight:600}' +
    '#btr .up{color:#4ade80}#btr .dn{color:#f87171}#btr .warn{margin-top:10px;font-size:11.5px;padding:9px 11px;border-radius:10px;background:rgba(248,113,113,.08);border:1px solid rgba(248,113,113,.3);color:#fca5a5}' +
    '#btr .ok{margin-top:10px;font-size:11.5px;padding:9px 11px;border-radius:10px;background:rgba(74,222,128,.06);border:1px solid rgba(74,222,128,.25);color:#86efac}' +
    '#btr .bar{display:flex;flex-wrap:wrap;align-items:center;gap:10px;margin-top:16px}' +
    '#btr button{font-size:11px;font-weight:900;text-transform:uppercase;letter-spacing:.06em;padding:10px 16px;border-radius:10px;cursor:pointer;border:1px solid rgba(255,255,255,.1);background:#18181b;color:#d4d4d8}' +
    '#btr button.go{background:#60a5fa;border-color:#60a5fa;color:#000}#btr button:disabled{opacity:.4;cursor:not-allowed}' +
    '#btr .msg{font-size:11.5px;color:#a1a1aa}#btr a{color:#93c5fd}#btr .log{margin-top:12px;font-size:10.5px;color:#52525b}';

  function liveLine(k) {
    var d = LIVE && LIVE[k];
    if (!d) return '<span>Live</span><b>Not published yet (page shows its built-in data)</b>';
    return '<span>Live</span><b>' + d.n.toLocaleString() + ' trades · ' + esc(d.first) + ' – ' + esc(d.last) + ' · ' + usd(d.net) + '</b>';
  }

  function slotHtml(k) {
    var cur = (LIVE && LIVE[k]) || DEFAULTS[k];
    return '<div class="slot"><h4>' + esc(DEFAULTS[k].name) + ' slot</h4>' +
      '<div class="row"><label>Name<input type="text" id="btr-' + k + '-name" value="' + esc(cur.name) + '"></label>' +
      '<label>Risk $<input type="number" id="btr-' + k + '-risk" value="' + esc(cur.risk) + '"></label>' +
      '<label>Daily loss limit $<input type="number" id="btr-' + k + '-dll" value="' + esc(cur.dll) + '"></label></div>' +
      '<label class="drop" id="btr-' + k + '-drop" for="btr-' + k + '-file">Drop the NinjaTrader Trades-grid export (.csv)<br><span style="color:#52525b">Leave empty to keep the live file</span></label>' +
      '<input type="file" id="btr-' + k + '-file" accept=".csv" style="display:none">' +
      '<div class="kv">' + liveLine(k) + '</div><div id="btr-' + k + '-out"></div></div>';
  }

  function render() {
    var root = $('btr-root'); if (!root) return;
    root.innerHTML = '<div id="btr"><div style="display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px">' +
      '<div><div class="eb">// Backtest Results · results.html</div><div class="sub">Drop a new export into a slot, check the numbers, publish. The page and its CSV downloads update right away.</div></div>' +
      '<a href="results.html" target="_blank" style="font-size:11px;font-weight:700">View page ↗</a></div>' +
      '<div class="grid">' + KEYS.map(slotHtml).join('') + '</div>' +
      '<div class="row" style="margin-top:14px;max-width:320px"><label>Knightfall version shown on the page<input type="text" id="btr-version" value="' + esc((LIVE && LIVE.version) || '') + '" placeholder="e.g. v1.4.17"></label></div>' +
      '<div class="bar"><button class="go" id="btr-pub">Publish to results page</button>' +
      '<button id="btr-revert"' + (PREV ? '' : ' disabled') + '>Revert to previous' + (PREV ? ' (' + esc(PREV.updated || '') + ')' : '') + '</button>' +
      '<span class="msg" id="btr-msg"></span></div>' +
      '<div class="log">' + LOG.slice(0, 3).map(function (l) {
        return esc(new Date(l.at).toLocaleString()) + ' · ' + esc(l.action || 'publish') + (l.steady ? ' · steady ' + l.steady.n + ' to ' + esc(l.steady.end) + ' · standard ' + l.standard.n + ' to ' + esc(l.standard.end) : '');
      }).join('<br>') + '</div></div>';
    KEYS.forEach(function (k) {
      $('btr-' + k + '-file').addEventListener('change', function (e) { onFile(k, e.target.files[0]); e.target.value = ''; });
      ['name', 'risk', 'dll'].forEach(function (f) { $('btr-' + k + '-' + f).addEventListener('input', function () { if (NEW[k]) showSlot(k); }); });
    });
    $('btr-pub').addEventListener('click', publish);
    $('btr-revert').addEventListener('click', revert);
    if (!document.getElementById('btr-css')) { var st = document.createElement('style'); st.id = 'btr-css'; st.textContent = CSS; document.head.appendChild(st); }
  }

  function settings(k) {
    return { name: $('btr-' + k + '-name').value.trim() || DEFAULTS[k].name,
             risk: Math.round(+$('btr-' + k + '-risk').value) || DEFAULTS[k].risk,
             dll: Math.round(+$('btr-' + k + '-dll').value) || 0 };
  }

  function showSlot(k) {
    var x = NEW[k], out = $('btr-' + k + '-out');
    if (!x) { out.innerHTML = ''; return; }
    if (x.error) { out.innerHTML = '<div class="warn">' + esc(x.error) + '</div>'; return; }
    var s = x.stats = stats(x.T, settings(k), k), old = LIVE && LIVE[k];
    var diff = function (a, b, f) { if (b == null) return ''; var d = a - b; return d ? ' <span class="' + (d > 0 ? 'up' : 'dn') + '">(' + (d > 0 ? '+' : '') + f(d) + ')</span>' : ''; };
    var h = '<div class="kv">' +
      '<span>New file</span><b>' + esc(x.fileName) + '</b>' +
      '<span>Trades</span><b>' + s.n.toLocaleString() + diff(s.n, old && old.n, String) + '</b>' +
      '<span>Range</span><b>' + esc(s.first) + ' – ' + esc(s.last) + '</b>' +
      '<span>Win · PF</span><b>' + s.win + '% · ' + s.pf.toFixed(2) + '</b>' +
      '<span>Net</span><b>' + usd(s.net) + diff(s.net, old && old.net, usd) + '</b>' +
      '<span>Max drawdown</span><b>' + usd(s.dd) + '</b>' +
      '<span>Green months</span><b>' + s.green + ' of ' + s.fullmonths + '</b>' +
      '<span>Instrument</span><b>' + esc(x.check.instrument || '—') + ' · ' + esc(x.check.strategy || '—') + '</b>' +
      '<span>Commission</span><b>' + usd(x.check.commission) + '</b></div>';
    if (!x.check.commission) {
      h += '<div class="warn"><b>Commission is $0 in this export.</b> The results page says every figure is after $1.90/contract commission and 1-tick slippage. Re-run the Strategy Analyzer with commission and slippage on, then re-export. Publishing this would overstate the results.' +
        '<label style="display:block;margin-top:6px;color:#a1a1aa"><input type="checkbox" id="btr-' + k + '-override"> I know. Publish it anyway.</label></div>';
    } else {
      h += '<div class="ok">Commission found. Make sure slippage was 1 tick — it can\'t be read from the export.</div>';
    }
    out.innerHTML = h;
  }

  function onFile(k, f) {
    if (!f) return;
    var rd = new FileReader();
    rd.onload = function () {
      try { var p = parse(String(rd.result)); NEW[k] = { csv: String(rd.result), T: p.T, check: p.check, fileName: f.name }; }
      catch (e) { NEW[k] = { error: f.name + ': ' + e.message }; }
      $('btr-' + k + '-drop').classList.toggle('on', !!(NEW[k] && !NEW[k].error));
      showSlot(k); crossCheck();
    };
    rd.readAsText(f);
  }

  function crossCheck() {
    var a = NEW.steady && NEW.steady.stats, b = NEW.standard && NEW.standard.stats, m = $('btr-msg');
    var A = a || (LIVE && LIVE.steady), B = b || (LIVE && LIVE.standard);
    if (!A || !B || (!a && !b)) { m.textContent = ''; return; }
    var notes = [];
    if (A.end !== B.end) notes.push('The two setups end on different dates (' + A.last + ' vs ' + B.last + ').');
    if (A.n !== B.n) notes.push('Trade counts differ (' + A.n + ' vs ' + B.n + '). Normal if the daily loss limit skipped trades.');
    m.textContent = notes.join(' ');
  }

  function build() {
    var page = {};
    for (var i = 0; i < KEYS.length; i++) {
      var k = KEYS[i], x = NEW[k], s = settings(k);
      if (x && x.error) throw new Error('Fix the ' + DEFAULTS[k].name + ' file first.');
      if (x && !x.check.commission && !($('btr-' + k + '-override') || {}).checked) throw new Error(DEFAULTS[k].name + ': commission is $0. Re-export, or tick "publish anyway".');
      var d = x ? stats(x.T, s, k) : (LIVE && LIVE[k] ? JSON.parse(JSON.stringify(LIVE[k])) : null);
      if (!d) throw new Error('No ' + DEFAULTS[k].name + ' data yet. Upload both files the first time.');
      d.name = s.name; d.risk = s.risk; d.dll = s.dll;
      page[k] = d;
    }
    var t = new Date();
    page.updated = MON[t.getMonth()] + ' ' + t.getDate() + ', ' + t.getFullYear();
    page.version = $('btr-version').value.trim();
    page.published_at = t.toISOString();
    return page;
  }

  async function call(path, body) {
    var res = await fetch(API + path, { method: body ? 'POST' : 'GET', headers: { 'Content-Type': 'application/json', 'Authorization': 'Bearer ' + token() }, body: body ? JSON.stringify(body) : undefined });
    var data = {}; try { data = await res.json(); } catch (e) {}
    if (!res.ok || data.error) throw new Error(data.error || ('HTTP ' + res.status));
    return data;
  }

  async function publish() {
    var m = $('btr-msg'), btn = $('btr-pub');
    if (!NEW.steady && !NEW.standard && !confirm('No new files. Publish just the name / risk / version changes?')) return;
    var page;
    try { page = build(); } catch (e) { m.innerHTML = '<span class="dn">' + esc(e.message) + '</span>'; return; }
    btn.disabled = true; m.textContent = 'Publishing…';
    try {
      var csv = {}; KEYS.forEach(function (k) { if (NEW[k] && NEW[k].csv) csv[k] = NEW[k].csv; });
      await call('/api/admin/backtest-results', { page: page, csv: csv });
      NEW = { steady: null, standard: null };
      await load();
      $('btr-msg').innerHTML = '<span class="up">Published. results.html is showing it now.</span>';
    } catch (e) { m.innerHTML = '<span class="dn">' + esc(e.message) + '</span>'; btn.disabled = false; }
  }

  async function revert() {
    if (!PREV || !confirm('Put the previous backtest (' + (PREV.updated || '') + ') back on the results page?')) return;
    try { await call('/api/admin/backtest-results/revert', {}); NEW = { steady: null, standard: null }; await load(); $('btr-msg').innerHTML = '<span class="up">Reverted.</span>'; }
    catch (e) { $('btr-msg').innerHTML = '<span class="dn">' + esc(e.message) + '</span>'; }
  }

  async function load() {
    try { var d = await call('/api/admin/backtest-results'); LIVE = d.page; PREV = d.prev; LOG = d.log || []; }
    catch (e) { LIVE = null; PREV = null; LOG = []; }
    render();
  }

  window.btrStats = stats; window.btrParse = parse;   // used by the build check
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', load); else load();
})();
