"""Agent Jualan: sediakan draf mesej WhatsApp untuk kedai dalam CSV.

Skrip ini TIDAK menghantar apa-apa. Ia menulis fail Markdown dengan teks mesej
dan pautan wa.me; pengguna buka pautan, lampirkan gambar mockup, dan tekan hantar sendiri.

Contoh:
    python draf_mesej.py data/2026-12-19_bangi-kedai-makan-20.csv --nombor 6 11 --nama "Rahman" --syarikat "Laman Kedai"
"""

import argparse
import csv
import re
from pathlib import Path
from urllib.parse import quote

TAMBAHAN_JENIS = {
    "catering": "Untuk katering, website juga boleh ada borang tempahan kenduri dan senarai pakej, "
                "supaya pelanggan tak perlu tanya satu-satu.",
}


def nombor_wa(telefon):
    """Pulangkan (nombor_antarabangsa, mudah_alih?) untuk nombor Malaysia."""
    d = re.sub(r"\D", "", telefon or "")
    if not d:
        return "", False
    if d.startswith("0"):
        d = "60" + d[1:]
    elif not d.startswith("60"):
        d = "60" + d
    return d, d.startswith("601")


def teks_mesej(r, nama_anda, syarikat):
    nama = r["nama"]
    tambahan = next((t for k, t in TAMBAHAN_JENIS.items() if k in nama.lower()), "")
    baris = [
        f"Salam, Tuan/Puan pemilik {nama}.",
        "",
        f"Saya {nama_anda} dari {syarikat}. Kami bantu kedai makan sekitar Bangi ada website sendiri. "
        f"Saya jumpa kedai Tuan/Puan di Google Maps: {r['rating']}★ dengan "
        f"{int(r['bil_ulasan']):,} ulasan. Tahniah, itu sangat bagus! "
        + ("Saya perasan kedai ini ada Facebook, tapi belum ada website sendiri. Pelanggan "
         "yang tak guna FB susah nak tengok menu dan maklumat kedai."
         if r.get("status_website") == "sosial_sahaja" else
         "Tapi saya perasan kedai ini belum ada website, jadi pelanggan baharu "
         "yang cari di Google cuma nampak maklumat asas."),
        "",
        "Saya ada buat satu contoh reka bentuk ringkas (gambar dilampirkan). Ia cuma contoh "
        "dan tidak disiarkan di mana-mana. Kalau berminat, saya boleh siapkan versi sebenar "
        "dengan menu, gambar dan butang tempahan WhatsApp.",
    ]
    if tambahan:
        baris += ["", tambahan]
    baris += [
        "",
        "Kalau tak berminat, balas STOP dan saya tak akan hubungi lagi. Terima kasih 🙏",
    ]
    return "\n".join(baris)


from pengurus import PAKEJ

SKRIP_BALASAN = """## Skrip balasan (jika mereka balas)

Lebih mudah: tampal balasan pemilik dalam Pembantu balasan di `data/pengurus.html`.

**"Berapa harga?"**
> Ada 3 pakej. """ + " ".join(f"{i}) {p['nama']}: RM{p['setup']} sekali + RM{p['bulan']}/bulan. {p['isi']}."
                            for i, p in enumerate(PAKEJ, 1)) + """ Tiada komisen untuk setiap pesanan, dan domain serta hosting termasuk dalam yuran bulanan. Siap dalam 3 hingga 5 hari bekerja selepas menu dan gambar diterima.

**"Dah ada Facebook / Google Maps, buat apa website?"**
> Betul, FB dan Maps dah bagus. Website menambah satu lagi pintu: menu dan harga boleh dilihat terus tanpa login FB, nampak lebih profesional untuk tempahan katering atau pejabat, dan semua maklumat terkumpul di satu pautan yang boleh diletak di Maps, Instagram dan kad nama.

**"Nanti dulu / fikir dulu."**
> Takpe, tak ada paksaan. Saya simpan contoh ini selama 2 minggu. Bila waktu yang sesuai untuk saya hubungi semula? Tuan/Puan pilih masa, saya ikut.

**"Dapat nombor saya dari mana?"**
> Dari profil Google Maps kedai Tuan/Puan, yang dipaparkan untuk pelanggan. Saya tak simpan untuk tujuan lain, dan boleh padam sekarang jika Tuan/Puan mahu.

Harga di atas ialah cadangan awal, belum dimuktamadkan. Ubah ikut keputusan anda.
"""


def main(argv=None):
    ap = argparse.ArgumentParser(description="Sediakan draf mesej WhatsApp (tidak menghantar).")
    ap.add_argument("csv", type=Path)
    ap.add_argument("--nombor", type=int, nargs="+", required=True)
    ap.add_argument("--nama", default="[NAMA ANDA]", help="Nama anda dalam mesej")
    ap.add_argument("--syarikat", default="Laman Kedai", help="Nama perniagaan (daftar dengan SSM)")
    ap.add_argument("--keluar", type=Path,
                    default=Path(__file__).parent / "data" / "outreach" / "draf_mesej.md")
    a = ap.parse_args(argv)

    with open(a.csv, encoding="utf-8-sig") as f:
        baris = list(csv.DictReader(f))

    bahagian = [
        "# Draf mesej WhatsApp (BELUM DIHANTAR)",
        "",
        "Cara guna: buka pautan WhatsApp, lampirkan gambar mockup kedai itu, baca semula, "
        "kemudian tekan hantar sendiri. Hantar 5 hingga 10 mesej sehari sahaja. Selepas hantar, "
        "kemas kini `status_jualan` dan `tarikh_hubungi` dalam CSV.",
        "",
    ]
    for n in a.nombor:
        r = baris[n - 1]
        intl, mudah_alih = nombor_wa(r["telefon"])
        teks = teks_mesej(r, a.nama, a.syarikat)
        bahagian += [f"## {n}. {r['nama']}", "",
                     f"- Telefon: {r['telefon'] or 'tiada'}"]
        if not intl:
            bahagian.append("- ⚠️ Tiada nombor. Hubungi melalui FB atau datang ke kedai.")
        elif not mudah_alih:
            bahagian.append("- ⚠️ Talian tetap: biasanya tiada WhatsApp. Telefon sahaja, atau "
                            "datang ke kedai dengan gambar mockup.")
        else:
            bahagian.append(f"- WhatsApp: https://wa.me/{intl}?text={quote(teks)}")
        bahagian += [f"- Gambar mockup: `data/mockup/{n:02d}-*-depan.png` (skrin pertama) dan `{n:02d}-*.png` (penuh)", "", "```", teks, "```", ""]
    bahagian.append(SKRIP_BALASAN)

    a.keluar.parent.mkdir(parents=True, exist_ok=True)
    a.keluar.write_text("\n".join(bahagian), encoding="utf-8")
    print(a.keluar)
    from log_agent import catat
    catat("Jualan", f"Sedia {len(a.nombor)} draf WhatsApp", "Menunggu bos semak & tekan hantar", a.keluar)


if __name__ == "__main__":
    main()
