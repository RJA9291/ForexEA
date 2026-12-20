"""Pelayan webhook WhatsApp Cloud API untuk Agent Jualan.

Terima mesej pemilik, minta otak cadangkan jawapan, kemudian hantar balasan secara automatik,
tetapi HANYA kepada nombor dalam WA_NOMBOR_DIBENARKAN (mod ujian).

Env (jangan simpan dalam fail):
  WA_TOKEN              token akses dari Meta (API Setup)
  WA_PHONE_NUMBER_ID    "Phone number ID" nombor penghantar
  WA_APP_SECRET         App secret (App settings > Basic), untuk sahkan tandatangan webhook
  WA_VERIFY_TOKEN       teks rahsia pilihan anda, juga diisi di Meta semasa sediakan webhook
  WA_NOMBOR_DIBENARKAN  nombor yang agent boleh balas, cth 60123456789 (asingkan dengan koma)
  WA_GRAPH_VERSI        versi Graph API (default v23.0)
  ANTHROPIC_API_KEY     atau `ant auth login`

    python agent_whatsapp/pelayan.py --port 8787
"""

import argparse
import hashlib
import hmac
import json
import os
import sys
import threading
import urllib.request
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

AKAR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AKAR))
FOLDER = AKAR / "data" / "wa"
KUNCI = threading.Lock()


def nombor_dibenarkan():
    return {n.strip().lstrip("+") for n in os.environ.get("WA_NOMBOR_DIBENARKAN", "").split(",") if n.strip()}


def fail_perbualan(wa_id, folder=None):
    if not wa_id.isdigit():
        raise ValueError("wa_id tidak sah")
    return (folder or FOLDER) / f"{wa_id}.json"


def baca_perbualan(wa_id, folder=None):
    f = fail_perbualan(wa_id, folder)
    if f.exists():
        return json.loads(f.read_text(encoding="utf-8"))
    return {"wa_id": wa_id, "kedai": {}, "keadaan": {"peringkat": "Dihubungi", "susulan": ""}, "sejarah": [], "berhenti": False, "diproses": []}


def simpan_perbualan(p, folder=None):
    (folder or FOLDER).mkdir(parents=True, exist_ok=True)
    fail_perbualan(p["wa_id"], folder).write_text(json.dumps(p, ensure_ascii=False, indent=1), encoding="utf-8")


def tandatangan_sah(badan, kepala, rahsia):
    if not rahsia:
        return False
    jangka = "sha256=" + hmac.new(rahsia.encode(), badan, hashlib.sha256).hexdigest()
    return hmac.compare_digest(jangka, kepala or "")


