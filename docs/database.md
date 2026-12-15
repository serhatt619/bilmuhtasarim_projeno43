# SQLite veritabanı

```mermaid
erDiagram
    CATEGORIES o|--o{ PRODUCTS : siniflandirir
    PRODUCTS o|--o{ SCAN_HISTORY : eslesir
    PRODUCTS ||--o| FAVORITES : favorilenir
    PRODUCTS ||--o| STOCK_LEVELS : stoklanir
    PRODUCTS ||--o{ STOCK_MOVEMENTS : hareket_icerir
    CATEGORIES {
        INTEGER id PK
        TEXT name UK
    }
    PRODUCTS {
        INTEGER id PK
        TEXT barcode UK
        TEXT name
        TEXT brand
        INTEGER category_id FK
        INTEGER price
        TEXT description
        TEXT manufacturer
        TEXT country
        TEXT created_at
        TEXT updated_at
    }
    SCAN_HISTORY {
        INTEGER id PK
        TEXT barcode
        INTEGER product_id FK
        INTEGER is_successful
        TEXT scanned_at
        TEXT product_name
    }
    FAVORITES {
        INTEGER id PK
        INTEGER product_id FK,UK
        TEXT created_at
    }
    SETTINGS {
        TEXT key PK
        TEXT value
    }
    STOCK_LEVELS {
        INTEGER product_id PK,FK
        INTEGER quantity
    }
    STOCK_MOVEMENTS {
        INTEGER id PK
        INTEGER product_id FK
        INTEGER delta
        INTEGER quantity_after
        TEXT created_at
    }
```

`PRAGMA user_version` şemayı sürümler. Sürüm 3, geçmiş kaydına ürün adının anlık kopyasını ekler. Böylece katalogdan çıkarılan bir ürünün geçmişi görünmeye devam eder. SQLite bağlantısı yabancı anahtarları açar. Şema geçişi ve katalog kurulumu tek yazma işlemi olarak tamamlanır. Zaman damgaları UTC olarak kaydedilir ve geçmiş ekranında yerel saate çevrilir. Fiyatlar kuruş cinsindendir.

1.2.0 ilk açılışında Türkiye kataloğu yüklenecektir. Eski kurulumlarda yalnızca dağıtılmış küresel kataloğun barkod kümesiyle özdeş olan ürün kataloğu otomatik değiştirilir. Eşleşen barkodların ürün kimlikleri ve favorileri korunur. Geçmiş satırları ve kullanıcı ayarları korunur. Yeni katalogda yer almayan ürünlerin eski favori bağlantıları kaldırılır. Kendi ürün kataloğunu içeren kurulumlar mevcut verilerini kullanmaya devam eder.

Şema sürümü 4 stok adedi ve hareket tablolarını ekler. Bir hareket ve bu hareketin yarattığı yeni adet, tek SQLite yazma işlemi olarak kaydedilir. 1.3.0, Türkiye kataloğu bulunan kurulumlarda katalogdaki ürünlerin kategorilerini barkod üzerinden günceller. Ürün kimlikleri, stok, geçmiş ve favori bağlantıları korunur.

Windows'ta varsayılan konum `%LOCALAPPDATA%/Okıyıcı/okiyici.db`, Linux'ta `$XDG_DATA_HOME/Okıyıcı/okiyici.db` veya `~/.local/share/Okıyıcı/okiyici.db` olur. Flet paketinin `FLET_APP_STORAGE_DATA` dizini varsa ona öncelik verilir. 1.4.0 itibarıyla Android, Windows uygulamasının yerel HTTPS hizmeti üzerinden Windows veritabanına erişir ve bağlantı ayarlarını uygulamanın özel dizininde saklar.

Şema sürümü 5, yinelenen stok isteklerini tanımak için hareketlere isteğe bağlı işlem kimliği ekler. Windows uygulaması aynı dosyayı açarak şemayı yükseltir. Android, bağlantı kesilirse aynı işlem kimliğiyle stok isteğini tekrar gönderebilir.

Barkodun benzersiz anahtarı doğrudan aramada kullanılır. Ürün adı, marka, kategori, fiyat ve geçmişin ürün ilişkisine indeks eklenmiştir. Ad ve barkod alt dize araması SQLite'ta katalog üzerinde tarama yapar. Sonuçlar boyutlandırılmış olarak döner. Geçmişe kayıt ve ürün eşleşmesi atomiktir. Favori tekilliği veritabanınca korunur.

