"""Self-contained, metadata-only HTML report. No external files or scripts."""
from html import escape

CSS = r"""
* { box-sizing: border-box; }
:root { color-scheme: dark; --background:#090d15; --panel:#101927; --panel2:#0e1520; --line:#243248; --text:#e7edf7; --muted:#91a5bf; --blue:#79b8ff; --accent:#59a5fa; --green:#77dabb; --amber:#f6cb83; --red:#ff9eac; --mono:ui-monospace, SFMono-Regular, Consolas, monospace; }
body { margin:0; color:var(--text); background:var(--background); font:14px/1.5 system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; }
.top { min-height:70px; border-bottom:1px solid var(--line); padding:0 clamp(16px,5vw,68px); display:flex; align-items:center; justify-content:space-between; gap:16px; background:#0b111c; }
.brand { display:flex; align-items:center; gap:12px; font-size:17px; font-weight:750; letter-spacing:-.3px; white-space:nowrap; }
.logo { width:32px; height:32px; background:#162b43; border:1px solid #335d8f; border-radius:8px; display:grid; place-items:center; color:var(--blue); font-size:17px; }
.badge { display:inline-flex; align-items:center; gap:7px; color:var(--green); border:1px solid #2e584e; background:#122820; border-radius:4px; padding:5px 9px; font:10px/1.5 var(--mono); letter-spacing:.55px; white-space:nowrap; }
.dot { width:6px; height:6px; background:currentColor; border-radius:50%; display:inline-block; flex:none; }
main { width:min(1220px,100%); margin:auto; padding:42px 28px 46px; }
.kicker { font:11px/1.5 var(--mono); letter-spacing:1.9px; color:var(--blue); text-transform:uppercase; display:flex; align-items:center; gap:10px; }
.kicker:before { content:""; width:24px; height:1px; background:var(--accent); }
h1 { margin:10px 0 7px; font-size:clamp(34px,4.2vw,53px); font-weight:690; letter-spacing:-2px; line-height:1.06; }
.subtitle { max-width:790px; margin:0; color:var(--muted); font-size:15px; line-height:1.6; }
.stats { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:12px; margin:28px 0 19px; }
.stat { min-height:105px; border:1px solid var(--line); background:var(--panel); padding:18px 17px; border-radius:9px; }
.stat-label { color:var(--muted); font-size:12px; display:flex; align-items:center; gap:7px; }
.stat-value { font-size:33px; font-weight:660; letter-spacing:-1.6px; line-height:1.16; margin:8px 0 0; font-variant-numeric:tabular-nums; white-space:nowrap; }
.stat-value small { font-size:13px; font-weight:500; color:var(--muted); letter-spacing:0; }
.status { display:flex; align-items:flex-start; gap:14px; padding:17px 18px; border:1px solid var(--line); border-left:3px solid var(--accent); background:#111d2e; border-radius:7px; margin-bottom:25px; }
.status-symbol { width:26px; height:26px; background:#1b324c; color:var(--blue); border-radius:50%; display:grid; place-items:center; font-weight:700; flex:none; }
.status h2 { font-size:13px; margin:0 0 4px; font-weight:700; }
.status p { margin:0; color:var(--muted); font-size:12.5px; }
.card { border:1px solid var(--line); border-radius:9px; background:var(--panel2); overflow:hidden; }
.card-head { display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:8px 18px; padding:15px 19px; border-bottom:1px solid var(--line); }
.card-head h2 { font-size:17px; letter-spacing:-.3px; margin:0; }
.card-head p { font:11px/1.5 var(--mono); color:var(--muted); margin:0; }
.filterbar { display:flex; flex-wrap:wrap; align-items:center; gap:7px; padding:12px 19px; border-bottom:1px solid var(--line); }
.filterbar .filter-caption { margin-right:4px; color:var(--muted); font:11px/1.5 var(--mono); letter-spacing:.6px; text-transform:uppercase; }
.filter { position:absolute; opacity:0; width:1px; height:1px; overflow:hidden; }
.filterbar label { cursor:pointer; padding:5px 11px; border:1px solid transparent; border-radius:5px; color:var(--muted); font-size:12px; }
.filter:focus-visible ~ .filterbar label { outline-offset:3px; }
#all:checked ~ .filterbar label[for="all"], #f1:checked ~ .filterbar label[for="f1"], #f2:checked ~ .filterbar label[for="f2"], #f3:checked ~ .filterbar label[for="f3"] { color:var(--blue); background:#162a42; border-color:#305278; }
#all:focus-visible ~ .filterbar label[for="all"], #f1:focus-visible ~ .filterbar label[for="f1"], #f2:focus-visible ~ .filterbar label[for="f2"], #f3:focus-visible ~ .filterbar label[for="f3"] { outline:2px solid #b2d8ff; }
#f1:checked ~ .list .row:not(.f1), #f2:checked ~ .list .row:not(.f2), #f3:checked ~ .list .row:not(.f3) { display:none; }
.empty-filter { display:none; padding:17px 19px; color:var(--muted); }
#f1:checked ~ .list:not(:has(.row.f1)) .empty-filter, #f2:checked ~ .list:not(:has(.row.f2)) .empty-filter, #f3:checked ~ .list:not(:has(.row.f3)) .empty-filter { display:block; }
.tablehead,.row { display:grid; grid-template-columns:var(--cols); align-items:center; gap:12px; padding:12px 19px; }
.tablehead { color:var(--muted); border-bottom:1px solid var(--line); font:10px/1.5 var(--mono); text-transform:uppercase; letter-spacing:.6px; }
.row { min-height:61px; border-bottom:1px solid #202b3c; }
.row:last-child { border-bottom:none; }
.row:hover { background:#151f2e; }
.cell-title { color:var(--text); font-weight:620; overflow-wrap:anywhere; }
.cell-sub { color:var(--muted); font:11px/1.4 var(--mono); overflow-wrap:anywhere; margin-top:3px; }
.cell { min-width:0; overflow-wrap:anywhere; }
.chip { align-self:center; justify-self:start; display:inline-flex; align-items:center; gap:5px; border-radius:4px; padding:4px 8px; font:10px/1.3 var(--mono); text-transform:uppercase; letter-spacing:.35px; white-space:nowrap; border:1px solid; }
.good { color:var(--green); } .warn { color:var(--amber); } .danger { color:var(--red); } .info { color:var(--blue); } .muted { color:var(--muted); }
.chip.good { background:#142923; border-color:#285c4d; } .chip.warn { background:#352b1e; border-color:#5a4729; } .chip.danger { background:#351f2a; border-color:#633546; } .chip.info { background:#15283e; border-color:#315476; }
.foot { color:var(--muted); margin-top:17px; padding:0 2px; font-size:11.5px; display:flex; flex-wrap:wrap; justify-content:space-between; gap:8px 20px; }
.foot strong { color:var(--blue); letter-spacing:.3px; font-weight:650; }
@media (max-width:680px) { .top{padding:0 14px;min-height:60px;} main{padding:24px 12px 24px;} h1{letter-spacing:-1.2px;} .subtitle{font-size:13px;} .stats{grid-template-columns:repeat(2,minmax(0,1fr));gap:7px;margin:20px 0 14px;} .stat{min-height:91px;padding:12px;} .stat-value{font-size:28px;} .status{gap:10px;padding:12px;margin-bottom:16px;} .tablehead{display:none;} .card-head,.filterbar{padding:12px;} .row{grid-template-columns:1fr 1fr;padding:12px;gap:8px 12px;} .row strong,.cell-title,.cell-sub{font-size:13px;} .row .identity{grid-column:span 2;} .row .secondary{font-size:11px;} .row .chip{align-self:start;} .row .mobile-label:before{content:attr(data-label) ": "; color:var(--muted); font:10px/1.2 var(--mono); text-transform:uppercase;} .badge{font-size:9px;} }
@media print { :root{color-scheme:light;--text:#142033;--muted:#465a73;--line:#c8d2df;--panel:#f3f6fa;--panel2:white;--background:white;--blue:#245890;} .top{background:white;} .filterbar,.filter{display:none;} .row{display:grid!important;break-inside:avoid;} .status{background:#e8f0fa;} }

"""


