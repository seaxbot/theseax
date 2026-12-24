#!/usr/bin/env python3
"""Council meeting video desk collector (owner's request, 5 Dec 2026).

YouTube recordings are only LISTED here (queue.json): YouTube refuses downloads from GitHub's servers, so the desk
reads their captions in the owner's browser. Public-i webcasts (Southend, Thurrock, Epping Forest) are transcribed here.

Finds new recordings of Essex council meetings (YouTube channels and Public-i webcast portals, list in
tools/councilvideo/sources.json), turns each into a timestamped transcript and saves it to the branch
"councilvideo-data" for the council video desk (ops/councilvideo.md), which reads them and emails the owner the
story leads. Captions published with the video are used when there are any; otherwise the sound is transcribed
with a Whisper speech model downloaded from Hugging Face (faster-whisper).

A transcript made by a machine mishears names and figures. It is a lead, never a source to quote from unchecked.

usage: collect.py OUTDIR   (OUTDIR holds the previous state; runs in GitHub Actions, see council-video.yml)
"""
import json, os, re, subprocess, sys, time, glob, html, urllib.request, datetime

OUT = sys.argv[1] if len(sys.argv) > 1 else "/tmp/cv"
HERE = os.path.dirname(os.path.abspath(__file__))
WORK = "/tmp/cv-work"
UA = "TheSeaxNewsDesk/1.0 (+https://theseax.com/about/; info@theseax.com)"
MAX_AGE_DAYS = int(os.environ.get("CV_MAX_AGE_DAYS", "6"))
MAX_VIDEOS = int(os.environ.get("CV_MAX_VIDEOS", "3"))
BUDGET_S = int(os.environ.get("CV_BUDGET_S", "6000"))
MODEL = os.environ.get("CV_MODEL", "distil-small.en")
MEETING_RX = re.compile(r"\b(council|cabinet|committee|scrutiny|panel|board|planning|licensing|audit|forum|hearing|examination|budget|meeting)\b", re.I)
SKIP_RX = re.compile(r"\b(test stream|trailer|recruit|how to|christmas message|short)\b", re.I)
T0 = time.time()
NOW = datetime.datetime.now(datetime.timezone.utc)


def log(*a):
    print(*a, flush=True)


