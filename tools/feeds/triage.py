"""AI triage of the hourly feed, paid from the owner's monthly Claude API credits (owner, 19 Dec 2026:
"I've claimed it - make the most of it").

Runs inside .github/workflows/feeds-collect.yml after the collector, only when the repository secret
data/anthropic-wif.env holds the keyless (Workload Identity Federation) sign-in IDs. Reads the new items in latest.txt plus what the site already has (edition.json and the
last 60 days of data/archive.json), asks a small fast Claude model to sort them, and writes triage.txt to the
feed-data branch for the newsroom and the 5.30pm gap check.

It never publishes anything and never fetches a lead's link: it only ranks the headlines the collector already saved.
Usage: python3 tools/feeds/triage.py <feeds dir> <repo dir>
"""
import json, os, sys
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

def call(prompt):
    """Uses the official SDK, which signs in with Workload Identity Federation (no stored key) from the
    ANTHROPIC_FEDERATION_RULE_ID / ORGANIZATION_ID / SERVICE_ACCOUNT_ID / IDENTITY_TOKEN_FILE environment,
    or with ANTHROPIC_API_KEY if that is set instead."""
    import anthropic
    client = anthropic.Anthropic(max_retries=3)
    kw = dict(model=MODEL, max_tokens=12000, messages=[{"role": "user", "content": prompt}])
    try:
        m = client.messages.create(thinking={"type": "disabled"}, **kw)
    except Exception as e:
        print("thinking off not accepted, retrying plain:", str(e)[:200])
        m = client.messages.create(**kw)
    print("stop:", m.stop_reason, "blocks:", [b.type for b in m.content])
    text = "".join(b.text for b in m.content if b.type == "text")
    u = m.usage
    return text, {"input_tokens": u.input_tokens, "output_tokens": u.output_tokens}

def main():
    feeds, repo = sys.argv[1], sys.argv[2]
    if not (os.environ.get("ANTHROPIC_FEDERATION_RULE_ID") or os.environ.get("ANTHROPIC_API_KEY")):
        print("no Claude API sign-in configured: triage skipped"); return
    src = os.path.join(feeds, "latest.txt")
    if not os.path.exists(src):
        print("no latest.txt: triage skipped"); return
    feed = open(src, encoding="utf-8", errors="replace").read()[:MAX_FEED_CHARS]
    site = "\n".join(site_headlines(repo))
    text, usage = call(PROMPT.format(feed=feed, site=site))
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
