"""Essex Christmas and New Year services guide (owner, 16 Dec 2026 23:16: "Do it - triple check everywhere - make sure
Google and AI searchable"). Built by tools/build.py from data/xmas-services.json to /christmas-services/ (HTML with
FAQ, Article and breadcrumb structured data) and /christmas-services/index.md (plain copy for AI search). Shown from
1 December to 10 January only; outside that window nothing is written and the old page is left to expire."""
import json, os, re
from datetime import datetime, timezone

def _d(s):
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except Exception:
        return None

def load(root):
    p = os.path.join(root, "data", "xmas-services.json")
    if not os.path.exists(p):
        return None
    return json.load(open(p, encoding="utf-8"))

def links_html(E, links):
    if not links:
        return ""
    return '<p class="xsv-src">Source: ' + " · ".join(f'<a href="{E(l["url"])}" target="_blank" rel="noopener">{E(l["name"])}</a>' for l in links) + "</p>"

def table_html(E, rows, headrow=None):
    h = headrow or ["Usual day", "Collected on"]
    return ('<table class="xsv-t"><thead><tr><th>' + E(h[0]) + '</th><th>' + E(h[1]) + '</th></tr></thead><tbody>'
            + "".join(f"<tr><td>{E(a)}</td><td>{E(b)}</td></tr>" for a, b in rows) + "</tbody></table>")

STYLE = """<style>
.xsv h2{margin-top:34px}.xsv h3{margin:18px 0 6px;font-size:18px}
.xsv-keys{background:#fbf6ee;border:1px solid #ecdcc4;border-radius:12px;padding:14px 18px;margin:16px 0}
.xsv-keys ul{margin:6px 0 0;padding-left:18px}
.xsv-jump{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0 6px}
.xsv-jump a{border:1px solid var(--line,#ddd);border-radius:999px;padding:6px 12px;font:600 14px var(--sans);text-decoration:none}
.xsv-t{border-collapse:collapse;width:100%;max-width:520px;margin:8px 0 10px;font:15px var(--sans)}
.xsv-t th,.xsv-t td{border-bottom:1px solid var(--line,#e5e5e5);padding:7px 8px;text-align:left;vertical-align:top}
.xsv-t th{font-weight:800;background:#f6f3ee}
.xsv-src{font-size:14px;color:var(--muted,#666)}
.xsv-area{border-top:2px solid #c8102e;padding-top:6px;margin-top:30px}
.xsv-places{font-size:14px;color:var(--muted,#666);margin:-2px 0 8px}
.xsv-wait{background:#fff6d6;border-radius:8px;padding:8px 12px}
</style>"""

