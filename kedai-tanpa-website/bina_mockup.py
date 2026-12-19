"""Agent Pembina: jana mockup website satu muka surat untuk kedai dalam CSV.

Mockup ini untuk ditunjuk kepada pemilik kedai sahaja: bertanda CONTOH, noindex,
tanpa logo atau gambar dari Google Maps, butang tempahan dimatikan.

Contoh:
    python bina_mockup.py data/2026-12-19_bangi-kedai-makan-20.csv --nombor 6 11 12 14 20
"""

import argparse
import csv
import html
import re
from pathlib import Path

# (kata kunci dalam nama, tajuk jenis, menu contoh, warna utama, warna aksen, ikon)
PROFIL = [
    (("nasi lemak", "ناسي لماق"), "Nasi Lemak",
     ["Nasi Lemak Biasa", "Nasi Lemak Ayam Goreng", "Nasi Lemak Sotong", "Nasi Lemak Rendang", "Teh Tarik"],
     "#1f6f43", "#f2b632", "🍛"),
    (("catering",), "Restoran & Katering",
     ["Nasi Campur", "Lauk Kampung", "Set Katering Kenduri", "Set Mesyuarat Pejabat", "Kuih-muih"],
     "#7a2e1f", "#e8a23a", "🍲"),
    (("steak", "meat", "grill"), "Steak & Grill",
     ["Ribeye Steak", "Chicken Chop", "Lamb Chop", "Mushroom Soup", "Fresh Juice"],
     "#2b2118", "#d9822b", "🥩"),
    (("chop", "chiken", "chicken"), "Chicken Chop & Western",
     ["Chicken Chop Black Pepper", "Fish & Chips", "Spaghetti Bolognese", "Lamb Chop", "Ais Limau"],
     "#3b2a6b", "#f0a030", "🍗"),
    (("ikan bakar",), "Ikan Bakar & Masakan Melayu",
     ["Ikan Bakar Segar", "Sotong Bakar", "Air Asam & Sambal Kicap", "Sayur Campur", "Air Limau Nipis"],
     "#0f4c5c", "#f4a259", "🐟"),
    (("roti canai",), "Roti Canai & Sarapan",
     ["Roti Canai Kosong", "Roti Telur", "Roti Planta", "Kari Daging", "Teh Tarik"],
     "#6b3e26", "#f2c14e", "🫓"),
    (("nasi kukus",), "Nasi Kukus",
     ["Nasi Kukus Ayam Berempah", "Nasi Kukus Daging", "Kuah Kari Campur", "Sambal Belacan", "Sirap Bandung"],
     "#4a5d23", "#e9b949", "🍗"),
    (("jepun", "japan", "sushi"), "Masakan Jepun",
     ["Chicken Katsu Don", "Ramen", "Sushi Set", "Udon", "Ocha"],
     "#8c1c13", "#f0c987", "🍣"),
    (("cafe", "kafe"), "Kafe",
     ["Kopi Latte", "Nasi Lemak Kafe", "Pasta", "Kek Harian", "Minuman Sejuk"],
     "#3d2c2e", "#d4a373", "☕"),
    (("warung", "warong"), "Warung Masakan Kampung",
     ["Nasi Campur Lauk Kampung", "Ikan Bakar", "Masak Lemak Cili Api", "Sayur Kampung", "Air Kelapa"],
     "#2e5e2a", "#e0a526", "🍽️"),
]
PROFIL_DEFAULT = ("Restoran", ["Hidangan Utama", "Set Nasi", "Minuman", "Pencuci Mulut", "Menu Istimewa"],
                  "#1d3d5c", "#e6a23c", "🍽️")


def profil_untuk(nama):
    n = nama.lower()
    for kunci, *lain in PROFIL:
        if any(k in n for k in kunci):
            return lain
    return list(PROFIL_DEFAULT)


def slug(teks):
    s = re.sub(r"[^a-z0-9]+", "-", teks.lower()).strip("-")
    return s[:50] or "kedai"


