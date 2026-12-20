#!/usr/bin/env python3
"""One-off owner update: Hatfield Peverel thatched house fire, 20 Dec 2026."""
import json
import os
import subprocess
import tempfile
from datetime import datetime, timezone

STORY_ID = "hatfield-peverel-thatched-house-fire-sportsman-lane-closed"
STAMP = "2026-12-20T20:50:00Z"

with open("edition.json", encoding="utf-8") as f:
    edition = json.load(f)

story = next((s for s in edition.get("stories", []) if s.get("id") == STORY_ID), None)
if story is None:
    raise SystemExit("ERROR: target story not found in edition.json")

headline = "Hatfield Peverel fire out as firefighters save thatched roof"
body = [
    "Firefighters have put out a fire at a thatched house in Hatfield Peverel.",
    "Update, 8.50pm: Essex County Fire and Rescue Service said the fire is now out. There is fire damage to the first floor of the house, but the thatched roof has been saved.",
    "Crews are expected to remain at the scene for about another hour. An investigation into the cause of the fire will take place on Monday 21 December.",
    "Sportsman Lane was closed while crews worked at the scene. The fire service has not confirmed that the road has reopened.",
    "The fire service has not said whether anyone was hurt."
]
summary = "The fire is out and the thatched roof has been saved, although the first floor of the house was damaged."
points = [
    "Fire out; thatched roof saved",
    "Fire damage to the first floor",
    "Cause investigation due on Monday 21 December"
]

if story.get("headline") == headline and story.get("body") == body:
    print("PUSHED ALREADY: story already has the 8.50pm update")
    raise SystemExit(0)

story["headline"] = headline
story["summary"] = summary
story["body"] = body
story["points"] = points
story["updated"] = STAMP
story["researchNote"] = (story.get("researchNote", "").rstrip()
    + " Update 20 Dec 2026, 20:50: Essex County Fire and Rescue Service confirmed the fire was out, the first floor was damaged, the thatched roof was saved, crews expected to remain about another hour, and the cause would be investigated on Monday 21 December.")

payload = {"items": [{**story, "section": "stories"}]}
fd, path = tempfile.mkstemp(prefix="hatfield-peverel-update-", suffix=".json")
try:
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False)
    result = subprocess.run(
        ["python3", "tools/publish.py", "--items", path, "--desk", "owner"],
        text=True, capture_output=True
    )
    if result.stdout:
        print(result.stdout, end="")
    if result.stderr:
        print(result.stderr, end="")
    raise SystemExit(result.returncode)
finally:
    os.unlink(path)
