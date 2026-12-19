"""Agent Pembina: jana mockup website satu muka surat untuk kedai dalam CSV.

Mockup ini untuk ditunjuk kepada pemilik kedai sahaja: bertanda CONTOH, noindex,
tanpa logo atau gambar dari Google Maps, butang tempahan dimatikan.

Susun atur ikut corak laman restoran yang paling banyak menukar pelawat kepada
pelanggan: gambar makanan di atas, butang tindakan jelas, menu bergambar dengan
harga, bukti sosial, waktu/lokasi mudah dijumpai, bar butang melekat di telefon.

Gambar ialah gambar hiasan berlesen bebas dari Wikimedia Commons (dipautkan, tidak
dimuat turun); versi sebenar guna gambar kedai sendiri.

Contoh:
    python bina_mockup.py data/2026-12-19_bangi-kedai-makan-20.csv --nombor 6 11 12 14 20
"""

import argparse
import csv
import html
import json
import re
from pathlib import Path
from urllib.parse import quote

_C = "https://thumb.wikimedia.org/wikipedia/commons/thumb/"
# kunci: (url, kredit). Kredit kosong = CC0/domain awam (tiada atribusi wajib).
GAMBAR = {
    "nasi_lemak": (_C + "d/d4/Nasi_Lemak_-_Roti_King_2025-09-19.jpg/1280px-Nasi_Lemak_-_Roti_King_2025-09-19.jpg", ""),
    "nasi_lemak_ayam": (_C + "9/9e/Nasi_lemak_%28coconut_chicken_rice%29_from_Mamak_Kitchen_in_Taipei.jpg/1280px-Nasi_lemak_%28coconut_chicken_rice%29_from_Mamak_Kitchen_in_Taipei.jpg",
                        "midnightbreakfastcafe, CC BY 2.0"),
    "steak": (_C + "a/ae/Steak_bien_cuit.jpg/1280px-Steak_bien_cuit.jpg", ""),
    "chicken_chop": (_C + "7/73/Chicken_Chop_sliced.jpg/1280px-Chicken_Chop_sliced.jpg", "Choo Yut Shing, CC BY 2.0"),
    "roti_canai": (_C + "5/54/Roti_Canai_%284553382259%29.jpg/1280px-Roti_Canai_%284553382259%29.jpg", "Geoff Peters, CC BY 2.0"),
    "teh_tarik": (_C + "f/ff/Teh_Tarik_Kinabalu_Park.jpg/1280px-Teh_Tarik_Kinabalu_Park.jpg", ""),
}

# (kata kunci, jenis, slogan, [(menu, gambar)], warna utama, aksen)
PROFIL = [
    (("nasi lemak", "ناسي لماق"), "Nasi Lemak", "Sambal pekat, nasi wangi santan, sejak awal pagi.",
     [("Nasi Lemak Ayam Goreng", "nasi_lemak_ayam"), ("Nasi Lemak Biasa", "nasi_lemak"),
      ("Teh Tarik", "teh_tarik")], "#14532d", "#f59e0b"),
    (("catering",), "Restoran & Katering", "Lauk kampung setiap hari, katering untuk kenduri dan pejabat.",
     [("Nasi Campur Lauk Kampung", "nasi_lemak"), ("Set Katering Kenduri", "nasi_lemak_ayam"),
      ("Teh Tarik", "teh_tarik")], "#7c2d12", "#f59e0b"),
    (("steak", "meat", "grill"), "Steak & Grill", "Daging dipanggang sempurna, harga mesra keluarga.",
     [("Steak Panggang", "steak"), ("Chicken Chop", "chicken_chop"), ("Minuman Segar", "teh_tarik")],
     "#1c1917", "#ea580c"),
    (("chop", "chiken", "chicken"), "Chicken Chop & Western", "Chicken chop rangup, sos istimewa buatan sendiri.",
     [("Chicken Chop Black Pepper", "chicken_chop"), ("Steak Panggang", "steak"), ("Teh Tarik", "teh_tarik")],
     "#312e81", "#f59e0b"),
    (("ikan bakar",), "Ikan Bakar & Masakan Melayu", "Ikan segar dibakar atas bara, air asam padu.",
     [("Set Nasi & Lauk Kampung", "nasi_lemak"), ("Ayam Goreng Berempah", "nasi_lemak_ayam"),
      ("Teh Tarik", "teh_tarik")], "#134e4a", "#f97316"),
    (("roti canai",), "Roti Canai & Sarapan", "Roti canai garing, kuah kari pekat, teh tarik berbuih.",
     [("Roti Canai", "roti_canai"), ("Nasi Lemak", "nasi_lemak"), ("Teh Tarik", "teh_tarik")],
     "#78350f", "#facc15"),
    (("nasi kukus",), "Nasi Kukus", "Nasi kukus panas, ayam berempah, kuah kari campur.",
     [("Nasi Kukus Ayam Berempah", "nasi_lemak_ayam"), ("Nasi & Sambal", "nasi_lemak"), ("Teh Tarik", "teh_tarik")],
     "#3f6212", "#eab308"),
    (("jepun", "japan", "sushi"), "Masakan Jepun", "Hidangan Jepun segar dalam suasana santai.",
     [("Chicken Katsu", "chicken_chop"), ("Set Daging", "steak"), ("Minuman", "teh_tarik")],
     "#7f1d1d", "#fbbf24"),
    (("cafe", "kafe"), "Kafe", "Tempat lepak santai: kopi, makanan dan suasana selesa.",
     [("Minuman Panas", "teh_tarik"), ("Nasi Lemak Kafe", "nasi_lemak_ayam"), ("Western", "chicken_chop")],
     "#292524", "#d97706"),
    (("warung", "warong"), "Warung Masakan Kampung", "Masakan kampung macam air tangan mak.",
     [("Nasi & Lauk Kampung", "nasi_lemak"), ("Ayam Goreng Berempah", "nasi_lemak_ayam"), ("Teh Tarik", "teh_tarik")],
     "#14532d", "#f59e0b"),
]
PROFIL_DEFAULT = ("Restoran", "Hidangan sedap, harga berpatutan, layanan mesra.",
                  [("Hidangan Utama", "nasi_lemak_ayam"), ("Set Nasi", "nasi_lemak"), ("Minuman", "teh_tarik")],
                  "#1e3a5f", "#f59e0b")


