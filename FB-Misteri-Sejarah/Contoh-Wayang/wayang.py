"""10 s shadow-puppet test scene: fisherman walks along a jetty, stops and speaks; the ship in the fog vanishes.
  python wayang.py still 1.0 4.2 ...   -> build/still.png (contact sheet)
  python wayang.py                      -> contoh-wayang-10s.mp4
"""
import math, subprocess, sys, wave
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
import reel_3d as r3
from reel_fx import FONT_TXT, FPS, H, W, cover

DUR, T_A, T_B = 10.5, 3.5, 5.6
IMG = HERE.parent / "Reel-27/images"
DECK, SCALE, SR = 1500, 1.0, 48000
STEP, STEP_T, N_STEP, X0 = 128, 0.68, 4, -150
WALK_END = STEP_T * N_STEP
INK, CUT, GOLD = (17, 11, 9, 255), (168, 104, 48, 255), (255, 178, 84, 255)
SS = 2  # supersampling of the puppet


def smooth(a, b, t):
    x = min(max((t - a) / (b - a), 0), 1)
    return x * x * (3 - 2 * x)


def read_wav(p):
    with wave.open(str(p)) as w:
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768


def mouth_curve():
    """Jaw opening 0..1 per frame, from the loudness of the voice."""
    env = np.zeros(round(DUR * FPS) + 2, np.float32)
    for k, t0 in (("a", T_A), ("b", T_B)):
        v = read_wav(HERE / f"build/{k}.wav")
        for i in range(len(env)):
            c = int((i / FPS - t0) * SR)
            if -800 < c < len(v):
                seg = v[max(c - 800, 0):c + 800]
                env[i] = max(env[i], float(np.sqrt((seg ** 2).mean())) if len(seg) else 0)
    env = np.clip(env / np.percentile(env[env > 0.01], 85), 0, 1)
    env = np.where(env < 0.12, 0, env)
    return np.convolve(env, [.25, .5, .25], "same")


def spline(pts, n=8):
    p = np.array(pts, float)
    out = []
    for i in range(len(p)):
        a, b, c, d = p[i - 1], p[i], p[(i + 1) % len(p)], p[(i + 2) % len(p)]
        for k in range(n):
            u = k / n
            out.append(0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    return np.array(out)


def rot(p, deg, about=(0, 0)):
    a = math.radians(deg)
    q = np.asarray(p, float) - about
    return q @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]) + about


class Pen:
    """Draws cut-leather parts in frame pixels onto a supersampled RGBA layer."""
    def __init__(self):
        self.im = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def part(self, pts, fill=INK, edge=CUT, w=1.6):
        q = [tuple(p * SS) for p in np.asarray(pts, float)]
        self.d.polygon(q, fill=fill)
        if edge:
            self.d.line(q + [q[0], q[1]], fill=edge, width=round(w * SS), joint="curve")

    def limb(self, a, b, ra, rb):
        a, b = np.array(a, float), np.array(b, float)
        u = (b - a) / max(np.hypot(*(b - a)), 1e-6)
        n = np.array([-u[1], u[0]])
        ang = math.atan2(n[1], n[0])
        arc = lambda c, r, s: [c + r * np.array([math.cos(ang + s + k * math.pi / 8), math.sin(ang + s + k * math.pi / 8)]) for k in range(9)]
        self.part(arc(a, ra, 0) + arc(b, rb, math.pi))

    def hole(self, c, rx, ry=None, deg=0):
        ry = ry or rx
        e = np.array([[rx * math.cos(k * math.pi / 8), ry * math.sin(k * math.pi / 8)] for k in range(16)])
        self.part(rot(e, deg) + c, GOLD, None)

    def rod(self, a, b, w=5):
        self.d.line([tuple(np.array(a) * SS), tuple(np.array(b) * SS)], fill=(26, 17, 11, 255), width=w * SS)