def e(value):
    return escape(str(value), quote=True)


def stat(label, value, tone=""):
    return f'<div class="stat"><div class="stat-label"><span class="dot {tone}"></span>{e(label)}</div><div class="stat-value {tone}">{e(value)}</div></div>'


def document(name, symbol, content):
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>{e(name)} | Local report</title><style>{CSS}</style></head><body>
<header class="top"><div class="brand"><span class="logo" aria-hidden="true">{symbol}</span>{e(name)}</div>
<span class="badge"><span class="dot"></span> OFFLINE REPORT</span></header>
<main>{content}</main></body></html>\n'''


def html_report(manifest):
    """Display manifest paths and statuses, never the collected Markdown or raw input."""
    included = manifest['included']
    skipped = manifest['skipped']
    files = manifest['files']
    masked = sum(item.get('redacted_lines', 0) for item in files)
    rows = []
    for item in files:
        ok = item['status'] == 'included'
        path = item.get('path', 'Path withheld')
        note = (f"{item['redacted_lines']} masked line(s)" if ok else item['reason'].replace('-', ' '))
        size = f"{item['bytes']:,} B" if ok else '—'
        label = 'Included' if ok else 'Skipped'
        tone = 'good' if ok else 'warn'
        rows.append(
            f'<div role="row" class="row {"f1" if ok else "f2"}">'
            f'<div role="cell" class="cell identity"><div class="cell-title">{e(path)}</div>'
            f'<div class="cell-sub">SELECTION {item["selection"]:03d}</div></div>'
            f'<div role="cell" class="chip {tone}"><span class="dot"></span>{label}</div>'
            f'<div role="cell" class="cell mobile-label secondary" data-label="Size">{size}</div>'
            f'<div role="cell" class="cell mobile-label secondary {tone if not ok or item.get("redacted_lines", 0) else "muted"}" data-label="Note">{e(note)}</div></div>'
        )
    stats = (stat('Selected entries', included + skipped) + stat('Included', included, 'good') +
             stat('Skipped', skipped, 'warn') + stat('Masked lines', masked, 'info'))
    body = f'''<div class="kicker">Local review / Selection manifest</div>
