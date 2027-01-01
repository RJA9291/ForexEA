"""Generate voiceover WAVs from a Voiceover-Parts.txt file with Microsoft Edge TTS.

Same input and output layout as tools/kokoro/gen_episode.py (part01.wav ... and
full.wav), for languages Kokoro cannot speak, e.g. Malay. Also writes part01.json ...:
[[word, start, end], ...] in seconds, which build_episode.py uses for captions and cuts.

Usage (system python, needs `edge-tts` and ffmpeg):
  python tools/edge_tts_parts.py <parts.txt> <out_dir> [voice] [rate] [part_gap] [paragraph_gap]
  defaults: ms-MY-OsmanNeural +0% 0.4 0.3
The part gap must match "part_gap" in the edit.json read by build_episode.py.
"""
import asyncio
import json
import re
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import edge_tts

SR = 24000

parts_file, out_dir = Path(sys.argv[1]), Path(sys.argv[2])
voice = sys.argv[3] if len(sys.argv) > 3 else "ms-MY-OsmanNeural"
rate = sys.argv[4] if len(sys.argv) > 4 else "+0%"
part_gap = float(sys.argv[5]) if len(sys.argv) > 5 else 0.4
para_gap = float(sys.argv[6]) if len(sys.argv) > 6 else 0.3


def silence(seconds):
    return b"\x00\x00" * int(SR * seconds)


async def stream(text, mp3):
    words = []
    with open(mp3, "wb") as f:
        async for c in edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary").stream():
            if c["type"] == "audio":
                f.write(c["data"])
            elif c["type"] == "WordBoundary":
                words.append([c["text"], c["offset"] / 1e7, (c["offset"] + c["duration"]) / 1e7])
    return words


def speak(text, tmp):
    mp3 = Path(tmp) / "p.mp3"
    for attempt in range(3):
        try:
            words = asyncio.run(stream(text, mp3))
            break
        except Exception as e:  # network service: retry transient failures
            if attempt == 2:
                sys.exit(f"Edge TTS failed: {e}")
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(mp3), "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
                       capture_output=True)
    if r.returncode != 0:
        sys.exit(r.stderr.decode(errors="replace")[-1500:])
    return r.stdout, words


def write_wav(path, pcm):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm)


raw = parts_file.read_text(encoding="utf-8")
chunks = re.split(r"^===== PART (\d+).*?=====\s*$", raw, flags=re.M)[1:]
parts = [(int(chunks[i]), chunks[i + 1]) for i in range(0, len(chunks), 2)]
out_dir.mkdir(parents=True, exist_ok=True)

full = []
with tempfile.TemporaryDirectory() as tmp:
    for num, body in parts:
        paragraphs = [p.strip() for p in body.strip().split("\n\n")]
        paragraphs = [p for p in paragraphs if p and not p.startswith("Gambar:")]
        pcm, words = b"", []
        for p in paragraphs:
            audio, ws = speak(p, tmp)
            t0 = len(pcm) / 2 / SR
            words += [[w, round(a + t0, 3), round(b + t0, 3)] for w, a, b in ws]
            pcm += audio + silence(para_gap)
        (out_dir / f"part{num:02d}.json").write_text(json.dumps(words, ensure_ascii=False), encoding="utf-8")
        path = out_dir / f"part{num:02d}.wav"
        write_wav(path, pcm)
        print(f"{path.name}: {len(pcm) / 2 / SR:6.1f}s")
        full += [pcm, silence(part_gap)]

full_pcm = b"".join(full)
write_wav(out_dir / "full.wav", full_pcm)
print(f"full.wav: {len(full_pcm) / 2 / SR:.1f}s")