def feet(t):
    """World x and lift of both feet plus hip x: the standing foot never slides."""
    k = min(int(t / STEP_T), N_STEP)
    u = smooth(0.08, 0.92, t / STEP_T - k) if k < N_STEP else 0
    planted = [X0 + STEP * k, X0 + STEP * (k - 1)]  # last landed foot, and the one about to swing
    if k >= N_STEP:  # bring the feet together
        v = smooth(0, 0.5, t - WALK_END)
        planted[1] += STEP * 0.62 * v
        lift = 22 * math.sin(math.pi * v)
        pos = [(planted[0], 0), (planted[1], lift)]
        hip = X0 + STEP * (N_STEP - 0.5) + STEP * 0.31 * v
    else:
        pos = [(planted[0], 0), (planted[1] + 2 * STEP * u, 46 * math.sin(math.pi * u))]
        hip = X0 + STEP * (k - 0.5) + STEP * (t / STEP_T - k)
    if k % 2:
        pos.reverse()
    return pos, hip


def knee(hip, ankle, l1, l2):
    v = np.array(ankle, float) - hip
    d = min(np.hypot(*v), l1 + l2 - 0.5)
    a = math.acos((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))
    b = math.atan2(v[1], v[0]) - a  # bends forward (to the right)
    return np.array(hip) + l1 * np.array([math.cos(b), math.sin(b)])


def leg(p, hip, foot, l1=172, l2=168):
    fx, lift = foot
    ankle = np.array([fx, DECK - 22 - lift])
    kn = knee(hip, ankle, l1, l2)
    p.limb(hip, kn, 40, 27)
    p.limb(kn, ankle, 25, 14)
    tilt = -lift * 0.35
    sole = [(-24, -12), (8, -16), (46, 0), (74, 10), (66, 21), (20, 22), (-26, 21)]
    p.part(rot(spline(sole, 5), -tilt) + ankle)
    p.hole((ankle * .25 + kn * .75), 5)
    return kn


def arm(p, sh, a1, a2, hand, l1=122, l2=112):
    d = lambda a: np.array([math.sin(math.radians(a)), math.cos(math.radians(a))])
    el = np.array(sh) + l1 * d(a1)
    wr = el + l2 * d(a2)
    p.limb(sh, el, 25, 18)
    p.limb(el, wr, 17, 10)
    p.hole((np.array(sh) * .45 + el * .55), 6)
    p.hole((el * .7 + wr * .3), 4)
    for off in (0, 7):  # bangle
        q = wr - (10 + off) * d(a2)
        n = d(a2 + 90) * 13
        p.d.line([tuple((q - n) * SS), tuple((q + n) * SS)], fill=GOLD, width=2 * SS)
    if hand == "point":
        shape = [(-9, -4), (9, -4), (12, 18), (9, 26), (6, 66), (0, 68), (-3, 30), (-10, 30), (-13, 12)]
    else:
        shape = [(-10, -4), (10, -4), (15, 16), (8, 32), (-8, 32), (-15, 14)]
    p.part(rot(spline(shape, 4), -a2) + wr)
    return wr, wr + 26 * d(a2)


