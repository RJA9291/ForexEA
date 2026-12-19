"""Cuba Agent Jualan dalam terminal, tanpa WhatsApp (guna otak sebenar, perlukan kelayakan Claude).

Anda berlakon sebagai pemilik. Taip mesej, agent membalas. Taip 'keluar' untuk berhenti.

    python agent_whatsapp/cuba_chat.py data/2026-12-19_bangi-kedai-makan-20.csv --nombor 11
"""

import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from agent_whatsapp.otak import fikir  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("csv", type=Path)
    ap.add_argument("--nombor", type=int, required=True)
    a = ap.parse_args(argv)
    with open(a.csv, encoding="utf-8-sig") as f:
        r = list(csv.DictReader(f))[a.nombor - 1]
    kedai = {"nama": r["nama"], "rating": r["rating"], "ulasan": r["bil_ulasan"], "alamat": r["alamat"], "status_website": r["status_website"]}
    keadaan, sejarah = {"peringkat": "Dihubungi", "susulan": ""}, []
    print(f"Anda pemilik {kedai['nama']}. Mulakan dengan 'hi'.\n")
    while True:
        teks = input("Pemilik > ").strip()
        if teks.lower() in ("keluar", "exit", "quit"):
            break
        if not teks:
            continue
        sejarah.append({"role": "user", "content": teks})
        h = fikir(sejarah, kedai, keadaan)
        keadaan.update(peringkat=h["peringkat"], susulan=h["susulan"])
        if h["balas"]:
            sejarah.append({"role": "assistant", "content": h["balas"]})
            print(f"\nAgent > {h['balas']}\n")
        print(f"   [{h['niat']} · peringkat {h['peringkat']} · susulan {h['susulan'] or '-'}"
              f"{' · ⚠️ SERAH KEPADA BOS: ' + h['sebab_serah'] if h['serah_kepada_bos'] else ''}]\n")


if __name__ == "__main__":
    main()
