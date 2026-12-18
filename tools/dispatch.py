"""The Seax job dispatcher (owner, 18 Dec 2026 22:31: "How do we ensure GitHub does what we ask of it - like the
vanguard stuff didn't work"). GitHub's one-off timed jobs can be skipped, so every timed job is also listed in
data/schedule.json and this runs every 10 minutes: anything due and not yet done runs, and is marked done.
A job missed by 10 minutes is picked up on the next pass, so nothing is lost.

data/schedule.json: {"jobs": [{"id", "at": "YYYY-MM-DDTHH:MM:SSZ" (UTC), "cmd": "shell command", "done": "" or time, "repeat_until": text (optional: keep running every pass until the output contains it),
"result": "", "daily": "HH:MM" (optional, UTC; repeats every day), "until": "YYYY-MM-DDTHH:MM:SSZ" (optional,
stop trying after this)}]}. Commands must be safe to run twice (each scheduled script checks whether its work is
already live)."""
import json, subprocess, sys
from datetime import datetime, timezone, timedelta
P = "data/schedule.json"
d = json.load(open(P))
now = datetime.now(timezone.utc)
iso = lambda x: x.strftime("%Y-%m-%dT%H:%M:%SZ")
T = lambda s: datetime.fromisoformat(s.replace("Z", "+00:00"))
ran = 0
for j in d["jobs"]:
    if j.get("daily"):
        hh, mm = map(int, j["daily"].split(":"))
        due = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
        if now < due or (j.get("done") and T(j["done"]) >= due) or now - due > timedelta(hours=2):
            continue
    else:
        if j.get("done") or now < T(j["at"]) or (j.get("until") and now > T(j["until"])):
            continue
    r = subprocess.run(j["cmd"], shell=True, capture_output=True, text=True, timeout=1500)
    out = (r.stdout + r.stderr).strip()
    print(f"== {j['id']} (exit {r.returncode})\n{out[-1500:]}")
    if j.get("repeat_until") and j["repeat_until"] not in out:
        j["result"] = out[-200:]  # stays not done: runs again next pass
    else:
        j["done"], j["result"] = iso(now), out[-200:]
    ran += 1
    subprocess.run(["git", "fetch", "-q", "origin", "main"]); subprocess.run(["git", "reset", "-q", "--hard", "origin/main"])
    cur = json.load(open(P))
    for c in cur["jobs"]:
        if c["id"] == j["id"]:
            c["done"], c["result"] = j.get("done", ""), j.get("result", "")
    json.dump(cur, open(P, "w"), indent=1, ensure_ascii=False)
    subprocess.run(["git", "add", P]); subprocess.run(["git", "commit", "-qm", f"Dispatcher: {j['id']}"])
    for _ in range(3):
        if subprocess.run(["git", "push", "-q"]).returncode == 0: break
        subprocess.run(["git", "pull", "-q", "--rebase"])
    d = cur
print(f"dispatcher: {ran} job(s) run at {iso(now)}")