def puppet(t, jaw, shift):
    """Returns the puppet layer (RGBA, frame size) and the lamp position."""
    p = Pen()
    foot, hx = feet(t)
    foot = [(x + shift, l) for x, l in foot]
    walking = 1 - smooth(WALK_END - 0.1, WALK_END + 0.4, t)
    ph = math.pi * t / STEP_T
    spread = abs(foot[0][0] - foot[1][0])
    hip = np.array([hx + shift, DECK - 22 - math.sqrt(max(338 ** 2 - (spread / 2) ** 2, 1)) + 1 + 2 * math.sin(t * 1.9)])
    talk = smooth(T_A - 0.45, T_A + 0.1, t) * (1 - smooth(DUR - 1.4, DUR - 0.5, t))
    lean = 7 * walking + 3 + 2.5 * math.sin(2 * ph) * walking + 1.2 * math.sin(t * 1.9) + 3 * jaw * talk
    body = lambda q: rot(np.asarray(q, float), lean) + hip
    sh = body([(0, -196)])[0]
    swing = math.cos(ph) * walking

    # far arm with the oil lamp
    wr, grip = arm(p, sh + (10, 4), 26 + 5 * swing - 20 * talk, 82 + 4 * math.sin(t * 1.3) - 34 * talk, "fist")
    sway = 9 * math.sin(ph + 0.8) * walking + 4 * math.sin(t * 2.2) * math.exp(-max(t - WALK_END, 0) * 0.5)
    lamp = lambda q: rot(np.asarray(q, float), sway) + grip
    p.d.line([tuple(lamp([(0, 0)])[0] * SS), tuple(lamp([(0, 34)])[0] * SS)], fill=(60, 38, 22, 255), width=3 * SS)
    p.part(lamp([(-17, 44), (0, 28), (17, 44)]))
    p.part(lamp([(-15, 44), (15, 44), (20, 92), (-20, 92)]), (255, 205, 120, 255))
    p.part(lamp(spline([(0, 54), (7, 74), (0, 86), (-7, 74)], 5)), (255, 246, 214, 255), None)
    for x in (-17, 17):
        p.d.line([tuple(lamp([(x * .85, 44)])[0] * SS), tuple(lamp([(x * 1.15, 92)])[0] * SS)], fill=INK, width=4 * SS)
    p.part(lamp([(-23, 91), (23, 91), (19, 106), (-19, 106)]))
    lamp_c = lamp([(0, 70)])[0]

    # control rods, as on a real wayang kulit puppet
    p.rod(hip + (-6, -40), (hip[0] - 24, DECK))

    k1 = leg(p, hip + (6, 0), foot[1])
    k0 = leg(p, hip + (-4, 0), foot[0])
    # short sarong, follows the knees
    front, back = max(k0[0], k1[0]), min(k0[0], k1[0])
    ky = min(k0[1], k1[1]) - 22
    skirt = spline([hip + (-50, -34), hip + (46, -34), (front + 34, ky - 30), (front + 36, ky + 6),
                    ((front + back) / 2, ky + 20), (back - 34, ky + 8), (back - 36, ky - 26)], 6)
    p.part(skirt)
    for i in range(6):
        u = (i + .5) / 6
        q = np.array([(back - 24) * (1 - u) + (front + 24) * u, ky - 4 + 10 * math.sin(math.pi * u)])
        p.hole(q, 7, 4, 45)
        p.hole(q + (0, -26), 3)
        p.hole((q * .55 + (hip + (-34 + 13.6 * i, -20)) * .45) + (0, -14), 6, 3, -45)

    torso = [(-46, 12), (-60, -50), (-74, -130), (-68, -198), (-26, -232), (22, -230), (52, -200), (58, -130), (54, -60), (46, 12)]
    p.part(body(spline(torso)))
    p.part(body([(-55, -34), (53, -34), (51, -10), (-53, -10)]))  # sash
    for i in range(7):
        p.hole(body([(-42 + 14 * i, -22)])[0], 4, 4)
    for x, y, rx, ry, g in [(-30, -170, 11, 5, 40), (-30, -170, 11, 5, -50), (22, -172, 11, 5, 40), (22, -172, 11, 5, -50),
                            (-4, -120, 15, 6, 0), (-4, -120, 15, 6, 90), (-36, -96, 9, 4, 60), (30, -96, 9, 4, -60),
                            (-4, -72, 10, 4, 0), (-48, -132, 7, 3, 80), (40, -132, 7, 3, -80), (-4, -206, 4, 4, 0), (12, -200, 4, 4, 0), (-20, -200, 4, 4, 0)]:
        p.hole(body([(x, y)])[0], rx, ry, g + lean)

    # head
    nod = -lean * 0.6 - 5 * talk + 4 * jaw + 2 * math.sin(t * 1.1) + 8 * smooth(8.4, 9.2, t)
    hd = lambda q: body(rot(np.asarray(q, float), nod) + (4, -214))
    p.part(hd(spline([(-24, 16), (-18, -46), (26, -42), (24, 16)], 5)))
    jw = lambda q: hd(rot(np.asarray(q, float), 24 * jaw, (-6, -44)))
    p.part(jw(spline([(-20, -48), (20, -38), (64, -35), (80, -32), (70, -18), (66, -6), (84, 40), (62, 18), (34, 8), (4, 2), (-20, -16)], 6)))
    skull = [(-46, -22), (-62, -72), (-50, -126), (-6, -150), (40, -138), (60, -106), (66, -92), (112, -66), (106, -54), (70, -52),
             (82, -42), (62, -37), (22, -36), (-12, -20)]
    p.part(hd(spline(skull, 6)))
    p.part(hd(spline([(-68, -88), (-60, -132), (-8, -166), (46, -152), (72, -112), (62, -100), (4, -108)], 6)))
    flap = 5 * math.sin(t * 2.4) + 7 * math.sin(2 * ph) * walking
    for g in (16, -14):  # loose ends of the headcloth hang behind
        p.part(hd(rot(spline([(-52, -112), (-74, -104), (-92, -58), (-100, -14), (-78, -26), (-64, -66)], 5), g + flap, (-56, -106))))
    p.part(hd(spline([(-66, -120), (-52, -126), (-46, -104), (-62, -96), (-74, -106)], 4)))
    p.part(hd(spline([(-20, -156), (10, -184), (52, -192), (62, -166), (50, -146), (16, -150)], 5)))
    for i in range(6):
        p.hole(hd([(-48 + 20 * i, -118 - 14 * math.sin(math.pi * (i + .5) / 6))])[0], 5, 3, nod)
    p.hole(hd([(36, -172)])[0], 9, 4, -20 + nod)
    p.hole(hd([(44, -84)])[0], 13, 4.5, 10 + lean + nod)
    p.part(hd(spline([(40, -87), (48, -87), (48, -81), (40, -81)], 3)), INK, None)
    p.hole(hd([(-20, -72)])[0], 5, 12, 10)
    p.hole(hd([(-20, -52)])[0], 4)

    # near arm: swings while walking, points at the ship while speaking
    up = talk * (0.88 + 0.12 * math.sin(t * 2.6))
    a1 = (-14 - 24 * swing) * (1 - up) + 84 * up
    a2 = (2 - 18 * swing) * (1 - up) + (100 + 7 * jaw) * up
    wr, _ = arm(p, sh + (-14, 2), a1, a2, "point")
    lay = p.im.resize((W, H), Image.LANCZOS)
    return lay, lamp_c


