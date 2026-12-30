import html
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"

def build_dashboard(summary, leads, errors):
    rows = []
    for lead in leads[:100]:
        title = html.escape(str(lead.get("title", "")))
        source = html.escape(str(lead.get("source", "")))
        url = html.escape(str(lead.get("url", "")), quote=True)
        product = html.escape(str(lead.get("product_name", "")))
        product_url = html.escape(str(lead.get("product_url", "")), quote=True)
        score = int(lead.get("score", 0))
        rows.append(f'<tr><td><b>{score}/10</b></td><td><a href="{url}" target="_blank" rel="noopener">{title}</a><small>{source}</small></td><td>{product}</td><td><a href="{product_url}" target="_blank" rel="noopener">Product page</a></td><td>Review manually</td></tr>')
    body = "\n".join(rows) or '<tr><td colspan="5">No qualified buying-intent signals in this run.</td></tr>'
    error_rows = "".join(f"<li>{html.escape(str(e))}</li>" for e in errors) or "<li>None</li>"
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    page = f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Madar Tech Sales Dashboard</title><style>
:root{{color-scheme:light dark;font:16px system-ui}}body{{margin:0;padding:20px;background:Canvas;color:CanvasText}}main{{max-width:1100px;margin:auto}}h1{{font-size:1.5rem}}.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}}.card{{padding:14px;border:1px solid #8886;border-radius:12px}}.num{{font-size:1.8rem;font-weight:700}}.muted,small{{display:block;opacity:.7}}.tablewrap{{overflow:auto;margin-top:20px}}table{{border-collapse:collapse;width:100%;min-width:700px}}th,td{{padding:12px;border-bottom:1px solid #8886;text-align:left;vertical-align:top}}a{{color:LinkText}}.notice{{padding:12px;border:1px solid #8886;border-radius:10px;margin:16px 0}}</style><main>
<h1>Madar Tech — Sales Intelligence</h1><p class="muted">Generated {generated} · Public-source research only</p>
<div class="cards"><div class="card"><span class="muted">Public items</span><div class="num">{summary.get("public_items_collected",0)}</div></div><div class="card"><span class="muted">Qualified signals</span><div class="num">{summary.get("qualified_opportunities",0)}</div></div><div class="card"><span class="muted">New CRM records</span><div class="num">{summary.get("new_crm_records",0)}</div></div><div class="card"><span class="muted">Feed errors</span><div class="num">{summary.get("feed_error_count",len(errors))}</div></div></div>
<div class="notice"><b>Important:</b> These are public buying-intent signals, not verified buyers. No messages are sent automatically. Review each source and community rules before replying. This dashboard does not claim traffic or sales.</div>
<h2>Qualified opportunities</h2><div class="tablewrap"><table><thead><tr><th>Fit score</th><th>Public request</th><th>Relevant product</th><th>Destination</th><th>Next action</th></tr></thead><tbody>{body}</tbody></table></div>
<h2>Source errors</h2><ul>{error_rows}</ul></main></html>"""
    (OUT / "index.html").write_text(page, encoding="utf-8")
