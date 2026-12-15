# Kullanıcı kılavuzu

1. **Barkod okut** ekranını açın. Okuyucuyu USB HID klavye moduna alın veya barkodu yazın.
   Kataloğu denemek için Ülker Rulokat barkodu `8690766086473` kullanılabilir.
2. Okuyucu Enter gönderdiğinde uygulama otomatik sorgular. **Ayarlar** bölümünde sembol sonlandırıcı da seçebilirsiniz. Sonlandırıcısı olmayan okuyucular için **Sorgula** düğmesini kullanın.
3. Sonuç kartındaki **Favorilere ekle** düğmesi ürünü kaydeder. **Favoriler** listesinden ürünü açıp **Favorilerden çıkar** düğmesini kullanabilirsiniz.
4. **Katalog** ekranında ürün adı veya barkodu yazın. Marka filtresi kaynaktaki tam marka adını kullanır. Bir kategori ve fiyat aralığı da seçebilirsiniz. Para alanlarına örneğin `25,50` yazın.
5. **Geçmiş** ekranında başarılı ve bulunamayan barkodlar görünür. Çöp kutusu tek kaydı siler. Tüm geçmişi temizlemek için ekrandaki onay adımını tamamlayın.
6. **İstatistikler** sayfasında sorgu ve katalog sayılarıyla kategori dağılımını kontrol edin. Uygulama temasını **Ayarlar** ekranından değiştirebilirsiniz.

## Deli USB okuyucu ile canlı sunum

Okuyucunun kullanım kılavuzundaki USB HID klavye ve Enter sonlandırıcı programlama barkodlarını kullanın. Önce bir metin alanında etikette yazan rakamların aynen geldiğini kontrol edin. Gerçek bir ürünün katalogda yer aldığını sunum öncesinde barkoduyla arayın. Ardından başarılı sorgu, bilinmeyen barkod ve iki ardışık okuma deneyin. Her geçerli okutma için geçmişte tek satır oluştuğunu ve odağın alanda kaldığını kontrol edin. Enter göndermeden **Sorgula** düğmesini deneyin.

## Android kamerası

1. **Barkod okut → Kamerayla okut** seçeneğine dokunun ve kamera izni verin.
2. Telefonun arka kamerasını ürün üzerindeki 1D barkoda doğrultun. Kamera ilk okunabilir sayısal barkodu sorgular ve kapanır.
3. Sonucu görünce bir sonraki ürün için **Kamerayla okut** düğmesini yeniden kullanın. **Kamerayı kapat** düğmesi taramayı iptal eder.
4. Kamera izni yoksa barkodu yazıp **Sorgula** düğmesine dokunun.

## Stok yönetimi

1. Barkodu okutun veya ürünü **Katalog** ya da **Stok** ekranından açın.
2. **Stok düzenle** düğmesini seçin. İşlem adedini yazıp **Stok girişi** ya da **Stok çıkışı** düğmesine basın.
3. Ürün kartından güncel adedi kontrol edin. **Stok düzenle** penceresinde son 10 hareket, yerel saat ve işlem sonrası adet görünür.
4. **Stok** menüsünden takip edilen ürünleri görün. Yeni bir ürün bulmak için **Takip edilen ürünler** filtresini kaldırıp ürün adı veya barkodla arayın.

Stok giriş çıkışları ürün başına adet olarak kaydedilir. Barkod okutmak tek başına stoğu değiştirmez. Mevcut miktarı aşan çıkış işlemi kaydedilmez.

## Ürün bilgileri

Çikolata ve gofretlerin kartındaki **Besin değerleri** bölümü, kaynakta bulunan değerleri 100 g üzerinden gösterir. Sigara kartındaki **Sigara emisyonları** bölümünde arşiv kaydı bulunan ürünler için paket yılı ve sigara başına nikotin, katran ve varsa karbon monoksit bilgisi görünür. Her iki bölümde de mevcut kaynak ürün kartından açılabilir.

## Windows ve Android bağlantısı

1. Windows paketinin tamamını bir klasöre çıkarın ve `Okiyici.exe` dosyasını açın. **Ayarlar → Ortak veritabanı** bölümündeki Windows Wi-Fi adresini ve bağlantı kodunu alın.
2. Telefonu aynı Wi-Fi ağına bağlayın. Android'de Okıyıcı'yı açıp adresi ve kodu girin, ardından **Bağlan** düğmesine dokunun.
3. Telefonda bir barkod okutun ve ürün kartında **Stok düzenle** ile hareket kaydedin. Windows'ta açık olan **Stok** listesi yaklaşık üç saniyede güncellenir.

İki uygulama Windows'taki `okiyici.db` dosyasını kullanır. Ürünler, stok, sorgu geçmişi, favoriler ve uygulama ayarları bu dosyada saklanır. Android'in erişebilmesi için Windows uygulaması açık kalmalıdır. Bağlantı TLS üzerinden yerel ağda kurulur. Windows güvenlik duvarı bağlantıyı engellerse Okıyıcı'ya güvenilen yerel ağda izin verin. Bağlantı koparsa Android'den yeni bir stok hareketi kaydetmeden önce Windows bağlantısını yeniden kurun.

Windows'ta önceden kaydedilen veriler korunur. 1.3.2 ve önceki Android sürümlerinde telefonun ayrı veritabanına yazılmış kayıtlar yerinde saklanır ve ortak veritabanına otomatik eklenmez.

