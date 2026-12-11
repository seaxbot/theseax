#!/usr/bin/env python3
"""One-off: save the YouTube captions of given videos with timestamps (owner's AI complaints story, 11 Dec 2026)."""
import sys, json, os
from youtube_transcript_api import YouTubeTranscriptApi
out = sys.argv[1]; os.makedirs(out, exist_ok=True)
for vid in sys.argv[2:]:
    try:
        api = YouTubeTranscriptApi()
        tr = api.fetch(vid, languages=["en", "en-GB"])
        lines = [f"{int(s.start)//3600}:{int(s.start)%3600//60:02d}:{int(s.start)%60:02d} {s.text}" for s in tr]
        open(os.path.join(out, vid + ".txt"), "w").write("\n".join(lines))
        print(vid, len(lines))
    except Exception as e:
        print(vid, "FAILED", repr(e)); open(os.path.join(out, vid + ".err"), "w").write(repr(e))
