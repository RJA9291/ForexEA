"""Animated infographic scene clips for vertical reels (system python: Pillow + ffmpeg).

  python tools/reel_fx.py info <image> <seconds> <out.mp4> --big 1511 --sub "Portugis tawan Melaka" [--motion wide_in]
  python tools/reel_fx.py map  <map image> <seconds> <out.mp4> --points "0.60,0.52:Melaka;0.36,0.38:Karam di sini?"
                               [--title "LALUAN TERAKHIR"]
  python tools/reel_fx.py grid <map image> <out.jpg>   (labelled 10x10 grid for reading point coordinates)

info: the image with a slow camera move and a fact card (big number counts up when numeric).
map:  the map with a route drawn from the first point through the others, a ship moving along
      it, and labelled pins. Point coordinates are fractions of the map image width/height.
"""
import argparse
import math
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
GOLD, RED, WHITE, INK = (232, 184, 74), (214, 48, 49), (255, 255, 255), (12, 16, 28)
FONT_BIG = "C:/Windows/Fonts/impact.ttf"
FONT_TXT = "C:/Windows/Fonts/ariblk.ttf"


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def cover(img, zoom=1.0, cx=0.5, cy=0.5):
    """Crop img to the frame aspect at the given zoom around (cx, cy), return W x H."""
    iw, ih = img.size
    scale = max(W / iw, H / ih) * zoom
    cw, ch = W / scale, H / scale
    x0 = min(max(cx * iw - cw / 2, 0), iw - cw)
    y0 = min(max(cy * ih - ch / 2, 0), ih - ch)
    return img.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch)), (x0, y0, scale)


def camera(kind, p):
    if kind == "wide_out":
        return 1.14 - 0.12 * p, 0.5, 0.5
    if kind == "pan_lr":
        return 1.18, 0.35 + 0.3 * p, 0.5
    if kind == "pan_rl":
        return 1.18, 0.65 - 0.3 * p, 0.5
    return 1.0 + 0.10 * p, 0.5, 0.5


class Encoder:
    def __init__(self, out):
        self.p = subprocess.Popen(
            ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
             "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", out],
            stdin=subprocess.PIPE)

    def add(self, frame):
        self.p.stdin.write(frame.convert("RGB").tobytes())

    def close(self):
        self.p.stdin.close()
        if self.p.wait() != 0:
            sys.exit("ffmpeg failed")


def font(path, size):
    return ImageFont.truetype(path, size)


def text_w(draw, s, f):
    a, _, b, _ = draw.textbbox((0, 0), s, font=f)
    return b - a


def label(draw, x, y, s, size=44, fg=WHITE, bg=(0, 0, 0, 190), border=GOLD, anchor="mb"):
    f = font(FONT_TXT, size)
    tw = text_w(draw, s, f)
    pad = 22
    w, h = tw + 2 * pad, size + 2 * pad - 6
    x0 = x - w / 2 if anchor[0] == "m" else x
    y0 = y - h if anchor[1] == "b" else y
    x0 = min(max(x0, 30), W - 30 - w)
    draw.rounded_rectangle((x0, y0, x0 + w, y0 + h), radius=18, fill=bg, outline=border, width=4)
    draw.text((x0 + pad, y0 + pad - 8), s, font=f, fill=fg)


def fact_card(base, t, dur, big, sub):
    """Draw the fact card on base (RGBA) at time t."""
    a_in, a_out = ease(t / 0.45), ease((dur - t) / 0.4)
    alpha = min(a_in, a_out)
    if alpha <= 0:
        return base
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    shown = big
    digits = big.rstrip("+%")
    if digits.isdigit():
        n = int(digits)
        start = n - 40 if 1000 <= n <= 2100 else 0
        shown = str(round(start + (n - start) * ease(t / 1.1))) + big[len(digits):]
    size = 210
    while size > 90 and text_w(d, big, font(FONT_BIG, size)) > W - 220:
        size -= 10
    fb, fs = font(FONT_BIG, size), font(FONT_TXT, 54)
    bw = max(text_w(d, big, fb), text_w(d, sub, fs)) + 120
    x0, y0 = (W - bw) / 2, 250 - 60 * (1 - a_in)
    d.rounded_rectangle((x0, y0, x0 + bw, y0 + 400), radius=36, fill=(10, 14, 26, 205), outline=GOLD, width=6)
    d.rounded_rectangle((W / 2 - 95, y0 - 30, W / 2 + 95, y0 + 30), radius=30, fill=RED)
    fc = font(FONT_TXT, 34)
    d.text((W / 2 - text_w(d, "FAKTA", fc) / 2, y0 - 24), "FAKTA", font=fc, fill=WHITE)
    d.text((W / 2 - text_w(d, shown, fb) / 2, y0 + 40), shown, font=fb, fill=GOLD)
    d.text((W / 2 - text_w(d, sub, fs) / 2, y0 + 300), sub, font=fs, fill=WHITE)
    layer.putalpha(layer.getchannel("A").point(lambda v: int(v * alpha)))
    return Image.alpha_composite(base, layer)


def cmd_info(a):
    img = Image.open(a.image).convert("RGB")
    n = round(a.seconds * FPS)
    enc = Encoder(a.out)
    for i in range(n):
        p = i / max(n - 1, 1)
        frame, _ = cover(img, *camera(a.motion, p))
        enc.add(fact_card(frame.convert("RGBA"), i / FPS, a.seconds, a.big, a.sub))
    enc.close()


