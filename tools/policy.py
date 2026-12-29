#!/usr/bin/env python3
"""The Seax source and copyright policy (owner's rule, Nov 2026).

Applied to every edition by tools/publish.py before it goes live, and again by tools/build.py
before story pages are built, so the rules hold even if a desk forgets them:

  1. Features are switched off: the edition's "features" list is always empty.
  2. Excluded outlets (tools/sources-policy.json "exclude"): items whose main url is from one of
     these outlets are dropped, and their links are removed from every "also" list.
  3. Link-only outlets ("linkOnly"): when every source of an item is a link-only outlet, the item
     keeps only our own headline and a one-sentence summary that links to the original. No body,
     no key points.
  4. Single-source cap: when an item's only source is one news outlet (not an official body and
     with no second outlet in "also"), or its main source is a link-only outlet, its body is cut
     to at most MAX_WORDS words in total (whole paragraphs and sentences, from the top) and at
     most 3 key points, so it never retells the original article.
     Emergency services' own social media accounts (Essex Police, fire, ambulance, coastguard,
     RNLI, air ambulance and the like) count as official sources, so their stories are never
     capped (owner's rule, 16 Nov 2026).
     RESEARCHED stories are not capped (owner's rule, 22 Nov 2026): an item with "researched": true whose
     "also" list holds at least two readable sources on hosts other than the main one (not link-only, not
     excluded), or at least one official source, has been built into The Seax's own story from background
     research. It keeps the original outlet as "source"/"url" for credit, and gets full copy.
  5. Map pictures (owner's rule, 22 Nov 2026): story ids listed in data/map-pictures.json always get
     "showMap": true, so they show the map instead of a town, Commons or stock photo that does not fit the
     story. The Facebook groups desk adds ids there with tools/usemap.py before posting.

Council Watch items are our own reporting from public council papers and are left alone.
Run directly to check a file:  python3 tools/policy.py edition.json
"""
import json, os, re, sys
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POLICY_FILE = os.path.join(ROOT, "tools", "sources-policy.json")
MAX_WORDS = 100
MAP_FILE = os.path.join(ROOT, "data", "map-pictures.json")

def map_ids():
    try:
        with open(MAP_FILE, encoding="utf-8") as f:
            d = json.load(f)
        return {str(x.get("id") if isinstance(x, dict) else x) for x in (d.get("ids") if isinstance(d, dict) else d) or []}
    except (OSError, ValueError):
        return set()

# Official bodies publish to inform the public; summarising their releases in full is fine.
OFFICIAL_SUFFIXES = (".moderngov.co.uk", ".gov.uk", ".police.uk", ".nhs.uk", ".ac.uk", ".sch.uk", ".mod.uk", ".gov")
OFFICIAL_HOSTS = {"gov.uk", "basildonmeetings.info", "parliament.uk",  # gov.uk itself added 8 Dec 2026 (bare host missed the .gov.uk suffix)
                  "judiciary.uk", "nationalhighways.co.uk", "essexhighways.org",
                  "travelessex.co.uk", "greateranglia.co.uk", "c2c-online.co.uk", "firstbus.co.uk",
                  "essexpoliceuk.substack.com", "content.govdelivery.com", "metoffice.gov.uk",
                  "essexprepared.co.uk", "essex-fire.gov.uk",
                  # London Stansted's own press office, like the rail and bus operators above (21 Nov 2026)
                  "stanstedairport.com",
                  # the health and care regulator: an official body, so its reports are not cut to 100 words (29 Dec 2026)
                  "cqc.org.uk", "www.cqc.org.uk"}


def load_policy():
    try:
        with open(POLICY_FILE, encoding="utf-8") as f:
            p = json.load(f)
    except Exception:
        p = {}
    norm = lambda xs: sorted({str(x).lower().strip().lstrip(".").removeprefix("www.") for x in (xs or []) if str(x).strip()})
    return {"linkOnly": norm(p.get("linkOnly")), "exclude": norm(p.get("exclude"))}


def host(u):
    try:
        h = (urlparse(str(u or "")).hostname or "").lower()
    except Exception:
        return ""
    return h[4:] if h.startswith("www.") else h


def on(h, domains):
    return bool(h) and any(h == d or h.endswith("." + d) for d in domains)


# Emergency services' own social media accounts are official sources too (owner's rule, 16 Nov 2026:
# "On direct Essex Police sourced stories you can go over 100 words ... Same with fire and ambulance
# and coastguard and other emergency service official accounts"). No word cap on these.
SOCIAL_HOSTS = {"facebook.com", "m.facebook.com", "x.com", "twitter.com", "instagram.com", "threads.net"}
OFFICIAL_SOCIAL = {"essexpoliceuk", "essexpolice", "ecfrs", "essexfire", "essexfirerescue",
                   "essexcountyfireandrescueservice", "eastenglandamb", "eeastnhs", "eeastambulance",
                   "hmcoastguard", "maritimecoastguardagency", "mcga_uk", "rnli", "ehaat",
                   "essexhertsairambulance", "btp", "britishtransportpolice",
                   # National Highways' own accounts, like its website (nationalhighways.co.uk) above (owner approved, 22 Nov 2026)
                   "highwayseast", "nationalhighways"}
EMERGENCY_SOURCE = re.compile(r"\b(police|fire|ambulance|coastguard|rnli|lifeboat|air ambulance|national highways|"
                              r"mountain rescue|search and rescue)\b", re.I)


