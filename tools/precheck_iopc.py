"""Free GitHub pre-check for the IOPC desk (owner, 18 Dec 2026: lean use of usage). Reads the IOPC news list for
Essex Police, compares it with data/iopc-seen.json and writes data/precheck-iopc.json. The Claude IOPC desk stops at
once when this says nothing is new."""
import json, re, urllib.request, os, datetime
URL = "https://www.policeconduct.gov.uk/news?field_police_force_target_id=40&field_key_area_target_id=All&field_news_type_target_id=All&created=&keys="
out = {"checked": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "ok": False, "new": []}
try:
    html = urllib.request.urlopen(urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0 (TheSeax precheck)"}), timeout=30).read().decode("utf-8", "replace")
    links = sorted(set("https://www.policeconduct.gov.uk" + m for m in re.findall(r'href="(/news/[^"#?]+)"', html) if m.count("/") >= 2 and m != "/news/"))
    seen = set(json.load(open("data/iopc-seen.json"))) if os.path.exists("data/iopc-seen.json") else set()
    out["new"] = [l for l in links if l not in seen]
    out["ok"] = bool(links)
    out["listed"] = len(links)
except Exception as e:
    out["error"] = str(e)[:200]
json.dump(out, open("data/precheck-iopc.json", "w"), indent=1)
print(out)
