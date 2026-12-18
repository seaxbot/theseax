#!/usr/bin/env python3
"""Writes the audio bulletin script straight from edition.json, with no Claude usage (owner, 18 Dec 2026: "make a
more lean use of usage tokens"; he agreed to a template bulletin that reads slightly less naturally).
Run by .github/workflows/bulletin.yml, then tools/bulletin.py turns the script into the MP3.

  python3 tools/bulletin_auto.py --slot am|mid|pm|night --out /tmp/bulletin.txt   (prints the story ids on the last line)

Rules kept from ops/bulletin.md: fixed opening and sign-off, five to six stories (lead first, then the front picks and
the freshest strong stories), only what the published summary says, numbers said in words, no em dashes, weather last
before the sign-off. Court and crime items are read in their published words only (the summary), never added to."""
import argparse, json, re, sys
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo

UK = ZoneInfo("Europe/London")
ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
ORD = {1: "first", 2: "second", 3: "third", 4: "fourth", 5: "fifth", 6: "sixth", 7: "seventh", 8: "eighth", 9: "ninth", 10: "tenth",
       11: "eleventh", 12: "twelfth", 13: "thirteenth", 14: "fourteenth", 15: "fifteenth", 16: "sixteenth", 17: "seventeenth",
       18: "eighteenth", 19: "nineteenth", 20: "twentieth", 30: "thirtieth"}


