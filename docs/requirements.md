# Gereksinimler

| Alan | Uygulamadaki karşılığı |
| --- | --- |
| Ana sayfa | Katalog, sorgu ve favori sayıları, son başarılı sorgular ve hızlı tarama |
| Sorgulama | Android kamera ve manuel giriş, masaüstü HID ve ayarlanabilir sonlandırıcı, baştaki sıfırların korunması |
| Ürün detayları | Barkod, ad, marka, kategori, fiyat, açıklama, üretici ve menşei |
| Katalog | Ad/barkod arama, tam marka ve kategori filtresi, fiyat aralığı, sıralama ve sayfalama |
| Geçmiş | Başarılı/başarısız sorgular, yerel saat, detay bağlantısı, tekil silme ve onaylı temizleme |
| Favoriler | Kalıcı ekleme, listeleme ve çıkarma |
| Stok yönetimi | Barkodla bulunan ürüne giriş ve çıkış, güncel adet, hareket kaydı, yetersiz stok kontrolü |
| İstatistikler | Altı sayaç, kategori dağılımı ve en sık sorgulanan ürün grafiği |
| Ayarlar | Açık, koyu ve sistem teması; otomatik gönderim ve sonlandırıcı |
| Mobil | Dar ekran menüsü, duyarlı form ve kartlar, Android kamera ve manuel giriş |
| Veri bütünlüğü | Metin barkod, benzersiz anahtarlar, FK, parametreli sorgu ve migration |
| Yerel ağda ortak veritabanı | Windows'ta yerel SQLite, Android'den Windows uygulamasına HTTPS erişimi |
| Performans | 10.000 kayıt, indeksler, sayfalama ve SQLite işlemlerinin arka planda yürütülmesi |

Desteklenen barkod girdisi 4–24 ASCII rakamıdır. Masaüstü okuyucu doğru klavye düzenine ve USB HID moduna ayarlanmalıdır. Android kamera akışı sayısal 1D etiketleri okur. Windows ve Android stok, geçmiş, favoriler ve ayarları Windows'taki ortak veritabanında tutar.

