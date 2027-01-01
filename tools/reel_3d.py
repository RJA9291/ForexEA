"""Turn a still image into a moving 3D-looking clip (system python: numpy, Pillow, onnxruntime + ffmpeg).

  python tools/reel_3d.py <image> <seconds> <out.mp4> [--move push|pull|left|right] [--air fog|bubbles|dust|none]
                          [--big 1923 --sub "Laut Sedili, Johor"] [--strength 1.0]

A depth map (Depth Anything V2 Small, Apache 2.0, local CPU) makes near things move more than far
things, and drifting fog, bubbles or dust is added in front of the picture. The depth map is saved
next to the output's folder and reused. --big/--sub draw the same fact card as reel_fx.py, --at seconds into the scene.
Model file: ~/.cache/depth-anything-v2-small/model.onnx (huggingface.co/onnx-community/depth-anything-v2-small)
"""
import argparse
import hashlib
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from reel_fx import FPS, H, W, Encoder, cover, fact_card

MODEL = Path.home() / ".cache/depth-anything-v2-small/model.onnx"
LW, LH = W // 4, H // 4  # displacement is smooth, so it is computed at quarter size


def depth_map(img, src, cache_dir):
    """Depth of the framed image as float32 LH x LW, 0 far .. 1 near."""
    st = src.stat()
    key = hashlib.sha1(f"{src}|{st.st_mtime_ns}|{W}x{H}".encode()).hexdigest()[:10]
    f = cache_dir / f"depth_{key}.png"
    if not f.exists():
        import onnxruntime as ort
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 2
        x = np.asarray(img.resize((392, 700), Image.BICUBIC), np.float32) / 255
        x = (x - [0.485, 0.456, 0.406]) / [0.229, 0.224, 0.225]
        s = ort.InferenceSession(str(MODEL), opts, providers=["CPUExecutionProvider"])
        d = s.run(None, {s.get_inputs()[0].name: x.transpose(2, 0, 1)[None].astype(np.float32)})[0].squeeze()
        lo, hi = np.percentile(d, 1), np.percentile(d, 99)
        d = np.clip((d - lo) / max(hi - lo, 1e-6), 0, 1)
        Image.fromarray((d * 255).astype(np.uint8)).save(f)
    d = Image.open(f).resize((LW, LH), Image.BICUBIC)
    # Grow near objects slightly, then blur: the stretch lands on the background, not on their edges.
    d = d.filter(ImageFilter.MaxFilter(7)).filter(ImageFilter.GaussianBlur(4))
    return np.asarray(d, np.float32) / 255


def camera(move, p, k):
    """(base zoom, extra zoom of the nearest point, sideways and upward shift of the nearest point in px)."""
    s = p * p * (3 - 2 * p)
    m = 0.5 * p + 0.5 * s
    if move == "pull":
        return 1.10 - 0.05 * m, 0.13 * k * (1 - m), 0.0, 0.0
    if move in ("left", "right"):
        sign = 1 if move == "right" else -1
        return 1.10 + 0.02 * m, 0.03 * k * m, sign * 75 * k * (m - 0.5), 0.0
    return 1.04 + 0.05 * m, 0.13 * k * m, 0.0, -14 * k * m


def upsample(a):
    return np.asarray(Image.fromarray(a.astype(np.float32), "F").resize((W, H), Image.BILINEAR))


GX, GY = np.meshgrid((np.arange(LW) + 0.5) * W / LW - W / 2, (np.arange(LH) + 0.5) * H / LH - H / 2)
GX, GY = GX.astype(np.float32), GY.astype(np.float32)


def sample_low(d, x, y):
    ix = np.clip((x + W / 2) * LW / W, 0, LW - 1).astype(np.int32)
    iy = np.clip((y + H / 2) * LH / H, 0, LH - 1).astype(np.int32)
    return d[iy, ix]


def warp(src, d, cam):
    zoom, near, sx, sy = cam
    dd = d
    for _ in range(3):  # look the depth up where the pixel comes from
        z = zoom + near * dd
        x, y = GX / z - sx * (dd - 0.4), GY / z - sy * (dd - 0.4)
        dd = 0.5 * dd + 0.5 * sample_low(d, x, y)
    z = zoom + near * dd
    x = np.clip(upsample(GX / z - sx * (dd - 0.4)) + W / 2 - 0.5, 0, W - 1.001)
    y = np.clip(upsample(GY / z - sy * (dd - 0.4)) + H / 2 - 0.5, 0, H - 1.001)
    x0, y0 = x.astype(np.int32), y.astype(np.int32)
    fx, fy = (x - x0)[..., None], (y - y0)[..., None]
    flat, i = src.reshape(-1, 3), y0 * W + x0
    top = flat[i] * (1 - fx) + flat[i + 1] * fx
    bot = flat[i + W] * (1 - fx) + flat[i + W + 1] * fx
    return top * (1 - fy) + bot * fy


