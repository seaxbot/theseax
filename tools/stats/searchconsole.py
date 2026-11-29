"""Weekly Google Search Console read-out for The Seax (set up 29 Nov 2026). No key is stored anywhere: the workflow
proves to Google that it is running in seaxbot/theseax on main, and Google hands it a short-lived read-only token for
the service account gsc-reader@seax-search-stats.iam.gserviceaccount.com, which the owner's Search Console lists as a
Restricted (read-only) user. Saves clicks, impressions, average position, top queries and top pages to
OUT/searchconsole.json on the "search-data" branch for the growth desk's scorecard."""
import json, os, sys, urllib.request, urllib.parse
from datetime import date, timedelta, datetime, timezone

SITE = "sc-domain:theseax.com"
API = "https://www.googleapis.com/webmasters/v3/sites/" + urllib.parse.quote(SITE, safe="")
TOKEN = os.environ.get("GSC_TOKEN", "").strip()
OUT = sys.argv[1] if len(sys.argv) > 1 else "."

def call(path, body=None):
    req = urllib.request.Request(API + path, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": "Bearer " + TOKEN, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)

def query(start, end, dims=(), limit=50, search_type="web"):
    body = {"startDate": start.isoformat(), "endDate": end.isoformat(), "dimensions": list(dims),
            "rowLimit": limit, "type": search_type, "dataState": "all"}
    rows = call("/searchAnalytics/query", body).get("rows", [])
    out = []
    for r in rows:
        x = {"clicks": r.get("clicks", 0), "impressions": r.get("impressions", 0),
             "ctr": round(r.get("ctr", 0), 4), "position": round(r.get("position", 0), 1)}
        for d, k in zip(dims, r.get("keys", [])):
            x[d] = k
        out.append(x)
    return out

def block(start, end):
    b = {"start": start.isoformat(), "end": end.isoformat()}
    for name, fn in (("total", lambda: (query(start, end) or [{"clicks": 0, "impressions": 0, "ctr": 0, "position": 0}])[0]),
                     ("queries", lambda: query(start, end, ("query",), 100)),
                     ("pages", lambda: query(start, end, ("page",), 100)),
                     ("days", lambda: query(start, end, ("date",), 100)),
                     ("devices", lambda: query(start, end, ("device",), 5)),
                     ("news", lambda: (query(start, end, (), 1, "news") or [None])[0]),
                     ("discover", lambda: (query(start, end, (), 1, "discover") or [None])[0])):
        try:
            b[name] = fn()
        except Exception as e:
            b[name + "Error"] = str(e)[:300]
    return b

def main():
    if not TOKEN:
        print("no token"); sys.exit(1)
    today = date.today()
    end = today - timedelta(days=1)
    data = {"site": SITE, "fetched": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "note": "Google's figures for the newest two or three days are provisional.",
            "last7": block(end - timedelta(days=6), end),
            "prev7": block(end - timedelta(days=13), end - timedelta(days=7)),
            "last28": block(end - timedelta(days=27), end),
            "prev28": block(end - timedelta(days=55), end - timedelta(days=28))}
    s28, e28 = end - timedelta(days=27), end
    for name, dims, lim in (("pageQueries", ("page", "query"), 400), ("deviceQueries", ("device", "query"), 300),
                            ("devicePages", ("device", "page"), 200)):
        try:
            data[name] = query(s28, e28, dims, lim)
        except Exception as e:
            data[name + "Error"] = str(e)[:300]
    # Is Google indexing the pages? Ask it about the front page, standing pages and the newest and most-shown stories.
    try:
        urls = ["https://theseax.com/", "https://theseax.com/news/", "https://theseax.com/investigates/",
                "https://theseax.com/about/", "https://theseax.com/chelmsford/"]
        urls += [r["page"] for r in (data["last28"].get("pages") or [])[:5] if r.get("page") not in urls]
        try:
            ed = json.load(open("edition.json"))
            newest = sorted(ed.get("stories", []), key=lambda x: x.get("time", ""), reverse=True)
            urls += ["https://theseax.com/story/%s/" % x["id"] for x in newest[:6]]
            older = [x for x in newest if x.get("time", "") < (today - timedelta(days=3)).isoformat()]
            urls += ["https://theseax.com/story/%s/" % x["id"] for x in older[:6]]
        except Exception as e:
            data["inspectListError"] = str(e)[:200]
        out = []
        for u in urls[:24]:
            try:
                req = urllib.request.Request("https://searchconsole.googleapis.com/v1/urlInspection/index:inspect",
                                             data=json.dumps({"inspectionUrl": u, "siteUrl": SITE}).encode(),
                                             headers={"Authorization": "Bearer " + TOKEN, "Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=60) as r:
                    i = json.load(r).get("inspectionResult", {}).get("indexStatusResult", {})
                out.append({"url": u, "verdict": i.get("verdict"), "coverage": i.get("coverageState"),
                            "lastCrawl": i.get("lastCrawlTime"), "fetch": i.get("pageFetchState"),
                            "robots": i.get("robotsTxtState"), "googleCanonical": i.get("googleCanonical"),
                            "userCanonical": i.get("userCanonical"), "crawledAs": i.get("crawledAs")})
            except Exception as e:
                out.append({"url": u, "error": str(e)[:200]})
        data["inspected"] = out
    except Exception as e:
        data["inspectError"] = str(e)[:300]
    try:
        data["sitemaps"] = [{"path": s.get("path"), "lastDownloaded": s.get("lastDownloaded"), "errors": s.get("errors"),
                             "warnings": s.get("warnings"), "isPending": s.get("isPending"),
                             "contents": s.get("contents")} for s in call("/sitemaps").get("sitemap", [])]
    except Exception as e:
        data["sitemapsError"] = str(e)[:300]
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "searchconsole.json"), "w") as f:
        json.dump(data, f, indent=1)
    t = data["last28"].get("total") or {}
    print("last 28 days: %s clicks, %s impressions, position %s" % (t.get("clicks"), t.get("impressions"), t.get("position")))
    errs = [k for b in ("last7", "last28") for k in data[b] if k.endswith("Error")]
    if errs:
        print("errors:", errs, data["last28"].get("totalError", ""))
        if "totalError" in data["last28"]:
            sys.exit(1)

main()