def jetty(shift):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    dark, line = (10, 9, 10, 255), (52, 38, 27, 255)
    for i in range(-1, 6):
        x = 60 + i * 262 + shift
        d.polygon([(x - 19, DECK), (x + 19, DECK), (x + 23, H), (x - 23, H)], fill=dark)
        d.line([(x - 262, DECK + 200), (x, DECK + 60)], fill=dark, width=13)
    d.rectangle((0, DECK - 6, W, DECK + 40), fill=dark)
    for i in range(-2, 30):
        x = i * 46 + shift
        d.line([(x, DECK - 6), (x - 3, DECK + 16)], fill=line, width=2)
    d.line([(0, DECK + 17), (W, DECK + 17)], fill=line, width=2)
    d.line([(0, DECK - 6), (W, DECK - 6)], fill=(96, 66, 40, 255), width=2)
    x = 930 + shift  # mooring post with rope
    d.rounded_rectangle((x - 24, DECK - 150, x + 24, DECK), 8, fill=dark, outline=line, width=2)
    for k in range(4):
        d.line([(x - 27, DECK - 96 + 11 * k), (x + 27, DECK - 101 + 11 * k)], fill=(70, 50, 33, 255), width=8)
    return im


def glow(cx, cy, r):
    y, x = np.ogrid[0:H, 0:W]
    q = np.sqrt((x - cx) ** 2 + (y - cy) ** 2) / r
    return np.exp(-(q * 2.0) ** 1.4).astype(np.float32)[..., None]