def bezier(pts, u):
    """Point at u in [0,1] along a smooth path through pts (quadratic segments bowed sideways)."""
    segs = len(pts) - 1
    k = min(int(u * segs), segs - 1)
    s = u * segs - k
    (x0, y0), (x1, y1) = pts[k], pts[k + 1]
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    nx, ny = -(y1 - y0), x1 - x0
    cx, cy = mx + 0.18 * nx, my + 0.18 * ny
    return ((1 - s) ** 2 * x0 + 2 * (1 - s) * s * cx + s * s * x1,
            (1 - s) ** 2 * y0 + 2 * (1 - s) * s * cy + s * s * y1)


def ship(d, x, y, ang, size=46):
    c, s = math.cos(ang), math.sin(ang)

    def rot(px, py):
        return x + px * c - py * s, y + px * s + py * c
    hull = [rot(-size, -size * 0.25), rot(size, -size * 0.25), rot(size * 0.6, size * 0.35), rot(-size * 0.7, size * 0.35)]
    d.polygon(hull, fill=(70, 40, 20), outline=GOLD)
    d.polygon([rot(-size * 0.1, -size * 0.3), rot(-size * 0.1, -size * 1.5), rot(size * 0.75, -size * 0.4)], fill=WHITE)


def pin(d, x, y, colour, t_on, t, ring=False):
    if t < t_on:
        return
    k = ease((t - t_on) / 0.35)
    r = 22 * k
    if ring:
        pr = 22 + 40 * ((t - t_on) % 1.2) / 1.2
        d.ellipse((x - pr, y - pr, x + pr, y + pr), outline=colour + (int(255 * (1 - (pr - 22) / 40)),), width=6)
    d.ellipse((x - r, y - r, x + r, y + r), fill=colour, outline=WHITE, width=5)


def cmd_map(a):
    img = Image.open(a.image).convert("RGB")
    pts_raw = [p.split(":", 1) for p in a.points.split(";")]
    pts = [(float(xy.split(",")[0]), float(xy.split(",")[1]), name) for xy, name in pts_raw]
    iw, ih = img.size
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    n = round(a.seconds * FPS)
    dur = a.seconds
    draw_from, draw_to = 0.8, max(1.6, dur - 1.6)
    enc = Encoder(a.out)
    for i in range(n):
        t = i / FPS
        frame, (x0, y0, sc) = cover(img, 1.0 + 0.08 * (i / max(n - 1, 1)), cx, cy)
        frame = frame.convert("RGBA")
        scr = [((px * iw - x0) * sc, (py * ih - y0) * sc) for px, py, _ in pts]
        layer = Image.new("RGBA", frame.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(layer)
        u = ease((t - draw_from) / (draw_to - draw_from))
        steps = 80
        for k in range(int(steps * u)):
            if k % 2 == 0:
                d.line([bezier(scr, k / steps), bezier(scr, (k + 1) / steps)], fill=RED + (255,), width=12)
        pin(d, *scr[0], GOLD, 0.2, t)
        for j, (sx, sy) in enumerate(scr[1:], 1):
            pin(d, sx, sy, RED, draw_from + (draw_to - draw_from) * j / (len(scr) - 1), t, ring=j == len(scr) - 1)
        if 0 < u < 1 or t >= draw_from:
            hx, hy = bezier(scr, u)
            bx, by = bezier(scr, max(u - 0.02, 0))
            if u < 1:
                ship(d, hx, hy - 30, math.atan2(hy - by, hx - bx) * 0.15)
        glow = layer.filter(ImageFilter.GaussianBlur(6))
        frame = Image.alpha_composite(frame, glow)
        frame = Image.alpha_composite(frame, layer)
        ld = ImageDraw.Draw(frame)
        if t > 0.3:
            label(ld, scr[0][0], scr[0][1] + 40, pts[0][2], anchor="mt")
        for j, (sx, sy) in enumerate(scr[1:], 1):
            if t > draw_from + (draw_to - draw_from) * j / (len(scr) - 1) + 0.2:
                label(ld, sx, sy - 40, pts[j][2], border=RED)
        if a.title:
            label(ld, W / 2, 230, a.title, size=58, bg=(10, 14, 26, 215), anchor="mb")
        enc.add(frame)
    enc.close()


def cmd_grid(a):
    img = Image.open(a.image).convert("RGB")
    img = img.resize((800, round(800 * img.height / img.width)))
    d = ImageDraw.Draw(img)
    f = font(FONT_TXT, 18)
    for k in range(1, 10):
        x, y = img.width * k / 10, img.height * k / 10
        d.line([(x, 0), (x, img.height)], fill=RED, width=1)
        d.line([(0, y), (img.width, y)], fill=RED, width=1)
        d.text((x + 3, 3), f"{k / 10:.1f}", font=f, fill=WHITE, stroke_width=2, stroke_fill=INK)
        d.text((3, y + 3), f"{k / 10:.1f}", font=f, fill=WHITE, stroke_width=2, stroke_fill=INK)
    img.save(a.out, quality=90)


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    i = sp.add_parser("info")
    i.add_argument("image"); i.add_argument("seconds", type=float); i.add_argument("out")
    i.add_argument("--big", required=True); i.add_argument("--sub", default="")
    i.add_argument("--motion", default="wide_in")
    m = sp.add_parser("map")
    m.add_argument("image"); m.add_argument("seconds", type=float); m.add_argument("out")
    m.add_argument("--points", required=True); m.add_argument("--title", default="")
    g = sp.add_parser("grid")
    g.add_argument("image"); g.add_argument("out")
    a = ap.parse_args()
    {"info": cmd_info, "map": cmd_map, "grid": cmd_grid}[a.cmd](a)


if __name__ == "__main__":
    main()