def official_social(url, source=""):
    """True when the url is a post or page of an emergency service's own social media account."""
    h = host(url)
    if h not in SOCIAL_HOSTS:
        return False
    try:
        first = (urlparse(str(url)).path.strip("/").split("/") or [""])[0].lower()
    except Exception:
        first = ""
    if first in OFFICIAL_SOCIAL:
        return True
    # photo.php, posts and permalinks carry no account name: go by the credited source
    return bool(EMERGENCY_SOURCE.search(str(source or "")))


def official(h):
    return bool(h) and (h in OFFICIAL_HOSTS or any(h.endswith(s) for s in OFFICIAL_SUFFIXES)
                        or any(h.endswith("." + o) for o in OFFICIAL_HOSTS))


def cap_words(text, n=MAX_WORDS):
    """Keep whole sentences up to about n words."""
    words = str(text).split()
    if len(words) <= n:
        return str(text).strip()
    out = []
    for s in re.split(r"(?<=[.!?])\s+", str(text).strip()):
        if out and len(" ".join(out + [s]).split()) > n:
            break
        out.append(s)
    res = " ".join(out)
    if len(res.split()) > n:  # one very long sentence: cut at a word boundary
        res = " ".join(words[:n]).rstrip(",;:") + "."
    return res


def cap_body(paras, n=MAX_WORDS):
    """Whole paragraphs from the top while they fit in n words; the paragraph that overflows is cut by sentence."""
    out, used = [], 0
    for p in paras:
        w = len(p.split())
        if used + w <= n:
            out.append(p); used += w; continue
        rest = n - used
        if rest >= 25 or not out:
            cut = cap_words(p, max(rest, 25))
            if cut:
                out.append(cut)
        break
    return out


def apply(ed, pol=None):
    """Apply the policy to an edition in place. Returns a small report dict."""
    pol = pol or load_policy()
    rep = {"featuresRemoved": len(ed.get("features") or []), "excluded": [], "linkOnly": [], "capped": []}
    ed["features"] = []
    sport = ed.get("sport") if isinstance(ed.get("sport"), dict) else {}
    sections = [("stories", ed), ("official", ed), ("courts", ed), ("community", ed), ("stories", sport)]
    maps = map_ids()
    for key, holder in sections:
        items = holder.get(key)
        if not isinstance(items, list):
            continue
        kept = []
        for it in items:
            if not isinstance(it, dict):
                kept.append(it); continue
            main = host(it.get("url"))
            if on(main, pol["exclude"]):
                rep["excluded"].append(it.get("id")); continue
            also = [a for a in (it.get("also") or []) if isinstance(a, dict)]
            also = [a for a in also if not on(host(a.get("url")), pol["exclude"])]
            if "also" in it:
                it["also"] = also
            if it.get("id") in maps:
                it["showMap"] = True
            hosts = {h for h in [main] + [host(a.get("url")) for a in also] if h}
            # owner's rule 22 Nov 2026: a story built into our own with background research gets full copy
            extra = {host(a.get("url")) for a in also} - {main, ""}
            readable = {h for h in extra if not on(h, pol["linkOnly"])}
            researched = it.get("researched") is True and (len(readable) >= 2 or any(official(h) for h in readable))
            if it.get("researched") is True and not researched:
                it.pop("researched", None)  # not enough research sources yet: normal rules apply
            # owner, 22 Nov 2026 ("needs to be longer and link to the stories"): a piece built only from our own
            # theseax.com stories (e.g. the Sunday "The week in Essex" round-up) is our own copy, so it is never capped
            own = bool(hosts) and all(h == "theseax.com" or h.endswith(".theseax.com") for h in hosts)
            if researched or own:
                it.pop("singleSource", None)
                it.pop("linkOnly", None)
            elif hosts and all(on(h, pol["linkOnly"]) for h in hosts):
                if it.get("body") or it.get("points") or not it.get("linkOnly"):
                    rep["linkOnly"].append(it.get("id"))
                it.pop("body", None)
                it["points"] = []
                if it.get("summary"):
                    it["summary"] = cap_words(re.split(r"(?<=[.!?])\s+", str(it["summary"]).strip())[0], 40)
                it["linkOnly"] = True
            elif (len(hosts) <= 1 and not official(main) and not official_social(it.get("url"), it.get("source"))) \
                    or on(main, pol["linkOnly"]):
                body = [str(p).strip() for p in (it.get("body") if isinstance(it.get("body"), list) else []) if str(p).strip()]
                pts = it.get("points") if isinstance(it.get("points"), list) else []
                new = cap_body(body)
                if new != body or len(pts) > 3:
                    rep["capped"].append(it.get("id"))
                if body:
                    it["body"] = new
                it["points"] = pts[:3]
                it["singleSource"] = True
            else:
                it.pop("singleSource", None)
            kept.append(it)
        holder[key] = kept
    # front and lead must still point at stories that exist
    ids = {s.get("id") for s in ed.get("stories") or [] if isinstance(s, dict)}
    ids |= {s.get("id") for s in (ed.get("sport") or {}).get("stories") or [] if isinstance(s, dict)}  # pinned sport stories (27 Dec 2026)
    if isinstance(ed.get("front"), list):
        ed["front"] = [i for i in ed["front"] if i in ids]
    return rep


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "edition.json")
    ed = json.load(open(path, encoding="utf-8"))
    r = apply(ed)
    print(json.dumps({k: (v if isinstance(v, int) else len(v)) for k, v in r.items()}),
          "\nlinkOnly:", r["linkOnly"], "\ncapped:", r["capped"], "\nexcluded:", r["excluded"])
