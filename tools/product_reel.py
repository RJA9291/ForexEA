"""Vertical 1080x1920 product reel from product photos, Edge TTS narration and headlines.

Square photos sit full-width on a blurred backdrop; tall (portrait) images fill the frame.

  python tools/product_reel.py <spec.json> <out.mp4>

spec.json:
  {"voice": "ms-MY-YasminNeural", "rate": "+8%",
   "scenes": [{"image": "img/red.jpg", "head": "BEG ANAK BERAT?", "say": "Mak ayah, ..."}, ...]}
Image paths are relative to spec.json. Each scene lasts as long as its narration plus a short pause.
Narration should spell numbers in words: Edge TTS misreads some digit forms in Malay.
"""
import asyncio
import json
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

import edge_tts
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
PAUSE = 0.25
RED, WHITE, YELLOW = (229, 57, 53), (255, 255, 255), (255, 214, 0)
FONT_HEAD = "C:/Windows/Fonts/impact.ttf"
FONT_SUB = "C:/Windows/Fonts/arialbd.ttf"


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def fit_font(draw, text, path, size, max_w):
    while size > 40:
        f = ImageFont.truetype(path, size)
        a, _, b, _ = draw.textbbox((0, 0), text, font=f)
        if b - a <= max_w:
            return f
        size -= 4
    return ImageFont.truetype(path, size)


def backdrop(img):
    bg = img.resize((H, H), Image.LANCZOS).crop(((H - W) // 2, 0, (H - W) // 2 + W, H))
    bg = bg.filter(ImageFilter.GaussianBlur(40))
    return Image.blend(bg, Image.new("RGB", (W, H), (0, 0, 0)), 0.45)


def full_bleed(img, zoom):
    """Portrait image cropped to fill the 9:16 frame, zoomed around its centre."""
    scale = max(W / img.width, H / img.height) * zoom
    cw, ch = W / scale, H / scale
    x0, y0 = (img.width - cw) / 2, (img.height - ch) / 2
    return img.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch))


def overlay(head, say):
    """Static RGBA layer: headline box (top) and narration caption (bottom)."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    fh = fit_font(d, head, FONT_HEAD, 120, W - 140)
    a, t, b, bt = d.textbbox((0, 0), head, font=fh)
    bw, bh = b - a + 80, bt - t + 60
    x0, y0 = (W - bw) / 2, 300
    d.rounded_rectangle((x0, y0, x0 + bw, y0 + bh), radius=28, fill=RED + (240,))
    d.text((W / 2, y0 + bh / 2), head, font=fh, fill=WHITE, anchor="mm")
    fs = ImageFont.truetype(FONT_SUB, 50)
    lines = textwrap.wrap(say, 30)
    y = 1650
    for line in lines:
        d.text((W / 2, y), line, font=fs, fill=YELLOW, anchor="mm", stroke_width=5, stroke_fill=(0, 0, 0))
        y += 66
    return layer


def render(img_path, head, say, seconds, out):
    img = Image.open(img_path).convert("RGB")
    bg = backdrop(img)
    top = overlay(head, say)
    n = round(seconds * FPS)
    enc = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", str(out)],
        stdin=subprocess.PIPE)
    tall = img.height / img.width > 1.5
    for i in range(n):
        p = i / max(n - 1, 1)
        if tall:
            frame = full_bleed(img, 1.0 + 0.08 * p)
        else:
            size = round(W * (1.0 + 0.06 * p))
            prod = img.resize((size, size), Image.LANCZOS)
            frame = bg.copy()
            frame.paste(prod, ((W - size) // 2, 480 + (W - size) // 2))
        frame = frame.convert("RGBA")
        pop = ease(i / FPS / 0.3)
        if pop < 1:
            faded = top.copy()
            faded.putalpha(faded.getchannel("A").point(lambda v: int(v * pop)))
            frame = Image.alpha_composite(frame, faded)
        else:
            frame = Image.alpha_composite(frame, top)
        enc.stdin.write(frame.convert("RGB").tobytes())
    enc.stdin.close()
    if enc.wait() != 0:
        sys.exit("ffmpeg failed on " + str(out))


def duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def main():
    spec_path, out = Path(sys.argv[1]), Path(sys.argv[2])
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    voice, rate = spec.get("voice", "ms-MY-YasminNeural"), spec.get("rate", "+0%")
    tmp = Path(tempfile.mkdtemp(prefix="reel_"))
    clips = []
    for i, sc in enumerate(spec["scenes"], 1):
        mp3 = tmp / f"s{i}.mp3"
        asyncio.run(edge_tts.Communicate(sc["say"], voice, rate=rate).save(str(mp3)))
        secs = duration(mp3) + PAUSE
        silent = tmp / f"s{i}_v.mp4"
        render(spec_path.parent / sc["image"], sc["head"], sc["say"], secs, silent)
        clip = tmp / f"s{i}.mp4"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(silent), "-i", str(mp3), "-af", "apad",
                        "-t", f"{secs:.3f}", "-c:v", "copy", "-c:a", "aac", "-ar", "48000", "-b:a", "192k",
                        str(clip)], check=True)
        clips.append(clip)
        print(f"scene {i}: {secs:.2f}s")
    lst = tmp / "list.txt"
    lst.write_text("".join(f"file '{c.as_posix()}'\n" for c in clips), encoding="utf-8")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", str(out)], check=True)
    print(f"done: {out} ({duration(out):.1f}s)")


if __name__ == "__main__":
    main()
