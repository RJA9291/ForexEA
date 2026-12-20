import tempfile
import unittest
from pathlib import Path
from unittest import mock

from agent_whatsapp import pelayan, telegram

KEDAI = {"nama": "Warong Ujian", "rating": "4.6", "ulasan": "120", "alamat": "Bangi", "status_website": "tiada"}
HASIL = {"balas": "Terima kasih tuan!", "niat": "sapaan", "peringkat": "Dihubungi", "susulan": "",
         "serah_kepada_bos": False, "sebab_serah": "", "nota_bos": "uji"}


def kemas(teks, chat_id=555, mid=1, jenis="private"):
    return {"update_id": mid, "message": {"message_id": mid, "text": teks, "chat": {"id": chat_id, "type": jenis}}}


class UjiTelegram(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.p = [mock.patch.object(telegram, "FOLDER", Path(self.tmp.name)), mock.patch.object(pelayan, "catat", lambda *a: None),
                  mock.patch.object(telegram, "api", lambda *a, **k: None)]
        for p in self.p:
            p.start()
        self.dihantar = []
        self.hantar = lambda c, t: self.dihantar.append((c, t))
        self.fikir = mock.Mock(return_value=dict(HASIL))

    def tearDown(self):
        for p in self.p:
            p.stop()
        self.tmp.cleanup()

    def urus(self, u):
        return telegram.urus_kemas_kini(u, "123456", KEDAI, self.fikir, self.hantar)

    def test_chat_asing_diabaikan(self):
        self.assertIsNone(self.urus(kemas("hi")))
        self.assertIsNone(self.urus(kemas("/mula 000000")))
        self.assertEqual(self.dihantar, [])
        self.fikir.assert_not_called()

    def test_pasang_kemudian_berbual(self):
        self.assertIn("dipasangkan", self.urus(kemas("/mula 123456", mid=1)))
        self.urus(kemas("hi", mid=2))
        self.fikir.assert_called_once()
        sejarah, kedai, _ = self.fikir.call_args[0]
        self.assertEqual(sejarah[-1]["content"], "hi")
        self.assertEqual(kedai["nama"], "Warong Ujian")
        self.assertEqual(self.dihantar[-1], ("555", "Terima kasih tuan!"))

    def test_chat_lain_tetap_diabaikan_selepas_pasangan(self):
        self.urus(kemas("/mula 123456"))
        self.assertIsNone(self.urus(kemas("hi", chat_id=777, mid=5)))
        self.fikir.assert_not_called()

    def test_kumpulan_diabaikan(self):
        self.assertIsNone(self.urus(kemas("/mula 123456", chat_id=-100, jenis="group")))

    def test_semula_padam_sejarah(self):
        self.urus(kemas("/mula 123456", mid=1))
        self.urus(kemas("hi", mid=2))
        self.urus(kemas("/semula", mid=3))
        p = pelayan.baca_perbualan("555", telegram.FOLDER)
        self.assertEqual(p["sejarah"], [])
        self.assertEqual(self.fikir.call_count, 1)

    def test_hantar_gambar_contoh_sekali(self):
        gambar = Path(self.tmp.name) / "web.png"
        gambar.write_bytes(b"png")
        kedai = {**KEDAI, "contoh": {"website": str(gambar), "app": ""}}
        dihantar_gambar = []
        self.fikir.return_value = {**HASIL, "hantar_contoh": "kedua"}
        urus = lambda u: telegram.urus_kemas_kini(u, "123456", kedai, self.fikir, self.hantar,
                                                  lambda c, f, k: dihantar_gambar.append(f))
        urus(kemas("/mula 123456", mid=1))
        urus(kemas("boleh", mid=2))
        self.assertEqual(dihantar_gambar, [str(gambar)])
        p = pelayan.baca_perbualan("555", telegram.FOLDER)
        self.assertEqual(p["keadaan"]["contoh_dihantar"], ["website"])
        self.assertEqual(p["sejarah"][-1]["lampiran"], ["website"])
        urus(kemas("cantik", mid=3))
        self.assertIn("[Dilampirkan: gambar contoh website]", self.fikir.call_args[0][0][-2]["content"])

    def test_hantar_demo_banyak_gambar(self):
        fail = []
        for n in ("a", "b", "c"):
            f = Path(self.tmp.name) / f"{n}.png"; f.write_bytes(b"png"); fail.append(str(f))
        kedai = {**KEDAI, "contoh": {"website": "", "app": "", "demo": fail}}
        dihantar = []
        self.fikir.return_value = {**HASIL, "hantar_contoh": "demo"}
        urus = lambda u: telegram.urus_kemas_kini(u, "123456", kedai, self.fikir, self.hantar,
                                                  lambda c, f, k: dihantar.append(f))
        urus(kemas("/mula 123456", mid=1))
        urus(kemas("dummy boleh?", mid=2))
        self.assertEqual(dihantar, fail)
        p = pelayan.baca_perbualan("555", telegram.FOLDER)
        self.assertEqual(p["sejarah"][-1]["lampiran"], ["demo"])

    def test_amaran_bos_tidak_berulang(self):
        log = []
        self.fikir.return_value = {**HASIL, "serah_kepada_bos": True, "sebab_serah": "minta diskaun"}
        with mock.patch.object(pelayan, "catat", lambda t, b: log.append(t)):
            self.urus(kemas("/mula 123456", mid=1))
            self.urus(kemas("kurang sikit?", mid=2))
            self.urus(kemas("kurang la", mid=3))
            self.fikir.return_value = {**HASIL, "peringkat": "Setuju & Deposit", "serah_kepada_bos": True, "sebab_serah": "nak bayar"}
            self.urus(kemas("ok saya ambil", mid=4))
        self.assertEqual(sum(t.startswith("⚠️ Perlu bos") for t in log), 2)


class UjiOtak(unittest.TestCase):
    def test_konteks_contoh(self):
        from agent_whatsapp.otak import teks_contoh
        self.assertIn("TIADA", teks_contoh({}, {}))
        t = teks_contoh({"contoh": {"website": "a.png", "app": ""}}, {"contoh_dihantar": ["website"]})
        self.assertIn("website", t)
        self.assertNotIn("app (", t)
        self.assertIn("Sudah dihantar: website", t)

    def test_konteks_lead_iklan(self):
        from agent_whatsapp.otak import konteks_kedai
        t = konteks_kedai({"sumber": "iklan", "nama": "", "contoh": {"website": "a.png"}}, {})
        self.assertIn("iklan Facebook", t)
        self.assertIn("BELUM DIKETAHUI", t)
        self.assertNotIn("Google Maps", t)


if __name__ == "__main__":
    unittest.main()
