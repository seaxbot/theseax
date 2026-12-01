"""Rival and official front pages for the morning email (owner, 1 Dec 2026). Runs on GitHub's servers, so no approval
prompt is needed. For each page: top headlines with links and, where the page gives it, a one-line summary. Reads the
page's own RSS feed first if it has one, otherwise the HTML. Writes OUT/rivals.json. Headlines only: never full text."""
import json, re, sys, os, html, urllib.request, datetime
from html.parser import HTMLParser
OUT = sys.argv[1] if len(sys.argv) > 1 else "."
UA = "Mozilla/5.0 (compatible; TheSeaxBot/1.0; +https://theseax.com/about/)"
SITES = [
 ("Essex Live", "https://www.essexlive.news/", ["https://www.essexlive.news/?service=rss"]),
 ("Echo (Southend, Basildon)", "https://www.echo-news.co.uk/news/", ["https://www.echo-news.co.uk/news/rss/"]),
 ("Gazette (Colchester)", "https://www.gazette-news.co.uk/news/", ["https://www.gazette-news.co.uk/news/rss/"]),
 ("Braintree and Witham Times", "https://www.braintreeandwithamtimes.co.uk/news/", ["https://www.braintreeandwithamtimes.co.uk/news/rss/"]),
 ("Clacton Gazette", "https://www.clactonandfrintongazette.co.uk/news/", ["https://www.clactonandfrintongazette.co.uk/news/rss/"]),
 ("Maldon Standard", "https://www.maldonandburnhamstandard.co.uk/news/", ["https://www.maldonandburnhamstandard.co.uk/news/rss/"]),
 ("Harwich and Manningtree Standard", "https://www.harwichandmanningtreestandard.co.uk/news/", ["https://www.harwichandmanningtreestandard.co.uk/news/rss/"]),
 ("BBC News Essex", "https://www.bbc.co.uk/news/england/essex", ["https://feeds.bbci.co.uk/news/england/essex/rss.xml"]),
 ("ITV Anglia", "https://www.itv.com/news/anglia", []),
 ("Essex Briefing", "https://essexbriefing.co.uk/", ["https://essexbriefing.co.uk/feed/"]),
 ("Your Thurrock", "https://www.yourthurrock.com/", ["https://www.yourthurrock.com/feed/"]),
 ("Your Harlow", "https://www.yourharlow.com/", ["https://www.yourharlow.com/feed/"]),
 ("Basildon Today", "https://basildontoday.co.uk/", ["https://basildontoday.co.uk/feed/"]),
 ("Saffron Walden Reporter", "https://www.saffronwaldenreporter.co.uk/news/", []),
 ("Yellow Advertiser", "https://www.yellowad.co.uk/", ["https://www.yellowad.co.uk/feed/"]),
 ("Nub News (Thurrock)", "https://thurrock.nub.news/", []),
 ("Essex County Council news", "https://www.essex.gov.uk/news", []),
 ("Essex Police news", "https://www.essex.police.uk/news/news-search/?ct=News", []),
 ("Essex Fire news", "https://www.essex-fire.gov.uk/news", []),
]
def get(u):
    req = urllib.request.Request(u, headers={"User-Agent": UA, "Accept": "text/html,application/xhtml+xml,application/rss+xml,application/xml;q=0.9,*/*;q=0.8", "Accept-Language": "en-GB,en;q=0.8"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.status, r.read(2_500_000).decode("utf-8", "replace")
def clean(t):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t or ""))).strip()
def from_rss(x):
    out = []
    for m in re.finditer(r"<(item|entry)\b.*?</\1>", x, re.S | re.I):
        b = m.group(0)
        t = re.search(r"<title[^>]*>(.*?)</title>", b, re.S | re.I)
        l = re.search(r"<link[^>]*>(.*?)</link>", b, re.S | re.I) or re.search(r'<link[^>]*href="([^"]+)"', b, re.I)
        d = re.search(r"<(description|summary)[^>]*>(.*?)</\1>", b, re.S | re.I)
        p = re.search(r"<(pubDate|published|updated)[^>]*>(.*?)</\1>", b, re.S | re.I)
        if t:
            out.append({"h": clean(re.sub(r"<!\[CDATA\[|\]\]>", "", t.group(1)))[:200], "url": clean(re.sub(r"<!\[CDATA\[|\]\]>", "", l.group(1))) if l else "",
                        "s": clean(re.sub(r"<!\[CDATA\[|\]\]>", "", d.group(2)))[:260] if d else "", "date": clean(p.group(2)) if p else ""})
    return out
class Links(HTMLParser):
    def __init__(self, base):
        super().__init__(); self.base = base; self.a = None; self.txt = []; self.items = []; self.skip = 0
    def handle_starttag(self, tag, at):
        if tag in ("nav", "footer", "header", "script", "style"): self.skip += 1
        if tag == "a" and not self.skip:
            self.a = dict(at).get("href"); self.txt = []
    def handle_endtag(self, tag):
        if tag in ("nav", "footer", "header", "script", "style") and self.skip: self.skip -= 1
        if tag == "a" and self.a is not None:
            t = re.sub(r"\s+", " ", "".join(self.txt)).strip()
            if 30 <= len(t) <= 200 and len(t.split()) >= 5:
                h = urllib.parse.urljoin(self.base, self.a)
                if h.startswith("http") and not any(x["url"] == h for x in self.items):
                    self.items.append({"h": t, "url": h, "s": "", "date": ""})
            self.a = None
    def handle_data(self, d):
        if self.a is not None: self.txt.append(d)
import urllib.parse
res = []
for name, page, feeds in SITES:
    r = {"name": name, "page": page, "items": [], "via": "", "error": ""}
    for f in feeds:
        try:
            st, x = get(f); it = from_rss(x)
            if it: r["items"] = it[:12]; r["via"] = "feed"; break
        except Exception as e:
            r["error"] = ("feed: " + str(e))[:160]
    if not r["items"]:
        try:
            st, x = get(page); p = Links(page); p.feed(x)
            r["items"] = p.items[:12]; r["via"] = "page"; r["error"] = "" if r["items"] else "no headlines found on the page (it may build them with JavaScript or block automated reading)"
        except Exception as e:
            r["error"] = (r["error"] + " | page: " + str(e))[:300]
    res.append(r); print("%-34s %-5s %2d  %s" % (name, r["via"], len(r["items"]), (r["items"][0]["h"][:70] if r["items"] else r["error"][:90])))
os.makedirs(OUT, exist_ok=True)
json.dump({"fetched": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "note": "Headlines and short summaries only, in the order each site gives them (feeds are newest first, pages roughly top to bottom).", "sites": res}, open(os.path.join(OUT, "rivals.json"), "w"), ensure_ascii=False, indent=1)
