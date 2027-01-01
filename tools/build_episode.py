"""Build a finished episode video from scene images + Kokoro voiceover parts.

Usage (from the series folder):
  ..\\tools\\kokoro\\.venv\\Scripts\\python ..\\tools\\build_episode.py ep01-edit.json

The config lists scenes in order; each scene starts at <offset> seconds into
voiceover part <part>. Every scene is cut into 6-9 s "shots" with slow zoom/pan
moves toward the focus points, so no still image sits unchanged on screen.

Optional config keys (defaults give the original 16:9 episode output):
  width/height          frame size, e.g. 1080x1920 for a vertical reel
  fit: "cover"          scale images keeping aspect ratio and crop to the frame
  shot_seconds          target shot length (default 7.5)
  caption_font_size, caption_margin_v, caption_words
  end_card_seconds: 0   no end card; end_title_size, end_subtitle_size
  scene "offset_frac"   start at this fraction of its part's length (added to "offset")
  scene "word"          start at this word (index) of its part instead, from audio/partNN.json (edge_tts_parts.py);
                        info "say" makes the fact card wait for those words. Captions follow the same word times.
  scene "motion"        camera move of its first shot: wide_in, wide_out, pan_lr, pan_rl
  scene "info"          {"big": "1511", "sub": "..."}: fact card over the image (tools/reel_fx.py)
  scene "map"           {"title": "...", "points": [{"name": "...", "xy": [fx, fy]}, ...]}: animated route
  scene "fx3d"          {"move": "push|pull|left|right", "air": "fog|bubbles|dust|none"}: depth-based 3D camera
                        move with drifting particles, together with "info" if present (tools/reel_3d.py)
  scene "style"         {"style": "suluh|kamera|komik|kertas|filem|papan", ...}: animated scene style, with the
                        top-level "board" for papan scenes (tools/reel_styles.py)
"""
import hashlib
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import soundfile as sf

FPS = 30
W, H = 1920, 1080
SHOT_TARGET_S = 7.5
FADE_S = 0.35
END_FADE_S = 1.2
LEAD_S = 0.06  # pictures and captions appear this long before the word is heard
FONT = "C\\:/Windows/Fonts/impact.ttf"


def run(cmd, cwd=None):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"FAILED: {' '.join(map(str, cmd))}\n{r.stderr[-2000:]}")
    return r


def clamp_expr(f, axis):
    dim = "iw" if axis == "x" else "ih"
    return f"max(0,min({dim}-{dim}/zoom,{f}*{dim}-{dim}/zoom/2))"


def motion(kind, n, focus):
    p = f"(on/{max(n - 1, 1)})"
    center_x, center_y = clamp_expr(0.5, "x"), clamp_expr(0.5, "y")
    if kind == "wide_in":
        return f"1+0.10*{p}", center_x, center_y
    if kind == "wide_out":
        return f"1.14-0.12*{p}", center_x, center_y
    if kind == "pan_lr":
        return "1.18", f"(iw-iw/zoom)*{p}", center_y
    if kind == "pan_rl":
        return "1.18", f"(iw-iw/zoom)*(1-{p})", center_y
    fx, fy = focus
    return f"1.28+0.14*{p}", clamp_expr(fx, "x"), clamp_expr(fy, "y")


def shot_kinds(count, n_focus):
    base = ["wide_in", "F0", "pan_lr", "F1", "wide_out", "F2", "pan_rl", "F3"]
    kinds, i = [], 0
    while len(kinds) < count:
        k = base[i % len(base)]
        if k.startswith("F"):
            if n_focus == 0:
                k = "wide_in"
            else:
                k = f"F{int(k[1:]) % n_focus}"
        kinds.append(k)
        i += 1
    return kinds


def speech_segments(wav, min_gap):
    r = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(wav), "-af", f"silencedetect=noise=-45dB:d={min_gap}", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    total = sf.info(str(wav)).duration
    segs, cur = [], 0.0
    for s, e in zip(starts, ends):
        if s - cur > 0.15:
            segs.append((cur, s))
        cur = e
    if total - cur > 0.15:
        segs.append((cur, total))
    return segs


