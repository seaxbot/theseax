"""Facebook groups queue builder, paid from the owner's monthly Claude API credits (owner, 19 Dec 2026: "do what you
think to maximise this resource - facebook groups would be where most of our traffic comes from").

Runs hourly in .github/workflows/fb-queue.yml, before each groups desk run. It does the slow thinking work the
desk used to do on the owner's Max plan usage:
  1. picks the stories to push (owner push blocks at the top of ops/fbgroups.md first, then weight 6+ from the
     last 24 hours, newest and heaviest first),
  2. matches each story to eligible groups (status on/caution, right town, never posted there before,
     most-followed first),
  3. asks a small Claude model to write a different two-sentence hook for every story-group pair, read each
     group's rules, and run the legal check twice, dropping anything in doubt.
The result goes to the branch "fb-queue" as queue.json (and queue.txt). The desk then only has to post.
It never posts anything itself.
Usage: python3 tools/fbqueue.py <out dir>
"""
import json, os, re, sys, time
from datetime import datetime, timedelta, timezone

MODEL = os.environ.get("SEAX_QUEUE_MODEL", "claude-haiku-5-5")
PAIRS_PER_RUN = 180         # one desk run posts about 14 to 25; 70 leaves room for declines and rules
SITE = "https://theseax.com/story/"
now = datetime.now(timezone.utc)

