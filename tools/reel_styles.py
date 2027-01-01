"""Animated scene styles for reels (system python: numpy, Pillow, onnxruntime + ffmpeg).

  python tools/reel_styles.py <spec.json> <seconds> <out.mp4> [--still 0.5,2.0]   (--still writes <out>.png instead)

spec["style"], image paths absolute, times in seconds from the start of the scene:
  suluh   torch beam searching a dark picture: image, path [[t, x, y], ...], radius
  kamera  trail-camera footage: image, name, tag, glitch [t, ...], figure {x0, x1, y, h, t0, t1, depth} (shape behind trees)
  komik   comic page: panels [{image, box [x0,y0,x1,y1], zoom, cx, cy, at, until}], boxes [{text, x, y, at, size}],
          bubbles [{text, box, tail [x, y], at}]
  kertas  stop-motion paper layers: image
  filem   old sepia film, 16 frames a second with flicker, scratches and gate weave: image
  papan   investigation board: board {image, items {id: ...}}, show [id, ...], new {id: t}, strings [[a, b, t], ...],
          cam [[t, x, y, view width], ...]; board may have crop [x0, y0, x1, y1] (fractions); items are {image, zoom, cx, cy, cap} | {note} | {empty: caption}, with x, y, rot, w
All styles take "info" {big, sub} for the fact card. Negative times mean "already there".
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from reel_3d import LH, LW, Fog, Particles, depth_map, noise, sample_low, upsample, warp
from reel_fx import FPS, H, W, Encoder, cover, ease, fact_card

BOARD_W, BOARD_H = 2700, 4800


def font(name, size):
    return ImageFont.truetype(f"C:/Windows/Fonts/{name}.ttf", size)


def smooth(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def track(keys, t):
    """Eased position between [t, a, b, ...] keys."""
    if t <= keys[0][0]:
        return keys[0][1:]
    for a, b in zip(keys, keys[1:]):
        if t < b[0]:
            u = smooth((t - a[0]) / (b[0] - a[0]))
            return [p + (q - p) * u for p, q in zip(a[1:], b[1:])]
    return keys[-1][1:]


def to_img(a):
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


class Scene3D:
    def __init__(self, spec, cache):
        p = Path(spec["image"])
        img, _ = cover(Image.open(p).convert("RGB"), spec.get("zoom", 1.0), spec.get("cx", .5), spec.get("cy", .5))
        framed = p if spec.get("zoom", 1.0) == 1.0 else cache / f"framed_{p.stem}.png"
        if framed.parent == cache:
            img.save(framed)  # its own file, so the depth cache does not mix it with the full picture
        self.d = depth_map(img, framed, cache)
        self.src = np.asarray(img, np.float32)
        self.rng = np.random.default_rng(int(hashlib.sha1(p.name.encode()).hexdigest()[:8], 16))
        self.spec = spec
        self.setup()

    def setup(self):
        pass


class Suluh(Scene3D):
    def setup(self):
        self.air = Particles(self.rng, "dust")
        self.y, self.x = np.mgrid[0:LH, 0:LW].astype(np.float32) * 4 + 2

    def frame(self, t, dur):
        p = t / dur
        f = warp(self.src, self.d, (1.05 + 0.05 * p, 0.10 * p, 18 * np.sin(t * 0.9), -10 * p))
        x, y = track(self.spec["path"], t)
        x += 9 * np.sin(t * 2.3) + 5 * np.sin(t * 5.1)
        y += 8 * np.sin(t * 1.9 + 1) + 4 * np.sin(t * 4.3)
        r = self.spec.get("radius", 400)
        q = np.hypot((self.x - x) / r, (self.y - y) / (r * 1.08))
        spot = 1 / (1 + np.exp((q - 1) * 11)) * (1.15 - 0.35 * q) + 0.10 * np.exp(-(q / 1.9) ** 2)
        on = min(1.0, t / 0.25) if self.spec.get("switch_on") else 1.0
        f = f * (0.045 + 1.4 * on * upsample(np.clip(spot, 0, 2)))[..., None] * np.array([1.06, 1.0, 0.86], np.float32)
        b = self.spec.get("blink")  # {"at": [t, ...], "x", "y", "rx", "ry"}: the eyes close for a moment
        if b and any(0 <= t - k < .16 for k in b["at"]):
            f = f * (1 - .93 * upsample(np.exp(-(((self.x - b["x"]) / b["rx"]) ** 2 + ((self.y - b["y"]) / b["ry"]) ** 2) ** 2)))[..., None]
        return to_img(self.air.add(f, t))


class Kamera(Scene3D):
    def setup(self):
        s = self.spec
        self.fog = Fog(self.rng, self.d)
        self.grain = self.rng.normal(0, 11, (H + 200, W + 200, 1)).astype(np.float32)
        yy, xx = np.ogrid[0:H, 0:W]
        self.vig = np.clip(1.15 - ((xx - W / 2) / (W * .78)) ** 2 - ((yy - H / 2) / (H * .72)) ** 2, .12, 1).astype(np.float32)[..., None]
        self.lines = np.where(np.arange(H) % 4 == 0, .82, 1.0).astype(np.float32)[:, None, None]
        self.hud = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(self.hud)
        c = (232, 245, 232, 255)
        for x, y, sx, sy in ((60, 190, 1, 1), (W - 60, 190, -1, 1), (60, 1560, 1, -1), (W - 60, 1560, -1, -1)):
            d.line((x, y, x + 110 * sx, y), fill=c, width=6)
            d.line((x, y, x, y + 110 * sy), fill=c, width=6)
        d.text((100, 1500), s.get("name", "KAMERA HUTAN"), font=font("consolab", 46), fill=c, anchor="lm")
        d.text((W - 100, 1500), s.get("tag", "ILUSTRASI"), font=font("consolab", 46), fill=c, anchor="rm")

    def figure(self, t):
        g = self.spec["figure"]
        u = (t - g["t0"]) / (g["t1"] - g["t0"])
        if not 0 < u < 1:
            return None
        x, h = g["x0"] + (g["x1"] - g["x0"]) * u, g["h"]
        y = g["y"] + 10 * np.sin(u * 16)
        im = Image.new("L", (LW, LH), 0)
        d = ImageDraw.Draw(im)
        g1 = .09 * np.sin(u * 16)  # stooped, neckless, long swinging arms
        for cx, cy, rx, ry in ((.10, -.33, .11, .13), (.02, -.20, .23, .19), (-.01, .06, .18, .24),
                               (-.17 - g1, .06, .06, .27), (.19 + g1, .06, .06, .27),
                               (-.08 + g1, .34, .08, .18), (.07 - g1, .34, .08, .18)):
            a, b = (x + cx * h) / 4, (y + cy * h) / 4
            d.ellipse((a - rx * h / 4, b - ry * h / 4, a + rx * h / 4, b + ry * h / 4), fill=255)
        m = np.asarray(im.filter(ImageFilter.GaussianBlur(2.2)), np.float32) / 255
        front = np.clip((self.d - g["depth"]) / .06, 0, 1)
        return upsample(m * (1 - front) * min(1, u * 8, (1 - u) * 8))[..., None]

    def frame(self, t, dur):
        f = self.src
        if self.spec.get("figure"):
            m = self.figure(t)
            if m is not None:
                f = f * (1 - .86 * m)
        p = t / dur
        f = warp(f, self.d, (1.06 + .02 * p, .04 * p, 12 * np.sin(t * .8), 5 * np.sin(t * 1.1)))
        f = self.fog.add(f, t)
        lum = f @ np.array([.3, .55, .15], np.float32)
        f = lum[..., None] * np.array([.62, 1.08, .70], np.float32) * self.vig * self.lines
        k = int(t * FPS)
        ox, oy = (k * 73) % 200, (k * 137) % 200
        f = f + self.grain[oy:oy + H, ox:ox + W]
        for g in self.spec.get("glitch", []):
            if g <= t < g + .22:
                r = np.random.default_rng(k)
                for _ in range(5):
                    y0, n = int(r.integers(0, H - 90)), int(r.integers(14, 80))
                    f[y0:y0 + n] = np.roll(f[y0:y0 + n], int(r.integers(-130, 130)), 1) * 1.3
        im = to_img(f).convert("RGBA")
        im.alpha_composite(self.hud)
        d = ImageDraw.Draw(im)
        if int(t * 2) % 2 == 0:
            d.ellipse((100, 232, 136, 268), fill=(235, 30, 30))
        d.text((155, 251), "REC", font=font("consolab", 54), fill=(232, 245, 232), anchor="lm")
        s = self.spec.get("clock", 0) + t
        d.text((W - 100, 251), f"{int(s // 60):02d}:{int(s % 60):02d}:{int(s * 100 % 100):02d}", font=font("consolab", 54), fill=(232, 245, 232), anchor="rm")
        return im


class Kertas(Scene3D):
    def setup(self):
        n = noise(self.rng, 270, 480, 6)
        g = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32)
        self.grain = ((g - 128) * .10 + self.rng.normal(0, 4, (H, W)))[..., None].astype(np.float32)
        self.last = (None, None)

    def frame(self, t, dur):
        k = int(t * 12)  # stop-motion: twelve poses a second
        if self.last[0] != k:
            s = k / 12
            up = ease(s / .7)
            f = warp(self.src, self.d, (1.10 - .02 * s / dur, .02 + .06 * s / dur, 95 * np.sin(s * 1.15 - .8),
                                        (1 - up) * -150 + 12 * np.sin(s * 1.6)))
            self.last = (k, to_img(f + np.roll(self.grain, k * 37, 1)))
        return self.last[1].copy()


class Filem(Scene3D):
    def setup(self):
        self.grain = self.rng.normal(0, 15, (H + 200, W + 200, 1)).astype(np.float32)
        yy, xx = np.ogrid[0:H, 0:W]
        self.vig = np.clip(1.12 - ((xx - W / 2) / (W * .80)) ** 2 - ((yy - H / 2) / (H * .74)) ** 2, .12, 1).astype(np.float32)[..., None]
        m = Image.new("L", (W, H), 0)
        ImageDraw.Draw(m).rounded_rectangle((44, 50, W - 44, H - 50), 70, fill=255)
        self.gate = np.asarray(m.filter(ImageFilter.GaussianBlur(6)), np.float32)[..., None] / 255
        self.last = (None, None)

    def frame(self, t, dur):
        k = int(t * 16)
        if self.last[0] != k:
            s, r = k / 16, np.random.default_rng(k + 501)
            p = s / dur
            f = warp(self.src, self.d, (1.07 + .05 * p, .10 * p, 22 * np.sin(s * .8), -8 * p))
            g = np.clip((f @ np.array([.3, .59, .11], np.float32) - 118) * 1.15 + 122, 0, 255)[..., None]
            f = g * np.array([1.0, .86, .64], np.float32) * (.93 + .09 * r.random()) + 12
            ox, oy = r.integers(0, 200, 2)
            f = f * self.vig + self.grain[oy:oy + H, ox:ox + W]
            f = np.roll(f, (int(r.integers(-3, 4)), int(r.integers(-2, 3))), (0, 1)) * self.gate + 6
            im = to_img(f)
            d = ImageDraw.Draw(im)
            held = np.random.default_rng(k // 6)  # long scratches stay a few frames, specks only one
            for _ in range(int(held.integers(0, 3))):
                x = int(held.integers(80, W - 80)) + int(r.integers(-3, 4))
                d.line([(x + 2 * np.sin(j / 3), 50 + j * 70) for j in range(27)], fill=(226, 206, 166), width=2)
            for _ in range(int(r.integers(4, 16))):
                x, y, q = int(r.integers(60, W - 60)), int(r.integers(60, H - 60)), int(r.integers(2, 8))
                d.ellipse((x, y, x + q, y + q * 1.6), fill=(240, 225, 190) if r.random() < .5 else (20, 14, 9))
            self.last = (k, im)
        return self.last[1].copy()


class Komik:
    def __init__(self, spec, cache):
        self.spec = spec
        self.page = Image.new("RGB", (W, H), (240, 233, 214))
        rng = np.random.default_rng(3)
        self.page = to_img(np.asarray(self.page, np.float32) + rng.normal(0, 5, (H, W, 1)))
        self.panels = []
        for p in spec["panels"]:
            x0, y0, x1, y1 = p["box"]
            w, h = x1 - x0, y1 - y0
            im = Image.open(p["image"]).convert("RGB")
            s = max(w / im.width, h / im.height) * p.get("zoom", 1.0) * 1.15
            self.panels.append((p, w, h, im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)))

    def frame(self, t, dur):
        im = self.page.copy()
        shake = 0.0
        for p, w, h, big in self.panels:
            at = p.get("at", -9)
            if t < at or t >= p.get("until", 1e9):
                continue
            k = smooth((t - p.get("zoom_from", max(at, 0))) / max(dur, 3))
            cw, ch = w * (1.15 - .15 * k), h * (1.15 - .15 * k)  # slow push in
            x0 = min(max(p.get("cx", .5) * big.width - cw / 2, 0), big.width - cw)
            y0 = min(max(p.get("cy", .5) * big.height - ch / 2, 0), big.height - ch)
            tile = big.resize((w, h), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))
            ImageDraw.Draw(tile).rectangle((0, 0, w - 1, h - 1), outline=(10, 10, 10), width=11)
            u = ease((t - at) / .26)
            if at >= 0 and t - at < .6:
                shake = max(shake, 14 * (1 - (t - at) / .6) * (u > .9))
            if u < 1:
                z = 1 + .35 * (1 - u)
                tile = tile.resize((round(w * z), round(h * z)), Image.BILINEAR).convert("RGBA").rotate(5 * (1 - u), expand=True)
                tile.putalpha(tile.getchannel("A").point(lambda v: int(v * u)))
                im.paste(tile, (round(p["box"][0] + w / 2 - tile.width / 2), round(p["box"][1] + h / 2 - tile.height / 2)), tile)
            else:
                im.paste(tile, tuple(p["box"][:2]))
        d = ImageDraw.Draw(im)
        for b in self.spec.get("boxes", []):
            if t >= b["at"]:
                f = font("comicbd", b.get("size", 52))
                q = d.multiline_textbbox((b["x"], b["y"]), b["text"], font=f)
                d.rectangle((q[0] - 22, q[1] - 16, q[2] + 22, q[3] + 18), fill=(255, 231, 128), outline=(10, 10, 10), width=6)
                d.multiline_text((b["x"], b["y"]), b["text"], font=f, fill=(12, 12, 12))
        for b in self.spec.get("bubbles", []):
            u = (t - b["at"]) / .22
            if u > 0:
                z = ease(u) * (1 + .12 * np.sin(min(u, 1) * np.pi))
                x0, y0, x1, y1 = b["box"]
                cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2 * z, (y1 - y0) / 2 * z
                tx, ty = cx + (b["tail"][0] - cx) * z, cy + (b["tail"][1] - cy) * z
                base = [(cx - rx * .28, cy + ry * .8), (cx + rx * .16, cy + ry * .8)]
                d.polygon([base[0], base[1], (tx, ty)], fill=(255, 255, 255), outline=(10, 10, 10), width=6)
                d.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=(255, 255, 255), outline=(10, 10, 10), width=7)
                d.polygon([(base[0][0] + 7, base[0][1] - 14), (base[1][0] - 7, base[1][1] - 14), (tx, ty - 14 * z)], fill=(255, 255, 255))
                d.multiline_text((cx, cy), b["text"], font=font("comicbd", max(8, int(b.get("size", 58) * z))), fill=(12, 12, 12), anchor="mm", align="center")
        return ImageChops.offset(im, round(shake * np.sin(t * 70)), round(shake * np.cos(t * 83))) if shake else im


class Papan:
    def __init__(self, spec, cache):
        self.spec, b = spec, spec["board"]
        bg = Image.open(b["image"]).convert("RGB")
        if b.get("crop"):  # part of the picture that is cork, as fractions
            q = b["crop"]
            bg = bg.crop((int(q[0] * bg.width), int(q[1] * bg.height), int(q[2] * bg.width), int(q[3] * bg.height)))
        s = max(BOARD_W / bg.width, BOARD_H / bg.height)
        bg = bg.resize((round(bg.width * s), round(bg.height * s)), Image.BICUBIC)
        x, y = (bg.width - BOARD_W) // 2, (bg.height - BOARD_H) // 2
        a = np.asarray(bg.crop((x, y, x + BOARD_W, y + BOARD_H)), np.float32)
        yy, xx = np.ogrid[0:BOARD_H, 0:BOARD_W]
        lamp = np.exp(-(((xx - BOARD_W / 2) / 2100) ** 2 + ((yy - BOARD_H * .47) / 3300) ** 2)).astype(np.float32)[..., None]
        grain = np.random.default_rng(8).normal(0, 7, (BOARD_H, BOARD_W, 1)).astype(np.float32)
        self.base = to_img((a * b.get("bright", 1.0) + grain) * (.45 + .6 * lamp))
        self.items = {k: (v, self.card(v)) for k, v in b["items"].items() if k in spec["show"] or k in spec.get("new", {})}
        for k in spec["show"]:
            self.put(self.base, k, 1.0)
        self.old = [s for s in spec.get("strings", []) if s[2] < 0]
        self.fresh = [s for s in spec.get("strings", []) if s[2] >= 0]
        for s in self.old:
            self.string(self.base, s, 1.0)
        self.pins(self.base, spec["show"])

    def card(self, v):
        w = v.get("w", 700)
        if "note" in v:
            f = font("Inkfree", v.get("size", 100))
            q = ImageDraw.Draw(Image.new("L", (1, 1))).multiline_textbbox((0, 0), v["note"], font=f, align="center", stroke_width=2)
            im = Image.new("RGB", (int(q[2]) + 110, int(q[3]) + 100), (246, 220, 118))
            ImageDraw.Draw(im).multiline_text((55, 45), v["note"], font=f, fill=(140, 18, 18), align="center", stroke_width=2, stroke_fill=(140, 18, 18))
        else:
            im = Image.new("RGB", (w + 70, w + 190), (240, 234, 219))
            if "image" in v:
                p = Image.open(v["image"]).convert("RGB")
                c = min(p.width, p.height) / v.get("zoom", 1.0)
                x = min(max(v.get("cx", .5) * p.width - c / 2, 0), p.width - c)
                y = min(max(v.get("cy", .5) * p.height - c / 2, 0), p.height - c)
                im.paste(p.resize((w, w), Image.LANCZOS, box=(x, y, x + c, y + c)), (35, 35))
                cap = v.get("cap", "")
            else:
                ImageDraw.Draw(im).rectangle((35, 35, 35 + w, 35 + w), fill=(22, 20, 20))
                ImageDraw.Draw(im).text((35 + w / 2, 35 + w / 2), "?", font=font("georgiab", int(w * .75)), fill=(150, 26, 28), anchor="mm")
                cap = v["empty"]
            ImageDraw.Draw(im).text((im.width / 2, w + 112), cap, font=font("Inkfree", 92), fill=(35, 28, 28), anchor="mm", stroke_width=2, stroke_fill=(35, 28, 28))
        return im.convert("RGBA").rotate(v.get("rot", 0), Image.BICUBIC, expand=True)

    def pin_xy(self, k):
        v, im = self.items[k]
        r = np.radians(v.get("rot", 0))
        h = (v.get("w", 700) + 190 if "note" not in v else im.height) / 2 - 26
        return v["x"] - h * np.sin(r), v["y"] - h * np.cos(r)

    def put(self, bg, k, u, origin=(0, 0), scale=1.0):
        """Paste an item; u 0..1 is its landing, origin/scale map board to view."""
        v, im = self.items[k]
        z = scale * (1 + .45 * (1 - u))
        im = im.resize((max(1, round(im.width * z)), max(1, round(im.height * z))), Image.BICUBIC)
        x, y = (v["x"] - origin[0]) * scale - im.width / 2, (v["y"] - origin[1]) * scale - im.height / 2
        lift = (18 + 90 * (1 - u)) * scale
        pad = int(70 * scale) + 4
        sh = Image.new("L", (im.width + 2 * pad, im.height + 2 * pad), 0)
        sh.paste(im.getchannel("A").point(lambda a: int(a * .6 * u)), (pad, pad))
        sh = sh.filter(ImageFilter.GaussianBlur(20 * scale))
        bg.paste((0, 0, 0), (round(x - pad + lift * .7), round(y - pad + lift)), sh)
        if u < 1:
            im.putalpha(im.getchannel("A").point(lambda a: int(a * min(1, u * 2))))
        bg.paste(im, (round(x), round(y)), im)

    def string(self, bg, s, u, origin=(0, 0), scale=1.0):
        (ax, ay), (bx, by) = self.pin_xy(s[0]), self.pin_xy(s[1])
        bx, by = ax + (bx - ax) * u, ay + (by - ay) * u
        a, b = ((ax - origin[0]) * scale, (ay - origin[1]) * scale), ((bx - origin[0]) * scale, (by - origin[1]) * scale)
        d, o, w = ImageDraw.Draw(bg), 14 * scale, max(2, round(12 * scale))
        d.line((a[0] + o, a[1] + 1.7 * o, b[0] + o, b[1] + 1.7 * o), fill=(26, 15, 11), width=w)
        d.line((*a, *b), fill=(200, 22, 28), width=w)

    def pins(self, bg, ids, origin=(0, 0), scale=1.0):
        d = ImageDraw.Draw(bg)
        for k in ids:
            x, y = self.pin_xy(k)
            x, y, r = (x - origin[0]) * scale, (y - origin[1]) * scale, 32 * scale
            d.ellipse((x - r, y - r, x + r, y + r), fill=(214, 30, 36), outline=(110, 8, 10), width=max(1, round(5 * scale)))
            d.ellipse((x - r * .5, y - r * .6, x, y - r * .1), fill=(255, 175, 175))

    def frame(self, t, dur):
        x, y, w = track(self.spec["cam"], t)
        w *= 1 - .035 * t / dur  # never quite still
        x, y = x + 7 * np.sin(t * .9), y + 9 * np.sin(t * .7)
        w = min(w, BOARD_W)
        h = w * H / W
        x0, y0 = min(max(x - w / 2, 0), BOARD_W - w), min(max(y - h / 2, 0), BOARD_H - h)
        s = W / w
        im = self.base.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + w, y0 + h))
        new = self.spec.get("new", {})
        here = [k for k, at in new.items() if t >= at]
        for k in here:
            self.put(im, k, ease((t - new[k]) / .3), (x0, y0), s)
        for q in self.fresh:
            if t >= q[2]:
                self.string(im, q, ease((t - q[2]) / .45), (x0, y0), s)
        self.pins(im, [k for k in here if t - new[k] > .25], (x0, y0), s)
        return im


STYLES = {"suluh": Suluh, "kamera": Kamera, "kertas": Kertas, "komik": Komik, "papan": Papan, "filem": Filem}


def main():
    spec = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    dur, out = float(sys.argv[2]), Path(sys.argv[3])
    scene = STYLES[spec["style"]](spec, out.resolve().parent)
    info = spec.get("info")

    def draw(t):
        im = scene.frame(t, dur)
        return fact_card(im.convert("RGBA"), t - info.get("at", 0), dur - info.get("at", 0), info["big"], info.get("sub", "")) if info else im

    if "--still" in sys.argv:
        ts = [float(x) for x in sys.argv[sys.argv.index("--still") + 1].split(",")]
        sheet = Image.new("RGB", (405 * len(ts), 720))
        for i, t in enumerate(ts):
            sheet.paste(draw(t).convert("RGB").resize((405, 720), Image.LANCZOS), (405 * i, 0))
        sheet.save(out.with_suffix(".png"))
        return
    tmp = out.with_suffix(".part.mp4")
    enc = Encoder(str(tmp))
    for i in range(round(dur * FPS)):
        enc.add(draw(i / FPS))
    enc.close()
    tmp.replace(out)


if __name__ == "__main__":
    main()
