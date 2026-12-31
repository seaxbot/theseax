"""Owner, Thu 31 Dec 2026 22:47: Loughton car meet dispersal order story "post live til 6am". Takes it off the site at 06:00 on Fri 1 Jan 2027. Safe to run twice."""
import json, os, subprocess, sys, datetime
n = datetime.datetime.now(datetime.timezone.utc)
if not ("202701010600" <= n.strftime("%Y%m%d%H%M") <= "202701011200"):
    sys.exit("outside 06:00-12:00 Fri 1 Jan window, skipping")
ID = "loughton-car-meet-dispersal-order-oakwood-hill-langston-road-until-6am-1-january-2027"
run = lambda *a, **k: subprocess.run(list(a), capture_output=True, text=True, **k)
def sync():
    run("git", "fetch", "-q", "origin", "main"); run("git", "reset", "-q", "--hard", "origin/main")
sync()
if ID not in open("tools/takedown.txt", encoding="utf-8").read():
    open("tools/takedown.txt", "a", encoding="utf-8").write("\n# owner, 31 Dec 2026 22:47: Loughton dispersal order story live until 06:00 on 1 Jan only\n" + ID + "\n")
    run("git", "add", "tools/takedown.txt")
    run("git", "-c", "user.name=The Seax editor", "-c", "user.email=info@theseax.com", "commit", "-qm", "Loughton dispersal order ended: story off the site")
    run("git", "pull", "-q", "--rebase")
    if run("git", "push", "-q", "origin", "HEAD:main").returncode: sys.exit("STOP: takedown push failed")
    sync()
ed = json.load(open("edition.json"))
if not any(s.get("id") == ID for k in ("stories", "courts") for s in ed.get(k, [])) and not os.path.isdir("story/" + ID):
    print("TAKEN DOWN (already)"); sys.exit(0)
for k in ("stories", "courts"):
    ed[k] = [s for s in ed.get(k, []) if s.get("id") != ID]
ed["frontPin"] = [p for p in ed.get("frontPin") or [] if p.get("id") != ID]
json.dump(ed, open("/tmp/loughton-off.json", "w"), ensure_ascii=False, indent=1)
base = run("git", "rev-parse", "HEAD").stdout.strip()
r = run("python3", "tools/publish.py", "--edition", "/tmp/loughton-off.json", "--base", base, "--desk", "owner", "--author", "The Seax editor", env=dict(os.environ, SEAX_NO_BRIEFING="1"), timeout=900)
print(r.stdout[-600:], r.stderr[-300:])
print("TAKEN DOWN" if "PUSHED" in r.stdout else "STOP: takedown publish failed")