def get(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en-GB,en;q=0.9"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "replace")


def run(cmd, timeout=3600):
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def stamp(sec):
    sec = int(sec)
    return f"{sec // 3600:02d}:{sec % 3600 // 60:02d}:{sec % 60:02d}"


def youtube_list(src):
    out = []
    try:
        x = get("https://www.youtube.com/feeds/videos.xml?channel_id=" + src["channel"])
        for m in re.finditer(r"<entry>(.*?)</entry>", x, re.S):
            e = m.group(1)
            vid = re.search(r"<yt:videoId>([^<]+)", e); t = re.search(r"<title>([^<]*)", e); p = re.search(r"<published>([^<]+)", e)
            if vid and t and p:
                out.append({"id": vid.group(1), "title": html.unescape(t.group(1)), "published": p.group(1)[:19] + "Z"})
    except Exception as ex:
        log("  feed failed for", src["name"], type(ex).__name__, str(ex)[:100], "- trying yt-dlp")
        for tab in ("streams", "videos"):
            rc, o = run(["yt-dlp", "--flat-playlist", "--playlist-end", "6", "--print", "%(id)s\t%(title)s", f"https://www.youtube.com/channel/{src['channel']}/{tab}"], 120)
            for ln in o.splitlines():
                if "\t" in ln and re.fullmatch(r"[\w-]{11}", ln.split("\t")[0]):
                    out.append({"id": ln.split("\t")[0], "title": ln.split("\t")[1], "published": NOW.strftime("%Y-%m-%dT%H:%M:%SZ"), "undated": True})
    for v in out:
        v["url"] = "https://www.youtube.com/watch?v=" + v["id"]
    return out


def publici_list(src):
    out = []
    base = src["portal"].rstrip("/")
    for path in ("/core/portal/home", "/core/portal/webcasts"):
        try:
            x = get(base + path)
        except Exception as ex:
            log("  portal failed", base + path, type(ex).__name__, str(ex)[:100]); continue
        for m in re.finditer(r'href="([^"]*?/core/portal/webcast_interactive/(\d+))"[^>]*>(.*?)</a>', x, re.S):
            title = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", m.group(3))).strip()
            if title and not any(o["id"] == "pi" + m.group(2) for o in out):
                href = m.group(1)
                href = "https:" + href if href.startswith("//") else href if href.startswith("http") else base + href
                out.append({"id": "pi" + m.group(2), "title": html.unescape(title)[:160], "published": "", "url": href, "publici": True})
        if out:
            break
    if not out:
        log("  no webcasts found on", base)
    return out[:8]


def vtt_to_lines(path):
    """YouTube's automatic captions repeat each line as it scrolls: keep each new line once, stamped every ~30s."""
    lines, last, seen = [], -99, []
    cur = 0
    for ln in open(path, encoding="utf-8", errors="replace"):
        ln = ln.strip()
        m = re.match(r"(\d+):(\d\d):(\d\d)\.\d+ -->", ln)
        if m:
            cur = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3)); continue
        if not ln or ln.startswith(("WEBVTT", "Kind:", "Language:", "NOTE")) or "-->" in ln:
            continue
        ln = html.unescape(re.sub(r"<[^>]+>", "", ln)).strip()
        if not ln or ln in seen[-4:]:
            continue
        seen.append(ln)
        if cur - last >= 30:
            lines.append(f"\n[{stamp(cur)}] {ln}"); last = cur
        else:
            lines.append(" " + ln)
    return "".join(lines).strip()


_model = None


def whisper(wav):
    global _model
    from faster_whisper import WhisperModel
    if _model is None:
        log("  loading speech model from Hugging Face:", MODEL)
        _model = WhisperModel(MODEL, device="cpu", compute_type="int8", cpu_threads=os.cpu_count() or 4)
    import wave, numpy as np   # read the 16 kHz mono WAV ourselves: avoids the audio decoder library, which broke on GitHub (5 Dec 2026)
    with wave.open(wav, "rb") as w:
        audio = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    segs, info = _model.transcribe(audio, language="en", vad_filter=True, beam_size=1, condition_on_previous_text=False)
    lines, last = [], -99
    for s in segs:
        if s.start - last >= 30:
            lines.append(f"\n[{stamp(s.start)}] {s.text.strip()}"); last = s.start
        else:
            lines.append(" " + s.text.strip())
        if time.time() - T0 > BUDGET_S + 1500:
            lines.append("\n[TRANSCRIPT CUT SHORT: time limit reached]"); break
    return "".join(lines).strip(), info.duration