def bina_html(r):
    jenis, menu, warna, aksen, ikon = profil_untuk(r["nama"])
    e = html.escape
    nama = e(r["nama"])
    kawasan = e(r["alamat"].split(",")[-2].strip() if r["alamat"].count(",") >= 2 else r["alamat"])
    menu_html = "\n".join(
        f'<li><span>{e(m)}</span><span class="harga">RM —</span></li>' for m in menu
    )
    return f"""<!DOCTYPE html>
<html lang="ms">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<title>CONTOH — {nama}</title>
<style>
  :root {{ --utama: {warna}; --aksen: {aksen}; }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; color: #222; background: #faf7f2; line-height: 1.55; }}
  .contoh {{ background: #c0392b; color: #fff; text-align: center; padding: 8px 12px; font-size: 14px; font-weight: 600; position: sticky; top: 0; z-index: 10; }}
  header {{ background: linear-gradient(135deg, var(--utama), #000 160%); color: #fff; padding: 56px 20px 64px; text-align: center; }}
  .ikon {{ font-size: 56px; }}
  h1 {{ font-size: clamp(28px, 6vw, 44px); margin: 8px 0 4px; }}
  .jenis {{ opacity: .85; font-size: 18px; }}
  .lencana {{ display: inline-block; margin-top: 18px; background: rgba(255,255,255,.15); border: 1px solid rgba(255,255,255,.35); border-radius: 999px; padding: 6px 16px; font-weight: 600; }}
  .lencana b {{ color: var(--aksen); }}
  .butang {{ display: flex; gap: 12px; justify-content: center; flex-wrap: wrap; margin-top: 24px; }}
  .btn {{ background: var(--aksen); color: #222; text-decoration: none; font-weight: 700; padding: 12px 22px; border-radius: 10px; }}
  .btn.alt {{ background: transparent; color: #fff; border: 2px solid #fff; }}
  .btn[aria-disabled="true"] {{ opacity: .6; cursor: not-allowed; }}
  main {{ max-width: 860px; margin: -32px auto 0; padding: 0 16px 48px; }}
  section {{ background: #fff; border-radius: 16px; padding: 24px; margin-bottom: 18px; box-shadow: 0 4px 18px rgba(0,0,0,.06); }}
  h2 {{ color: var(--utama); font-size: 22px; margin-bottom: 12px; }}
  ul.menu {{ list-style: none; }}
  ul.menu li {{ display: flex; justify-content: space-between; border-bottom: 1px dashed #ddd; padding: 10px 0; }}
  .harga {{ color: #999; }}
  .nota {{ font-size: 13px; color: #888; margin-top: 10px; }}
  .galeri {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }}
  .galeri div {{ aspect-ratio: 1; border-radius: 12px; background: linear-gradient(135deg, var(--aksen), var(--utama)); display: grid; place-items: center; color: #fff; font-size: 13px; text-align: center; padding: 6px; }}
  .grid2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 18px; }}
  @media (max-width: 640px) {{ .grid2 {{ grid-template-columns: 1fr; }} }}
  footer {{ text-align: center; font-size: 13px; color: #888; padding: 24px 16px 40px; }}
</style>
</head>
<body>
<div class="contoh">CONTOH REKA BENTUK — bukan laman rasmi {nama}. Disediakan untuk tontonan pemilik sahaja.</div>
<header>
  <div class="ikon">{ikon}</div>
  <h1>{nama}</h1>
  <div class="jenis">{e(jenis)} · {kawasan}</div>
  <div class="lencana"><b>★ {e(r["rating"])}</b> di Google · {int(r["bil_ulasan"]):,} ulasan</div>
  <div class="butang">
    <a class="btn" aria-disabled="true" href="#" title="Akan disambung ke WhatsApp anda selepas diluluskan">💬 Tempah via WhatsApp</a>
    <a class="btn alt" href="{e(r["pautan_maps"])}" target="_blank" rel="noopener">📍 Arah ke kedai</a>
  </div>
</header>
<main>
  <section>
    <h2>Tentang Kami</h2>
    <p>Ruang ini untuk cerita kedai anda: sejak bila dibuka, masakan istimewa dan apa yang membuatkan pelanggan datang semula. Ratusan pelanggan sudah memberi ulasan baik di Google; laman ini membantu pelanggan baharu jumpa anda dengan lebih mudah.</p>
  </section>
  <section>
    <h2>Menu Pilihan</h2>
    <ul class="menu">
{menu_html}
    </ul>
    <p class="nota">Menu dan harga contoh sahaja; akan diganti dengan menu sebenar anda.</p>
  </section>
  <section>
    <h2>Galeri</h2>
    <div class="galeri"><div>Gambar hidangan anda</div><div>Suasana kedai</div><div>Menu istimewa</div></div>
    <p class="nota">Gambar sebenar akan diambil atau dibekalkan oleh anda.</p>
  </section>
  <div class="grid2">
    <section>
      <h2>Waktu Operasi</h2>
      <p>Isnin – Ahad<br>(akan diisi mengikut waktu sebenar)</p>
    </section>
    <section>
      <h2>Lokasi</h2>
      <p>{e(r["alamat"])}</p>
    </section>
  </div>
</main>
<footer>Rating dan alamat: sumber Google. Contoh reka bentuk ini akan dipadam jika pemilik tidak berminat.</footer>
</body>
</html>
"""


def main(argv=None):
    ap = argparse.ArgumentParser(description="Jana mockup website untuk kedai dalam CSV.")
    ap.add_argument("csv", type=Path)
    ap.add_argument("--nombor", type=int, nargs="+", required=True, help="Nombor baris (bermula 1)")
    ap.add_argument("--keluar", type=Path, default=Path(__file__).parent / "data" / "mockup")
    a = ap.parse_args(argv)

    with open(a.csv, encoding="utf-8-sig") as f:
        baris = list(csv.DictReader(f))
    a.keluar.mkdir(parents=True, exist_ok=True)
    hasil = []
    for n in a.nombor:
        r = baris[n - 1]
        laluan = a.keluar / f"{n:02d}-{slug(r['nama'])}.html"
        laluan.write_text(bina_html(r), encoding="utf-8")
        hasil.append(laluan)
        print(laluan)
    return hasil


if __name__ == "__main__":
    main()
