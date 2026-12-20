"""Agent Jualan melalui bot Telegram (saluran ujian sementara WhatsApp belum diluluskan Meta).

Guna otak dan peraturan yang sama dengan agent WhatsApp. Tiada webhook atau terowong:
bot menarik mesej sendiri dari Telegram (long polling).

Bot Telegram boleh dicari sesiapa sahaja, jadi bot hanya melayan chat yang sudah dipasangkan
dengan kod sekali guna yang dipaparkan di terminal semasa bot dihidupkan.

Env (jangan simpan dalam fail):
  TG_BOT_TOKEN        token dari @BotFather
  ANTHROPIC_API_KEY   atau `ant auth login`

    python agent_whatsapp/telegram.py data/2026-12-19_bangi-kedai-makan-20.csv --nombor 11

Dalam Telegram: hantar "/mula KOD" kepada bot, kemudian "hi". "/semula" memulakan semula perbualan.
"""

import argparse
import csv
import json
import os
import secrets
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

AKAR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AKAR))
from agent_whatsapp import pelayan  # noqa: E402

FOLDER = AKAR / "data" / "tg"


def fail_pasangan():
    return FOLDER / "pasangan.json"


def baca_pasangan():
    f = fail_pasangan()
    return set(json.loads(f.read_text(encoding="utf-8"))) if f.exists() else set()


def simpan_pasangan(ids):
    FOLDER.mkdir(parents=True, exist_ok=True)
    fail_pasangan().write_text(json.dumps(sorted(ids)), encoding="utf-8")


def api(kaedah, **param):
    url = f"https://api.telegram.org/bot{os.environ['TG_BOT_TOKEN']}/{kaedah}"
    req = urllib.request.Request(url, data=json.dumps(param).encode(), method="POST",
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=param.get("timeout", 0) + 20) as r:
        return json.loads(r.read())["result"]


def hantar_telegram(chat_id, teks):
    api("sendMessage", chat_id=int(chat_id), text=teks)