def transcribe(v):
    """(text, method, seconds) or (None, reason, 0)."""
    os.makedirs(WORK, exist_ok=True)
    for f in glob.glob(WORK + "/*"):
        os.remove(f)
    wav = WORK + "/a.wav"
    if v.get("publici"):
        try:
            page = get(v["url"])
        except Exception as ex:
            return None, "page " + type(ex).__name__, 0
        if re.search(r"(is|will be) (currently )?live|not yet (started|available)|scheduled to start", page, re.I) and ".mp4" not in page:
            return None, "not finished", 0
        m = re.search(r"https?:[\\/]+[^\"'\s]+?\.m3u8", page) or re.search(r"https?:[\\/]+[^\"'\s]+?\.mp4", page)
        stream = m.group(0).replace("\\/", "/") if m else ""
        if not stream:
            m = re.search(r"(fms/council/[\w/-]+\.mp4)", page)
            stream = "https://vod-edge-01.public-i.tv/" + m.group(1) + "/playlist.m3u8" if m else ""
        if not stream:
            hints = sorted(set(re.findall(r"[\w./:-]*(?:mp4|m3u8|stream|vod)[\w./:-]*", page)))[:12]
            log("  no recording on the page yet (an upcoming or unpublished webcast); hints:", " ".join(hints)[:200])
            return None, "not finished", 0
        dt = re.search(r"(\d{1,2}(?:st|nd|rd|th)? \w+ \d{4})", page)
        v["dateText"] = dt.group(1) if dt else ""
        rc, o = run(["ffmpeg", "-y", "-loglevel", "error", "-i", stream, "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", wav], 3000)
        if rc or not os.path.exists(wav):
            return None, "ffmpeg " + o[-200:], 0
    else:
        rc, o = run(["yt-dlp", "--skip-download", "--write-subs", "--write-auto-subs", "--sub-langs", "en.*,en", "--sub-format", "vtt",
                     "--print", "after_video:%(live_status)s|%(duration)s|%(upload_date)s", "--no-simulate", "-o", WORK + "/s", v["url"]], 300)
        info = re.search(r"^(\w+)\|(\d+|NA)\|(\d{8}|NA)$", o, re.M)
        if info and info.group(1) in ("is_live", "is_upcoming"):
            return None, "not finished", 0
        if info and info.group(3) != "NA":
            v["published"] = f"{info.group(3)[:4]}-{info.group(3)[4:6]}-{info.group(3)[6:]}T00:00:00Z" if v.get("undated") else v["published"]
        dur = int(info.group(2)) if info and info.group(2) != "NA" else 0
        subs = sorted(glob.glob(WORK + "/s*.vtt"), key=lambda p: ("orig" not in p, len(p)))
        if subs:
            text = vtt_to_lines(subs[0])
            if len(text) > 800:
                return text, "YouTube captions", dur
        if rc and not info:
            log("  yt-dlp:", o.strip()[-300:])
        rc, o = run(["yt-dlp", "-f", "bestaudio/best", "-x", "--audio-format", "wav", "--postprocessor-args", "ffmpeg:-ac 1 -ar 16000", "-o", WORK + "/a.%(ext)s", v["url"]], 2400)
        if rc or not os.path.exists(wav):
            return None, "download " + o.strip()[-240:], 0
    try:
        text, dur = whisper(wav)
    except Exception as ex:
        return None, "whisper " + type(ex).__name__ + " " + str(ex)[:160], 0
    return (text, "Whisper speech model (" + MODEL + ") via Hugging Face", int(dur)) if len(text) > 400 else (None, "empty transcript", 0)


# Owner, Thu 24 Dec 2026, 21:14: "Pause council video transcribe/story generation until they get going in the new year
# again. Nothing new will come out of old ones". Nothing is collected or transcribed before PAUSE_UNTIL (the first
# working day of 2027), and recordings published before NOT_BEFORE are never picked up afterwards.
PAUSE_UNTIL = datetime.datetime(2027, 1, 4, tzinfo=datetime.timezone.utc)
NOT_BEFORE = "2027-01-01T00:00:00Z"

