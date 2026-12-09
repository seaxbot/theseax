"""One-off (owner, 9 Dec 2026): transcribe Harlow Council's 9 Dec special meeting webcast with timestamps."""
import subprocess, sys, json
from faster_whisper import WhisperModel
SRC = "https://vod-edge-01.public-i.tv/fms/council/harlow/harlow09dec26_155377_en_GB_hd.mp4/chunklist.m3u8"
wav = "/tmp/h.wav"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", SRC, "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", wav], check=True, timeout=3000)
m = WhisperModel("distil-small.en", device="cpu", compute_type="int8")
import wave, numpy as np
w = wave.open(wav); audio = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
segs, info = m.transcribe(audio, language="en", vad_filter=True, beam_size=1, condition_on_previous_text=False)
out = []
for s in segs:
    t = int(s.start); out.append(f"[{t//3600}:{t%3600//60:02d}:{t%60:02d}] {s.text.strip()}")
open(sys.argv[1], "w").write("\n".join(out))
print("lines", len(out))
