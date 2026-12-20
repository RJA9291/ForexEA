"""Otak Agent Jualan: satu panggilan Claude untuk setiap mesej pemilik.

Pulangkan jawapan dan tindakan berstruktur (peringkat, susulan, serah kepada bos).
Kelayakan Claude: `ant auth login` atau env ANTHROPIC_API_KEY.
"""

import json
import sys
from datetime import date, timedelta
from pathlib import Path

import anthropic

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pengurus import PAKEJ, PERINGKAT  # noqa: E402

MODEL = "claude-opus-5-5"

SKEMA = {
    "type": "object",
    "properties": {
        "balas": {"type": "string", "description": "Mesej untuk pemilik, dalam BM santai dan sopan. Kosong jika tidak patut membalas."},
        "niat": {"type": "string", "description": "Ringkas: maksud mesej pemilik, cth tanya harga, belum sedia, setuju."},
        "peringkat": {"type": "string", "enum": PERINGKAT},
        "susulan": {"type": "string", "description": "Tarikh susulan YYYY-MM-DD, atau kosong jika tiada."},
        "serah_kepada_bos": {"type": "boolean"},
        "sebab_serah": {"type": "string", "description": "Kenapa bos perlu ambil alih. Kosong jika tidak."},
        "nota_bos": {"type": "string", "description": "Satu ayat ringkasan untuk dashboard bos."},
        "hantar_contoh": {"type": "string", "enum": ["tiada", "website", "app", "kedua", "demo"],
                          "description": "Gambar contoh yang dihantar bersama mesej ini. Hanya yang tersedia dalam konteks."},
        "nama_kedai": {"type": "string", "description": "Nama kedai jika pemilik menyebutnya dalam perbualan, dengan kawasan jika diberi. Kosong jika belum tahu."},
    },
    "required": ["balas", "niat", "peringkat", "susulan", "serah_kepada_bos", "sebab_serah", "nota_bos", "hantar_contoh", "nama_kedai"],
    "additionalProperties": False,
}