<h1>Context review</h1><p class="subtitle">Inspect what entered the parcel, what was skipped, and which lines were masked. This view does not display raw file contents.</p>
<section class="stats" aria-label="Manifest summary">{stats}</section>
<section class="status" aria-label="Privacy reminder"><span class="status-symbol" aria-hidden="true">i</span><div><h2>{'Partial selection · manual review required' if skipped else 'Selection complete · manual review required'}</h2><p>Masking is not a privacy guarantee. Review <code>context.md</code> and <code>manifest.json</code> before sharing. Nothing has been uploaded.</p></div></section>
<section class="card" style="--cols: minmax(0,2fr) minmax(0,1.05fr) minmax(0,.7fr) minmax(0,1.4fr)"><div class="card-head"><h2>Selection details</h2><p>MARKDOWN BUDGET USED: {manifest['bundle_bytes']:,} B</p></div>
<input class="filter" type="radio" name="filter" id="all" checked><input class="filter" type="radio" name="filter" id="f1"><input class="filter" type="radio" name="filter" id="f2">
<div class="filterbar" role="group" aria-label="Filter by inclusion status"><span class="filter-caption">Show</span><label for="all">All {included + skipped}</label><label for="f1">Included {included}</label><label for="f2">Skipped {skipped}</label></div>
<div class="list" role="table" aria-label="Selected files"><div role="row" class="tablehead"><span role="columnheader">Path / selection</span><span role="columnheader">Status</span><span role="columnheader">Clean bytes</span><span role="columnheader">Review note</span></div>{''.join(rows)}<p class="empty-filter">No entries match this filter.</p></div></section>
<footer class="foot"><span>Original source files unchanged · no raw text in this report</span><strong>ONCILLA / CONTEXTPARCEL</strong></footer>'''
    return document('ContextParcel', '▣', body)
