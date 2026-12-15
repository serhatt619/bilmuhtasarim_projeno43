"""Localize the packaged categories using Open Food Facts' Turkish taxonomy."""

import argparse
import csv
import json
import re
from collections import deque
from pathlib import Path

from scripts.import_products import source
from app.database.connection import Database

LABELS = {
    "waters": "Sular", "spring-waters": "Kaynak suları", "drinking-water": "İçme suları",
    "mineral-waters": "Maden suları", "flavored-carbonated-mineral-waters": "Aromalı maden suları",
    "chocolates": "Çikolatalar", "milk-chocolates": "Sütlü çikolatalar", "cheeses": "Peynirler",
    "iced-teas": "Soğuk çaylar", "biscuits": "Bisküviler", "skin-care": "Cilt bakım ürünleri",
    "yogurts": "Yoğurtlar", "candies": "Şekerlemeler", "cakes": "Kekler", "sodas": "Gazlı içecekler",
    "ice-creams": "Dondurmalar", "wafers": "Gofretler", "filled-wafers": "Dolgulu gofretler",
    "eggs": "Yumurtalar", "chicken-eggs": "Tavuk yumurtaları",
    "sweetened-beverages": "Şekerli içecekler", "milks": "Sütler", "snacks": "Atıştırmalıklar",
    "chewing-gum": "Sakızlar", "fruit-juices": "Meyve suları", "mueslis": "Müsliler",
    "energy-drinks": "Enerji içecekleri", "ayran": "Ayran", "fruit-based-beverages": "Meyveli içecekler",
    "instant-coffees": "Hazır kahveler", "non-alcoholic-beverages": "Alkolsüz içecekler",
    "potato-crisps": "Patates cipsleri", "bars": "Atıştırmalık barlar",
    "chocolate-biscuits": "Çikolatalı bisküviler", "corn-chips": "Mısır cipsleri", "kefir": "Kefir",
    "crisps": "Cipsler", "crackers-appetizers": "Krakerler", "beverages": "İçecekler",
    "confectioneries": "Şekerlemeler", "mayonnaises": "Mayonezler", "colas": "Kolalar",
    "ice-cream-bars": "Çubuklu dondurmalar", "lemonades": "Limonatalar",
    "gummi-candies": "Yumuşak şekerlemeler", "sauces": "Soslar", "protein-bars": "Protein barları",
    "halva": "Helvalar", "breakfast-cereals": "Kahvaltılık gevrekler", "instant-noodles": "Hazır erişteler",
    "chocolate-spreads": "Sürülebilir çikolatalar", "carbonated-drinks": "Gazlı içecekler",
    "coffees": "Kahveler", "cocoa-and-hazelnuts-spreads": "Kakaolu fındık ezmeleri",
    "fruit-sodas": "Meyveli gazlı içecekler", "filled-biscuits": "Dolgulu bisküviler",
    "beef-sausages": "Dana sosisleri", "foods": "Gıdalar", "dairies": "Süt ürünleri",
    "cereals-and-potatoes": "Tahıllar ve patates", "meats": "Et ürünleri",
    "fishes": "Balıklar", "fruits": "Meyveler", "vegetables": "Sebzeler",
    "biscuits-and-cakes": "Bisküvi ve kekler", "frozen-foods": "Dondurulmuş gıdalar",
    "plant-based-foods": "Bitkisel gıdalar", "pastas": "Makarnalar",
    "groceries": "Market ürünleri", "food": "Gıdalar", "gluten-free-foods": "Glütensiz gıdalar",
    "vegan-foods": "Vegan gıdalar", "hair-care": "Saç bakım ürünleri", "toners": "Cilt tonikleri",
    "leave-in-conditioners": "Durulanmayan saç kremleri", "labneh": "Labne peynirleri",
    "hair-treatments": "Saç bakım ürünleri", "hand-creams": "El kremleri",
    "superfoods": "Süper gıdalar", "şalgam-suyu": "Şalgam suları",
    "body-milks": "Vücut losyonları", "quick-food": "Hazır gıdalar",
    "make-up": "Makyaj ürünleri", "cleansers": "Cilt temizleyicileri", "oral-care": "Ağız bakım ürünleri",
    "cologne": "Kolonyalar", "wet-wipes": "Islak mendiller", "plant-based-protein-bars": "Bitkisel protein barları",
    "lip-balms": "Dudak bakım ürünleri", "sirke": "Sirkeler", "scalp-treatments": "Saç derisi bakım ürünleri",
    "non-carbonated-drinks": "Gazsız içecekler", "sunscreen": "Güneş koruyucular",
    "bubble-gum": "Sakızlar", "salep-drinks": "Salep içecekleri", "powdered-drink-mixes": "Toz içecekler",
    "sesame-seed-purees": "Tahinler", "tobacco-products": "Tütün ürünleri", "probiotic-drinks": "Probiyotik içecekler",
    "hazır-gıda": "Hazır gıdalar", "kuruyemiş": "Kuruyemişler", "nachos": "Mısır cipsleri",
    "cikolata": "Çikolatalar", "kahve": "Kahveler", "macaroni": "Makarnalar",
    "cooking-creams": "Yemeklik kremalar", "malt-drink": "Malt içecekleri",
}
GROUPS = {
    "Cilt ve kişisel bakım": r"skin|shampoo|cosmetic|deodorant|dental|toothpaste|soap|makeup|perfume|body care|hair|mascara|fragrance|body cream",
    "Ev ve temizlik ürünleri": r"detergent|household|laundry|cleaner|dishwash",
    "Bebek ürünleri": r"baby|infant|toddler",
    "Kahve, çay ve sıcak içecekler": r"coffee|\btea\b|\bteas\b|mate|yerba",
    "Süt ürünleri": r"cheese|yogurt|dairy|\bmilk\b|kefir|ayran|mozzarella",
    "Dondurmalar": r"ice cream|ice pop|sorbet",
    "Çikolata ve şekerlemeler": r"chocolate|candy|candies|gummi|nougat|confection|marshmallow|praline|halva",
    "Bisküvi ve kekler": r"biscuit|cookie|wafer|cake|pastr|croissant|shortbread",
    "İçecekler": r"water|beverage|soft drink|soda|cola|juice|lemonad|nectar|wine|beer|smoothie|kombucha",
    "Et ve deniz ürünleri": r"meat|beef|sausage|fish|tuna|chicken|turkey breast|pork|salmon|seafood",
    "Soslar ve çeşniler": r"sauce|seasoning|spice|ketchup|mayonnaise|mustard|salt|vinegar|dressing",
    "Yağlar ve ezmeler": r"\boils?\b|margarine|butter|spread|tahini",
    "Meyve ve sebzeler": r"fruit|vegetable|tomato|pickl|cucumber|berries|olive|apple|banana|mushroom|peach",
    "Tahıl, makarna ve ekmek": r"pasta|noodle|grain|rice|cereal|bread|flour|bulgur|oats|pita|muesli|wrap",
    "Bakliyat ve kuruyemiş": r"lentil|chickpea|beans|legume|peanut|hazelnut|almond|nuts|sunflower seeds",
    "Tatlılar ve tatlı malzemeleri": r"dessert|pudding|custard|\bsugar\b|jam|honey|sweetener|syrup",
    "Atıştırmalıklar": r"snack|crisps|chips|popcorn|crackers",
    "Dondurulmuş gıdalar": r"frozen",
    "Hazır yemekler": r"meal|pizza|soup|sandwich|ready to eat|lasagna|lasagne",
    "Takviye edici gıdalar": r"supplement|vitamin|whey|protein powder",
    "Hayvan mamaları": r"pet food|cat food|dog food",
}
FALLBACK = "Diğer ürünler"


