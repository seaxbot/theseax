"""Keeps data/fb-group-log.json small (owner, 18 Dec 2026: lean use of usage). Posts older than 4 days move to
data/fb-group-log-archive.json. Run daily by .github/workflows/rotate-fblog.yml (no Claude usage)."""
import json, time, os
P, A = "data/fb-group-log.json", "data/fb-group-log-archive.json"
d = json.load(open(P))
cut = (time.time() - 4 * 86400) * 1000
old = [p for p in d.get("posts", []) if (p.get("t") or 0) < cut]
d["posts"] = [p for p in d.get("posts", []) if (p.get("t") or 0) >= cut]
a = json.load(open(A)) if os.path.exists(A) else {"posts": []}
a["posts"].extend(old)
json.dump(a, open(A, "w"), ensure_ascii=False, separators=(",", ":"))
json.dump(d, open(P, "w"), ensure_ascii=False, indent=1)
print(f"moved {len(old)} posts, {len(d['posts'])} kept")