# Gambar utama khusus setiap kedai (place_id -> [url, kredit]) supaya tiada dua kedai sama.
HERO_KHAS = json.loads((Path(__file__).parent / "gambar_hero.json").read_text(encoding="utf-8")) \
    if (Path(__file__).parent / "gambar_hero.json").exists() else {}

LOGO = """<svg class="logo-lk" viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="8" fill="#0f766e"/>
<path d="M6 12l2.5-5h15L26 12" fill="#fbbf24"/><path d="M6 12h20v1.5a3.3 3.3 0 0 1-6.6 0 3.3 3.3 0 0 1-6.8 0 3.3 3.3 0 0 1-6.6 0z" fill="#f97316"/>
<rect x="8" y="16" width="16" height="10" rx="1.5" fill="#fff"/><rect x="11" y="19" width="4" height="7" fill="#0f766e"/><rect x="17.5" y="19" width="4" height="3.5" rx=".6" fill="#99f6e4"/></svg>"""


def profil_untuk(nama):
    n = nama.lower()
    for kunci, *lain in PROFIL:
        if any(k in n for k in kunci):
            return lain
    return list(PROFIL_DEFAULT)


def slug(teks):
    s = re.sub(r"[^a-z0-9]+", "-", teks.lower()).strip("-")
    return s[:50] or "kedai"


