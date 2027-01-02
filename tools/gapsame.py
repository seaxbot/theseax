"""Is a gap desk draft already on The Seax? (2 Jan 2027: the Castle Point budget draft repeated our 29 Dec story, because
its headline was about something else.) Compares sources and the whole text, not headlines."""
import math, re
STOP = set("the and for that with from have has been will was were are its their this they not but which said says say council essex".split())
def _w(s): return {x for x in re.findall(r"£?\d[\d,.]*\d|[a-z]{4,}", s.lower()) if x not in STOP}
def _t(s): return " ".join([str(s.get("headline", "")), str(s.get("summary", ""))] + [str(p) for p in s.get("points") or []] + [str(b) for b in s.get("body") or []])
def _u(u): return re.sub(r"^https?://(www\.)?", "", str(u or "").split("?")[0].split("#")[0]).rstrip("/").lower()
def _urls(s): return {u for u in [_u(s.get("url"))] + [_u(a.get("url")) for a in s.get("also") or [] if isinstance(a, dict)] if u.count("/") >= 1 and len(u) > 30}
def same(draft, edition):
    """(id, headline, certain) of the site story this draft is closest to, or None. certain = same main source page and much the
    same text: drop it. Otherwise it is only flagged for the owner, because follow-ups share a lot of words."""
    docs = [s for k in ("stories", "official", "courts", "community") for s in edition.get(k) or [] if isinstance(s, dict) and s.get("id")]
    ws = [_w(_t(s)) for s in docs]; df = {}
    for w in ws:
        for x in w: df[x] = df.get(x, 0) + 1
    val = lambda x: math.log((len(docs) + 1) / (df.get(x, 0) + 1))
    d, du = _w(_t(draft)), _urls(draft); tot = sum(map(val, d)) or 1; best = (0, None)
    for s, w in zip(docs, ws):
        tx = sum(val(x) for x in d & w) / tot
        one = bool(_u(draft.get("url"))) and len(_u(draft.get("url"))) > 30 and _u(draft.get("url")) == _u(s.get("url"))
        sc = tx + (1 if one and tx >= 0.4 else 0)
        if sc > best[0]: best = (sc, s)
    return (best[1]["id"], best[1]["headline"], best[0] >= 1) if best[0] >= 0.45 else None