def words(n):
    n = int(n)
    if n < 20: return ONES[n]
    if n < 100: return TENS[n // 10] + ("" if n % 10 == 0 else "-" + ONES[n % 10])
    if n < 1000:
        r = n % 100
        return ONES[n // 100] + " hundred" + ("" if r == 0 else " and " + words(r))
    if n < 1_000_000:
        r = n % 1000
        return words(n // 1000) + " thousand" + ("" if r == 0 else (" and " if r < 100 else " ") + words(r))
    if n < 1_000_000_000:
        r = n % 1_000_000
        return words(n // 1_000_000) + " million" + ("" if r == 0 else " " + words(r))
    return str(n)


def ordinal(d):
    if d in ORD: return ORD[d]
    t, o = divmod(d, 10)
    return TENS[t] + "-" + ORD[o]


def say(text):
    """Make published text speakable: money, percentages, plain numbers, times. Leaves names and road numbers alone."""
    t = text.replace("\u2014", ", ").replace("\u2013", " to ")
    MON = "January February March April May June July August September October November December".split()
    t = re.sub(r"\b(\d{1,2}) (" + "|".join(MON) + r")\b", lambda m: f"the {ordinal(int(m.group(1)))} of {m.group(2)}", t)
    t = re.sub(r"\b(" + "|".join(MON) + r") (\d{1,2})\b(?!,? ?\d{4}\d)", lambda m: f"{m.group(1)} the {ordinal(int(m.group(2)))}", t)
    def money(m):
        whole, dec, unit = m.group(1).replace(",", ""), m.group(2), (m.group(3) or "").lower()
        big = {"m": " million", "bn": " billion", "k": " thousand"}.get(unit, "")
        if dec and big:
            return f"{words(whole)} point {' '.join(ONES[int(c)] for c in dec)}{big} pounds"
        if dec:
            return f"{words(whole)} pounds {words(dec.ljust(2, '0')[:2])}"
        return f"{words(whole)}{big} pounds"
    t = re.sub(r"£(\d[\d,]*)(?:\.(\d+))?\s?(m|bn|k)?\b", money, t)
    t = re.sub(r"(\d+(?:\.\d+)?)%", lambda m: (words(m.group(1).split('.')[0]) + (" point " + " ".join(ONES[int(c)] for c in m.group(1).split('.')[1]) if '.' in m.group(1) else "")) + " per cent", t)
    t = re.sub(r"\b(\d{1,2})\.(\d{2})\s?(am|pm)\b", lambda m: f"{words(m.group(1))} {words(m.group(2)) if m.group(2) != '00' else ''} {m.group(3)}".replace("  ", " "), t)
    t = re.sub(r"\b(\d{1,2})(am|pm)\b", lambda m: f"{words(m.group(1))} {m.group(2)}", t)
    # plain numbers not glued to letters (keeps A12, M25, J16)
    t = re.sub(r"(?<![A-Za-z\d])(\d{1,3}(?:,\d{3})+|\d+)(?![\d.]*[A-Za-z])", lambda m: words(m.group(1).replace(",", "")) if len(m.group(1).replace(",", "")) <= 9 and not re.fullmatch(r"(19|20)\d\d", m.group(1)) else m.group(1), t)
    t = t.replace("&", "and").replace("(", ", ").replace(")", ",")
    t = re.sub(r"\s+,", ",", re.sub(r",\s*,", ",", t))
    return re.sub(r"\s{2,}", " ", t).strip()


SIGNPOSTS = ["We start in {p}.", "Now to {p}.", "Over to {p}.", "Over in {p}.", "Next, {p}.", "And in {p}."]


def place_lead(place, i):
    if not place or place.lower() in ("essex", "christmas"): return ""
    sp = SIGNPOSTS[min(i, len(SIGNPOSTS) - 1)].format(p=place)
    return sp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--slot", default="auto")
    ap.add_argument("--out", default="/tmp/bulletin.txt")
    a = ap.parse_args()
    now = datetime.now(timezone.utc); uk = now.astimezone(UK)
    slot = a.slot if a.slot != "auto" else ("am" if 4 <= uk.hour < 11 else "mid" if uk.hour < 15 else "pm" if uk.hour < 21 else "night")
    ed = json.load(open("edition.json"))
    stories = {s["id"]: s for s in ed.get("stories", []) if not s.get("linkOnly")}
    since = {"am": now - timedelta(hours=16), "mid": now - timedelta(hours=7), "pm": now - timedelta(hours=11), "night": now - timedelta(hours=8)}[slot]
    def t(s):
        try: return datetime.fromisoformat(str(s.get("headlineAt") or s.get("time")).replace("Z", "+00:00"))
        except Exception: return datetime(2000, 1, 1, tzinfo=timezone.utc)
    order = []
    lead = (ed.get("lead") or {}).get("id")
    for i in [lead] + list(ed.get("front") or []):
        if i in stories and i not in order: order.append(i)
    fresh = sorted([s for s in stories.values() if t(s) >= since and s["id"] not in order and (s.get("weight") or 0) >= 5
                    and s.get("place") != "Christmas"], key=lambda s: ((s.get("weight") or 0), t(s)), reverse=True)
    order += [s["id"] for s in fresh]
    picked, places = [], {}
    for i in order:
        s = stories[i]
        pl = s.get("place") or ""
        if places.get(pl, 0) >= 2: continue
        picked.append(s); places[pl] = places.get(pl, 0) + 1
        if len(picked) >= 6: break
    opening = {"am": "morning update", "mid": "afternoon update", "pm": "evening update"}.get(slot)
    paras = [f"Welcome to your {opening} from the See-Ax. It's {uk.strftime('%A')}, the {ordinal(uk.day)} of {uk.strftime('%B')}."
             if opening else "Welcome to your overnight bulletin from the See-Ax."]
    total = 0
    for n, s in enumerate(picked):
        head = place_lead(s.get("place", ""), n)
        body = say(s.get("summary") or "")
        if n < 3 and s.get("body"):
            first = say(re.sub(r"^## .*", "", s["body"][0]))
            if first and first[:60] != body[:60] and len((body + first).split()) < 80: body = first + " " + body
        p = (head + " " + body).strip()
        if total + len(p.split()) > 250 and n >= 4: break
        paras.append(p); total += len(p.split())
    # sport: today's or last night's Essex results
    res = [r for r in (ed.get("sport") or {}).get("results", []) if r.get("status") == "FT"][:2]
    if res:
        bits = [f"{r['home']} {words(r['hs'])}, {r['away']} {words(r['as'])}" for r in res]
        paras.append("In sport, " + (bits[0] + "." if len(bits) == 1 else bits[0] + ", and " + bits[1] + "."))
    w = ed.get("weather") or {}
    days = w.get("days") or []
    if days:
        d0 = days[0] if slot != "night" else (days[1] if len(days) > 1 else days[0])
        when = "Tomorrow" if slot == "night" else "Today"
        paras.append(f"Now the weather. {when}, {str(d0.get('desc','')).lower() or 'mixed'}, with a high of {words(d0.get('hi',0))} degrees, and a low of {words(d0.get('lo',0))} tonight." if slot != "night"
                     else f"Now the weather. Tomorrow, {str(d0.get('desc','')).lower()}, with a high of {words(d0.get('hi',0))} degrees.")
    paras.append("That's all for now. For the full stories, head to the See-Ax dot com.")
    txt = "\n\n".join(p.replace("\u2014", ",") for p in paras)
    open(a.out, "w").write(txt + "\n")
    print(txt); print("STORIES", ",".join(s["id"] for s in picked[:len(paras) - 3]))


if __name__ == "__main__":
    main()
