"""Turn a reel script.md into the files the vertical reel pipeline needs.

Usage: python tools/make_reel_parts.py <reel_dir> <output.mp4 name> [part_gap]

Reads <reel_dir>/script.md and writes:
  parts.txt          one PART per scene (read by the TTS tools)
  image-prompts.md   one vertical 9:16 prompt per image
  edit.json          1080x1920 build config for build_episode.py

Script format, per scene (narration = the other lines):
  [SCENE: shot A | shot B]          every " | "-separated shot is one image, shown for an equal share
                                    of the scene; a shot written as PETA is the scene's animated map
  narration may hold " // " where the next shot starts; cuts then follow the spoken word
  [INFO: 1511 | Portugis tawan Melaka | 2]   optional fact card; on shot 2 of the scene, or without
                                    the number on the scene's first non-map shot; an optional fourth
                                    field is the narration word(s) at which the card appears
  [PETA: <region, English> | <title> | <place A> > <place B> > ...]   optional, needed for a PETA shot
Map point coordinates are filled into edit.json after the map image exists (see prompts/fb_reel_gambar.md).
"""
import json
import re
import sys
from pathlib import Path

MOTIONS = ["wide_in", "pan_lr", "wide_out", "pan_rl"]
TAIL = "Keep the main subject in the centre third. No gore, no text, letters or numbers anywhere."

root = Path(sys.argv[1])
output = sys.argv[2]
part_gap = float(sys.argv[3]) if len(sys.argv) > 3 else 0.4

scenes = []  # dicts: desc, body lines, info, peta
for line in (root / "script.md").read_text(encoding="utf-8").splitlines():
    s = line.strip()
    tag = re.match(r"\[(SCENE|INFO|PETA):(.*)\]$", s)
    if tag and tag.group(1) == "SCENE":
        scenes.append({"desc": tag.group(2).strip(), "body": [], "info": None, "peta": None})
        continue
    if tag and scenes:
        fields = [x.strip() for x in tag.group(2).split("|")]
        scenes[-1][tag.group(1).lower()] = fields
        continue
    if s.startswith(("#", "**", "---", ">")) or not scenes:
        continue
    scenes[-1]["body"].append(line)

if not scenes:
    sys.exit("No [SCENE: ...] blocks in script.md")
for sc in scenes:
    sc["body"] = re.sub(r"\n{3,}", "\n\n", "\n".join(sc["body"]).strip())
problems = [i + 1 for i, sc in enumerate(scenes) if not sc["body"]]
if problems:
    sys.exit(f"Scenes with no narration: {problems}")
bad_peta = [i + 1 for i, sc in enumerate(scenes)
            if ("PETA" in [x.strip() for x in sc["desc"].split("|")]) != bool(sc["peta"])
            or (sc["peta"] and (len(sc["peta"]) != 3 or ">" not in sc["peta"][2]))]
if bad_peta:
    sys.exit(f"Scenes {bad_peta}: a PETA shot needs [PETA: region | title | A > B], and the tag needs a PETA shot")
for i, sc in enumerate(scenes, 1):
    pieces = [p.split() for p in sc["body"].split("//")]
    sc["cuts"] = [sum(map(len, pieces[:k])) for k in range(len(pieces))]
    if len(pieces) > 1 and len(pieces) != len([d for d in sc["desc"].split("|") if d.strip()]):
        sys.exit(f"Scene {i}: {len(pieces) - 1} '//' marks do not match its shots")
    sc["body"] = re.sub(r"\s*//\s*", " ", sc["body"])
    if sc["info"] and len(sc["info"]) > 3 and sc["info"][3].lower() not in sc["body"].lower():
        sys.exit(f"Scene {i}: card words not in the narration: {sc['info'][3]}")
digits = sorted({m for sc in scenes for m in re.findall(r"\S*\d\S*", sc["body"])})
if digits:
    print("WARNING digits left in narration (TTS may misread):", digits)

parts = [f"===== PART {i:02d} ({len(sc['body'])} chars) =====\nGambar: {sc['desc']}\n\n{sc['body']}\n"
         for i, sc in enumerate(scenes, 1)]
(root / "parts.txt").write_text("\n".join(parts), encoding="utf-8")

shots = []  # (part number, offset fraction, prompt text, extra edit.json keys)
for i, sc in enumerate(scenes, 1):
    descs = [x.strip() for x in sc["desc"].split("|") if x.strip()]
    info_at = None
    if sc["info"]:
        info_at = int(sc["info"][2]) - 1 if len(sc["info"]) > 2 else next(
            (k for k, d in enumerate(descs) if d != "PETA"), None)
    for k, d in enumerate(descs):
        extra = {}
        if d == "PETA":
            region, title, route = sc["peta"]
            d = (f"A clean top-down illustrated map of {region} in a dark navy and gold vintage style, flat sea "
                 f"colour, subtle paper texture, land in muted gold-brown. No labels, no compass rose, no ships, no icons")
            extra["map"] = {"title": title, "points": [{"name": p.strip(), "xy": None} for p in route.split(">")]}
        elif k == info_at:
            extra["info"] = {"big": sc["info"][0], "sub": sc["info"][1] if len(sc["info"]) > 1 else ""}
            if len(sc["info"]) > 3:
                extra["info"]["say"] = sc["info"][3]
        if len(sc["cuts"]) > 1:
            extra["word"] = sc["cuts"][k]
        shots.append((i, k / len(descs), d, extra))

prompts = [f"# Prompt gambar Reel ({len(shots)} gambar, menegak 9:16)\n",
           f"Simpan sebagai `scene01.png` sampai `scene{len(shots):02d}.png` dalam folder `images/`.\n"]
for n, (_, _, d, extra) in enumerate(shots, 1):
    note = " (PETA: selepas simpan, isi koordinat titik dalam edit.json)" if "map" in extra else ""
    prompts.append(f"### Gambar {n}{note}\n```\nImage {n}. Vertical 9:16 portrait image. {d}. {TAIL}\n```\n")
(root / "image-prompts.md").write_text("\n".join(prompts), encoding="utf-8")

cfg_path = root / "edit.json"
if not cfg_path.exists():
    cfg = {
        "audio_dir": "audio", "image_dir": "images", "parts_file": "parts.txt", "build_dir": "build",
        "output": output, "part_gap": part_gap,
        "width": 1080, "height": 1920, "fit": "cover", "shot_seconds": 5.0,
        "caption_font_size": 72, "caption_margin_v": 560, "caption_words": 4,
        "end_title": "FOLLOW", "end_subtitle": "KISAH BARU SETIAP MALAM 9PM", "end_card_seconds": 2.0,
        "end_title_size": 150, "end_subtitle_size": 58,
        "hum_amplitude": 0.0, "burn_captions": True,
        "scenes": [{"image": f"scene{n:02d}.png", "part": part, "offset_frac": round(frac, 3), "hum": False,
                    "focus": [], "motion": MOTIONS[(n - 1) % len(MOTIONS)], **({"cut": "hard"} if frac else {}),
                    **extra}
                   for n, (part, frac, _, extra) in enumerate(shots, 1)],
    }
    cfg_path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")

words = sum(len(sc["body"].split()) for sc in scenes)
print(f"{len(scenes)} scenes, {len(shots)} images, {words} words")
