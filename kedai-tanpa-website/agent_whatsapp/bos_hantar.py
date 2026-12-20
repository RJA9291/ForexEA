"""Bos hantar mesej atau gambar sendiri kepada pemilik melalui nombor Cloud API.

Nombor Cloud API tiada app WhatsApp, jadi guna skrip ini untuk perkara yang agent serahkan
kepada bos (contoh website khas, butiran bayaran, jawapan diskaun). Mesej dicatat dalam
sejarah perbualan supaya agent tahu apa yang bos sudah kata.

    python agent_whatsapp/bos_hantar.py 60123456789 --baca
    python agent_whatsapp/bos_hantar.py 60123456789 --teks "Ini contoh website khas untuk kedai Tuan 👇" --gambar data/mockup/21-x-depan.png
    python agent_whatsapp/bos_hantar.py 60123456789 --henti-agent

Hanya dalam 24 jam selepas mesej terakhir pemilik; di luar tempoh itu Meta hanya benarkan templat.
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path

AKAR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AKAR))
from agent_whatsapp.pelayan import KUNCI, baca_perbualan, hantar_gambar_whatsapp, hantar_whatsapp, simpan_perbualan  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("ke", help="Nombor pemilik, format 601xxxxxxxx")
    ap.add_argument("--teks", default="")
    ap.add_argument("--gambar", action="append", default=[], type=Path)
    ap.add_argument("--baca", action="store_true", help="Papar sejarah perbualan")
    ap.add_argument("--henti-agent", action="store_true", help="Agent berhenti membalas nombor ini; bos ambil alih")
    ap.add_argument("--sambung-agent", action="store_true", help="Agent mula membalas semula")
    a = ap.parse_args(argv)
    p = baca_perbualan(a.ke)
    if a.baca:
        print(f"Kedai: {p['kedai'].get('nama') or '-'} · peringkat {p['keadaan'].get('peringkat')}")
        for m in p["sejarah"]:
            siapa = "PEMILIK" if m["role"] == "user" else ("BOS" if m.get("bos") else "AGENT")
            print(f"[{m.get('masa', '')}] {siapa}: {m['content']}")
        return
    for g in a.gambar:
        if not g.is_file():
            sys.exit(f"Tiada fail: {g}")
    if a.teks:
        hantar_whatsapp(a.ke, a.teks)
    for g in a.gambar:
        hantar_gambar_whatsapp(a.ke, g, "")
    with KUNCI:
        p = baca_perbualan(a.ke)
        if a.teks or a.gambar:
            isi = a.teks + (f"\n[Dilampirkan: {', '.join(g.name for g in a.gambar)}]" if a.gambar else "")
            p["sejarah"].append({"role": "assistant", "content": isi.strip(), "masa": datetime.now().isoformat(timespec="seconds"), "bos": True})
        if a.henti_agent:
            p["bos_ambil_alih"] = True
        if a.sambung_agent:
            p["bos_ambil_alih"] = False
        simpan_perbualan(p)
    print("Selesai.")


if __name__ == "__main__":
    main()
