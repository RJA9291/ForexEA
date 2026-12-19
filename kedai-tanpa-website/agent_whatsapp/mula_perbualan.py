"""Daftar satu nombor ujian sebagai "pemilik" sebuah kedai dari CSV.

Selepas ini, bila nombor itu mesej nombor WhatsApp agent, agent tahu kedai mana yang dibincangkan
dan akan mulakan dengan pitch. Pilihan --templat menghantar templat "hello_world" terlebih dahulu
(templat sahaja dibenarkan di luar tetingkap 24 jam).

    python agent_whatsapp/mula_perbualan.py data/2026-12-19_bangi-kedai-makan-20.csv --nombor 11 --ke 60123456789
"""

import argparse
import csv
import json
import os
import sys
import urllib.request
from pathlib import Path

AKAR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AKAR))
from agent_whatsapp.pelayan import baca_perbualan, nombor_dibenarkan, simpan_perbualan  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("csv", type=Path)
    ap.add_argument("--nombor", type=int, required=True, help="Baris kedai dalam CSV")
    ap.add_argument("--ke", required=True, help="Nombor ujian anda, format 601xxxxxxxx")
    ap.add_argument("--templat", action="store_true", help="Hantar templat hello_world dahulu")
    ap.add_argument("--set-semula", action="store_true", help="Padam sejarah perbualan lama nombor ini")
    a = ap.parse_args(argv)
    ke = a.ke.lstrip("+").replace("-", "").replace(" ", "")
    if ke not in nombor_dibenarkan():
        sys.exit(f"{ke} tiada dalam WA_NOMBOR_DIBENARKAN. Agent hanya untuk nombor ujian yang dibenarkan.")
    with open(a.csv, encoding="utf-8-sig") as f:
        r = list(csv.DictReader(f))[a.nombor - 1]
    p = baca_perbualan(ke)
    if a.set_semula:
        p.update(sejarah=[], berhenti=False, diproses=[], keadaan={"peringkat": "Dihubungi", "susulan": ""})
    p["kedai"] = {"nama": r["nama"], "rating": r["rating"], "ulasan": r["bil_ulasan"], "alamat": r["alamat"],
                  "status_website": r["status_website"]}
    simpan_perbualan(p)
    print(f"{ke} kini berlakon sebagai pemilik {r['nama']}.")
    if a.templat:
        versi = os.environ.get("WA_GRAPH_VERSI", "v23.0")
        url = f"https://graph.facebook.com/{versi}/{os.environ['WA_PHONE_NUMBER_ID']}/messages"
        badan = json.dumps({"messaging_product": "whatsapp", "to": ke, "type": "template",
                            "template": {"name": "hello_world", "language": {"code": "en_US"}}}).encode()
        req = urllib.request.Request(url, data=badan, method="POST", headers={
            "Authorization": f"Bearer {os.environ['WA_TOKEN']}", "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            print("Templat dihantar:", resp.status)
    print("Sekarang hantar apa-apa mesej (cth 'hi') dari telefon anda ke nombor agent. Agent akan mula pitch.")


if __name__ == "__main__":
    main()