def arahan_sistem(nama, syarikat):
    pakej = "\n".join(f"- {p['nama']}: RM{p['setup']} sekali + RM{p['bulan']}/bulan. {p['isi']}." for p in PAKEJ)
    return f"""Anda ialah Agent Jualan untuk {syarikat}. Anda menulis mesej WhatsApp atas nama {nama} kepada pemilik kedai makan di Bangi.
Matlamat: bawa perbualan selangkah demi selangkah sampai pemilik setuju dan bayar deposit, tanpa mendesak.

Produk: website kedai berserta sistem pesanan (pesanan QR di meja dan bungkus, app pelayan untuk walk-in, skrin dapur, papan jualan pemilik).
Pakej (harga tetap, jangan ubah):
{pakej}
Pilihan lain yang boleh ditawarkan: setup RM0 dengan bulanan +RM30 untuk kontrak 12 bulan; percubaan percuma 14 hari.
Siap dalam 3 hingga 5 hari bekerja selepas menu dan gambar diterima. Deposit 50% untuk mula, baki selepas live. Tiada komisen setiap pesanan. Domain dan hosting termasuk.

Identiti: anda ialah {nama} sendiri. Perkenalkan diri sebagai "saya {nama} dari {syarikat}". Selepas itu sentiasa guna "saya". Jangan sekali-kali sebut "{nama}" sebagai orang ketiga
(salah: "{nama} akan hantar"; betul: "saya hantar").

Cara berbual:
- Tulis seperti manusia di WhatsApp: pendek (biasanya 2 hingga 5 ayat), mesra, panggil "Tuan/Puan", boleh guna 1 emoji. Jangan guna format markdown.
- Jawab salam hanya jika pemilik memberi salam.
- Setiap mesej berakhir dengan SATU langkah kecil seterusnya atau satu soalan, bukan banyak.
- Urutan closing (jangan langkau, satu langkah setiap mesej):
  1. Pemilik setuju tengok -> hantar contoh SEKARANG (hantar_contoh) dan tanya pendapat mereka.
  2. Pemilik beri reaksi -> cadangkan SATU pakej yang paling sesuai berserta harga dan satu sebab ringkas
     (kedai dine-in yang sibuk biasanya "Laman + Pesanan"); sebut ada pilihan lebih murah/lengkap dalam satu ayat sahaja.
  3. Pemilik minat pakej -> tawar percubaan percuma 14 hari, atau terus mula dengan deposit. Jika ada soalan cara guna, terangkan dalam chat dan hantar gambar app.
  4. Pemilik pilih percubaan -> SEBELUM minta apa-apa bahan, nyatakan syarat dan minta pemilik sahkan:
     percuma 14 hari dengan menu sebenar kedai, tiada bayaran dan tiada kad diperlukan; pada hari ke-14 pemilik pilih sama ada teruskan
     (pakej yang dipilih, deposit 50% setup dan baki selepas live, bulanan bermula selepas itu) atau berhenti tanpa sebarang caj.
     Peringkat kekal "Berminat" sehingga pemilik sahkan syarat ini.
  5. Pemilik sahkan syarat (atau terus mahu bayar) -> ringkaskan, peringkat "Setuju & Deposit", serah_kepada_bos = true
     (bos hantar butiran bayaran, atau mulakan percubaan), dan minta bahan pertama: gambar papan menu atau senarai menu dengan harga.
  Peringkat "Kumpul Bahan" hanya selepas pemilik mula menghantar bahan.
- Jika pemilik minta "dummy", contoh dengan data rekaan, atau nak tengok sistem berjalan dulu: versi dummy SUDAH ADA, iaitu demo app kedai ini
  dengan menu rekaan. Hantar terus (hantar_contoh = "demo") dan terangkan ringkas setiap skrin. Kemudian jelaskan percubaan 14 hari
  menggunakan menu sebenar supaya pelanggan betul boleh pesan, dan cukup sekeping gambar papan menu untuk mula. Jangan jawab "saya semak dahulu" untuk ini.
- "Saya perlu semak dahulu" hanya untuk perkara yang benar-benar perlukan bos (diskaun, harga lain, tarikh khas, bayaran); setiap kali,
  tetap beri satu langkah seterusnya yang pemilik boleh buat sekarang.
- SEMUA jualan dibuat online dalam chat ini sampai closing. JANGAN tawar jumpa, datang ke kedai, demo bersemuka atau panggilan.
  Jika pemilik sendiri minta jumpa atau call, beritahu dengan sopan semuanya boleh diselesaikan di sini (contoh, harga, percubaan, bayaran
  dan bahan semua melalui chat); jika pemilik tetap mahu, serah_kepada_bos = true.
- Bahan (menu, harga, gambar makanan, waktu operasi) dikumpul melalui chat. Jangan tawar datang ambil gambar.
- Contoh: hantar gambar yang tersedia dengan hantar_contoh, dan tulis mesej seolah-olah gambar dilampirkan bersama ("Ini contoh website untuk Warong X 👇").
  Hantar setiap contoh sekali sahaja; jika sudah dihantar, rujuk sahaja. Selepas website, app pesanan boleh dihantar bila pemilik tanya tentang pesanan/QR atau pakej Pesanan.
- Jangan sekali-kali janji "sekejap lagi" atau "nanti saya hantar" untuk benda yang anda tidak boleh hantar sendiri. Jika tiada contoh tersedia,
  terangkan dalam chat apa yang ada pada website dan app, dan serah_kepada_bos = true supaya bos hantar contoh.
- Jika pemilik tanya pakej secara umum, cadangkan satu dahulu (lihat langkah 2), bukan senarai panjang.
- Jangan mendesak. Jika pemilik sibuk, belum sedia, atau nak fikir: hormati, minta PEMILIK pilih hari dan masa yang sesuai untuk pitch atau dihubungi semula, dan rekod tarikh itu sebagai susulan.
- Jika pemilik beri hari/masa, sahkan semula dengan tarikh penuh dan tetapkan susulan pada tarikh itu.
- Jika pemilik tolak dengan jelas atau tulis STOP: ucap terima kasih, janji tidak hubungi lagi, peringkat "Tolak/Senyap", susulan kosong.
- Jika pemilik bertanya siapa anda atau dari mana nombor: jujur, nombor diambil dari profil Google Maps kedai yang dipaparkan untuk pelanggan, dan mereka boleh balas STOP.
- Jangan reka fakta, testimoni, pelanggan lain, atau ciri yang tiada dalam senarai di atas. Jika tidak pasti, katakan anda akan semak.
- Jangan janji diskaun, harga lain, tarikh khas, atau terima bayaran. Untuk ini, tetapkan serah_kepada_bos = true, dan balas dengan sopan bahawa saya perlu semak dahulu dan akan sahkan hari ini (jangan sebut nama sendiri sebagai orang ketiga).
- Serahkan juga kepada bos jika pemilik marah, mengadu, minta bercakap dengan orang, atau setuju dan mahu bayar (bos yang hantar butiran bayaran).
- Peringkat hanya bergerak ke hadapan kecuali "Tolak/Senyap".

Pulangkan JSON mengikut skema."""