def category_key(tag: str) -> str:
    return re.sub(r"\s+", "-", tag.strip().casefold())


def translated_category(tag: str, taxonomy: dict) -> str:
    original = category_key(tag)
    if not original:
        return ""
    queue = deque([original])
    seen = set()
    while queue:
        key = queue.popleft()
        if key in seen:
            continue
        seen.add(key)
        if key.startswith("en:") and key[3:] in LABELS:
            return LABELS[key[3:]]
        node = taxonomy.get(key) or {}
        if label := node.get("name", {}).get("tr"):
            return label.strip()
        queue.extend(node.get("parents", ()))
    if original.startswith("tr:"):
        return tag.split(":", 1)[1].replace("-", " ").strip()
    normalized = " ".join(key.partition(":")[2].replace("-", " ") for key in sorted(seen))
    return next((label for label, pattern in GROUPS.items() if re.search(pattern, normalized)), FALLBACK)


def localize(db: Database, raw_categories: dict[str, str], taxonomy: dict) -> tuple[int, int]:
    resolved = {tag: translated_category(tag, taxonomy) for tag in set(raw_categories.values())}
    with db.connect() as connection:
        connection.execute("BEGIN IMMEDIATE")
        products = connection.execute("SELECT barcode FROM products").fetchall()
        if not products or any(row["barcode"] not in raw_categories for row in products):
            raise ValueError("Kaynak CSV, katalogdaki barkodların tamamını içermelidir.")
        assignments = [(resolved[raw_categories[row["barcode"]]], row["barcode"]) for row in products]
        connection.executemany(
            "INSERT OR IGNORE INTO categories(name) VALUES (?)",
            [(label,) for label in sorted({label for label, _ in assignments if label})],
        )
        connection.executemany(
            "UPDATE products SET category_id = (SELECT id FROM categories WHERE name = ?) WHERE barcode = ?",
            assignments,
        )
        connection.execute("DELETE FROM categories WHERE NOT EXISTS (SELECT 1 FROM products WHERE category_id = categories.id)")
        connection.execute("""
            INSERT INTO settings(key, value) VALUES ('catalog_locale', 'tr')
            ON CONFLICT(key) DO UPDATE SET value = excluded.value
        """)
        count = connection.execute("SELECT count(*) FROM categories").fetchone()[0]
    return count, sum(label == FALLBACK for label, _ in assignments)


def main() -> None:
    parser = argparse.ArgumentParser(description="Türkiye kataloğundaki kategori adlarını yerelleştir.")
    parser.add_argument("input", type=Path)
    parser.add_argument("taxonomy", type=Path)
    parser.add_argument("--db", required=True, type=Path)
    args = parser.parse_args()
    if not args.db.is_file():
        parser.error("Paketlenecek SQLite kataloğunun yolunu girin.")
    taxonomy = json.loads(args.taxonomy.read_text(encoding="utf-8"))
    taxonomy = {category_key(key): node for key, node in taxonomy.items()}
    with source(str(args.input)) as stream:
        raw = {(row.get("code") or row.get("barcode") or "").strip(): (row.get("category") or "")
               for row in csv.DictReader(stream)}
    count, fallback = localize(Database(args.db), raw, taxonomy)
    print(f"Türkçe kategori: {count} | Diğer ürünler: {fallback}")


if __name__ == "__main__":
    main()