def noise(rng, w, h, octaves):
    """Smooth noise 0..1 that tiles sideways."""
    out = np.zeros((h, w), np.float32)
    for o in range(octaves):
        cw, ch = 3 * 2 ** o, 4 * 2 ** o
        g = rng.random((ch, cw)).astype(np.float32)
        g = np.concatenate([g, g, g], 1)
        big = np.asarray(Image.fromarray(g, "F").resize((w * 3, h), Image.BICUBIC))
        out += big[:, w:2 * w] / 2 ** o
    out -= out.min()
    return out / out.max()


class Fog:
    def __init__(self, rng, d):
        self.a, self.b = noise(rng, LW * 2, LH, 4), noise(rng, LW * 2, LH, 4)
        ramp = np.linspace(0, 1, LH, dtype=np.float32)[:, None]
        self.mask = (0.35 + 0.65 * (1 - d)) * np.exp(-((ramp - 0.55) / 0.3) ** 2)

    def add(self, frame, t):
        n = np.roll(self.a, int(t * 22), 1)[:, :LW] * np.roll(self.b, -int(t * 13), 1)[:, :LW]
        a = upsample(np.clip((n - 0.12) * 1.9, 0, 1) * self.mask * 0.42)[..., None]
        return frame * (1 - a) + np.array([176, 190, 198], np.float32) * a


def sprite(r, ring):
    n = int(r * 2 + 3)
    yy, xx = np.mgrid[0:n, 0:n] - (n - 1) / 2
    q = np.hypot(xx, yy) / r
    if ring:
        s = np.exp(-((q - 0.8) / 0.16) ** 2) + 0.18 * (q < 0.8) + 0.9 * np.exp(-(np.hypot(xx + r * 0.3, yy + r * 0.35) / (r * 0.2)) ** 2)
    else:
        s = np.exp(-(q * 1.7) ** 2)
    return np.clip(s, 0, 1).astype(np.float32)[..., None]


class Particles:
    def __init__(self, rng, kind):
        self.kind = kind
        n = 34 if kind == "bubbles" else 60
        near = rng.random(n) ** 2
        self.x, self.y, self.ph = rng.random(n) * W, rng.random(n) * (H + 200), rng.random(n) * 6.28
        self.colour = np.array([190, 235, 225] if kind == "bubbles" else [255, 214, 150], np.float32)
        self.v = (90 + 200 * near) if kind == "bubbles" else (10 + 28 * near)
        self.alpha = 0.25 + 0.35 * near
        self.sprites = [sprite(3 + 11 * k if kind == "bubbles" else 2.5 + 7 * k, kind == "bubbles") for k in near]

    def add(self, frame, t):
        for x, y, ph, v, a, s in zip(self.x, self.y, self.ph, self.v, self.alpha, self.sprites):
            n = s.shape[0]
            px = int(x + 14 * np.sin(t * 1.7 + ph) + (0 if self.kind == "bubbles" else 12 * t))
            py = int((y - v * t) % (H + 200)) - 100
            if px < 0 or py < 0 or px + n > W or py + n > H:
                continue
            if self.kind == "dust":
                a = a * (0.65 + 0.35 * np.sin(t * 2.3 + ph))
            box = frame[py:py + n, px:px + n]
            box += (self.colour - box) * s * a
        return frame


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image", type=Path)
    ap.add_argument("seconds", type=float)
    ap.add_argument("out", type=Path)
    ap.add_argument("--move", default="push", choices=["push", "pull", "left", "right"])
    ap.add_argument("--air", default="none", choices=["fog", "bubbles", "dust", "none"])
    ap.add_argument("--strength", type=float, default=1.0)
    ap.add_argument("--big", default="")
    ap.add_argument("--sub", default="")
    ap.add_argument("--at", type=float, default=0.0)
    a = ap.parse_args()

    img, _ = cover(Image.open(a.image).convert("RGB"))
    d = depth_map(img, a.image.resolve(), a.out.resolve().parent)
    src = np.asarray(img, np.float32)
    rng = np.random.default_rng(int(hashlib.sha1(a.image.name.encode()).hexdigest()[:8], 16))
    air = Fog(rng, d) if a.air == "fog" else Particles(rng, a.air) if a.air != "none" else None

    n = round(a.seconds * FPS)
    tmp = a.out.with_suffix(".part.mp4")
    enc = Encoder(str(tmp))
    for i in range(n):
        frame = warp(src, d, camera(a.move, i / max(n - 1, 1), a.strength))
        if air:
            frame = air.add(frame, i / FPS)
        out = Image.fromarray(np.clip(frame, 0, 255).astype(np.uint8))
        if a.big:
            out = fact_card(out.convert("RGBA"), i / FPS - a.at, a.seconds - a.at, a.big, a.sub)
        enc.add(out)
    enc.close()
    tmp.replace(a.out)


if __name__ == "__main__":
    main()
