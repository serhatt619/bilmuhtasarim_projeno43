# Mimari

```mermaid
flowchart TD
    H["Klavye veya USB HID"] --> U["Flet ekranları ve navigasyon"]
    A["Android kamera ve gömülü ML Kit"] --> U
    U --> S["Doğrulama ve istatistik servisleri"]
    U --> R["Ürün, geçmiş, favori ve ayar repository katmanı"]
    S --> R
    S --> D["SQLite bağlantı ve migration katmanı"]
    R --> D
    I["CSV, JSON veya Open Food Facts aktarımı"] --> C["Dağıtılan katalog"]
    C --> D
    D --> L["Uygulamanın yazılabilir SQLite dosyası"]
```

Flet, Windows ve Linux'ta masaüstü istemcisi ile Python işlemi arasındaki yerel iletişimi kendi başlatır. Windows uygulaması aynı SQLite dosyasını kullanan bir HTTPS hizmetini de başlatır. Android'deki gömülü Python çalışma zamanı, bağlantı koduyla eşleştiği Windows uygulamasına yerel ağ üzerinden bağlanır. Flet olayları asenkron, SQLite işlemleri iş parçacığında ve yazma işlemleri transaction içinde çalışır.

## Tarama akışı

```mermaid
flowchart TD
    A["Barkod ekranına gir ve girişe odaklan"] --> B["Klavye veya HID karakterleri"]
    B --> C{"Sorgula düğmesi veya etkin sonlandırıcı?"}
    C -- "Hayır" --> B
    C -- "Evet" --> D["Girişi al, temizle ve yeniden odakla"]
    D --> E{"4–24 ASCII rakamı mı?"}
    E -- "Hayır" --> F["Giriş hatasını göster"]
    E -- "Evet" --> G["Barkodu bul ve taramayı transaction içinde kaydet"]
    G --> I{"Ürün var mı?"}
    I -- "Evet" --> J["Ürün kartı ve favori işlemi"]
    I -- "Hayır" --> K["Ürün bulunamadı bildirimi"]
```

Giriş ilk olayda tüketilir. İkinci bir gönderim aynı alanı boş gördüğünde yeni sorgu üretmez. Aynı barkod yeniden yazılıp sonlandırıldığında yeni bir tarama sayılır.

Android kamera uzantısı ilk geçerli sayısal 1D barkodu metin olarak Flet'e iletir. Kamera alanı sonuç geldiğinde kapanır ve aynı Python barkod servisi sorguyu işler. Önceki kamera oturumlarından kalan olaylar yok sayılır. Kamera görüntüsü uygulamanın Python katmanına aktarılmaz ve cihazda dosya olarak kaydedilmez.