def iso(s):
    try: return datetime.strptime(str(s)[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)
    except Exception: return None

ed = json.load(open("edition.json"))
stories = {s["id"]: s for s in ed.get("stories", []) if s.get("id")}
groups = [g for g in json.load(open("data/fb-groups.json"))["groups"] if g.get("status") in ("on", "caution")]
log = json.load(open("data/fb-group-log.json"))
if log.get("paused"):
    print("groups desk paused:", log.get("pauseReason")); sys.exit(0)
posts = log.get("posts", [])
since = (now - timedelta(hours=24)).timestamp() * 1000
# owner, 22 Dec 2026: no cap on numbers, but never repeat a story in a group, so check the older posts too
try: older = json.load(open("data/fb-group-log-archive.json")).get("posts", [])
except Exception as e: sys.exit(f"cannot read the post archive, not queueing (would risk repeats): {e}")
done = {(p.get("g"), p.get("s")) for p in posts + older}
per_group_24h = {}
pending = set()
live_before = {}
for p in posts:
    if str(p.get("result", "")).lower().startswith("live"):
        live_before[p.get("g")] = live_before.get(p.get("g"), 0) + 1
    if p.get("t", 0) >= since:
        per_group_24h[p.get("g")] = per_group_24h.get(p.get("g"), 0) + 1
    if "pending" in str(p.get("result", "")).lower() and p.get("t", 0) >= since:
        pending.add(p.get("g"))

brief = open("ops/fbgroups.md", encoding="utf-8").read()
top = brief.split("# ARCHIVE NOTE")[0][:14000]
pushed = [i for i in re.findall(r'"([a-z0-9][a-z0-9-]{20,})"', top) + re.findall(r'theseax\.com/story/([a-z0-9][a-z0-9-]{20,})', top) if i in stories]
pushed = list(dict.fromkeys(pushed))
held = set(re.findall(r"HOLD[^\n]{0,200}?\"([a-z0-9-]{20,})\"", brief))

def fresh(s):
    t = iso(s.get("headlineAt") or s.get("time"))
    return t and (now - t) < timedelta(hours=24)
pick = list(dict.fromkeys(pushed))
lead = (ed.get("lead") or {}).get("id")
if lead in stories and lead not in pick: pick.insert(len(pushed), lead)
rest = [s for s in stories.values() if (s.get("weight") or 0) >= 6 and fresh(s) and s["id"] not in pick]
rest.sort(key=lambda s: str(s.get("headlineAt") or s.get("time")), reverse=True)
rest.sort(key=lambda s: -(s.get("weight") or 0))
pick += [s["id"] for s in rest]
pick = [i for i in pick if i not in held and not stories[i].get("sponsored")][:20]

def words(s):
    w = " ".join([str(s.get("place", "")), " ".join(s.get("areas") or []), s.get("headline", "")]).lower()
    return w
def essex_wide(s):
    a = [x.lower() for x in (s.get("areas") or [])]
    return "all" in a or str(s.get("place", "")).strip().lower() in ("essex", "christmas", "") or a == ["essex"]

import datetime as _dt
TODAY_ISO = _dt.datetime.now(_dt.timezone(_dt.timedelta(0))).isoweekday()
pairs = []
for sid in pick:
    s = stories[sid]; w = words(s); wide = essex_wide(s)
    cands = []
    for g in groups:
        k = g["key"]
        if (k, sid) in done or k in pending: continue
        if g.get("kind") in ("sport", "politics") and "sport" not in w: continue
        if g.get("days") and TODAY_ISO not in g["days"]: continue
        tag = s.get("tag") or ""
        nm = (g.get("name", "") + " " + (g.get("note") or "")[:300]).lower()
        if re.search(r"\bc2c\b|rail customers", nm) and tag not in ("Transport", "Travel"): continue
        if re.search(r"nostalgia|heritage|history only|memories", nm) and tag not in ("History", "Heritage"): continue
        if re.search(r"traffic|travel", g.get("name", "").lower()) and tag not in ("Transport", "Travel", "Roads", "Crash"): continue
        if re.search(r"events|what'?s on|fetes|days out", g.get("name", "").lower()) and tag not in ("What's On", "Christmas", "Community"): continue
        if g.get("onlyTags") and tag not in g["onlyTags"]: continue
        if g.get("avoidTags") and tag in g["avoidTags"]: continue
        m = [x.lower() for x in (g.get("match") or [])]
        local = any(x and x in w for x in m)
        county = g.get("kind") == "county" or "essex" in m
        if local or (wide and (county or g.get("kind") in ("town", "events", "parents"))) or (county and not local and (s.get("weight") or 0) >= 7):
            cands.append((0 if local else 1, -(g.get("members") or 0), g))
    cands.sort(key=lambda x: (x[0], x[1]))
    for _, _, g in cands[: (100 if sid in pushed else 50)]:
        pairs.append((sid, g))
# interleave so every story gets its best groups before any story gets its 15th
by = {}
for sid, g in pairs: by.setdefault(sid, []).append(g)
order, i = [], 0
while len(order) < PAIRS_PER_RUN and any(by.values()):
    for sid in pick:
        if by.get(sid):
            order.append((sid, by[sid].pop(0)))
            if len(order) >= PAIRS_PER_RUN: break
used_g = {}
final = []
for sid, g in order:
    used_g[g["key"]] = used_g.get(g["key"], 0) + 1
    final.append((sid, g))
if not final:
    print("nothing to queue"); sys.exit(0)

def brief_story(s):
    body = " ".join(b for b in (s.get("body") or []) if not b.startswith("##"))[:1500]
    return {"id": s["id"], "headline": s.get("headline"), "summary": s.get("summary"), "points": s.get("points"),
            "place": s.get("place"), "areas": s.get("areas"), "tag": s.get("tag"), "body_start": body}
S = [brief_story(stories[i]) for i in dict.fromkeys(sid for sid, _ in final)]
G = [{"pair": n, "story": sid, "group_key": g["key"], "group": g["name"], "members": g.get("members"),
      "towns": g.get("match"), "kind": g.get("kind"), "rules": (g.get("note") or "")[:400],
      "onlyTags": g.get("onlyTags"), "avoidTags": g.get("avoidTags"), "days": g.get("days"),
      "seax_posts_live_here_last_4_days": live_before.get(g["key"], 0)}
     for n, (sid, g) in enumerate(final)]

PROMPT = """You prepare Facebook group posts for The Seax, an independent Essex news website, posted as The Seax Page.
Today is {day} (UK time). For EACH pair below, write the hook for that story in that group, then check it.

HOOK RULES (the owner's): at most TWO short sentences, ideally under 25 words, written for that group's town (use that town's own figure, street or detail if the story has one), the most striking fact first, plain friendly British English, no clickbait, no hashtags, no emoji strings, NO em dashes or en dashes, and never the same wording twice across the whole list. Facts ONLY from the story; never add or imply anything it does not say.

GROUP RULES: read each group's rules, kind and tags (posting days have already been checked in code, so ignore day limits). "seax_posts_live_here_last_4_days" above 0 means the group has accepted Seax news posts recently. Mark ok=false for a clear reason: the rules ban news links, links or Pages; crime stories where the rules bar them; the story is about a different town from the group's (but a story from anywhere in a district, such as Tendring or Castle Point, fits a group that says it covers that district, and a police appeal fits nearby towns' groups); or anything else the rules forbid. TOPIC LIMITS ARE STRICT: if the rules or kind say the group is for one subject only (rail or c2c, nostalgia or heritage, events or what's on, travel or traffic, crime watch, family), any story outside that subject is ok=false, however big the story. onlyTags and avoidTags are strict too. When in doubt about topic, drop it; aim to keep every pair that a careful human editor would post.

LEGAL CHECK, do it twice for every hook: (1) nothing beyond the story; (2) crime and courts: nobody named or identifiable before charge unless police named them; charged cases are active, so no comment, speculation, guilt, previous convictions or linking anyone to footage; "alleged" stays alleged; (3) police missing-person and wanted appeals, and people police have named as charged, ARE fine to share as the story reports them (that is the point of an appeal); otherwise no child identified, no victim of a sexual offence identified, inquests only as the facts heard; (4) nothing defamatory about a named person or business beyond what the story attributes. If a real legal doubt remains, ok=false with the reason.

Reply with JSON only: a list of objects {{"pair": <number>, "ok": true|false, "hook": "<text>", "why": "<short reason if ok is false, else empty>"}}, one per pair, in order.

STORIES
{stories}

PAIRS
{pairs}
"""

def call(prompt):
    import anthropic
    c = anthropic.Anthropic(max_retries=3)
    kw = dict(model=MODEL, max_tokens=24000, messages=[{"role": "user", "content": prompt}])
    def run(**k):   # streamed: large replies need it
        with c.messages.stream(**k) as s:
            return s.get_final_message()
    try: m = run(thinking={"type": "disabled"}, **kw)
    except Exception as e:
        print("plain retry:", str(e)[:150]); m = run(**kw)
    text = "".join(b.text for b in m.content if b.type == "text")
    return text, {"input_tokens": m.usage.input_tokens, "output_tokens": m.usage.output_tokens}

text, usage = call(PROMPT.format(day=now.strftime("%A %d %B %Y"), stories=json.dumps(S, ensure_ascii=False),
                                 pairs=json.dumps(G, ensure_ascii=False)))
j = text[text.find("["): text.rfind("]") + 1]
res = {r["pair"]: r for r in json.loads(j)}
queue, dropped = [], []
seen_hooks = set()
SIGN_OFF = "Follow The Seax for Essex news"   # owner, 19 Dec 2026 19:10: every group post ends with this line
for n, (sid, g) in enumerate(final):
    r = res.get(n) or {}
    hook = re.sub(r"\s*[\u2014\u2013]\s*", ", ", (r.get("hook") or "").strip())
    if not r.get("ok") or not hook or hook.lower() in seen_hooks:
        dropped.append({"story": sid, "group": g["key"], "why": r.get("why") or "no hook / duplicate"}); continue
    seen_hooks.add(hook.lower())
    queue.append({"n": len(queue) + 1, "story": sid, "headline": stories[sid].get("headline"),
                  "group": g["key"], "groupId": g["id"], "groupName": g["name"], "members": g.get("members"),
                  "url": f"{SITE}{sid}/?ref=fbg-{g['key']}", "hook": hook, "pushed": sid in pushed})
os.makedirs(sys.argv[1], exist_ok=True)
out = {"built": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "model": MODEL, "usage": usage, "queue": queue, "dropped": dropped}
json.dump(out, open(os.path.join(sys.argv[1], "queue.json"), "w"), ensure_ascii=False, indent=1)
with open(os.path.join(sys.argv[1], "queue.txt"), "w") as f:
    f.write(f"FB GROUPS QUEUE built {out['built']} by {MODEL} ({len(queue)} posts ready, {len(dropped)} dropped)\n")
    for q in queue:
        f.write(f"{q['n']:>3}. {q['groupName']} ({q['members']}) | {q['story']}\n     {q['hook']}\n     {q['url']}\n     {SIGN_OFF}\n")
    for d in dropped: f.write(f"DROPPED {d['story']} in {d['group']}: {d['why']}\n")
with open(os.path.join(sys.argv[1], "usage.jsonl"), "a") as f:
    f.write(json.dumps({"t": out["built"], **usage, "ready": len(queue)}) + "\n")
print("queue:", len(queue), "ready,", len(dropped), "dropped; usage", usage)