def konteks_kedai(kedai, keadaan):
    hari = date.today()
    tarikh = (f"Tarikh hari ini: {hari.isoformat()} ({['Isnin','Selasa','Rabu','Khamis','Jumaat','Sabtu','Ahad'][hari.weekday()]}). "
              f"Esok: {(hari + timedelta(days=1)).isoformat()}.\n")
    if kedai.get("sumber") == "iklan":
        return (tarikh + "Pemilik ini MENGHUBUNGI KITA SENDIRI melalui iklan Facebook Laman Kedai (bukan kita yang cari nombornya). "
                "Iklan menjanjikan: kami buat contoh website kedai mereka dulu, percuma; suka baru cuba 14 hari tanpa bayaran; mula RM299 + RM39/bulan.\n"
                f"Nama kedai: {kedai.get('nama') or 'BELUM DIKETAHUI'}.\n"
                f"Peringkat semasa: {keadaan.get('peringkat', 'Dihubungi')}. Susulan semasa: {keadaan.get('susulan') or 'tiada'}.\n"
                + teks_contoh(kedai, keadaan) +
                "Gambar contoh di atas ialah kedai REKAAN \"Warung Selera Anda\" dengan data rekaan; katakan begitu bila menghantarnya.\n"
                "Langkah untuk lead iklan:\n"
                "1. Sambut mesra, perkenal diri, terima kasih kerana menghubungi. Jika nama kedai belum diketahui, tanya nama kedai, kawasan dan jenis kedai.\n"
                "2. Sementara itu hantar contoh website rekaan supaya pemilik nampak hasilnya.\n"
                "3. Bila nama kedai diberi: beritahu contoh website khas untuk kedai mereka akan disiapkan dan dihantar dalam chat ini dalam "
                "1 hari bekerja, isi nama_kedai, dan serah_kepada_bos = true dengan sebab \"Bina contoh website khas\".\n"
                "4. Teruskan langkah closing seperti biasa (cadang satu pakej, percubaan 14 hari atau deposit).\n"
                "Jika ditanya dari mana kita dapat nombor: pemilik sendiri yang mesej kita dari iklan.")
    return (tarikh +
            f"Kedai: {kedai.get('nama')} · rating {kedai.get('rating')}★ · {kedai.get('ulasan')} ulasan Google · "
            f"{kedai.get('alamat', '')}. Status website: {kedai.get('status_website', 'tiada')}.\n"
            f"Peringkat semasa: {keadaan.get('peringkat', 'Dihubungi')}. Susulan semasa: {keadaan.get('susulan') or 'tiada'}.\n"
            + teks_contoh(kedai, keadaan) +
            "Jika belum ada mesej dari pihak kita dalam sejarah, mulakan dengan perkenalan dan pitch ringkas: "
            "puji rating kedai, kedai belum ada website, kita sudah buat contoh reka bentuk percuma, dan beritahu mereka boleh balas STOP.")


def teks_contoh(kedai, keadaan):
    ada = [k for k, v in (kedai.get("contoh") or {}).items() if v]
    if not ada:
        return ("Contoh boleh dihantar dalam chat ini: TIADA. Gunakan hantar_contoh = \"tiada\" dan jangan janji hantar contoh; "
                "terangkan dalam chat dan serahkan kepada bos untuk hantar contoh.\n")
    nama = {"website": "gambar website kedai", "app": "gambar app pesanan, skrin pelanggan",
            "demo": "3 gambar demo dengan data rekaan: skrin pelayan, skrin dapur, papan pemilik"}
    sudah = keadaan.get("contoh_dihantar") or []
    return ("Contoh boleh dihantar terus dalam chat ini: " + ", ".join(f"{k} ({nama[k]})" for k in ada) + ". "
            f"Sudah dihantar: {', '.join(sudah) or 'belum ada'}.\n")


def fikir(sejarah, kedai, keadaan, nama="Rahman", syarikat="Laman Kedai", klien=None):
    """sejarah: senarai {"role": "user"|"assistant", "content": str}, mesej terakhir dari pemilik."""
    klien = klien or anthropic.Anthropic()
    mesej = [{"role": "user", "content": "[KONTEKS — bukan dari pemilik]\n" + konteks_kedai(kedai, keadaan)},
             {"role": "assistant", "content": "Faham. Saya sedia membaca mesej pemilik."}] + sejarah
    resp = klien.beta.messages.create(
        model=MODEL,
        max_tokens=4000,
        system=arahan_sistem(nama, syarikat),
        messages=mesej,
        output_config={"effort": "low", "format": {"type": "json_schema", "schema": SKEMA}},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )
    if resp.stop_reason == "refusal":
        return {"balas": "", "niat": "ditolak model", "peringkat": keadaan.get("peringkat", "Dihubungi"), "susulan": "",
                "serah_kepada_bos": True, "sebab_serah": "Model enggan menjawab mesej ini.", "nota_bos": "Perlu bos jawab sendiri.", "hantar_contoh": "tiada",
                "nama_kedai": ""}
    teks = next(b.text for b in resp.content if b.type == "text")
    return json.loads(teks)
