# Okıyıcı

Okıyıcı barkodları SQLite kataloğunda sorgular ve ürün stoklarını takip eder. Windows'ta USB HID okuyucu ve klavye, Android'de telefon kamerası ve manuel giriş kullanılır. İki uygulama Windows'taki 10.276 ürünlük başlangıç kataloğunu ve stok kayıtlarını paylaşır. Android, Windows uygulamasına yerel ağ üzerinden bağlanır.

**Fırat Üniversitesi · Mühendislik Fakültesi · Bilgisayar Mühendisliği**  
**Ders** Bilgisayar Mühendisliği Tasarım  
**Proje** Ürün Etiketlerinden Otomatik Bilgi Okuma Uygulaması  
**Ekip** Okıyıcı  
**Takım üyeleri** Ahmet Mert Kumcu, Doğan Sonar, Serhat Özgan  
[Projenin GitHub adresi](https://github.com/serhatt619/bilmuhtasarim_projeno43)

## Hızlı başlangıç

Proje kökünde Windows PowerShell ile:

```powershell
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements-dev.txt
.venv/Scripts/python src/main.py
```

Linux'ta Python yolları için `.venv/bin/python` kullanın. Windows taşınabilir paketinde arşivi bir klasöre çıkarın ve `Okiyici.exe` dosyasını çalıştırın. Paket Python çalışma zamanını ve kataloğu içerir.

Barkod ekranında ilk deneme için `8690766086473` girip **Enter** tuşuna basın. Ekranda Ülker Rulokat Fındıklı Kremalı Rulo Gofret görüntülenir. Okuyucuyu USB HID klavye moduna alın. Varsayılan sonlandırıcı **Enter** olup Ayarlar ekranında `;`, `#` ve `*` seçenekleri de bulunur. Sonlandırıcı göndermeyen okuyucular için **Sorgula** düğmesini kullanın.

Ürün kartından **Stok düzenle** düğmesine basın, işlem adedini yazın ve **Stok girişi** veya **Stok çıkışı** seçin. **Stok** menüsünde takip edilen ürünler cari adetleriyle listelenir. Stok kaydı bulunmayan bir ürün sıfır adetle başlar.

## Teknoloji ve yapı

Python 3.10+, Flet 0.28.3, Python `sqlite3`, Pytest 8.4.2 ve Git. Windows doğrulaması Python 3.14.0 ve SQLite 3.50.4 ile yapıldı.

```text
src/main.py              Flet giriş noktası
src/assets/              Özgün ikon ve başlangıç kataloğu
src/app/config.py        Uygulama veri yolu ve sürüm
src/app/database/        Şema, geçişler ve bağlantılar
src/app/models/          Arama ve sorgu sonuç modelleri
src/app/repositories/    Ürün, geçmiş, favori ve ayar erişimi
src/app/services/        Doğrulama, katalog filtreleri ve istatistik
src/app/ui/              Ekranlar, bileşenler, tema ve navigasyon
data/                    Katalog atfı ve ayrı sentetik CSV
scripts/                 Veri aktarımı, benchmark ve Windows paketleme
extensions/              Android kamera denetiminin Flet uzantısı
tests/                   Geçici SQLite veritabanlarıyla otomatik senaryolar
docs/                    Mimari, gereksinimler, veritabanı, build ve kullanım
```

Windows arayüzü yerel Python servislerine erişir. Android aynı servislere Windows uygulaması üzerinden bağlanır. SQLite işlemleri arayüz olay döngüsünün dışında çalıştırılır. Katalog, geçmiş ve favoriler 30 kayıtta bir sayfalanır. Barkod metin olarak saklanır. Yerel fiyatlar, girilmişse kuruş cinsinden tam sayı olarak tutulur.

## Katalog ve lisans

`src/assets/catalog.db`, Open Food Facts'in Türkiye satış etiketli 10.276 benzersiz ürününü içerir. Katalog [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) kapsamında dağıtılır. Kaynak, alan eşlemeleri, aktarım ve eski kurulumdan geçiş bilgileri [katalog notunda](data/README.md) bulunur.

## Doğrulama ve build

```powershell
.venv/Scripts/python -m pytest -q
.venv/Scripts/python scripts/benchmark.py --seed src/assets/catalog.db
.venv/Scripts/flet build windows
.venv/Scripts/python scripts/build_android.py --arch arm64-v8a
```

Linux üzerinde `.venv/bin/flet build linux` çalıştırılır. Bütün platformların araç zinciri, sistem bağımlılıkları ve çıktı konumları [build belgesinde](docs/build.md) yer alır.

- [Mimari ve tarama akışı](docs/architecture.md)
- [Fonksiyonel ve teknik gereksinimler](docs/requirements.md)
- [Veritabanı ve ER diyagramı](docs/database.md)
- [Testler ve performans](docs/testing.md)
- [Kullanım ve Deli okuyucu kontrolü](docs/user-guide.md)

Katalog, Türkiye satış etiketi bulunan topluluk kayıtlarıyla sınırlıdır. Android tarafında **Barkod okut → Kamerayla okut** ile arka kamerayı açın. Kamera izni verilmezse barkodu elle girebilirsiniz. Geçerli fakat katalogda bulunmayan barkodlar geçmişe başarısız sorgu olarak yazılır. Boş ve geçersiz metinler giriş hatası olarak gösterilir.

