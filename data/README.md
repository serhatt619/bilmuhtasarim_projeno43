# Katalog kaynağı ve veri lisansı

Bu veritabanı [Open Food Facts](https://world.openfoodfacts.org/) katkıcılarının kayıtlarından türetilmiştir. Paketlenen `src/assets/catalog.db`, erişilebilir SQLite biçiminde [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/) ile dağıtılır. Tekil veritabanı içeriğine [Database Contents License 1.0](https://opendatacommons.org/licenses/dbcl/1-0/) uygulanır. Yeniden dağıtılan türetilmiş kataloğun lisansını ve kaynak atfını koruyun. Kaynak lisans açıklaması [Open Food Facts](https://openfoodfacts.github.io/openfoodfacts-server/api/tutorials/license-be-on-the-legal-side/) tarafından yayımlanır.

10 Aralık 2026 tarihinde [Open Food Facts'in açık veri inceleme servisindeki `food_products` veri setinden](https://sql.openfoodfacts.org/explore/?dataset_type=table&dataset_id=33) `en:turkey` satış ülkesi etiketiyle 11.871 satır dışa aktarıldı. Adı boş, sayısal veya yer tutucu olan kayıtlar ile GTIN kontrol hanesi geçersiz kayıtlar ayıklandı. **10.276 ürün** kataloğa aktarıldı. Katalogda 868 veya 869 ile başlamayan 1.287 barkod bulunur.

1.3.0 sürümünde ürünlerin kategori etiketleri [Open Food Facts kategori sözlüğü](https://static.openfoodfacts.org/data/taxonomies/categories.json) ve Türkçe karşılıklarla **390 Türkçe kategoriye** eşlendi. Doğrudan karşılığı olmayan etiketler mevcut olduğunda en yakın Türkçe üst kategoriye bağlandı. Belirsiz etiketli 175 ürün “Diğer ürünler” grubuna alındı. Kaynak kategori etiketi boş olan ürünler kategorisiz tutuldu.

1.4.1 sürümünde aynı veri setindeki `nutriments` alanından 278 çikolata, gofret ve ilgili katı ürün için barkod üzerinden 100 g başına besin değerleri eklendi. Sadece kaynakta bulunan ve birim kontrolünden geçen değerler aktarılır. Sigara alanları için barkod ve paket yılıyla eşleşen üç Türkiye arşiv kaydında bulunan katran ve nikotin değerleri kullanıldı. Karbon monoksit alanı için eşleşen paket ölçümü bulunmadı. Arşiv kaynakları [tobacco-emissions.csv](tobacco-emissions.csv) dosyasında yer alır. Paketlenen SQLite dosyasının SHA-256 özeti `5330b51eb2a5336ec56f3be8a3063645c230b96b3924fcf8ebd63509c047a0b1` değeridir.

`code` metin olarak korundu. Ürün adında Türkçe çeviri, ardından kaydın ana dili önceliklidir. Marka `brands`, kategori `categories_tags` listesinin son öğesi ve menşei `origins_tags` alanından alınır. Türkiye satış etiketi katalog seçimi için kullanılır. Fiyat ve üretici bu dışa aktarımda sağlanmadı. Bilinmeyen alanlar boş bırakıldı. Ürün verileri topluluk katkılarına dayanır ve mağaza bazında güncel bulunurluk bilgisi içermez.

## İncelenen kaynaklar

| Kaynak | Sonuç |
| --- | --- |
| [Open Food Facts](https://openfoodfacts.github.io/openfoodfacts-server/api/tutorials/license-be-on-the-legal-side/) | Satış ülkesi ve barkod alanları mevcut. ODbL 1.0 kapsamında dağıtım yapılabiliyor. Kullanılan kaynak. |
| [ShelfPedia Türkiye](https://shelfpedia.com/tr-tr/veriler/) | ODbL kapsamında 2.740 satırlık bir Türkiye kesiti yayımlıyor. |
| [HızlıDepom](https://hizlidepom.com/) ve [Camgöz](https://camgoz.net/swagger-ui/index.html) | Türkiye ürünleri sunan barkod API'leri. Toplu verinin bu uygulamayla yeniden dağıtılmasına izin veren bir açık lisans doğrulanamadı. |
| [Türkçe gıda kataloğu](https://huggingface.co/datasets/Hulusiaa/tr_food_product_catalog_with_ingredients) | Ürün ve içerik verileri mevcut. Yayımlanan şemada barkod alanı bulunmuyor. |

## Yeniden üretim

Open Food Facts veri setinde `list_contains(countries_tags, 'en:turkey')` koşuluyla filtre uygulayın. CSV sütunları `code,product_name_tr,brands,category,description,origins,countries_tags` şeklinde seçildi. `product_name_tr` ve `description` için Türkçe, ana dil ve ilk dolu kayıt sırasıyla kullanıldı. `category` için `list_extract(categories_tags, -1)`, `origins` için `array_to_string(origins_tags, ', ')` ve `countries_tags` için `array_to_string(countries_tags, ',')` uygulandı.

```sh
# Türkiye CSV'sinden yeni bir SQLite dosyası oluştur
python -m scripts.import_turkey turkiye.csv --db build/catalog-tr.db
python -m scripts.localize_categories turkiye.csv categories.json --db build/catalog-tr.db
python -m scripts.import_product_facts besin.csv --db build/catalog-tr.db

# Yerel dosyalardan aktar
python scripts/import_products.py urunler.csv --db build/yerel.db --label "Kurum kataloğu"
python scripts/import_products.py urunler.json --db build/yerel.db --label "Kurum kataloğu"

# Ayrı sentetik demo veritabanı
python scripts/import_products.py data/demo.csv --db build/demo.db --label "Sentetik test verisi"
```

JSON girişi nesne dizisi veya `products` dizisi içeren nesne olabilir. Barkodunu JSON dizesi olarak verin. CSV UTF-8 olmalıdır. Yerel alan adları `barcode,name,brand,category,price,description,manufacturer,country` şeklindedir. Yinelenen barkodda mevcut ürün korunur. Kaynak okuma hatası işlemin tamamını geri alır. Yeni dağıtımın kataloğunu hazırlamak için üretilen dosyayı `src/assets/catalog.db` konumuna koyun. Uygulamanın var olan kullanıcı veritabanına veri eklemek için kapalı uygulamanın yazılabilir SQLite dosyasını `--db` ile hedefleyin.

Besin CSV'si `code,no_nutrition_data,categories,energy_kcal,fat_g,saturated_fat_g,carbohydrates_g,sugars_g,fiber_g,protein_g,salt_g` alanlarını kullanır. `categories` kaynak kategori etiketlerinin virgülle birleştirilmiş halidir. Sayısal veri kaynaktaki `nutriments` dizisinin ilgili öğesindeki `100g` alanından gelir.

Okıyıcı 1.2.0, önceki sürümle gelen 10.000 ürünlük küresel kataloğu ilk açılışta Türkiye kataloğuna geçirir. Geçmiş satırları, ayarlar ve yeni katalogda eşleşen favoriler korunur. Katalogdan çıkan ürünlerin geçmiş kayıtları eski ürün adıyla görünür. Kendi ürün verisini içe aktarmış kurulumlar otomatik katalog değişiminden muaftır.