def hantar_whatsapp(ke, teks):
    versi = os.environ.get("WA_GRAPH_VERSI", "v23.0")
    url = f"https://graph.facebook.com/{versi}/{os.environ['WA_PHONE_NUMBER_ID']}/messages"
    badan = json.dumps({"messaging_product": "whatsapp", "to": ke, "type": "text", "text": {"body": teks}}).encode()
    req = urllib.request.Request(url, data=badan, method="POST", headers={
        "Authorization": f"Bearer {os.environ['WA_TOKEN']}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read())


def catat(tindakan, butiran):
    try:
        from log_agent import catat as c
        c("Jualan", tindakan, butiran, None)
    except Exception as e:
        print("log gagal:", e)


LABEL_CONTOH = {"website": "gambar contoh website", "app": "gambar contoh app pesanan",
                "demo": "gambar demo app dengan data rekaan (skrin pelayan, dapur, papan pemilik)"}
KAPSYEN = {"website": "Contoh website", "app": "Contoh app pesanan", "demo": "Demo (data rekaan)"}


def kandungan(m):
    lampiran = m.get("lampiran") or []
    return m["content"] + (f"\n[Dilampirkan: {', '.join(LABEL_CONTOH.get(x, x) for x in lampiran)}]" if lampiran else "")


def proses_mesej(wa_id, msg_id, teks, fikir=None, hantar=None, dibenarkan=None, folder=None, saluran="WhatsApp",
                 hantar_gambar=None):
    """Satu mesej masuk dari pemilik. Pulangkan keputusan otak (atau None jika diabaikan)."""
    if wa_id not in (nombor_dibenarkan() if dibenarkan is None else dibenarkan):
        print(f"Abaikan {wa_id}: bukan nombor ujian yang dibenarkan.")
        return None
    if fikir is None:
        from agent_whatsapp.otak import fikir
    hantar = hantar or hantar_whatsapp
    with KUNCI:
        p = baca_perbualan(wa_id, folder)
        if msg_id in p["diproses"]:
            return None  # Meta kadang-kadang hantar webhook yang sama dua kali
        p["diproses"] = (p["diproses"] + [msg_id])[-200:]
        p["sejarah"].append({"role": "user", "content": teks, "masa": datetime.now().isoformat(timespec="seconds")})
        if teks.strip().upper() == "STOP":
            p["berhenti"] = True
        simpan_perbualan(p, folder)
        if teks.strip().upper() == "STOP" and any(m.get("selepas_stop") for m in p["sejarah"][:-1]):
            return None  # sudah ucap selamat tinggal; jangan balas STOP berulang
        sejarah = [{"role": m["role"], "content": kandungan(m)} for m in p["sejarah"]]
    hasil = fikir(sejarah, p["kedai"], p["keadaan"])
    with KUNCI:
        p = baca_perbualan(wa_id, folder)
        p["keadaan"]["peringkat"] = hasil["peringkat"]
        p["keadaan"]["susulan"] = hasil["susulan"]
        if hasil["peringkat"] == "Tolak/Senyap":
            p["berhenti"] = True
        lampiran = []
        if hasil["balas"]:
            hantar(wa_id, hasil["balas"])
            pilih = {"website": ["website"], "app": ["app"], "kedua": ["website", "app"], "demo": ["demo"]}.get(hasil.get("hantar_contoh"), [])
            contoh = p["kedai"].get("contoh") or {}
            for k in pilih:
                fail = [f for f in ([contoh[k]] if isinstance(contoh.get(k), str) else contoh.get(k) or []) if f and Path(f).is_file()]
                if hantar_gambar and fail:
                    for f in fail:
                        hantar_gambar(wa_id, f, f"{KAPSYEN[k]}: {p['kedai'].get('nama', '')}")
                    lampiran.append(k)
            if lampiran:
                p["keadaan"]["contoh_dihantar"] = sorted(set(p["keadaan"].get("contoh_dihantar", [])) | set(lampiran))
            p["sejarah"].append({"role": "assistant", "content": hasil["balas"], "masa": datetime.now().isoformat(timespec="seconds"),
                                 "selepas_stop": p["berhenti"], "lampiran": lampiran})
        serah_baru = False
        if hasil["serah_kepada_bos"]:
            akhir = p["keadaan"].get("serah_terakhir")
            serah_baru = (not akhir or p["keadaan"].get("serah_peringkat") != hasil["peringkat"]
                          or (datetime.now() - datetime.fromisoformat(akhir)).total_seconds() > 3600)
            if serah_baru:
                p["keadaan"]["serah_terakhir"] = datetime.now().isoformat(timespec="seconds")
                p["keadaan"]["serah_peringkat"] = hasil["peringkat"]
        simpan_perbualan(p, folder)
    nama = p["kedai"].get("nama", wa_id)
    if serah_baru:
        catat(f"⚠️ Perlu bos: {nama}", hasil["sebab_serah"] or hasil["nota_bos"])
    catat(f"Balas {saluran}: {nama} ({hasil['niat']})", f"{hasil['nota_bos']} · peringkat {hasil['peringkat']}"
          + (f" · susulan {hasil['susulan']}" if hasil["susulan"] else "")
          + (f" · dihantar {', '.join(lampiran)}" if lampiran else ""))
    return hasil


class Pengendali(BaseHTTPRequestHandler):
    def do_GET(self):
        q = parse_qs(urlparse(self.path).query)
        token = os.environ.get("WA_VERIFY_TOKEN", "")
        if q.get("hub.mode") == ["subscribe"] and token and hmac.compare_digest(q.get("hub.verify_token", [""])[0], token):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(q.get("hub.challenge", [""])[0].encode())
        else:
            self.send_response(403)
            self.end_headers()

    def do_POST(self):
        badan = self.rfile.read(int(self.headers.get("Content-Length", 0) or 0))
        if not tandatangan_sah(badan, self.headers.get("X-Hub-Signature-256"), os.environ.get("WA_APP_SECRET", "")):
            self.send_response(401)
            self.end_headers()
            return
        self.send_response(200)
        self.end_headers()
        try:
            data = json.loads(badan)
        except ValueError:
            return
        for entri in data.get("entry", []):
            for ubah in entri.get("changes", []):
                for m in ubah.get("value", {}).get("messages", []):
                    if m.get("type") == "text":
                        threading.Thread(target=self._selamat, args=(m["from"], m["id"], m["text"]["body"]), daemon=True).start()

    @staticmethod
    def _selamat(wa_id, msg_id, teks):
        try:
            proses_mesej(wa_id, msg_id, teks)
        except Exception as e:
            print("Ralat memproses mesej:", repr(e))
            catat("⚠️ Agent WhatsApp ralat", repr(e)[:200])

    def log_message(self, fmt, *args):
        print("[webhook]", fmt % args)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8787)
    a = ap.parse_args(argv)
    hilang = [k for k in ("WA_TOKEN", "WA_PHONE_NUMBER_ID", "WA_APP_SECRET", "WA_VERIFY_TOKEN", "WA_NOMBOR_DIBENARKAN") if not os.environ.get(k)]
    if hilang:
        sys.exit("Env belum diset: " + ", ".join(hilang))
    print(f"Agent Jualan mendengar di http://localhost:{a.port}  (nombor dibenarkan: {', '.join(sorted(nombor_dibenarkan()))})")
    ThreadingHTTPServer(("127.0.0.1", a.port), Pengendali).serve_forever()


if __name__ == "__main__":
    main()