def chunk_words(text, max_words=6):
    words, chunks, cur = text.split(), [], []
    for w in words:
        cur.append(w)
        if len(cur) >= max_words or (len(cur) >= 3 and w[-1] in ".,?!:;\"”"):
            chunks.append(" ".join(cur))
            cur = []
    if cur:
        if chunks and len(cur) <= 2:
            chunks[-1] += " " + " ".join(cur)
        else:
            chunks.append(" ".join(cur))
    return chunks


def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def word_times(audio_dir, num, text):
    """(word, start, end) for every written word of a part, or None without TTS word times."""
    f = audio_dir / f"part{num:02d}.json"
    if not f.exists():
        return None
    spoken = [(a, b) for w, a, b in json.loads(f.read_text(encoding="utf-8")) for _ in norm(w)]
    words = text.split()
    if len(spoken) != sum(len(norm(w)) for w in words):
        sys.exit(f"part{num:02d}: word times do not match the narration, run the TTS again")
    out, k = [], 0
    for w in words:
        n = len(norm(w))
        out.append((w, spoken[k][0], spoken[k + n - 1][1]) if n else (w, out[-1][2], out[-1][2]))
        k += n
    return out


def say_time(words, say):
    """Start of the spoken phrase `say`."""
    want = [norm(w) for w in say.split()]
    have = [norm(w[0]) for w in words]
    for k in range(len(have) - len(want) + 1):
        if have[k:k + len(want)] == want:
            return words[k][1]
    sys.exit(f"words not in the narration: {say}")