def hantar_gambar_telegram(chat_id, laluan, kapsyen=""):
    sempadan = "----lk" + secrets.token_hex(8)
    bahagian = []
    for k, v in (("chat_id", str(chat_id)), ("caption", kapsyen)):
        bahagian.append(f'--{sempadan}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    bahagian.append(f'--{sempadan}\r\nContent-Disposition: form-data; name="photo"; filename="contoh.png"\r\n'
                    "Content-Type: image/png\r\n\r\n".encode() + Path(laluan).read_bytes() + b"\r\n")
    bahagian.append(f"--{sempadan}--\r\n".encode())
    req = urllib.request.Request(f"https://api.telegram.org/bot{os.environ['TG_BOT_TOKEN']}/sendPhoto",
                                 data=b"".join(bahagian), method="POST",
                                 headers={"Content-Type": f"multipart/form-data; boundary={sempadan}"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())["result"]


def kedai_dari_csv(laluan, nombor):
    with open(laluan, encoding="utf-8-sig") as f:
        r = list(csv.DictReader(f))[nombor - 1]
    return {"nama": r["nama"], "rating": r["rating"], "ulasan": r["bil_ulasan"], "alamat": r["alamat"],
            "status_website": r["status_website"], "contoh": cari_contoh(nombor)}


def cari_contoh(nombor):
    data = AKAR / "data"
    web = sorted((data / "mockup").glob(f"{nombor:02d}-*-depan.png")) or sorted((data / "mockup").glob(f"{nombor}-*-depan.png"))
    app = data / "demo" / f"{nombor:02d}-demo-app.png"
    demo = [str(f) for v in ("pelayan", "dapur", "pemilik") if (f := data / "demo" / f"{nombor:02d}-demo-{v}.png").is_file()]
    return {"website": str(web[0]) if web else "", "app": str(app) if app.is_file() else "", "demo": demo}


def set_semula(chat_id, kedai):
    p = pelayan.baca_perbualan(chat_id, FOLDER)
    p.update(kedai=kedai, sejarah=[], berhenti=False, diproses=[], keadaan={"peringkat": "Dihubungi", "susulan": ""})
    pelayan.simpan_perbualan(p, FOLDER)


def urus_kemas_kini(u, kod, kedai, fikir=None, hantar=None, hantar_gambar=None):
    """Satu kemas kini dari Telegram. Pulangkan teks status untuk terminal, atau None jika diabaikan."""
    hantar = hantar or hantar_telegram
    m = u.get("message") or {}
    teks, chat = m.get("text"), m.get("chat") or {}
    if not teks or chat.get("type") != "private":
        return None
    chat_id = str(chat["id"])
    if not chat_id.isdigit():
        return None
    pasangan = baca_pasangan()
    arahan = teks.strip()
    if chat_id not in pasangan:
        if kod and secrets.compare_digest(arahan, f"/mula {kod}"):
            simpan_pasangan(pasangan | {chat_id})
            set_semula(chat_id, kedai)
            hantar(chat_id, f"Disambungkan. Anda kini berlakon sebagai pemilik {kedai['nama']}. "
                            "Hantar \"hi\" untuk mula. /semula untuk mula semula.")
            return f"Chat {chat_id} dipasangkan sebagai pemilik {kedai['nama']}."
        return None
    if arahan in ("/semula", "/mula") or arahan.startswith("/mula "):
        set_semula(chat_id, kedai)
        hantar(chat_id, f"Perbualan dimulakan semula. Anda pemilik {kedai['nama']}. Hantar \"hi\".")
        return f"Chat {chat_id} dimulakan semula."
    try:
        api("sendChatAction", chat_id=int(chat_id), action="typing")
    except Exception:
        pass
    hasil = pelayan.proses_mesej(chat_id, f"tg{m.get('message_id')}", teks, fikir, hantar,
                                 dibenarkan=pasangan, folder=FOLDER, saluran="Telegram",
                                 hantar_gambar=hantar_gambar or hantar_gambar_telegram)
    if not hasil:
        return None
    gambar = f" 🖼️ {hasil.get('hantar_contoh')}" if hasil.get("hantar_contoh", "tiada") != "tiada" else ""
    return f"[{hasil['niat']} · {hasil['peringkat']}]{gambar} {hasil['balas'][:80]}" + ("  ⚠️ PERLU BOS" if hasil["serah_kepada_bos"] else "")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("csv", type=Path)
    ap.add_argument("--nombor", type=int, required=True, help="Baris kedai dalam CSV")
    a = ap.parse_args(argv)
    if not os.environ.get("TG_BOT_TOKEN"):
        sys.exit("Env belum diset: TG_BOT_TOKEN")
    kedai = kedai_dari_csv(a.csv, a.nombor)
    try:
        bot = api("getMe")
    except urllib.error.HTTPError as e:
        sys.exit(f"Token Telegram ditolak ({e.code}). Semak TG_BOT_TOKEN.")
    kod = f"{secrets.randbelow(10**6):06d}"
    print(f"Bot @{bot['username']} hidup. Kedai: {kedai['nama']}.")
    if baca_pasangan():
        for c in baca_pasangan():
            p = pelayan.baca_perbualan(c, FOLDER)
            p["kedai"] = kedai
            pelayan.simpan_perbualan(p, FOLDER)
        print("Chat yang sudah dipasangkan boleh terus berbual (hantar /semula untuk mula dari awal).")
    print(f"Untuk pasangkan chat baharu, hantar kepada bot:  /mula {kod}")
    offset = None
    while True:
        try:
            for u in api("getUpdates", timeout=30, offset=offset, allowed_updates=["message"]):
                offset = u["update_id"] + 1
                try:
                    s = urus_kemas_kini(u, kod, kedai)
                    if s:
                        print(s)
                except Exception as e:
                    print("Ralat memproses mesej:", repr(e)[:200])
                    pelayan.catat("⚠️ Agent Telegram ralat", repr(e)[:200])
        except KeyboardInterrupt:
            print("Berhenti.")
            return
        except Exception as e:
            print("Sambungan Telegram terputus, cuba lagi dalam 5 saat:", type(e).__name__)
            time.sleep(5)


if __name__ == "__main__":
    main()
