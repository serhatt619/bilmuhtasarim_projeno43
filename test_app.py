"""Otomatik testler: geçici veritabanı kullanır, gerçek urunler.db'ye dokunmaz."""
import os
import sqlite3
import tempfile
import unittest

import app as uygulama
import veritabani


class UrunApiTesti(unittest.TestCase):
    def setUp(self):
        self.klasor = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.klasor.name, "test.db")
        veritabani.veritabani_hazirla(self.db)
        uygulama.app.config["DB_YOLU"] = self.db
        self.istemci = uygulama.app.test_client()

    def tearDown(self):
        self.klasor.cleanup()

    def test_bilinen_barkod(self):
        r = self.istemci.get("/api/urun/8690504012345")
        self.assertEqual(r.status_code, 200)
        veri = r.get_json()
        self.assertTrue(veri["bulundu"])
        self.assertEqual(veri["urun"]["urun_adi"], "Zeytinyağı 1 L")
        self.assertEqual(veri["urun"]["stok"], 42)

    def test_bilinmeyen_barkod(self):
        r = self.istemci.get("/api/urun/9999999999999")
        self.assertEqual(r.status_code, 404)
        self.assertEqual(r.get_json()["mesaj"], "Kayıt bulunamadı")

    def test_bos_barkod(self):
        for yol in ("/api/urun/", "/api/urun/%20%20"):
            r = self.istemci.get(yol)
            self.assertEqual(r.status_code, 400, yol)
            self.assertFalse(r.get_json()["bulundu"])

    def test_basinda_sifir_olan_barkod(self):
        r = self.istemci.get("/api/urun/0012345678905")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json()["urun"]["barkod"], "0012345678905")
        # Sıfırları atılmış hali farklı bir barkod sayılır ve bulunmamalı.
        r2 = self.istemci.get("/api/urun/12345678905")
        self.assertEqual(r2.status_code, 404)

    def test_gecersiz_karakter_ve_sql_enjeksiyonu(self):
        for girdi in ("abc", "1%27%20OR%20%271%27=%271"):
            r = self.istemci.get("/api/urun/" + girdi)
            self.assertEqual(r.status_code, 400, girdi)

    def test_veritabani_hatasi(self):
        uygulama.app.config["DB_YOLU"] = os.path.join(self.klasor.name, "yok", "x.db")
        r = self.istemci.get("/api/urun/8690504012345")
        self.assertEqual(r.status_code, 500)
        self.assertIn("Veritabanına erişilemedi", r.get_json()["mesaj"])

    def test_tablo_yapisi_ve_benzersiz_barkod(self):
        con = sqlite3.connect(self.db)
        kolonlar = [(s[1], s[2]) for s in con.execute("PRAGMA table_info(urunler)")]
        self.assertEqual(
            kolonlar,
            [("id", "INTEGER"), ("barkod", "TEXT"), ("urun_adi", "TEXT"),
             ("kategori", "TEXT"), ("fiyat", "REAL"), ("stok", "INTEGER")],
        )
        with self.assertRaises(sqlite3.IntegrityError):
            con.execute("INSERT INTO urunler (barkod, urun_adi, kategori, fiyat, stok) "
                        "VALUES ('8690504012345', 'x', 'y', 1, 1)")
        con.close()

    def test_ana_sayfa(self):
        r = self.istemci.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertIn("Sorgula", r.get_data(as_text=True))


if __name__ == "__main__":
    unittest.main(verbosity=2)
