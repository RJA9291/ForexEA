"""Still mock-ups of six scene styles, made from the Reel 27 images. python gaya.py -> pilihan-gaya.png"""
import math, sys
from multiprocessing import Pool
from pathlib import Path
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
import reel_3d as r3
from reel_fx import cover
W, H = 1080, 1920
IMG = HERE.parent / "Reel-27/images"
F = lambda n, s: ImageFont.truetype(f"C:/Windows/Fonts/{n}.ttf", s)
rng = np.random.default_rng(4)
src = lambda n: IMG / f"scene{n:02d}.png"
load = lambda n, z=1.0, cx=.5, cy=.5: cover(Image.open(src(n)).convert("RGB"), z, cx, cy)[0]
arr = lambda im: np.asarray(im, np.float32)
pic = lambda a: Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def vignette(k=.8):
    y, x = np.ogrid[0:H, 0:W]
    return np.clip(1.15 - k * (((x - W / 2) / (W * .7)) ** 2 + ((y - H / 2) / (H * .62)) ** 2), .05, 1).astype(np.float32)[..., None]


def paste_shadow(bg, im, xy, deg, blur=14, off=(12, 18)):
    r = im.convert("RGBA").rotate(deg, Image.BICUBIC, expand=True)
    x, y = xy[0] - r.width // 2, xy[1] - r.height // 2
    sh = Image.new("L", (W, H), 0)
    sh.paste(r.getchannel("A").point(lambda v: v * 3 // 5), (x + off[0], y + off[1]))
    bg.paste((0, 0, 0), (0, 0), sh.filter(ImageFilter.GaussianBlur(blur)))
    bg.paste(r, (x, y), r)


def papan():
    n = r3.noise(rng, 270, 480, 6)
    big = arr(pic(n * 255).resize((W, H), Image.BICUBIC))[..., None] / 255
    a = np.array([120, 82, 50], np.float32) * (.72 + .4 * big) + rng.normal(0, 15, (H, W, 1))
    bg = pic(a)
    pins = []
    for k, (x, y, w, deg, cap, box) in {1: (300, 480, 440, 6, "RANEE, 1923", (1.25, .45, .45)), 11: (800, 620, 400, -7, "siapa dia?", (1.35, .5, .45)),
                                        6: (330, 1130, 420, -5, "isi peti?", (1.25, .5, .58)), 17: (800, 1290, 400, 5, "butang emas", (1.4, .55, .62))}.items():
        im = load(k, *box).resize((w - 40, (w - 40) * 16 // 9)).crop((0, (w - 40) // 3, w - 40, (w - 40) // 3 + w - 40))
        card = Image.new("RGB", (w, w + 70), (238, 232, 216))
        card.paste(ImageEnhance.Color(im).enhance(.7), (20, 20))
        ImageDraw.Draw(card).text((w / 2, w + 25), cap, font=F("Inkfree", 50), fill=(40, 30, 30), anchor="mm")
        paste_shadow(bg, card, (x, y), deg)
        pins.append((x, y - w // 2 - 14))
    for t, xy, deg, s in (("KENAPA\nKUANTAN?", (560, 880), -4, 58), ("10 minit\nsahaja", (180, 800), 8, 50), ("31 terkorban", (760, 1650), -3, 54)):
        d0 = ImageDraw.Draw(Image.new("L", (1, 1)))
        b = d0.multiline_textbbox((0, 0), t, font=F("Inkfree", s), align="center")
        note = Image.new("RGB", (int(b[2]) + 60, int(b[3]) + 50), (247, 222, 120))
        ImageDraw.Draw(note).multiline_text((30, 20), t, font=F("Inkfree", s), fill=(130, 20, 20), align="center", stroke_width=1, stroke_fill=(130, 20, 20))
        paste_shadow(bg, note, xy, deg, 8, (6, 9))
        pins.append((xy[0], xy[1] - note.height // 2 + 8))
    d = ImageDraw.Draw(bg)
    for i, j in ((0, 4), (4, 1), (4, 2), (2, 3), (0, 5), (5, 2), (3, 6), (1, 3)):
        a, b = pins[i], pins[j]
        d.line((a[0] + 4, a[1] + 8, b[0] + 4, b[1] + 8), fill=(40, 22, 15), width=5)
        d.line((*a, *b), fill=(196, 24, 28), width=5)
    for x, y in pins:
        d.ellipse((x - 15, y - 15, x + 15, y + 15), fill=(212, 32, 36), outline=(110, 8, 10), width=3)
        d.ellipse((x - 7, y - 9, x, y - 2), fill=(255, 170, 170))
    y, x = np.ogrid[0:H, 0:W]
    lamp = np.exp(-(((x - 560) / 640) ** 2 + ((y - 860) / 900) ** 2) * 1.1)[..., None]
    return pic(arr(bg) * (.28 + .95 * lamp) * np.array([1.05, .97, .84]))


def filem():
    g = arr(ImageOps.autocontrast(load(13, 1.55, .5, .52).convert("L").filter(ImageFilter.GaussianBlur(1.6)), cutoff=1))[..., None]
    a = g * np.array([1.0, .86, .64]) * .95 + 14
    a = a * vignette(.95) + rng.normal(0, 17, (H, W, 1))
    im = pic(a)
    d = ImageDraw.Draw(im)
    for _ in range(9):
        x = int(rng.integers(60, W - 60)); y0 = int(rng.integers(0, 900))
        d.line([(x + 2 * math.sin(k / 3), y0 + k * 60) for k in range(int(rng.integers(6, 24)))], fill=(235, 215, 175) if rng.random() < .6 else (25, 18, 12), width=int(rng.integers(1, 4)))
    for _ in range(60):
        x, y, r = rng.integers(0, W), rng.integers(0, H), rng.integers(1, 7)
        d.ellipse((x, y, x + r, y + r * 1.6), fill=(240, 225, 190) if rng.random() < .5 else (20, 14, 9))
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).rounded_rectangle((52, 60, W - 52, H - 60), 70, fill=255)
    im = Image.composite(im, Image.new("RGB", (W, H), (9, 7, 5)), m.filter(ImageFilter.GaussianBlur(6)))
    d = ImageDraw.Draw(im)
    d.text((W / 2, 1420), "Laut Sedili, 1923", font=F("georgiai", 82), fill=(240, 222, 184), anchor="mm")
    d.line((330, 1490, 750, 1490), fill=(240, 222, 184), width=3)
    return im


def kamera():
    im = load(16, 1.05)
    r, g, b = im.split()
    im = Image.merge("RGB", (ImageChops.offset(r, 6, 0), g, ImageChops.offset(b, -6, 0)))
    a = arr(ImageEnhance.Color(im).enhance(.65)) * np.array([.72, 1.0, .92]) * vignette(1.0) + rng.normal(0, 13, (H, W, 1))
    a[::4] *= .80
    for y0 in (520, 1310):
        a[y0:y0 + 26] = np.roll(a[y0:y0 + 26], 46, 1) * 1.25
    im = pic(a)
    d = ImageDraw.Draw(im)
    c = (235, 245, 240)
    for x, y, sx, sy in ((70, 200, 1, 1), (W - 70, 200, -1, 1), (70, H - 260, 1, -1), (W - 70, H - 260, -1, -1)):
        d.line((x, y, x + 110 * sx, y), fill=c, width=6); d.line((x, y, x, y + 110 * sy), fill=c, width=6)
    d.ellipse((110, 262, 146, 298), fill=(235, 30, 30))
    d.text((165, 280), "REC", font=F("consolab", 56), fill=c, anchor="lm")
    d.text((W - 110, 280), "00:03:17", font=F("consolab", 56), fill=c, anchor="rm")
    d.text((110, H - 330), "KEDALAMAN 20 m", font=F("consolab", 54), fill=c, anchor="lm")
    d.text((W - 110, H - 330), "ILUSTRASI", font=F("consolab", 38), fill=c, anchor="rm")
    d.line((W / 2 - 34, H / 2, W / 2 + 34, H / 2), fill=c, width=3); d.line((W / 2, H / 2 - 34, W / 2, H / 2 + 34), fill=c, width=3)
    return im


def suluh():
    a = arr(load(6, 1.1, .5, .6))
    y, x = np.ogrid[0:H, 0:W]
    q = np.sqrt(((x - 590) / 370) ** 2 + ((y - 1010) / 400) ** 2)
    spot = 1 / (1 + np.exp((q - 1) * 13)) * (1.12 - .35 * q)
    u = np.clip((H + 60 - y) / (H + 60 - 1010), 0, 1.05)  # beam from the viewer's hand
    beam = np.exp(-((x - (180 + 410 * u)) / (40 + 300 * u)) ** 2 * 1.6) * (y > 1010) * .10
    out = a * (.035 + 1.45 * np.clip(spot, 0, 2))[..., None] * np.array([1.08, 1.0, .82]) + beam[..., None] * np.array([255, 225, 160])
    im = pic(out + rng.normal(0, 4, (H, W, 1)))
    ImageDraw.Draw(im).text((W / 2, 400), "Apa di dalamnya?", font=F("georgiab", 92), fill=(232, 214, 176), anchor="mm")
    return im


def tinta(n, w, h, *box):
    im = ImageOps.fit(load(n, *box), (w, h))
    s = im.filter(ImageFilter.MedianFilter(7)).filter(ImageFilter.SMOOTH_MORE)
    c = arr(ImageEnhance.Color(ImageOps.posterize(ImageOps.autocontrast(s, cutoff=1), 3)).enhance(1.45)) + 14
    g = arr(ImageOps.autocontrast(s.convert("L")))
    e = arr(s.convert("L").filter(ImageFilter.GaussianBlur(1.5))) - arr(s.convert("L").filter(ImageFilter.GaussianBlur(5)))
    y, x = np.mgrid[0:h, 0:w]
    dots = (np.sin((x + y) * .42) * np.sin((x - y) * .42) > (g / 255 * 2.2 - .7)) & (g < 165)
    c = np.where(dots[..., None], c * .72, c)
    c = np.where((e < -4.5)[..., None], 12, c)
    return pic(np.where((g < 38)[..., None], 10, c))


def komik():
    im = Image.new("RGB", (W, H), (244, 238, 222))
    d = ImageDraw.Draw(im)
    for n, (x0, y0, x1, y1), box in ((1, (40, 60, 1040, 760), (1.0, .5, .42)), (11, (40, 790, 610, 1420), (1.45, .5, .42)), (4, (640, 790, 1040, 1420), (1.0, .5, .45)), (2, (40, 1450, 1040, 1860), (1.0, .5, .62))):
        t = tinta(n, x1 - x0, y1 - y0, *box)
        im.paste(t, (x0, y0))
        d.rectangle((x0, y0, x1, y1), outline=(8, 8, 8), width=9)

    def kotak(x, y, s, size=42, fill=(255, 232, 128)):
        f = F("comicbd", size)
        b = d.multiline_textbbox((x, y), s, font=f)
        d.rectangle((b[0] - 18, b[1] - 14, b[2] + 18, b[3] + 14), fill=fill, outline=(8, 8, 8), width=5)
        d.multiline_text((x, y), s, font=f, fill=(10, 10, 10))
    kotak(80, 92, "Laut Sedili, Johor. 1923.")
    kotak(676, 820, "Sepuluh\nminit...", 44)
    kotak(560, 1770, "Lepas itu, senyap.", 44)
    d.ellipse((60, 812, 350, 960), fill=(255, 255, 255), outline=(8, 8, 8), width=6)
    d.polygon([(232, 948), (290, 940), (300, 1002)], fill=(255, 255, 255))
    d.line([(232, 953), (300, 1002), (288, 945)], fill=(8, 8, 8), width=6)
    d.text((205, 886), "Hati-hati!", font=F("comicbd", 44), fill=(10, 10, 10), anchor="mm")
    return im


def kertas():
    base = load(11)
    d0 = Image.fromarray((r3.depth_map(base, src(11), HERE / "build") * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
    flat = ImageEnhance.Color(ImageOps.autocontrast(base.filter(ImageFilter.MedianFilter(9)), cutoff=1)).enhance(1.25)
    flat = pic(arr(ImageOps.posterize(flat, 4)) * 1.12 + 22)
    grain = rng.normal(0, 7, (H, W, 1)) + (arr(pic(r3.noise(rng, 270, 480, 6) * 255).resize((W, H)))[..., None] - 128) * .10
    flat = pic(arr(flat) + grain)
    out = flat.copy()
    for lo, dx in ((40, 4), (88, 9), (135, 13), (205, 18)):
        m = d0.point(lambda v: 255 if v > lo else 0).filter(ImageFilter.ModeFilter(9)).filter(ImageFilter.GaussianBlur(3)).point(lambda v: 255 if v > 127 else 0)
        rim = m.filter(ImageFilter.MaxFilter(11))
        sh = ImageChops.offset(rim.filter(ImageFilter.MaxFilter(5)), dx, dx + 6).filter(ImageFilter.GaussianBlur(dx * .9 + 4))
        out.paste((8, 8, 14), (0, 0), sh.point(lambda v: int(v * .62)))
        out.paste((238, 230, 212), (0, 0), rim.filter(ImageFilter.GaussianBlur(.8)))
        out.paste(flat, (0, 0), m.filter(ImageFilter.GaussianBlur(.8)))
    return out


STYLES = [("PAPAN SIASATAN", papan), ("FILEM LAMA 1920-AN", filem), ("KAMERA PENYELAM", kamera), ("LAMPU SULUH", suluh), ("KOMIK MISTERI", komik), ("KERTAS TIMBUL", kertas)]


def run(i):
    im = STYLES[i][1]()
    im.save(HERE / f"{i + 1}-{STYLES[i][0].lower().replace(' ', '-')}.png")
    return im


if __name__ == "__main__":
    with Pool(4) as p:
        ims = p.map(run, range(6), chunksize=1)
    w, h, t = 600, 1067, 110
    s = Image.new("RGB", (3 * w + 80, 2 * (h + t) + 60), (18, 18, 22))
    d = ImageDraw.Draw(s)
    for i, im in enumerate(ims):
        x, y = 20 + (i % 3) * (w + 20), 20 + (i // 3) * (h + t + 20)
        d.ellipse((x + 4, y + 16, x + 82, y + 94), fill=(232, 184, 74))
        d.text((x + 43, y + 54), str(i + 1), font=F("ariblk", 48), fill=(18, 18, 22), anchor="mm")
        d.text((x + 100, y + 55), STYLES[i][0], font=F("ariblk", 36), fill=(255, 255, 255), anchor="lm")
        s.paste(im.resize((w, h), Image.LANCZOS), (x, y + t))
    s.save(HERE / "pilihan-gaya.png")