def bina_html(r, hero=None):
    jenis, slogan, menu, warna, aksen = profil_untuk(r["nama"])
    e = html.escape
    nama = e(r["nama"])
    bahagian = [b.strip() for b in r["alamat"].split(",")]
    kawasan = e(bahagian[-2] if len(bahagian) >= 2 else r["alamat"])
    ulasan = f"{int(r['bil_ulasan']):,}"
    hero_url, hero_kredit = hero or GAMBAR[menu[0][1]]
    peta = "https://www.google.com/maps?output=embed&q=" + quote(f"{r['nama']}, {r['alamat']}")

    kad_menu = "\n".join(f"""
      <div class="kad">
        <div class="foto" style="background-image:url('{GAMBAR[g][0]}')"><span class="tag">{'Terlaris' if i == 0 else 'Pilihan'}</span></div>
        <div class="kad-isi"><h3>{e(m)}</h3><p>Penerangan ringkas hidangan anda.</p>
          <div class="baris"><b>RM —</b><span class="tambah">Pesan</span></div></div>
      </div>""" for i, (m, g) in enumerate(menu))

    kredit = sorted(({GAMBAR[g][1] for _, g in menu} | {hero_kredit}) - {""})
    kredit_html = ("Gambar hiasan: Wikimedia Commons" + (" (" + "; ".join(e(k) for k in kredit) + ")" if kredit else "")
                   + ". Versi sebenar akan guna gambar kedai anda.")

    return f"""<!DOCTYPE html>
<html lang="ms">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex, nofollow">
<title>CONTOH — {nama}</title>
<style>
  :root {{ --utama: {warna}; --aksen: {aksen}; --krim: #fbf7f0; }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; color: #1f2937; background: var(--krim); line-height: 1.55; padding-bottom: 72px; }}
  a {{ color: inherit; }}
  .contoh {{ display: flex; justify-content: space-between; align-items: center; gap: 10px; background: #0b1f1d; color: #d1fae5; padding: 5px 12px; font-size: 11.5px; }}
  .contoh .jenama {{ display: inline-flex; align-items: center; gap: 6px; font-weight: 800; color: #fff; letter-spacing: .2px; white-space: nowrap; }}
  .contoh .amaran {{ opacity: .8; text-align: right; }}
  .logo-lk {{ width: 18px; height: 18px; flex: none; }}
  .dibina {{ display: inline-flex; align-items: center; gap: 8px; margin-top: 14px; background: #fff; border: 1px solid #e5e7eb; border-radius: 999px; padding: 7px 14px 7px 8px; color: #374151; font-size: 13px; text-decoration: none; box-shadow: 0 2px 8px rgba(0,0,0,.05); }}
  .dibina b {{ color: #0f766e; }}
  .dibina .logo-lk {{ width: 22px; height: 22px; }}
  nav {{ position: sticky; top: 0; z-index: 20; display: flex; justify-content: space-between; align-items: center; padding: 12px 18px; background: rgba(255,255,255,.96); backdrop-filter: blur(6px); box-shadow: 0 1px 8px rgba(0,0,0,.06); }}
  nav .logo {{ font-weight: 800; color: var(--utama); font-size: 17px; max-width: 60%; overflow: hidden; white-space: nowrap; text-overflow: ellipsis; }}
  nav .btn-kecil {{ background: var(--utama); color: #fff; text-decoration: none; font-size: 14px; font-weight: 700; padding: 8px 14px; border-radius: 999px; }}
  .hero {{ position: relative; min-height: 520px; display: flex; align-items: flex-end; color: #fff;
          background: linear-gradient(180deg, rgba(0,0,0,.15) 0%, rgba(0,0,0,.55) 45%, rgba(0,0,0,.88) 100%), url('{hero_url}') center/cover; }}
  .hero-isi {{ padding: 28px 20px 34px; max-width: 760px; margin: 0 auto; width: 100%; }}
  .lencana {{ display: inline-flex; gap: 8px; align-items: center; background: rgba(255,255,255,.16); border: 1px solid rgba(255,255,255,.3); border-radius: 999px; padding: 6px 14px; font-size: 14px; font-weight: 600; }}
  .lencana .bintang {{ color: #fbbf24; letter-spacing: 1px; }}
  .hero h1 {{ font-size: clamp(32px, 8vw, 54px); line-height: 1.08; margin: 14px 0 8px; font-weight: 800; }}
  .hero p.slogan {{ font-size: 18px; opacity: .92; }}
  .hero .jenis {{ font-size: 14px; opacity: .8; margin-top: 4px; }}
  .cta {{ display: flex; gap: 10px; flex-wrap: wrap; margin-top: 22px; }}
  .btn {{ flex: 1 1 160px; text-align: center; text-decoration: none; font-weight: 800; padding: 15px 18px; border-radius: 12px; font-size: 16px; }}
  .btn.wa {{ background: #22c55e; color: #fff; }}
  .btn.alt {{ background: #fff; color: #111; }}
  .status {{ display: inline-flex; align-items: center; gap: 6px; margin-top: 14px; font-size: 14px; }}
  .status i {{ width: 9px; height: 9px; border-radius: 50%; background: #22c55e; display: inline-block; }}
  .jalur {{ display: grid; grid-template-columns: repeat(3, 1fr); background: #fff; text-align: center; box-shadow: 0 6px 20px rgba(0,0,0,.05); }}
  .jalur div {{ padding: 16px 8px; border-right: 1px solid #f1ece4; }}
  .jalur b {{ display: block; font-size: 20px; color: var(--utama); }}
  .jalur span {{ font-size: 12.5px; color: #6b7280; }}
  section {{ max-width: 960px; margin: 0 auto; padding: 44px 18px 8px; }}
  h2 {{ font-size: 26px; color: #111; margin-bottom: 6px; }}
  .sub {{ color: #6b7280; margin-bottom: 20px; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); gap: 16px; }}
  .kad {{ background: #fff; border-radius: 16px; overflow: hidden; box-shadow: 0 6px 20px rgba(0,0,0,.06); }}
  .foto {{ height: 180px; background: #ddd center/cover; position: relative; }}
  .tag {{ position: absolute; top: 10px; left: 10px; background: var(--aksen); color: #111; font-size: 12px; font-weight: 800; padding: 4px 10px; border-radius: 999px; }}
  .kad-isi {{ padding: 14px 16px 16px; }}
  .kad h3 {{ font-size: 17px; }}
  .kad p {{ font-size: 14px; color: #6b7280; margin: 4px 0 12px; }}
  .baris {{ display: flex; justify-content: space-between; align-items: center; }}
  .baris b {{ color: var(--utama); font-size: 17px; }}
  .tambah {{ background: var(--utama); color: #fff; font-size: 13px; font-weight: 700; padding: 7px 14px; border-radius: 999px; }}
  .nota {{ font-size: 12.5px; color: #9ca3af; margin-top: 12px; }}
  .ulasan {{ background: var(--utama); color: #fff; border-radius: 20px; padding: 28px 22px; text-align: center; }}
  .ulasan .besar {{ font-size: 46px; font-weight: 800; line-height: 1; }}
  .ulasan .bintang {{ color: #fbbf24; font-size: 22px; letter-spacing: 3px; margin: 6px 0; }}
  .petikan {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px; margin-top: 18px; text-align: left; }}
  .petikan div {{ background: rgba(255,255,255,.12); border-radius: 12px; padding: 14px; font-size: 14px; font-style: italic; }}
  .katering {{ display: flex; flex-wrap: wrap; gap: 16px; align-items: center; justify-content: space-between; background: #fff; border: 2px dashed var(--aksen); border-radius: 20px; padding: 24px; }}
  .katering h3 {{ font-size: 20px; }}
  .katering .btn {{ flex: 0 0 auto; background: var(--aksen); color: #111; }}
  .info {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }}
  .info .kotak {{ background: #fff; border-radius: 16px; padding: 20px; box-shadow: 0 6px 20px rgba(0,0,0,.05); }}
  .jadual div {{ display: flex; justify-content: space-between; padding: 6px 0; border-bottom: 1px solid #f3f4f6; font-size: 15px; }}
  iframe {{ width: 100%; height: 220px; border: 0; border-radius: 12px; margin-top: 10px; background: #e5e7eb; }}
  details {{ background: #fff; border-radius: 12px; padding: 14px 16px; margin-bottom: 10px; box-shadow: 0 3px 10px rgba(0,0,0,.04); }}
  summary {{ font-weight: 700; cursor: pointer; }}
  details p {{ margin-top: 8px; color: #4b5563; font-size: 15px; }}
  footer {{ text-align: center; font-size: 12.5px; color: #9ca3af; padding: 36px 16px 20px; }}
  .bar {{ position: fixed; left: 0; right: 0; bottom: 0; z-index: 30; display: grid; grid-template-columns: 1.3fr 1fr 1fr; background: #fff; box-shadow: 0 -4px 16px rgba(0,0,0,.1); }}
  .bar a {{ text-align: center; text-decoration: none; padding: 12px 4px; font-size: 13px; font-weight: 700; color: #374151; }}
  .bar a.utama {{ background: #22c55e; color: #fff; }}
  .bar a span {{ display: block; font-size: 20px; line-height: 1.1; }}
  @media (max-width: 680px) {{ .info {{ grid-template-columns: 1fr; }} .hero {{ min-height: 560px; }} }}
</style>
</head>
<body>
<div class="contoh"><span class="jenama">{LOGO} Laman Kedai</span><span class="amaran">Contoh reka bentuk · bukan laman rasmi</span></div>
<nav><div class="logo">{nama}</div><a class="btn-kecil" href="#menu">Lihat Menu</a></nav>

<header class="hero">
  <div class="hero-isi">
    <div class="lencana"><span class="bintang">★★★★★</span> {e(r["rating"])} · {ulasan} ulasan Google</div>
    <h1>{nama}</h1>
    <p class="slogan">{e(slogan)}</p>
    <p class="jenis">{e(jenis)} · {kawasan}</p>
    <div class="cta">
      <a class="btn wa" href="#" aria-disabled="true">💬 Pesan di WhatsApp</a>
      <a class="btn alt" href="{e(r["pautan_maps"])}" target="_blank" rel="noopener">📍 Arah ke kedai</a>
    </div>
    <div class="status"><i></i> Buka hari ini · waktu sebenar akan dipaparkan</div>
  </div>
</header>

<div class="jalur">
  <div><b>{e(r["rating"])}★</b><span>rating Google</span></div>
  <div><b>{ulasan}</b><span>ulasan pelanggan</span></div>
  <div><b>{kawasan.split()[-1] if kawasan else "Lokal"}</b><span>lokasi</span></div>
</div>

<section id="menu">
  <h2>Menu Terlaris</h2>
  <p class="sub">Hidangan yang paling kerap dipesan pelanggan.</p>
  <div class="grid">{kad_menu}
  </div>
  <p class="nota">Nama, harga dan gambar ialah contoh. Menu sebenar anda (dengan harga) akan dimasukkan di sini.</p>
</section>

<section>
  <div class="ulasan">
    <div class="besar">{e(r["rating"])}</div>
    <div class="bintang">★★★★★</div>
    <div>daripada {ulasan} ulasan di Google</div>
    <div class="petikan">
      <div>“Ulasan pilihan pelanggan anda akan dipaparkan di sini.”</div>
      <div>“Ulasan kedua: contohnya tentang rasa, harga atau layanan.”</div>
    </div>
  </div>
</section>

<section>
  <div class="katering">
    <div><h3>🎉 Tempahan kenduri, majlis & pejabat</h3><p>Pakej mengikut bajet, boleh hantar ke lokasi anda.</p></div>
    <a class="btn" href="#" aria-disabled="true">Minta sebut harga</a>
  </div>
</section>

<section>
  <h2>Waktu & Lokasi</h2>
  <div class="info">
    <div class="kotak jadual">
      <div><span>Isnin – Jumaat</span><b>— : —</b></div>
      <div><span>Sabtu – Ahad</span><b>— : —</b></div>
      <div><span>Cuti umum</span><b>Sila semak</b></div>
      <p class="nota">Waktu sebenar akan diisi oleh pemilik.</p>
    </div>
    <div class="kotak">
      <b>{e(r["alamat"])}</b>
      <iframe loading="lazy" src="{e(peta)}" title="Peta lokasi"></iframe>
    </div>
  </div>
</section>

<section>
  <h2>Soalan Lazim</h2>
  <details open><summary>Ada tempat letak kereta?</summary><p>Jawapan ringkas tentang parkir berhampiran kedai.</p></details>
  <details><summary>Boleh pesan bungkus atau penghantaran?</summary><p>Ya, pesan melalui WhatsApp atau platform penghantaran pilihan anda.</p></details>
  <details><summary>Boleh tempah meja untuk kumpulan besar?</summary><p>Hubungi kami di WhatsApp untuk tempahan.</p></details>
</section>

<footer>{kredit_html}<br><span class="dibina">{LOGO} Templat dijana oleh <b>Laman Kedai</b></span><br><br>Rating dan alamat: sumber Google. Contoh ini akan dipadam jika pemilik tidak berminat.</footer>

<div class="bar">
  <a class="utama" href="#" aria-disabled="true"><span>💬</span>WhatsApp</a>
  <a href="#" aria-disabled="true"><span>📞</span>Telefon</a>
  <a href="{e(r["pautan_maps"])}" target="_blank" rel="noopener"><span>📍</span>Arah</a>
</div>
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
    hasil, dipakai = [], {tuple(v)[0] for v in HERO_KHAS.values()}
    for n in a.nombor:
        r = baris[n - 1]
        hero = HERO_KHAS.get(r["place_id"])
        if not hero:
            calon = [GAMBAR[g] for _, g in profil_untuk(r["nama"])[2]] + list(GAMBAR.values())
            hero = next((c for c in calon if c[0] not in dipakai), calon[0])
            dipakai.add(hero[0])
        laluan = a.keluar / f"{n:02d}-{slug(r['nama'])}.html"
        laluan.write_text(bina_html(r, tuple(hero)), encoding="utf-8")
        hasil.append(laluan)
        print(laluan)
    from log_agent import catat
    catat("Pembina", f"Bina {len(hasil)} mockup website", ", ".join(p.stem for p in hasil[:5]) + (" ..." if len(hasil) > 5 else ""), a.keluar)
    return hasil


if __name__ == "__main__":
    main()