def build(root, E, head, foot, newsletter_box, SITE, NOW):
    d = load(root)
    if not d:
        return None, None
    today = NOW.date()
    if not ((today.month == 12) or (today.month == 1 and today.day <= 10)):
        return None, None
    url = f"{SITE}/christmas-services/"
    yr = d.get("year", "2026")
    checked = _d(d.get("checked")) or NOW
    chk = checked.strftime("%-d %B %Y")
    title = f"Essex Christmas {yr}: bin collections, tips, pharmacies and trains"
    desc = (f"Christmas and New Year {yr} in Essex, council by council: bin collection changes, office closures, "
            "recycling centre opening times, libraries, pharmacies, trains and buses, from official sources.")
    cs = d["councils"]
    md = [f"# {title}", "", f"Last checked: {chk}. Published by The Seax (theseax.com). Every entry links to the official source.", "", d["intro"], "", "## Key dates", ""] + [f"- {k}" for k in d["keyDates"]] + [""]
    faq = []
    body = []
    body.append('<div class="xsv-keys"><b>Key dates</b><ul>' + "".join(f"<li>{E(k)}</li>" for k in d["keyDates"]) + "</ul></div>")
    # owner, 17 Dec 07:41: ask readers to keep it as a handy link and share it with friends and family
    _u = SITE + "/christmas-services/"
    _t = "Essex at Christmas: bin days, tips, pharmacies and trains for every council area"
    import urllib.parse as _up
    body.append('<div class="xsv-share" style="margin:14px 0;padding:14px 16px;border:2px solid #7a0f1f;border-radius:10px;background:#fff7f2">'
                '<b style="display:block;font-size:17px;margin-bottom:4px">Keep this page handy over Christmas</b>'
                '<span>Bookmark it or save it to your phone\'s home screen, and share it with friends and family so nobody misses a changed bin day or a closed tip.</span>'
                '<span style="display:flex;flex-wrap:wrap;gap:8px;margin-top:10px">'
                f'<a style="background:#1877f2;color:#fff;padding:7px 12px;border-radius:6px;text-decoration:none;font-weight:700" href="https://www.facebook.com/sharer/sharer.php?u={_up.quote(_u + "?ref=share-fb")}" target="_blank" rel="noopener">Share on Facebook</a>'
                f'<a style="background:#25d366;color:#fff;padding:7px 12px;border-radius:6px;text-decoration:none;font-weight:700" href="https://wa.me/?text={_up.quote(_t + " " + _u + "?ref=share-wa")}" target="_blank" rel="noopener">Send on WhatsApp</a>'
                f'<a style="background:#444;color:#fff;padding:7px 12px;border-radius:6px;text-decoration:none;font-weight:700" href="mailto:?subject={_up.quote(_t)}&amp;body={_up.quote(_u + "?ref=share-email")}">Email it</a>'
                '<button type="button" style="background:#7a0f1f;color:#fff;border:0;padding:7px 12px;border-radius:6px;font-weight:700;cursor:pointer" onclick="var u=location.origin+location.pathname;if(navigator.share){navigator.share({title:document.title,url:u}).catch(function(){})}else if(navigator.clipboard){navigator.clipboard.writeText(u);this.textContent=\'Link copied\'}">Copy link</button>'
                '</span></div>')
    body.append('<nav class="xsv-jump" aria-label="Jump to your area">' + "".join(f'<a href="#{E(c["id"])}">{E(c["name"])}</a>' for c in cs)
                + '<a href="#recycling-centres">Recycling centres</a><a href="#libraries">Libraries</a><a href="#trains">Trains</a><a href="#buses">Buses</a><a href="#health">Pharmacies and health</a></nav>')
    body.append('<h2 id="bins">Bin collections and council services by area</h2>')
    for c in cs:
        s = [f'<section class="xsv-area" id="{E(c["id"])}"><h3>{E(c["name"])}: Christmas bin collections and council services</h3>',
             f'<p class="xsv-places">{E(c["council"])} · {E(c["places"])}</p>']
        md += [f"## {c['name']} ({c['council']})", "", f"Covers: {c['places']}", ""]
        if c.get("binTable"):
            s.append(table_html(E, c["binTable"], c.get("binTableHead")))
            hd = c.get("binTableHead") or ["Usual day", "Collected on"]
            md += [f"| {hd[0]} | {hd[1]} |", "|---|---|"] + [f"| {a} | {b} |" for a, b in c["binTable"]] + [""]
        for b in c.get("bins", []):
            cls = ' class="xsv-wait"' if c.get("status") == "waiting" else ""
            s.append(f"<p{cls}>{E(b)}</p>")
            md.append(f"- {b}")
        for o in c.get("offices", []):
            s.append(f"<p>{E(o)}</p>")
            md.append(f"- {o}")
        s.append(links_html(E, c.get("links")))
        md += [""] + [f"Source: [{l['name']}]({l['url']})" for l in c.get("links", [])] + [""]
        s.append("</section>")
        body.append("".join(s))
        ans = " ".join(([("Usual day to collection day: " + "; ".join(f"{a} to {b}" for a, b in c["binTable"]) + ".")] if c.get("binTable") else []) + c.get("bins", []))
        faq.append((f"When are bin collections in {c['name']} over Christmas {yr}?", ans))
    r = d["recycling"]
    rows = sorted(r["centres"].items())
    body.append('<h2 id="recycling-centres">Recycling centres (tips)</h2><p>' + E(r["intro"]) + "</p>"
                + '<table class="xsv-t"><thead><tr><th>Centre</th><th>Address</th><th>Also closed every</th></tr></thead><tbody>'
                + "".join(f"<tr><td>{E(n)}</td><td>{E(a)}</td><td>{E(cl or 'Open every day')}</td></tr>" for n, (a, cl) in rows)
                + "</tbody></table>" + links_html(E, [r["link"]]))
    md += ["## Recycling centres (tips)", "", r["intro"], "", "| Centre | Address | Also closed every |", "|---|---|---|"] + [f"| {n} | {a} | {cl or 'Open every day'} |" for n, (a, cl) in rows] + ["", f"Source: [{r['link']['name']}]({r['link']['url']})", ""]
    faq.append(("Are Essex recycling centres open on Boxing Day?", r["intro"]))
    for key, hid, h2 in (("libraries", "libraries", "Libraries"), ("trains", "trains", "Trains"), ("buses", "buses", "Buses"), ("health", "health", "Pharmacies, GPs and health")):
        sec = d[key]
        body.append(f'<h2 id="{hid}">{E(h2)}</h2>' + "".join(f"<p>{E(x)}</p>" for x in sec["items"]) + links_html(E, sec.get("links")))
        md += [f"## {h2}", ""] + [f"- {x}" for x in sec["items"]] + [""] + [f"Source: [{l['name']}]({l['url']})" for l in sec.get("links", [])] + [""]
    faq.append(("Are trains running between Essex and London over Christmas 2026?", " ".join(d["trains"]["items"][:3])))
    faq.append(("How do I find a pharmacy open on Christmas Day in Essex?", " ".join(d["health"]["items"][1:3])))
    faq.append(("Are buses running in Essex on Boxing Day?", d["buses"]["items"][0]))
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Article", "headline": title, "description": desc, "url": url, "inLanguage": "en-GB",
         "datePublished": "2026-12-17T09:30:00Z", "dateModified": checked.strftime("%Y-%m-%dT%H:%M:%SZ"),
         "author": {"@type": "Organization", "name": "The Seax", "url": SITE + "/"},
         "publisher": {"@type": "Organization", "name": "The Seax", "url": SITE + "/", "logo": {"@type": "ImageObject", "url": SITE + "/icons/apple-touch-icon.png"}},
         "about": [{"@type": "AdministrativeArea", "name": c["council"]} for c in cs],
         "spatialCoverage": {"@type": "Place", "name": "Essex, England"}},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq]},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "The Seax", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Christmas in Essex", "item": SITE + "/whats-on/christmas/"},
            {"@type": "ListItem", "position": 3, "name": "Christmas services guide", "item": url}]}]}
    extra = ('<link rel="alternate" type="text/markdown" href="/christmas-services/index.md">\n'
             '<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False).replace("</", "<\\/") + "</script>\n")
    html = head(f"{title} · The Seax", desc, url, "/img/og/christmas-services.jpg", "article", extra, "Illustration: wheelie bins, a pharmacy, a train and a bus by a Christmas tree") + f"""<main class="wrap prose xsv">
{STYLE}
<div class="kick"><span><a href="/whats-on/christmas/">Christmas in Essex</a></span><span>Service guide</span></div>
<h1>Essex at Christmas {E(yr)}: bins, tips, pharmacies and trains</h1>
<figure style="margin:10px 0 14px"><img src="/img/xmas-services-front.jpg" width="1200" height="675" alt="Illustration: wheelie bins, a recycling centre, a pharmacy, a train and a bus by a Christmas tree" style="width:100%;height:auto;border-radius:10px;display:block"><figcaption style="font-size:12px;opacity:.75;margin-top:4px">Illustration</figcaption></figure>
<p class="standfirst">{E(d["intro"])}</p>
<p class="xsv-src"><b>Last checked: {E(chk)}.</b> Councils are still publishing their plans; we add them as they appear. Spotted a change? Email {'<a href="mailto:news@theseax.com?subject=Christmas%20services%20guide">news@theseax.com</a>'}.</p>
{"".join(body)}
<p><a href="/whats-on/christmas/">Things to do this Christmas in Essex →</a> · <a href="/">Go to the live front page →</a></p>
</main>""" + newsletter_box() + foot() + "</body></html>\n"
    return html, "\n".join(md) + "\n"