S = {}


def setup():
    if S:
        return
    for n, f in (("ship", "scene01.png"), ("sea", "scene02.png")):
        img = cover(Image.open(IMG / f).convert("RGB"), 1.22, 0.40, 0.46)[0]
        S[n] = np.asarray(img, np.float32)
        S[n + "_d"] = depth(img, n)
    S["fog"] = r3.Fog(np.random.default_rng(5), S["ship_d"])
    S["mouth"] = mouth_curve()
    y, x = np.ogrid[0:H, 0:W]
    S["vig"] = np.clip(1.12 - 0.62 * (((x - W / 2) / (W * .62)) ** 2 + ((y - H * .47) / (H * .62)) ** 2), 0.22, 1).astype(np.float32)[..., None]


def depth(img, name):
    f = HERE / f"build/bg_{name}.png"
    if not f.exists():
        tmp = f.with_suffix(".tmp.png")
        img.save(tmp)
        tmp.replace(f)
    return r3.depth_map(img, f, HERE / "build")


CAPS = [(T_A, 5.15, "Aku nampak kapal tu."), (T_B, T_B + 1.15, "Sekejap je."), (T_B + 1.95, T_B + 3.9, "Lepas tu, hilang.")]


def frame(i):
    setup()
    t = i / FPS
    p = t / DUR
    cam = r3.camera("push", p, 0.8)
    gone = smooth(T_B + 1.9, T_B + 3.2, t)
    bg = r3.warp(S["ship"], S["ship_d"], cam) if gone < 1 else 0
    if gone > 0:
        bg = bg * (1 - gone) + r3.warp(S["sea"], S["sea_d"], cam) * gone
    bg = S["fog"].add(bg, t)
    bg *= np.array([.60, .68, .80], np.float32) * S["vig"]
    shift = -26 * p
    lay, lamp = puppet(t, float(S["mouth"][i]), shift)
    flick = 1 + 0.06 * math.sin(t * 13) + 0.05 * math.sin(t * 21 + 1)
    warm = np.array([255, 146, 58], np.float32)
    bg = bg + glow(*lamp, 620) * warm * 0.62 * flick
    out = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8)).convert("RGBA")
    out.alpha_composite(lay)
    out.alpha_composite(jetty(shift))
    f = np.asarray(out.convert("RGB"), np.float32)
    f = f + glow(*lamp, 170) * np.array([255, 170, 80], np.float32) * 0.55 * flick
    f *= smooth(-0.05, 0.6, t) * (1 - smooth(DUR - 0.45, DUR, t))
    im = Image.fromarray(np.clip(f, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    fl = ImageFont.truetype(FONT_TXT, 30)
    d.text((W / 2, 250), "LAKONAN SEMULA", font=fl, fill=(225, 205, 170), anchor="mm", stroke_width=3, stroke_fill=(0, 0, 0))
    for a, b, s in CAPS:
        if a <= t < b:
            d.text((W / 2, 1640), s, font=ImageFont.truetype(FONT_TXT, 58), fill=(255, 255, 255), anchor="mm", stroke_width=6, stroke_fill=(0, 0, 0))
    return im


def frame_bytes(i):
    return frame(i).tobytes()


def sound():
    n = int(DUR * SR)
    rng = np.random.default_rng(3)
    tt = np.arange(n) / SR
    mix = np.zeros(n, np.float32)

    def band(lo, hi):
        f = np.fft.rfft(rng.standard_normal(n))
        q = np.fft.rfftfreq(n, 1 / SR)
        f *= np.exp(-(q / hi) ** 2) * (1 - np.exp(-(q / lo) ** 2)) / np.sqrt(np.maximum(q, 20))
        x = np.fft.irfft(f, n)
        return x / np.abs(x).max()

    def put(x, at, g):
        k = int(at * SR)
        m = min(len(x), n - k)
        mix[k:k + m] += x[:m] * g

    swell = 0.35 + 0.65 * (0.5 + 0.5 * np.sin(2 * np.pi * tt / 4.3 - 1.2)) ** 2
    mix += band(120, 1500) * swell * 0.20 + band(1500, 6000) * swell ** 3 * 0.07
    mix += (np.sin(2 * np.pi * 55 * tt) + .6 * np.sin(2 * np.pi * 82.6 * tt)) * 0.025 * (1 + .4 * np.sin(2 * np.pi * .2 * tt))
    s = np.arange(int(.35 * SR)) / SR
    for k in range(1, N_STEP + 1):  # footsteps on planks
        hit = np.sin(2 * np.pi * (92 + 6 * (k % 2)) * s) * np.exp(-s * 26) + .5 * np.sin(2 * np.pi * 236 * s) * np.exp(-s * 48)
        put(hit + rng.standard_normal(len(s)) * np.exp(-s * 160) * .35, STEP_T * k - .03, 0.30)
    s = np.arange(int(.7 * SR)) / SR
    for at, f0 in ((1.5, 210), (3.05, 170)):  # creaking wood
        ph = 2 * np.pi * np.cumsum(f0 + 70 * np.sin(np.pi * s / .7) + 9 * rng.standard_normal(len(s)).cumsum() / 60) / SR
        put(np.sign(np.sin(ph / 6)) * np.sin(ph * 2.3) * np.sin(np.pi * s / .7) ** 2, at, 0.030)
    s = np.arange(int(2.0 * SR)) / SR  # distant ship horn
    horn = sum(np.sin(2 * np.pi * f * s) / (j + 1) for j, f in enumerate((116, 233, 349))) * np.clip(np.minimum(s / .25, (2.0 - s) / .7), 0, 1)
    put(horn, 1.2, 0.060)
    put(horn, 1.62, 0.022)
    s = np.arange(int(5 * SR)) / SR  # low gong
    gong = sum(a * np.sin(2 * np.pi * f * s + .15 * np.sin(2 * np.pi * 2.1 * s)) * np.exp(-s * d)
               for f, a, d in ((78, 1, .55), (156.8, .5, .8), (211, .35, 1.3), (318, .22, 2.0), (431, .12, 3)))
    put(gong * np.clip(s / .012, 0, 1), .05, 0.13)
    put(gong * np.clip(s / .012, 0, 1), T_B + 2.95, 0.19)
    for k, at in (("a", T_A), ("b", T_B)):
        v = read_wav(HERE / f"build/{k}.wav")
        v = v / np.abs(v).max()
        put(v, at, 0.80)
        for dl, g in ((.071, .13), (.127, .09), (.213, .055)):
            put(v, at + dl, g)
    mix *= np.clip((DUR - tt) / .5, 0, 1)
    mix = mix / max(np.abs(mix).max(), 1) * .95
    with wave.open(str(HERE / "build/mix.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())


if __name__ == "__main__":
    if sys.argv[1:2] == ["still"]:
        ts = [float(x) for x in sys.argv[2:]]
        setup()
        with Pool(5) as pool:
            ims = pool.map(frame, [round(t * FPS) for t in ts])
        sheet = Image.new("RGB", (432 * len(ims), 768))
        for k, m in enumerate(ims):
            sheet.paste(m.resize((432, 768), Image.LANCZOS), (432 * k, 0))
        sheet.save(HERE / "build/still.png")
        ims[len(ims) // 2].save(HERE / "build/full.png")
    else:
        sound()
        setup()
        out = HERE / "contoh-wayang-10s.mp4"
        enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                                "-i", str(HERE / "build/mix.wav"), "-af", "loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000", "-c:v", "libx264", "-preset", "fast",
                                "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
        with Pool(5) as pool:
            for b in pool.imap(frame_bytes, range(round(DUR * FPS)), chunksize=4):
                enc.stdin.write(b)
        enc.stdin.close()
        sys.exit(enc.wait())
