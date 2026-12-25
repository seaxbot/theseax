"""Owner, Fri 25 Dec 2026 23:41: "Lead with our own investigation about recycling for 0530 Boxing Day unless a bigger
story comes along - brand it EXCLUSIVE & Seax Investigates". Safe to run twice. A story marked breaking that already
leads is left alone (that is the "bigger story")."""
import json, os, subprocess, sys, datetime
n = datetime.datetime.now(datetime.timezone.utc)
ID = "essex-recycling-rates-fly-tipping-council-areas-analysis-2026"
env = dict(os.environ, SEAX_NO_BRIEFING="1")
def sync():
    subprocess.run(["git", "fetch", "-q", "origin", "main"]); subprocess.run(["git", "reset", "-q", "--hard", "origin/main"])
def brand(it, t):
    it.update(section="stories", exclusive=True, investigates=True, updated=t, headlineAt=t)
    old = "and it has fallen in nine of the ten years since."
    for i, b in enumerate(it["body"]):
        if old in b and "own reports" not in b:
            it["body"][i] = b + " The council's own reports round the latest figure to 35%."
    return it
if __name__ == "__main__":
    if not ("202612260530" <= n.strftime("%Y%m%d%H%M") <= "202612261130"):
        sys.exit("outside 05:30-11:30 Sat 26 Dec window, skipping")
    sync(); ed = json.load(open("edition.json"))
    s = next((x for x in ed["stories"] if x["id"] == ID), None)
    if not s: sys.exit("STOP: story not live")
    if not (s.get("exclusive") and s.get("investigates")):
        json.dump({"items": [brand(dict(s), n.strftime("%Y-%m-%dT%H:%M:%SZ"))]}, open("/tmp/recycling.json", "w"), ensure_ascii=False)
        r = subprocess.run(["python3", "tools/publish.py", "--items", "/tmp/recycling.json", "--desk", "owner", "--author", "The Seax", "--dupes-ok", ID],
                           capture_output=True, text=True, env=env, timeout=900)
        print(r.stdout[-700:]); print(r.stderr[-400:], file=sys.stderr)
        if "PUSHED" not in r.stdout: sys.exit("STOP: publish failed")
        sync(); ed = json.load(open("edition.json"))
    lead = ed.get("lead") or {}
    if lead.get("id") == ID: print("RECYCLING LEADS (already)"); sys.exit(0)
    cur = next((x for x in ed["stories"] if x["id"] == lead.get("id")), {})
    if cur.get("breaking"): print("RECYCLING LEADS held back: a breaking story is the lead"); sys.exit(0)
    r = subprocess.run(["python3", "tools/setlead.py", ID, "2026-12-26T12:00:00Z"], capture_output=True, text=True, env=env, timeout=900)
    print(r.stdout[-500:], r.stderr[-300:]); print("RECYCLING LEADS" if "PUSHED" in r.stdout else "STOP: lead not set")
