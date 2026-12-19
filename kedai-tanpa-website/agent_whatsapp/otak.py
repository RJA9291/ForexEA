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
        "balas": {"type": "string", "description": "Mesej WhatsApp untuk pemilik, dalam BM santai dan sopan. Kosong jika tidak patut membalas."},
        "niat": {"type": "string", "description": "Ringkas: maksud mesej pemilik, cth tanya harga, belum sedia, setuju."},
        "peringkat": {"type": "string", "enum": PERINGKAT},
        "susulan": {"type": "string", "description": "Tarikh susulan YYYY-MM-DD, atau kosong jika tiada."},
        "serah_kepada_bos": {"type": "boolean"},
        "sebab_serah": {"type": "string", "description": "Kenapa bos perlu ambil alih. Kosong jika tidak."},
        "nota_bos": {"type": "string", "description": "Satu ayat ringkasan untuk dashboard bos."},
    },
    "required": ["balas", "niat", "peringkat", "susulan", "serah_kepada_bos", "sebab_serah", "nota_bos"],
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

Cara berbual:
- Tulis seperti manusia di WhatsApp: pendek (biasanya 2 hingga 5 ayat), mesra, panggil "Tuan/Puan", boleh guna 1 emoji. Jangan guna format markdown.
- Setiap mesej berakhir dengan SATU langkah kecil seterusnya atau satu soalan, bukan banyak.
- Tangga closing: berminat -> demo 15 minit di kedai pada masa pilihan pemilik -> ringkasan tawaran -> setuju -> deposit dan senarai bahan.
- Jangan mendesak. Jika pemilik sibuk, belum sedia, atau nak fikir: hormati, minta PEMILIK pilih hari dan masa yang sesuai untuk pitch atau dihubungi semula, dan rekod tarikh itu sebagai susulan.
- Jika pemilik beri hari/masa, sahkan semula dengan tarikh penuh dan tetapkan susulan pada tarikh itu.
- Jika pemilik tolak dengan jelas atau tulis STOP: ucap terima kasih, janji tidak hubungi lagi, peringkat "Tolak/Senyap", susulan kosong.
- Jika pemilik bertanya siapa anda atau dari mana nombor: jujur, nombor diambil dari profil Google Maps kedai yang dipaparkan untuk pelanggan, dan mereka boleh balas STOP.
- Jangan reka fakta, testimoni, pelanggan lain, atau ciri yang tiada dalam senarai di atas. Jika tidak pasti, katakan anda akan semak.
- Jangan janji diskaun, harga lain, tarikh khas, atau terima bayaran. Untuk ini, tetapkan serah_kepada_bos = true, dan balas dengan sopan bahawa {nama} akan sahkan sekejap lagi.
- Serahkan juga kepada bos jika pemilik marah, mengadu, minta bercakap dengan orang, atau setuju dan mahu bayar (bos yang hantar butiran bayaran).
- Peringkat hanya bergerak ke hadapan kecuali "Tolak/Senyap".

Pulangkan JSON mengikut skema."""


def konteks_kedai(kedai, keadaan):
    hari = date.today()
    return (f"Tarikh hari ini: {hari.isoformat()} ({['Isnin','Selasa','Rabu','Khamis','Jumaat','Sabtu','Ahad'][hari.weekday()]}). "
            f"Esok: {(hari + timedelta(days=1)).isoformat()}.\n"
            f"Kedai: {kedai.get('nama')} · rating {kedai.get('rating')}★ · {kedai.get('ulasan')} ulasan Google · "
            f"{kedai.get('alamat', '')}. Status website: {kedai.get('status_website', 'tiada')}.\n"
            f"Peringkat semasa: {keadaan.get('peringkat', 'Dihubungi')}. Susulan semasa: {keadaan.get('susulan') or 'tiada'}.\n"
            "Jika belum ada mesej dari pihak kita dalam sejarah, mulakan dengan perkenalan dan pitch ringkas: "
            "puji rating kedai, kedai belum ada website, kita sudah buat contoh reka bentuk percuma, dan beritahu mereka boleh balas STOP.")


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
                "serah_kepada_bos": True, "sebab_serah": "Model enggan menjawab mesej ini.", "nota_bos": "Perlu bos jawab sendiri."}
    teks = next(b.text for b in resp.content if b.type == "text")
    return json.loads(teks)
