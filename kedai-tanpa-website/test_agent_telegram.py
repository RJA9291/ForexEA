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


if __name__ == "__main__":
    unittest.main()