def main():
    if NOW < PAUSE_UNTIL:
        log("paused by the owner until", PAUSE_UNTIL.strftime("%a %d %b %Y"), "(councils are not meeting over Christmas); nothing collected")
        return
    os.makedirs(OUT + "/transcripts", exist_ok=True)
    state = json.load(open(OUT + "/state.json")) if os.path.exists(OUT + "/state.json") else {"done": {}, "tries": {}}
    index = json.load(open(OUT + "/index.json")) if os.path.exists(OUT + "/index.json") else []
    sources = json.load(open(HERE + "/sources.json"))
    status, cands, queue = {"at": NOW.strftime("%Y-%m-%dT%H:%M:%SZ"), "sources": []}, [], []
    for i, src in enumerate(sources):
        vids = youtube_list(src) if src["type"] == "youtube" else publici_list(src)
        keep = []
        for v in vids:
            if v["id"] in state["done"] or state["tries"].get(v["id"], 0) >= 4:
                continue
            if SKIP_RX.search(v["title"]) or not (src.get("all") or v.get("publici") or MEETING_RX.search(v["title"])):
                continue
            if v["published"] and v["published"] < NOT_BEFORE:
                continue  # owner, 24 Dec 2026: no old (2026) recordings when the desk starts again
            if v["published"]:
                age = (NOW - datetime.datetime.strptime(v["published"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)).days
                if age > MAX_AGE_DAYS:
                    continue
            v.update(council=src["council"], councilName=src["name"], order=i)
            keep.append(v)
        status["sources"].append({"name": src["name"], "type": src["type"], "found": len(vids), "new": len(keep)})
        log(f"{src['name']} ({src['type']}): {len(vids)} listed, {len(keep)} new meeting recordings")
        if src["type"] == "youtube":   # YouTube refuses GitHub's servers (tested 5 Dec 2026): the desk reads these in the owner's browser
            queue += [{k: v[k] for k in ("id", "title", "url", "published", "council", "councilName")} for v in keep]
        else:
            cands += keep[:3]
    cands.sort(key=lambda v: (v["published"] or "9", -v["order"]), reverse=True)
    made, notes = 0, []
    for v in cands:
        if made >= MAX_VIDEOS or time.time() - T0 > BUDGET_S:
            notes.append(f"waiting for the next run: {v['councilName']}: {v['title']}"); continue
        log("transcribing:", v["councilName"], "|", v["title"], "|", v["url"])
        try:
            text, how, dur = transcribe(v)
        except Exception as ex:
            text, how, dur = None, type(ex).__name__ + " " + str(ex)[:160], 0
        if not text:
            log("  skipped:", how)
            if how != "not finished":
                state["tries"][v["id"]] = state["tries"].get(v["id"], 0) + 1
            notes.append(f"{v['councilName']}: {v['title']}: {how}"); continue
        fn = f"transcripts/{v['council']}-{v['id']}.txt"
        head = (f"COUNCIL: {v['councilName']}\nMEETING: {v['title']}\nVIDEO: {v['url']}\nPUBLISHED: {v['published'] or v.get('dateText', '')}\n"
                f"LENGTH: {stamp(dur)}\nTRANSCRIPT BY: {how}\n"
                "WARNING: machine transcript. Names, figures and votes may be misheard. Check every fact against the video at the timestamp, "
                "or the council's papers, before it is published. Speakers are not labelled.\n\n")
        open(OUT + "/" + fn, "w", encoding="utf-8").write(head + text + "\n")
        index.insert(0, {"id": v["id"], "council": v["council"], "councilName": v["councilName"], "title": v["title"], "url": v["url"],
                         "published": v["published"] or v.get("dateText", ""), "seconds": dur, "method": how, "file": fn,
                         "words": len(text.split()), "added": status["at"]})
        state["done"][v["id"]] = status["at"]; made += 1
        log(f"  done: {len(text.split())} words, {stamp(dur)}, {how}")
    for old in index[80:]:
        try:
            os.remove(OUT + "/" + old["file"])
        except OSError:
            pass
    index = index[:80]
    status.update(made=made, notes=notes[:30], seconds=int(time.time() - T0))
    queue.sort(key=lambda v: v["published"], reverse=True)
    json.dump(queue, open(OUT + "/queue.json", "w"), indent=1)
    json.dump(index, open(OUT + "/index.json", "w"), indent=1)
    json.dump(state, open(OUT + "/state.json", "w"))
    json.dump(status, open(OUT + "/status.json", "w"), indent=1)
    log(f"finished: {made} transcripts, {len(notes)} notes, {int(time.time() - T0)}s")


if __name__ == "__main__":
    main()
