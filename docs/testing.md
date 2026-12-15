# Testler ve performans

```sh
python -m pytest -q
python scripts/benchmark.py --seed src/assets/catalog.db
python scripts/benchmark.py
```

Windows 11, Python 3.14.0, SQLite 3.50.4 ve Pytest 8.4.2 ile **41 test geçti**. Kamera ve HID olayları, baştaki sıfırlar, filtreler, favoriler, geçmiş, şema geçişi ve Türkiye ürün aktarımına ek olarak stok giriş ve çıkışı, geçersiz adetler, yetersiz stok, eşzamanlı güncellemeler ve kategori geçişinde stok verisinin korunması test edildi.

Windows 1.2.0 taşınabilir paketi boş bir test dizininde 10.276 ürünle açıldı. Eski 10.000 ürünlük kataloğu içeren test kurulumunda paket, Türkiye kataloğunu yükledi. Katalogdan çıkan bir ürünün başarılı arama kaydı ve kullanıcı ayarları korundu. `8690766086473` barkodu yeni katalogda doğrulandı.

Windows 1.3.0 paketi, 1.2.0 veritabanı kopyasını yükseltti. Rulokat kartında “Dolgulu gofretler” kategorisi görüldü. Stok ekranından bir adet giriş ve bir adet çıkış kaydedildi. Arayüz ve SQLite hareket kaydı birlikte kontrol edildi.

Android 1.3.2 APK'sı Android 16 (API 36) x86_64 emülatöründe kuruldu. İlk açılışta 10.276 ürün görüntülendi. Uçak modunda, arka kameranın sanal sahnesindeki `8690766086473` EAN-13 barkodu tarandı ve Rulokat ürün kartı açıldı. Karttan bir adet stok girişi ve bir adet çıkış kaydedildi. Uygulama yeniden açıldığında iki hareket ve 0 adet bakiye korundu. Sıfır stoktan çıkış girişimi “Yetersiz stok” uyarısıyla reddedildi.

1.4.0 ortak veritabanı için 45 otomatik test geçti. Android 16 emülatörü, Windows paketinin Wi-Fi adresine bağlantı koduyla bağlandı. Android kamerası Rulokat barkodunu okudu. Android'deki bir adet giriş ve bir adet çıkış, Windows'ta açık duran Stok ekranında 1 ve 0 adet olarak göründü. Yanıtı kaybolan isteğin aynı işlem kimliğiyle yinelenmesini sınayan test, veritabanına tek hareket yazıldığını doğruladı. Windows veritabanının bir kopyası şema 4'ten 5'e yükseltildi ve SQLite bütünlük denetiminden geçti.

1.4.1 sürümünde 46 otomatik test geçti. Windows paketi bir test veritabanını şema 5'ten 6'ya yükseltti ve önceki dört stok hareketini korudu. Android 16 emülatöründe, ortak veritabanına bağlı APK ile Rulokat kameradan okutuldu ve 100 g başına 499 kcal ile 42 g şeker görüntülendi. Marlboro Touch barkodu elle girildi ve kartta 2018 arşiv paketi, 0,6 mg nikotin, 8 mg katran ve karbon monoksit için “Bilgi yok” görüntülendi.

## Gerçek katalog ölçümü

10.276 ürünlük Türkiye kataloğu üzerinde, geçici yerel veritabanıyla ölçüldü. Süreler Python servis çağrılarını kapsar. Ekranın çizim süresi dahil değildir. İş istasyonu, disk ve anlık iş yüküne göre değişir.

| İşlem | Medyan | p95 | Tekrar |
| --- | ---: | ---: | ---: |
| Barkod bulma ve geçmişe yazma | 22,809 ms | 41,418 ms | 50 |
| 100 barkodu ardışık işleme | 2.394,984 ms | 2.982,403 ms | 8 |
| Ürün ismi arama | 15,469 ms | 19,291 ms | 30 |
| Marka ve kategori filtresi | 0,832 ms | 1,315 ms | 30 |
| İstatistikler | 4,296 ms | 5,291 ms | 30 |
| İlk açılış ve katalog kopyalama | 115,851 ms | 150,966 ms | 10 |
| Hazır veritabanı ile başlangıç | 14,595 ms | 24,856 ms | 30 |

İlk tekil sorgu 27,808 ms sürdü. Veritabanı benzersiz barkod indeksini kullanır. Katalog sonuçları 30 kayıtla sayfalanır ve SQLite işi Flet olay döngüsü dışında yapılır.

## Manuel kabul

- **Deli USB okuyucu** · HID modu, Enter ve yapılandırılmış sembol, sonlandırıcısız manuel sorgu, aynı ve farklı barkodlarla ardışık tarama, kayıt başına tek geçmiş satırı ve odağın geri gelmesi.
- **Android cihaz** · APK kurulumu, 10.276 kaydın ilk açılışta yüklenmesi, kamera izni, izin reddedildiğinde manuel giriş, uçak modunda bilinen bir barkodun okunması, bilinmeyen barkod, art arda iki kamera oturumu, ekran döndürme ve kalıcı verinin yeniden açılışta korunması.
- **Uçtan uca çevrimdışı** · Cihazın ağını kapatın, yeniden başlatın ve sorgulama, arama, favori, geçmiş ve istatistikleri deneyin.
- **Linux** · Yerel sistemde Flet build, paket açılışı, kalıcı veri dizini ve HID testi.

Fiziksel Deli okuyucu, Android cihaz ve Linux paket testleri bu çalışmada yürütülemedi.

