"""SQLite veritabanı: bağlantı, tablo oluşturma ve örnek veri."""
import os
import sqlite3

# Veritabanı dosyası, bu dosyayla aynı klasörde oluşturulur.
VARSAYILAN_DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "urunler.db")

ORNEK_URUNLER = [
    # Barkodlar metin olarak saklanır; baştaki sıfırlar korunur.
    ("8690504012345", "Zeytinyağı 1 L", "Gıda", 389.90, 42),
    ("0012345678905", "Filtre Kahve 250 g", "Gıda", 164.50, 18),
    ("0000123456784", "Çamaşır Deterjanı 3 kg", "Temizlik", 249.00, 0),
    ("8697433210018", "Diş Macunu 75 ml", "Kişisel Bakım", 59.95, 120),
    ("5901234123457", "Defter A5 Çizgili", "Kırtasiye", 34.00, 75),
]


def baglanti_ac(db_yolu=VARSAYILAN_DB):
    baglanti = sqlite3.connect(db_yolu)
    baglanti.row_factory = sqlite3.Row
    return baglanti


def veritabani_hazirla(db_yolu=VARSAYILAN_DB):
    """Tabloyu oluşturur; tablo boşsa örnek kayıtları ekler."""
    with baglanti_ac(db_yolu) as baglanti:
        baglanti.execute(
            """
            CREATE TABLE IF NOT EXISTS urunler (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                barkod    TEXT NOT NULL UNIQUE,
                urun_adi  TEXT NOT NULL,
                kategori  TEXT NOT NULL,
                fiyat     REAL NOT NULL,
                stok      INTEGER NOT NULL
            )
            """
        )
        sayi = baglanti.execute("SELECT COUNT(*) FROM urunler").fetchone()[0]
        if sayi == 0:
            baglanti.executemany(
                "INSERT INTO urunler (barkod, urun_adi, kategori, fiyat, stok) "
                "VALUES (?, ?, ?, ?, ?)",
                ORNEK_URUNLER,
            )
    # "with" bloğu işlemi onaylar ama bağlantıyı kapatmaz; ayrıca kapatıyoruz.
    baglanti.close()


def barkod_ara(barkod, db_yolu=VARSAYILAN_DB):
    """Parametreli sorguyla barkodu arar. Bulursa sözlük, bulamazsa None döner."""
    baglanti = baglanti_ac(db_yolu)
    try:
        satir = baglanti.execute(
            "SELECT id, barkod, urun_adi, kategori, fiyat, stok "
            "FROM urunler WHERE barkod = ?",
            (barkod,),
        ).fetchone()
        return dict(satir) if satir else None
    finally:
        baglanti.close()


if __name__ == "__main__":
    veritabani_hazirla()
    print(f"Veritabanı hazır: {VARSAYILAN_DB}")
