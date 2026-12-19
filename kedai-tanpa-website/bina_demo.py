"""Jana demo app (website pesanan + pelayan + dapur + pemilik) untuk satu kedai dalam CSV.

Contoh:
    python bina_demo.py data/2026-12-19_bangi-kedai-makan-20.csv --nombor 11
"""

import argparse
import csv
import json
import re
from pathlib import Path

AKAR = Path(__file__).parent


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("csv", type=Path)
    ap.add_argument("--nombor", type=int, required=True)
    ap.add_argument("--meja", type=int, default=12)
    a = ap.parse_args(argv)
    with open(a.csv, encoding="utf-8-sig") as f:
        r = list(csv.DictReader(f))[a.nombor - 1]
    kedai = {"nama": r["nama"], "rating": r["rating"], "ulasan": f"{int(r['bil_ulasan']):,}", "meja": a.meja}
    templat = (AKAR / "demo_app" / "app.html").read_text(encoding="utf-8")
    html = re.sub(r"/\*KEDAI\*/.*?/\*END\*/", lambda _: "/*KEDAI*/" + json.dumps(kedai, ensure_ascii=False) + "/*END*/",
                  templat, count=1, flags=re.S)
    keluar = AKAR / "data" / "demo" / f"{a.nombor:02d}-demo-app.html"
    keluar.parent.mkdir(parents=True, exist_ok=True)
    keluar.write_text(html, encoding="utf-8")
    print(keluar)
    from log_agent import catat
    catat("Pembina", f"Bina demo app: {r['nama']}", f"{a.meja} meja, 4 paparan (pelanggan/pelayan/dapur/pemilik)", keluar)


if __name__ == "__main__":
    main()
