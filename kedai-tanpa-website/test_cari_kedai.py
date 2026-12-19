import unittest
from pathlib import Path

import cari_kedai as ck

FIXTURE = Path(__file__).parent / "contoh_respons.json"


class TestJenisWebsite(unittest.TestCase):
    def test_kategori(self):
        self.assertEqual(ck.jenis_website(None), "tiada")
        self.assertEqual(ck.jenis_website(""), "tiada")
        self.assertEqual(ck.jenis_website("https://m.facebook.com/x"), "sosial_sahaja")
        self.assertEqual(ck.jenis_website("linktr.ee/gerai"), "sosial_sahaja")
        self.assertEqual(ck.jenis_website("https://food.grab.com/grabfood/x"), "ada")
        self.assertEqual(ck.jenis_website("https://kafe-contoh.com.my"), "ada")
        # "x.com" tidak patut padan dengan domain yang hanya mengandunginya
        self.assertEqual(ck.jenis_website("https://box.com.my"), "ada")


class TestPenapis(unittest.TestCase):
    def test_hujung_ke_hujung(self, ):
        out = Path(__file__).parent / "data" / "_ujian.csv"
        baris = ck.main(["ujian", "--dari-fail", str(FIXTURE), "--keluar", str(out)])
        self.assertEqual([b["place_id"] for b in baris], ["A1", "A2", "A7"])
        self.assertTrue(out.exists())
        out.unlink()

    def test_tanpa_sosial(self):
        out = Path(__file__).parent / "data" / "_ujian2.csv"
        baris = ck.main(["ujian", "--dari-fail", str(FIXTURE), "--keluar", str(out), "--tanpa-sosial"])
        self.assertEqual([b["place_id"] for b in baris], ["A1"])
        out.unlink()

    def test_had(self):
        out = Path(__file__).parent / "data" / "_ujian3.csv"
        baris = ck.main(["ujian", "--dari-fail", str(FIXTURE), "--keluar", str(out), "--had", "1"])
        self.assertEqual(len(baris), 1)
        out.unlink()


if __name__ == "__main__":
    unittest.main()
