"""Owner, Sun 13 Dec 2026 21:55: take the Lumina competition down at midnight (entries closed, off the front page).
Run from the repo root: python3 data/scheduled/2026-12-14-lumina-close.py"""
import json, subprocess, sys, datetime
ID = "south-woodham-ferrers-marsh-farm-lumina-light-trail-competition-family-ticket"
now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
subprocess.run(["git", "fetch", "-q", "origin", "main"], check=True)
subprocess.run(["git", "reset", "-q", "--hard", "origin/main"], check=True)
e = json.load(open("edition.json"))
s = next((x for x in e["stories"] if x["id"] == ID), None)
if not s: sys.exit("STOP: story not in edition")
s = dict(s); s.pop("desk", None); s["section"] = "stories"
s["headline"] = "Our Marsh Farm Lumina family ticket competition has now closed"
s["summary"] = "Thank you to everyone who entered. A winner will be drawn at random from the correct answers this morning."
s["points"] = ["The winner will be contacted by email", "The prize is two adult and two child tickets"]
s["weight"] = 2; s["updated"] = now
b = [p for p in s["body"] if not p.startswith("Today is the last day")]
b.insert(0, "**This competition is now closed.** Entries closed at 11.59pm on Sunday 13 December. Thank you to everyone who entered.")
b = [("The answer was B) Five." if p.startswith("To enter, answer this question") else p) for p in b]
b = [p for p in b if not p.startswith("Email your answer")]
s["body"] = b
e["frontPin"] = [p for p in (e.get("frontPin") or []) if p.get("id") != ID]
json.dump({"items": [s]}, open("/tmp/lumina-close.json", "w"), ensure_ascii=False)
r = subprocess.run([sys.executable, "tools/publish.py", "--items", "/tmp/lumina-close.json", "--desk", "owner"], capture_output=True, text=True)
print(r.stdout[-1000:], r.stderr[-500:])
subprocess.run(["git", "fetch", "-q", "origin", "main"]); subprocess.run(["git", "reset", "-q", "--hard", "origin/main"])
e = json.load(open("edition.json"))
print("CLOSED" if ID not in e.get("front", []) and "closed" in next(x for x in e["stories"] if x["id"] == ID)["headline"] else "STOP: check Lumina story/front")
