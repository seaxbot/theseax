"""AI triage of the hourly feed, paid from the owner's monthly Claude API credits (owner, 19 Dec 2026:
"I've claimed it - make the most of it").

Runs inside .github/workflows/feeds-collect.yml after the collector, only when the repository secret
ANTHROPIC_API_KEY is set. Reads the new items in latest.txt plus what the site already has (edition.json and the
last 60 days of data/archive.json), asks a small fast Claude model to sort them, and writes triage.txt to the
feed-data branch for the newsroom and the 5.30pm gap check.

It never publishes anything and never fetches a lead's link: it only ranks the headlines the collector already saved.
Usage: python3 tools/feeds/triage.py <feeds dir> <repo dir>
"""
import json, os, sys, time, urllib.request, urllib.error
from datetime import datetime, timedelta, timezone

MODEL = os.environ.get("SEAX_TRIAGE_MODEL", "claude-haiku-5-5")
MAX_FEED_CHARS = 60000      # keeps each call small: about 38 runs a day stays well inside $100 a month
MAX_SITE_LINES = 900

def site_headlines(repo):
    out = []
    try:
        ed = json.load(open(os.path.join(repo, "edition.json")))
        for s in ed.get("stories", []):
            out.append(f"{s.get('id','')} | {s.get('headline','')}")
    except Exception as e:
        print("edition.json:", e)
    try:
        a = json.load(open(os.path.join(repo, "data/archive.json")))
        items = a if isinstance(a, list) else (a.get("items") or a.get("stories") or [])
        cut = (datetime.now(timezone.utc) - timedelta(days=60)).strftime("%Y-%m-%d")
        for s in items:
            t = str(s.get("time") or s.get("t") or "")
            if t[:10] >= cut:
                out.append(f"{s.get('id','')} | {s.get('headline') or s.get('h') or ''}")
    except Exception as e:
        print("archive.json:", e)
    seen, uniq = set(), []
    for l in out:
        if l not in seen:
            seen.add(l); uniq.append(l)
    return uniq[:MAX_SITE_LINES]

PROMPT = """You sort leads for The Seax, an independent news website for Essex, England.

Below are (A) headlines and press releases collected in the last hours from local media and official bodies, and (B) the stories The Seax already has.

For each item in A that is genuinely about Essex, England (including Southend and Thurrock) and is real news, decide:
- PRIORITY: 1 = must cover now (deaths confirmed by officials, serious crashes or road and rail closures, fires, missing people, court results, major council or NHS decisions, large money or job numbers); 2 = good story; 3 = small but worth a short item.
- COVERED: if a story in B already covers the same event, give its id; else "no".
- VERIFY: the official or allowed source a reporter should check before writing (for example Essex Police, National Highways, the named council, the NHS trust, the court list, the organisation's own release).

Rules: drop anything not about Essex, England; drop adverts, opinion columns, sport fixtures, quizzes and "in pictures" galleries unless they hold real news; never invent facts beyond the headline; list each event once even if several outlets carry it (say how many). Items from Newsquest titles (Echo, Gazette, Standard, Braintree & Witham Times, Chelmsford City News and others) and Reach titles (Essex Live) are TIPS ONLY: always name a different source in VERIFY.

Reply in plain text only, newest-first within each priority, one line per event, in this exact form:
P1 | COVERED: no | VERIFY: Essex Police | <short plain description of the event> | <time and outlet(s) as listed>
Then a final line: SUMMARY: <n> P1, <n> P2, <n> P3, <n> already covered.

(A) COLLECTED ITEMS
{feed}

(B) STORIES THE SEAX ALREADY HAS (id | headline)
{site}
"""

def call(prompt, key):
    body = json.dumps({"model": MODEL, "max_tokens": 4000,
                       "messages": [{"role": "user", "content": prompt}]}).encode()
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, method="POST", headers={
        "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                d = json.load(r)
            text = "".join(b.get("text", "") for b in d.get("content", []) if b.get("type") == "text")
            return text, d.get("usage", {})
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="replace")[:400]
            print(f"API error {e.code}: {msg}")
            if e.code in (429, 500, 502, 503, 529) and attempt < 2:
                time.sleep(20 * (attempt + 1)); continue
            raise
    raise RuntimeError("API unavailable")

def main():
    feeds, repo = sys.argv[1], sys.argv[2]
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not key:
        print("no ANTHROPIC_API_KEY secret: triage skipped"); return
    src = os.path.join(feeds, "latest.txt")
    if not os.path.exists(src):
        print("no latest.txt: triage skipped"); return
    feed = open(src, encoding="utf-8", errors="replace").read()[:MAX_FEED_CHARS]
    site = "\n".join(site_headlines(repo))
    text, usage = call(PROMPT.format(feed=feed, site=site), key)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")
    head = (f"AI TRIAGE of latest.txt, {now} (model {MODEL}, paid from the owner's monthly Claude API credits).\n"
            "A sorting aid only: every fact must still be verified from the named source before anything is written.\n"
            "Lines from Newsquest and Reach titles are tips only.\n\n")
    open(os.path.join(feeds, "triage.txt"), "w").write(head + text.strip() + "\n")
    log = os.path.join(feeds, "triage-usage.jsonl")
    with open(log, "a") as f:
        f.write(json.dumps({"t": now, "model": MODEL, **usage}) + "\n")
    print("triage written:", len(text), "chars; usage", usage)

if __name__ == "__main__":
    main()
