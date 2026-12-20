"""Video iklan menegak 1080x1920 untuk Laman Kedai: Edge TTS + Pillow + ffmpeg (percuma, tempatan).

    python bina_iklan.py <spec.json> <keluar.mp4>

spec.json:
  {"voice": "ms-MY-OsmanNeural", "rate": "+6%", "kredit": "Foto makanan: Wikimedia Commons (CC BY)",
   "scenes": [{"jenis": "foto|kad|telefon|tablet", "say": "...", "head": "...", "sub": "...",
               "lines": ["..."], "image": "x.png", "scroll": [0, 0.6], "tanda": "Contoh · data rekaan"}]}
Laluan gambar relatif kepada spec.json. Setiap babak selama naratifnya + jeda pendek.
Tulis nombor dalam "say" sebagai perkataan: Edge TTS tersilap baca sesetengah digit dalam BM.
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
JEDA = 0.3
HIJAU, HIJAU_GELAP, KUNING, PUTIH, MERAH = (21, 87, 54), (8, 32, 26), (255, 196, 0), (255, 255, 255), (229, 57, 53)
F_TEBAL = "C:/Windows/Fonts/seguibl.ttf"
F_BIASA = "C:/Windows/Fonts/segoeuib.ttf"


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return 1 - (1 - x) ** 3


def font(path, size):
    return ImageFont.truetype(path, size)


def muat(draw, teks, path, size, max_w, min_size=44):
    while size > min_size:
        f = font(path, size)
        a, _, b, _ = draw.textbbox((0, 0), teks, font=f)
        if b - a <= max_w:
            return f
        size -= 4
    return font(path, min_size)


def tajuk(d, teks, y, saiz=104, warna=PUTIH, latar=None):
    teks_baris = textwrap.wrap(teks, 14) or [""]
    for i, baris in enumerate(teks_baris):
        f = muat(d, baris, F_TEBAL, saiz, W - 120)
        a, t, b, bt = d.textbbox((W / 2, 0), baris, font=f, anchor="mt")
        yy = y + i * (saiz + 14)
        if latar:
            d.rounded_rectangle((a - 30, yy - 12, b + 30, yy + bt - t + 24), 22, fill=latar)
        d.text((W / 2, yy), baris, font=f, fill=warna, anchor="mt")
    return y + len(teks_baris) * (saiz + 14)


def sari_kata(d, teks):
    f = font(F_BIASA, 50)
    baris = textwrap.wrap(teks, 30)
    y = H - 140 - len(baris) * 64
    for b in baris:
        d.text((W / 2, y), b, font=f, fill=KUNING, anchor="mm", stroke_width=6, stroke_fill=(0, 0, 0))
        y += 64


def logo(d, y=70):
    d.rounded_rectangle((W / 2 - 200, y - 34, W / 2 + 200, y + 34), 34, fill=(0, 0, 0, 150))
    x = W / 2 - 160
    d.rounded_rectangle((x, y - 20, x + 40, y + 20), 8, fill=HIJAU)
    for i, w in enumerate([(255, 196, 0), PUTIH, (255, 196, 0), PUTIH]):
        d.rectangle((x + i * 10, y - 20, x + i * 10 + 10, y - 8), fill=w)
    d.rectangle((x + 14, y + 2, x + 26, y + 20), fill=PUTIH)
    d.text((W / 2 + 25, y), "LAMAN KEDAI", font=font(F_TEBAL, 40), fill=PUTIH, anchor="mm")


def ikon(dk, kind, cx, cy, r, alfa):
    warna = (229, 57, 53, alfa) if kind == "x" else (37, 170, 90, alfa)
    dk.ellipse((cx - r, cy - r, cx + r, cy + r), fill=warna)
    p = (255, 255, 255, alfa)
    if kind == "x":
        k = r * 0.45
        dk.line((cx - k, cy - k, cx + k, cy + k), fill=p, width=7)
        dk.line((cx - k, cy + k, cx + k, cy - k), fill=p, width=7)
    else:
        dk.line((cx - r * 0.5, cy, cx - r * 0.1, cy + r * 0.4, cx + r * 0.5, cy - r * 0.4), fill=p, width=7, joint="curve")


def latar_kecerunan():
    im = Image.new("RGB", (W, H), HIJAU_GELAP)
    d = ImageDraw.Draw(im)
    for y in range(H):
        k = y / H
        d.line((0, y, W, y), fill=tuple(int(HIJAU_GELAP[i] * (1 - k) + HIJAU[i] * k) for i in range(3)))
    return im


def foto_penuh(img, zoom):
    s = max(W / img.width, H / img.height) * zoom
    im = img.resize((int(img.width * s), int(img.height * s)), Image.LANCZOS)
    x, y = (im.width - W) // 2, (im.height - H) // 2
    return im.crop((x, y, x + W, y + H))


def bingkai(skrin, lebar, tinggi, jejari, skrol=0.0):
    """Skrin (gambar) dalam bingkai peranti; skrol 0..1 menggerakkan gambar tinggi ke atas."""
    s = lebar / skrin.width
    im = skrin.resize((lebar, int(skrin.height * s)), Image.LANCZOS)
    y = int(max(0, im.height - tinggi) * skrol)
    im = im.crop((0, y, lebar, y + tinggi))
    tepi = 22
    peranti = Image.new("RGBA", (lebar + tepi * 2, tinggi + tepi * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(peranti)
    d.rounded_rectangle((0, 0, peranti.width - 1, peranti.height - 1), jejari + tepi, fill=(15, 15, 18, 255))
    topeng = Image.new("L", (lebar, tinggi), 0)
    ImageDraw.Draw(topeng).rounded_rectangle((0, 0, lebar - 1, tinggi - 1), jejari, fill=255)
    peranti.paste(im, (tepi, tepi), topeng)
    return peranti


def bayang(lapisan, kabur=30):
    b = Image.new("RGBA", (lapisan.width + 120, lapisan.height + 120), (0, 0, 0, 0))
    b.paste((0, 0, 0, 150), (60, 80, 60 + lapisan.width, 80 + lapisan.height), lapisan.split()[3])
    return b.filter(ImageFilter.GaussianBlur(kabur))


def bingkai_babak(s, imej, t, dur):
    p = t / dur
    jenis = s["jenis"]
    if jenis == "foto":
        im = foto_penuh(imej, 1.0 + 0.08 * p).convert("RGBA")
        gelap = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(gelap).rectangle((0, 0, W, H), fill=(0, 0, 0, 90))
        im = Image.alpha_composite(im, gelap)
        jalur = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(jalur).rectangle((0, 1020, W, 1280), fill=(0, 0, 0, 120))
        im = Image.alpha_composite(im, jalur.filter(ImageFilter.GaussianBlur(40)))
    else:
        im = latar_kecerunan().convert("RGBA")
    d = ImageDraw.Draw(im)
    masuk = ease(t / 0.45)

    if jenis in ("telefon", "tablet"):
        if jenis == "telefon":
            lebar, tinggi, jejari, y0 = 530, 940, 54, 410
        else:
            lebar, tinggi, jejari, y0 = 960, int(960 * imej.height / imej.width), 30, 520
            tinggi = min(tinggi, 1100)
        a, b = s.get("scroll", [0, 0])
        peranti = bingkai(imej, lebar, tinggi, jejari, a + (b - a) * ease(min(1, max(0, (t - 0.6) / max(dur - 1.2, 0.1)))))
        skala = 0.92 + 0.08 * masuk
        peranti = peranti.resize((int(peranti.width * skala), int(peranti.height * skala)), Image.LANCZOS)
        x = (W - peranti.width) // 2
        y = int(y0 + (1 - masuk) * 300)
        bg = bayang(peranti)
        im.alpha_composite(bg, (x - 60, y - 60))
        im.alpha_composite(peranti, (x, y))
        d = ImageDraw.Draw(im)
        if s.get("tanda"):
            ft = font(F_BIASA, 30)
            d.rounded_rectangle((W / 2 - 230, y + peranti.height + 18, W / 2 + 230, y + peranti.height + 68), 25, fill=(0, 0, 0, 160))
            d.text((W / 2, y + peranti.height + 43), s["tanda"], font=ft, fill=PUTIH, anchor="mm")

    if s.get("head"):
        yh = 200 if jenis != "kad" else 520
        tajuk(d, s["head"], yh - int((1 - masuk) * 40), saiz=96 if jenis != "kad" else 112,
              warna=HIJAU_GELAP if jenis != "kad" else PUTIH, latar=KUNING if jenis != "kad" else None)
    if jenis in ("kad", "foto"):
        y = 860 if jenis == "kad" else 1080
        if s.get("sub"):
            f = font(F_BIASA, 64)
            for baris in textwrap.wrap(s["sub"], 24):
                d.text((W / 2, y), baris, font=f, fill=KUNING, anchor="mt", stroke_width=4, stroke_fill=(0, 0, 0))
                y += 84
            y += 30
        for i, baris in enumerate(s.get("lines", [])):
            muncul = ease((t - 0.5 - i * 0.55) / 0.35)
            if muncul <= 0:
                continue
            kotak = Image.new("RGBA", (W - 140, 120), (0, 0, 0, 0))
            dk = ImageDraw.Draw(kotak)
            dk.rounded_rectangle((0, 0, kotak.width - 1, 119), 30, fill=(255, 255, 255, int(235 * muncul)))
            jenis_ikon = {"❌": "x", "✅": "v"}.get(baris[:1])
            teks = baris[1:].strip() if jenis_ikon else baris
            tx = 40
            if jenis_ikon:
                ikon(dk, jenis_ikon, 70, 60, 32, int(255 * muncul))
                tx = 125
            dk.text((tx, 60), teks, font=muat(dk, teks, F_BIASA, 54, kotak.width - tx - 40), fill=(20, 20, 20, int(255 * muncul)),
                    anchor="lm")
            im.alpha_composite(kotak, (70 + int((1 - muncul) * 80), y))
            y += 145
        d = ImageDraw.Draw(im)
    if s.get("cta"):
        denyut = 1 + 0.04 * abs(((t * 1.6) % 2) - 1)
        bw, bh = int(760 * denyut), int(150 * denyut)
        bx, by = (W - bw) // 2, 1250
        d.rounded_rectangle((bx, by, bx + bw, by + bh), bh // 2, fill=(37, 211, 102))
        d.text((W / 2, by + bh / 2), s["cta"], font=font(F_TEBAL, 60), fill=PUTIH, anchor="mm")
    logo(d)
    if s.get("kredit"):
        d.text((W / 2, H - 50), s["kredit"], font=font(F_BIASA, 26), fill=(220, 220, 220), anchor="mm")
    sari_kata(d, s["say"])
    return im.convert("RGB")


async def suara(teks, voice, rate, out):
    await edge_tts.Communicate(teks, voice, rate=rate).save(str(out))


def tempoh(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def main():
    spec_path, keluar = Path(sys.argv[1]), Path(sys.argv[2])
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    voice, rate = spec.get("voice", "ms-MY-OsmanNeural"), spec.get("rate", "+0%")
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        klip = []
        for i, s in enumerate(spec["scenes"]):
            mp3 = tmp / f"{i}.mp3"
            asyncio.run(suara(s["say"], voice, rate, mp3))
            dur = tempoh(mp3) + JEDA
            if i == len(spec["scenes"]) - 1:
                s = {**s, "kredit": spec.get("kredit", "")}
                dur += 1.2
            imej = Image.open(spec_path.parent / s["image"]).convert("RGB") if s.get("image") else None
            mp4 = tmp / f"{i}.mp4"
            ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                                   "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", str(mp3),
                                   "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "20",
                                   "-c:a", "aac", "-b:a", "160k", "-af", f"apad=whole_dur={dur}", "-t", f"{dur}", str(mp4)],
                                  stdin=subprocess.PIPE)
            for n in range(int(dur * FPS)):
                ff.stdin.write(bingkai_babak(s, imej, n / FPS, dur).tobytes())
            ff.stdin.close()
            ff.wait()
            klip.append(mp4)
            print(f"babak {i + 1}: {dur:.1f}s")
        senarai = tmp / "senarai.txt"
        senarai.write_text("".join(f"file '{k.as_posix()}'\n" for k in klip), encoding="utf-8")
        keluar.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(senarai),
                        "-c", "copy", "-movflags", "+faststart", str(keluar)], check=True)
    print(keluar, f"{tempoh(keluar):.1f}s")


if __name__ == "__main__":
    main()
