import hashlib
import hmac
import json
import os
import tempfile
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest import mock

from agent_whatsapp import pelayan


def otak_palsu(balas="Baik Tuan/Puan.", peringkat="Berminat", serah=False):
    panggilan = []
    def fikir(sejarah, kedai, keadaan):
        panggilan.append(sejarah)
        return {"balas": balas, "niat": "ujian", "peringkat": peringkat, "susulan": "2026-12-21",
                "serah_kepada_bos": serah, "sebab_serah": "", "nota_bos": "ujian"}
    return fikir, panggilan


class UjiAgentWhatsApp(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.p = [mock.patch.object(pelayan, "FOLDER", Path(self.tmp.name)), mock.patch.object(pelayan, "catat", lambda *a: None),
                  mock.patch.dict(os.environ, {"WA_NOMBOR_DIBENARKAN": "60111111111", "WA_APP_SECRET": "rahsia", "WA_VERIFY_TOKEN": "sahkan"})]
        for x in self.p:
            x.start()
        self.dihantar = []
        self.hantar = lambda ke, teks: self.dihantar.append((ke, teks))

    def tearDown(self):
        for x in self.p:
            x.stop()
        self.tmp.cleanup()

    def test_nombor_luar_senarai_diabaikan(self):
        fikir, panggil = otak_palsu()
        self.assertIsNone(pelayan.proses_mesej("60199999999", "m1", "hi", fikir, self.hantar))
        self.assertEqual((panggil, self.dihantar), ([], []))

    def test_balas_dan_simpan_keadaan(self):
        fikir, _ = otak_palsu()
        pelayan.proses_mesej("60111111111", "m1", "berapa harga?", fikir, self.hantar)
        self.assertEqual(self.dihantar, [("60111111111", "Baik Tuan/Puan.")])
        p = pelayan.baca_perbualan("60111111111")
        self.assertEqual(p["keadaan"], {"peringkat": "Berminat", "susulan": "2026-12-21"})
        self.assertEqual([m["role"] for m in p["sejarah"]], ["user", "assistant"])

    def test_mesej_berganda_diproses_sekali(self):
        fikir, panggil = otak_palsu()
        pelayan.proses_mesej("60111111111", "m1", "hi", fikir, self.hantar)
        pelayan.proses_mesej("60111111111", "m1", "hi", fikir, self.hantar)
        self.assertEqual(len(panggil), 1)

    def test_stop_dibalas_sekali_sahaja(self):
        fikir, _ = otak_palsu("Baik, saya tidak akan hubungi lagi.", "Tolak/Senyap")
        pelayan.proses_mesej("60111111111", "m1", "STOP", fikir, self.hantar)
        pelayan.proses_mesej("60111111111", "m2", "stop", fikir, self.hantar)
        self.assertEqual(len(self.dihantar), 1)
        self.assertTrue(pelayan.baca_perbualan("60111111111")["berhenti"])

    def test_tandatangan(self):
        badan = b'{"a":1}'
        sah = "sha256=" + hmac.new(b"rahsia", badan, hashlib.sha256).hexdigest()
        self.assertTrue(pelayan.tandatangan_sah(badan, sah, "rahsia"))
        self.assertFalse(pelayan.tandatangan_sah(badan, "sha256=salah", "rahsia"))
        self.assertFalse(pelayan.tandatangan_sah(badan, sah, ""))

    def test_wa_id_tidak_sah_ditolak(self):
        with self.assertRaises(ValueError):
            pelayan.fail_perbualan("../../x")

    def test_webhook_http(self):
        srv = ThreadingHTTPServer(("127.0.0.1", 0), pelayan.Pengendali)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        asas = f"http://127.0.0.1:{srv.server_address[1]}"
        try:
            with urllib.request.urlopen(asas + "/?hub.mode=subscribe&hub.verify_token=sahkan&hub.challenge=123") as r:
                self.assertEqual(r.read(), b"123")
            with self.assertRaises(urllib.error.HTTPError):
                urllib.request.urlopen(asas + "/?hub.mode=subscribe&hub.verify_token=salah&hub.challenge=123")
            badan = json.dumps({"entry": []}).encode()
            req = urllib.request.Request(asas, data=badan, method="POST", headers={"X-Hub-Signature-256": "sha256=salah"})
            with self.assertRaises(urllib.error.HTTPError) as e:
                urllib.request.urlopen(req)
            self.assertEqual(e.exception.code, 401)
        finally:
            srv.shutdown()

    def test_mod_iklan_balas_lead_baru(self):
        def fikir(sejarah, kedai, keadaan):
            self.assertEqual(kedai["sumber"], "iklan")
            return {"balas": "Terima kasih Tuan!", "niat": "lead", "peringkat": "Berminat", "susulan": "", "serah_kepada_bos": True,
                    "sebab_serah": "Bina contoh website khas", "nota_bos": "lead iklan", "hantar_contoh": "website",
                    "nama_kedai": "Kedai Pak Ali, Bangi"}
        gambar = []
        with mock.patch.dict(os.environ, {"WA_MOD_IKLAN": "1"}), mock.patch.object(pelayan.Path, "is_file", lambda self: True):
            pelayan.proses_mesej("60188888888", "m1", "nak contoh website", fikir, self.hantar,
                                 hantar_gambar=lambda ke, f, k: gambar.append(k))
        self.assertEqual(self.dihantar, [("60188888888", "Terima kasih Tuan!")])
        self.assertEqual(gambar, ["Contoh website: kedai rekaan, data rekaan"])
        self.assertEqual(pelayan.baca_perbualan("60188888888")["kedai"]["nama"], "Kedai Pak Ali, Bangi")

    def test_had_balasan_harian(self):
        fikir, panggil = otak_palsu()
        with mock.patch.object(pelayan, "HAD_BALAS_SEHARI", 2):
            for i in range(3):
                pelayan.proses_mesej("60111111111", f"m{i}", "hi", fikir, self.hantar)
        self.assertEqual(len(panggil), 2)
        self.assertEqual(len(pelayan.baca_perbualan("60111111111")["sejarah"]), 5)

    def test_teks_mesej_gambar(self):
        self.assertEqual(pelayan.teks_mesej({"type": "text", "text": {"body": "hi"}}), "hi")
        self.assertIn("gambar: menu", pelayan.teks_mesej({"type": "image", "image": {"caption": "menu"}}))
        self.assertEqual(pelayan.teks_mesej({"type": "reaction"}), "")
        t = pelayan.teks_mesej({"type": "image", "from": "60111111111", "image": {"id": "123"}}, lambda i, w, m: "data/wa/media/x.jpg")
        self.assertIn("data/wa/media/x.jpg", t)

    def test_bos_ambil_alih_agent_diam(self):
        fikir, panggil = otak_palsu()
        p = pelayan.baca_perbualan("60111111111")
        p["bos_ambil_alih"] = True
        pelayan.simpan_perbualan(p)
        self.assertIsNone(pelayan.proses_mesej("60111111111", "m1", "bila boleh siap?", fikir, self.hantar))
        self.assertEqual((panggil, self.dihantar), ([], []))
        self.assertEqual(pelayan.baca_perbualan("60111111111")["sejarah"][-1]["content"], "bila boleh siap?")


if __name__ == "__main__":
    unittest.main()
