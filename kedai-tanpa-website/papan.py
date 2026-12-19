"""Jana data/papan.html: satu halaman untuk lihat semua kedai, mockup dan draf mesej.

Contoh:
    python papan.py data/2026-12-19_bangi-kedai-makan-20.csv --nama "Rahman"
"""

import argparse
import csv
import html
from pathlib import Path
from urllib.parse import quote

from draf_mesej import nombor_wa, teks_mesej


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("csv", type=Path)
    ap.add_argument("--nama", default="[NAMA ANDA]")
    ap.add_argument("--syarikat", default="Laman Kedai")
    a = ap.parse_args(argv)

    data_dir = Path(__file__).parent / "data"
    with open(a.csv, encoding="utf-8-sig") as f:
        baris = list(csv.DictReader(f))

    e = html.escape
    kad = []
    for n, r in enumerate(baris, 1):
        mock = data_dir / "mockup"
        png = next(iter(sorted(mock.glob(f"{n:02d}-*-depan.png"))), None) or next(iter(sorted(mock.glob(f"{n:02d}-*.png"))), None)
        html_mock = next(iter(sorted(mock.glob(f"{n:02d}-*.html"))), None)
        teks = teks_mesej(r, a.nama, a.syarikat)
        intl, mudah_alih = nombor_wa(r["telefon"])
        if intl and mudah_alih:
            butang = f'<a class="wa" href="https://wa.me/{intl}?text={quote(teks)}" target="_blank">Buka WhatsApp</a>'
        else:
            butang = '<span class="tetap">Talian tetap: telefon atau datang ke kedai</span>'
        gambar = (f'<a href="mockup/{png.name}" target="_blank"><img src="mockup/{png.name}" loading="lazy"></a>'
                  if png else '<div class="tiada">Tiada mockup</div>')
        lihat = f'<a href="mockup/{html_mock.name}" target="_blank">Buka mockup</a> · ' if html_mock else ""
        kad.append(f"""
<article>
  {gambar}
  <div class="isi">
    <h2>{n}. {e(r['nama'])}</h2>
    <p class="meta">★ {e(r['rating'])} · {int(r['bil_ulasan']):,} ulasan · {e(r['status_website'])} · {e(r['telefon'])}</p>
    <p class="meta">Status: <b>{e(r['status_jualan'])}</b></p>
    <p>{lihat}<a href="{e(r['pautan_maps'])}" target="_blank">Google Maps</a> ·
       <a href="https://www.google.com/search?q={quote(r['nama'] + ' Bangi website')}" target="_blank">Semak di Google</a></p>
    <pre>{e(teks)}</pre>
    {butang}
  </div>
</article>""")

    keluar = data_dir / "papan.html"
    keluar.write_text(f"""<!DOCTYPE html>
<html lang="ms"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex"><title>Papan Laman Kedai</title>
<style>
body {{ font-family: system-ui, "Segoe UI", sans-serif; background: #f4f1ec; margin: 0; color: #222; }}
header {{ background: #1f3b2c; color: #fff; padding: 20px 24px; }}
header p {{ margin: 4px 0 0; opacity: .8; font-size: 14px; }}
main {{ max-width: 1100px; margin: 0 auto; padding: 20px; display: grid; gap: 18px; }}
article {{ display: grid; grid-template-columns: 200px 1fr; gap: 18px; background: #fff; border-radius: 14px; padding: 16px; box-shadow: 0 2px 10px rgba(0,0,0,.06); }}
article img {{ width: 200px; height: 360px; object-fit: cover; object-position: top; border-radius: 10px; border: 1px solid #ddd; }}
h2 {{ margin: 0 0 6px; font-size: 20px; }}
.meta {{ margin: 2px 0; color: #555; font-size: 14px; }}
pre {{ white-space: pre-wrap; background: #f7f7f7; border-radius: 8px; padding: 12px; font-family: inherit; font-size: 14px; }}
.wa {{ display: inline-block; background: #25d366; color: #fff; padding: 10px 18px; border-radius: 8px; text-decoration: none; font-weight: 700; }}
.tetap {{ color: #b35c00; font-weight: 600; }}
a {{ color: #1f6f43; }}
@media (max-width: 700px) {{ article {{ grid-template-columns: 1fr; }} article img {{ width: 100%; height: 300px; }} }}
</style></head><body>
<header><h1>Laman Kedai: {len(baris)} kedai</h1>
<p>Tiada mesej dihantar dari halaman ini. Butang WhatsApp hanya membuka draf; anda yang tekan hantar. Kemas kini status dalam CSV.</p></header>
<main>{''.join(kad)}</main></body></html>""", encoding="utf-8")
    print(keluar)
    from log_agent import catat
    catat("Jualan", "Kemas kini papan jualan", f"{len(baris)} kedai", keluar)


if __name__ == "__main__":
    main()