def caption_groups(words, cuts, most):
    """Word index ranges for captions: never across a sentence end or a picture change, otherwise evenly sized."""
    runs, a = [], 0
    for k in range(1, len(words) + 1):
        if k == len(words) or k in cuts or words[k - 1][0][-1] in ".?!":
            runs.append((a, k))
            a = k
    groups = []
    for a, b in runs:
        c = next((k for k in range(a + 2, b - 1) if words[k - 1][0][-1] in ",:;"), None)
        for x, y in ([(a, c), (c, b)] if c else [(a, b)]):
            n = -(-(y - x) // most)
            groups += [(x + (y - x) * j // n, x + (y - x) * (j + 1) // n) for j in range(n)]
    return groups


def ts_ass(t):
    h, rem = divmod(t, 3600)
    m, s = divmod(rem, 60)
    return f"{int(h)}:{int(m):02d}:{int(s * 100 + 1e-6) / 100:05.2f}"


def ts_srt(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def fx_clip(build, i, img, n, sc, kind):
    """Render an infographic scene (fact card or animated map) with reel_fx.py; needs system python + Pillow."""
    fx = Path(__file__).with_name("reel_fx.py")
    if sc.get("map"):
        m = sc["map"]
        missing = [p["name"] for p in m["points"] if not p.get("xy")]
        if missing:
            sys.exit(f"scene {i + 1}: map points without xy in edit.json: {missing}")
        pts = ";".join(f"{p['xy'][0]},{p['xy'][1]}:{p['name']}" for p in m["points"])
        args = ["map", str(img), f"{n / FPS:.4f}", "", "--points", pts, "--title", m.get("title", "")]
    else:
        info = sc["info"]
        args = ["info", str(img), f"{n / FPS:.4f}", "", "--big", info["big"], "--sub", info.get("sub", ""),
                "--motion", kind if kind in ("wide_in", "wide_out", "pan_lr", "pan_rl") else "wide_in"]
    key = hashlib.sha1(f"{img}|{img.stat().st_mtime_ns}|{fx.stat().st_mtime_ns}|{W}x{H}|{args}".encode()).hexdigest()[:10]
    out = build / "clips" / f"s{i + 1:02d}_fx_{key}.mp4"
    args[3] = str(out)
    if not out.exists():
        run(["python", str(fx), *args])
    return out


def clip_3d_job(build, i, img, n, sc):
    """Output path and command for a 3D motion scene (reel_3d.py, system python); command is None when cached."""
    tool = Path(__file__).with_name("reel_3d.py")
    fx, info = sc["fx3d"], sc.get("info") or {}
    args = ["--move", fx.get("move", "push"), "--air", fx.get("air", "none"), "--strength", str(fx.get("strength", 1.0))]
    if info:
        args += ["--big", info["big"], "--sub", info.get("sub", "")]
        if info.get("at"):
            args += ["--at", str(info["at"])]
    stamps = [f.stat().st_mtime_ns for f in (img, tool, tool.with_name("reel_fx.py"))]
    key = hashlib.sha1(f"{img}|{stamps}|{n}|{W}x{H}|{args}".encode()).hexdigest()[:10]
    out = build / "clips" / f"s{i + 1:02d}_3d_{key}.mp4"
    return out, None if out.exists() else ["python", str(tool), str(img), f"{n / FPS:.4f}", str(out), *args]


def style_job(build, i, image_dir, n, sc, cfg):
    """Output path and command for an animated style scene (reel_styles.py, system python); command is None when cached."""
    tool = Path(__file__).with_name("reel_styles.py")
    spec = {**sc["style"], "info": sc.get("info")}
    spec.setdefault("image", sc["image"])
    if spec["style"] == "papan":
        spec["board"] = cfg["board"]
    files = [tool, tool.with_name("reel_3d.py"), tool.with_name("reel_fx.py")]

    def resolve(o):
        if isinstance(o, list):
            return [resolve(x) for x in o]
        if isinstance(o, dict):
            o = {k: resolve(v) for k, v in o.items()}
            if "image" in o:
                f = (image_dir / o["image"]).resolve()
                files.append(f)
                o["image"] = str(f)
        return o

    text = json.dumps(resolve(spec), ensure_ascii=False, sort_keys=True)
    stamps = [f.stat().st_mtime_ns for f in files]
    key = hashlib.sha1(f"{text}|{stamps}|{n}|{W}x{H}".encode()).hexdigest()[:10]
    out = build / "clips" / f"s{i + 1:02d}_gaya_{key}.mp4"
    spec_file = build / f"gaya_{i + 1:02d}.json"
    spec_file.write_text(text, encoding="utf-8")
    return out, None if out.exists() else ["python", str(tool), str(spec_file), f"{n / FPS:.4f}", str(out)]


def main():
    global W, H
    cfg_path = Path(sys.argv[1]).resolve()
    root = cfg_path.parent
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    W, H = cfg.get("width", W), cfg.get("height", H)
    shot_target = cfg.get("shot_seconds", SHOT_TARGET_S)
    if cfg.get("fit") == "cover":
        scale = f"scale={W * 2}:{H * 2}:flags=lanczos:force_original_aspect_ratio=increase,crop={W * 2}:{H * 2},setsar=1"
    else:
        scale = f"scale={W * 2}:{H * 2}:flags=lanczos,setsar=1"
    audio_dir, image_dir = root / cfg["audio_dir"], root / cfg["image_dir"]
    build = root / cfg.get("build_dir", "build")
    (build / "clips").mkdir(parents=True, exist_ok=True)

    parts = sorted(audio_dir.glob("part*.wav"))
    durs = [sf.info(str(p)).duration for p in parts]
    gap = cfg["part_gap"]
    part_start, t = [], 0.0
    for d in durs:
        part_start.append(t)
        t += d + gap
    audio_end = sf.info(str(audio_dir / "full.wav")).duration
    end_card_s = cfg.get("end_card_seconds", 3.0)

    scenes = cfg["scenes"]
    starts = [part_start[s["part"] - 1] + s.get("offset", 0.0) + s.get("offset_frac", 0.0) * durs[s["part"] - 1]
              for s in scenes]
    raw = (root / cfg["parts_file"]).read_text(encoding="utf-8")
    chunks = re.split(r"^===== PART (\d+).*?=====\s*$", raw, flags=re.M)[1:]
    bodies = {int(chunks[k]): [p.strip() for p in chunks[k + 1].strip().split("\n\n") if p.strip() and not p.strip().startswith("Gambar:")]
              for k in range(0, len(chunks), 2)}
    timed = {num: word_times(audio_dir, num, " ".join(paras)) for num, paras in bodies.items()}
    for i, s in enumerate(scenes):
        if s.get("word"):
            starts[i] = part_start[s["part"] - 1] + timed[s["part"]][s["word"]][1] - LEAD_S
        if (s.get("info") or {}).get("say"):
            at = part_start[s["part"] - 1] + say_time(timed[s["part"]], s["info"]["say"]) - LEAD_S - starts[i]
            s["info"]["at"] = round(max(at, 0), 2)
    bounds = [round(x * FPS) for x in starts] + [round(audio_end * FPS)]

    # ---- video clips ----
    clip_list = []
    jobs_3d = []
    for i, sc in enumerate(scenes):
        total = bounds[i + 1] - bounds[i]
        n_shots = max(1, round(total / (shot_target * FPS)))
        lens = [total // n_shots] * n_shots
        lens[-1] += total - sum(lens)
        kinds = shot_kinds(n_shots, len(sc.get("focus", [])))
        if n_shots == 1 and sc.get("focus"):
            kinds = ["F0"]
        if sc.get("motion"):
            kinds[0] = sc["motion"]
        next_hard = i + 1 < len(scenes) and scenes[i + 1].get("cut") == "hard"
        img = image_dir / sc["image"]
        if sc.get("style"):
            out, cmd = style_job(build, i, image_dir, total, sc, cfg)
            clip_list.append(out)
            if cmd:
                jobs_3d.append(cmd)
            print(f"scene {i + 1:02d}: {total / FPS:6.1f}s {sc['style']['style']}")
            continue
        if sc.get("fx3d"):
            out, cmd = clip_3d_job(build, i, img, total, sc)
            clip_list.append(out)
            if cmd:
                jobs_3d.append(cmd)
            print(f"scene {i + 1:02d}: {total / FPS:6.1f}s 3D")
            continue
        if sc.get("info") or sc.get("map"):
            clip_list.append(fx_clip(build, i, img, total, sc, kinds[0]))
            print(f"scene {i + 1:02d}: {total / FPS:6.1f}s infographic")
            continue
        for j, (n, kind) in enumerate(zip(lens, kinds)):
            focus = sc["focus"][int(kind[1:])] if kind.startswith("F") else None
            z, x, y = motion(kind, n, focus)
            vf = [
                scale,
                f"zoompan=z='{z}':x='{x}':y='{y}':d={n}:s={W}x{H}:fps={FPS}",
            ]
            if j == 0 and i > 0 and sc.get("cut") != "hard":
                vf.append(f"fade=t=in:st=0:d={FADE_S}")
            if j == n_shots - 1:
                if i == len(scenes) - 1:
                    vf.append(f"fade=t=out:st={n / FPS - END_FADE_S:.3f}:d={END_FADE_S}")
                elif not next_hard:
                    vf.append(f"fade=t=out:st={n / FPS - FADE_S:.3f}:d={FADE_S}")
            vf.append("format=yuv420p")
            key = hashlib.sha1(f"{img}|{img.stat().st_mtime_ns}|{n}|{','.join(vf)}".encode()).hexdigest()[:10]
            out = build / "clips" / f"s{i + 1:02d}_{j:02d}_{key}.mp4"
            if not out.exists():
                run(["ffmpeg", "-y", "-v", "error", "-i", str(img), "-vf", ",".join(vf), "-frames:v", str(n),
                     "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", str(out)])
            clip_list.append(out)
        print(f"scene {i + 1:02d}: {total / FPS:6.1f}s in {n_shots} shots")

    with ThreadPoolExecutor(5) as pool:
        list(pool.map(run, jobs_3d))

    # end card
    if end_card_s > 0:
        end_clip = build / "clips" / "zz_end.mp4"
        title, sub = cfg.get("end_title", "DAY 2"), cfg.get("end_subtitle", "COMING SOON")
        title_size, sub_size = cfg.get("end_title_size", 170), cfg.get("end_subtitle_size", 70)
        run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"color=c=black:s={W}x{H}:r={FPS}:d={end_card_s}",
             "-vf", f"drawtext=fontfile='{FONT}':text='{title}':fontcolor=0xE02020:fontsize={title_size}:x=(w-tw)/2:y=(h-th)/2-70,"
                    f"drawtext=fontfile='{FONT}':text='{sub}':fontcolor=white:fontsize={sub_size}:x=(w-tw)/2:y=(h/2)+90,"
                    f"fade=t=in:st=0:d=0.6,format=yuv420p",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", str(end_clip)])
        clip_list.append(end_clip)
    for stale in (build / "clips").glob("*.mp4"):
        if stale not in clip_list:
            stale.unlink()

    (build / "list.txt").write_text("".join(f"file '{c.as_posix()}'\n" for c in clip_list), encoding="utf-8")
    run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", "list.txt", "-c", "copy", "video.mp4"], cwd=build)

    # ---- audio: voice + low freezer hum in chosen scenes ----
    total_s = audio_end + end_card_s
    hum_ranges = [(starts[i], (starts[i + 1] if i + 1 < len(scenes) else audio_end))
                  for i, s in enumerate(scenes) if s.get("hum")]
    on = "+".join(f"between(t,{a:.2f},{b:.2f})" for a, b in hum_ranges) or "0"
    filt = (
        f"anoisesrc=color=brown:amplitude={cfg.get('hum_amplitude', 0.04)}:sample_rate=24000:duration={total_s:.2f},"
        f"lowpass=f=160,lowpass=f=160,volume=0:enable='not({on})'[hum];"
        f"[0:a]apad=whole_dur={total_s:.2f}[v];"
        f"[v][hum]amix=inputs=2:normalize=0:duration=first,loudnorm=I=-15:TP=-1.5:LRA=11,aresample=48000[a]"
    )
    run(["ffmpeg", "-y", "-v", "error", "-i", str(audio_dir / "full.wav"), "-filter_complex", filt,
         "-map", "[a]", "-c:a", "pcm_s16le", "audio.wav"], cwd=build)

    # ---- captions from paragraph timing ----
    caps = []
    for num, paras in bodies.items():
        if timed[num]:
            ws, p0 = timed[num], part_start[num - 1]
            cuts = {s["word"]: bounds[i] / FPS for i, s in enumerate(scenes) if s["part"] == num and s.get("word")}
            mine = [[cuts.get(x, max(p0, p0 + ws[x][1] - LEAD_S)), p0 + ws[y - 1][2] + .2, " ".join(w[0] for w in ws[x:y])]
                    for x, y in caption_groups(ws, cuts, cfg.get("caption_words", 6))]
            for c, after in zip(mine, mine[1:]):
                c[1] = after[0] if after[0] - c[1] < .3 else c[1]
            mine[-1][1] = min(mine[-1][1], p0 + durs[num - 1])
            caps += map(tuple, mine)
            continue
        segs = speech_segments(audio_dir / f"part{num:02d}.wav", 0.6)
        if len(segs) != len(paras):
            print(f"  part{num:02d}: {len(segs)} speech blocks vs {len(paras)} paragraphs, timing spread evenly")
            d = durs[num - 1]
            weights = [len(p) for p in paras]
            acc, segs = 0.0, []
            for w in weights:
                seg = d * w / sum(weights)
                segs.append((acc, acc + seg))
                acc += seg
        for para, (a, b) in zip(paras, segs):
            pieces = chunk_words(para.replace("\n", " "), cfg.get("caption_words", 6))
            weights = [len(c) + 2 for c in pieces]
            t0 = part_start[num - 1] + a
            span = b - a
            for c, w in zip(pieces, weights):
                dt = span * w / sum(weights)
                caps.append((t0, t0 + dt, c))
                t0 += dt

    for a, b, c in caps:  # a caption may never stay on screen into the next picture
        i = max(k for k, x in enumerate(bounds[:-1]) if x / FPS <= a + .001)
        if all(timed.values()) and b > bounds[i + 1] / FPS + .001:
            sys.exit(f"caption '{c}' runs from scene {i + 1} into the next picture")

    ass = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
        "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Cap,Arial Black,{cfg.get('caption_font_size', 64)},&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,"
        f"0,0,0,0,100,100,0,0,1,5,1,2,80,80,{cfg.get('caption_margin_v', 90)},1",
        "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    srt = []
    for n, (a, b, c) in enumerate(caps, 1):
        ass.append(f"Dialogue: 0,{ts_ass(a)},{ts_ass(b)},Cap,,0,0,0,,{c}")
        srt.append(f"{n}\n{ts_srt(a)} --> {ts_srt(b)}\n{c}\n")
    (build / "captions.ass").write_text("\n".join(ass) + "\n", encoding="utf-8")
    out_name = cfg["output"]
    (root / Path(out_name).with_suffix(".srt")).write_text("\n".join(srt), encoding="utf-8")

    # ---- final render ----
    vf = "ass=captions.ass" if cfg.get("burn_captions", True) else "null"
    run(["ffmpeg", "-y", "-v", "error", "-i", "video.mp4", "-i", "audio.wav", "-vf", vf,
         "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-maxrate", "8M", "-bufsize", "16M", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", str(root / out_name)], cwd=build)
    print(f"done: {out_name}  ({len(clip_list)} clips, {len(caps)} captions)")


if __name__ == "__main__":
    main()
