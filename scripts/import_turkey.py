"""Build a fresh Türkiye catalog from a country-tagged Open Food Facts CSV."""

import argparse
import csv
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Iterable, Iterator

from scripts.import_products import import_rows, source
from app.database.connection import Database
from app.repositories.settings_repository import SettingsRepository

SOURCE = "Open Food Facts · Türkiye · ODbL 1.0"
MARKET_TAG = "en:turkey"
PLACEHOLDERS = {
    "aa", "aaa", "deneme", "deneme ürünü", "dummy", "fake", "fake product", "n/a",
    "test", "test product", "test ürünü", "unknown", "ürün",
}


def valid_gtin(code: str) -> bool:
    if not re.fullmatch(r"[0-9]{8}|[0-9]{12,14}", code):
        return False
    return sum(
        int(digit) * (3 if index % 2 else 1) for index, digit in enumerate(reversed(code))
    ) % 10 == 0


def display_tag(tag: str) -> str:
    if tag == MARKET_TAG:
        return "Türkiye"
    return re.sub(r"^[a-z]{2}:", "", tag).replace("-", " ").strip()


def turkey_products(rows: Iterable[dict[str, str]]) -> Iterator[dict[str, str]]:
    for row in rows:
        countries = {tag.strip() for tag in (row.get("countries_tags") or "").split(",")}
        if MARKET_TAG not in countries:
            continue
        code = (row.get("code") or row.get("barcode") or "").strip()
        name = (row.get("product_name_tr") or row.get("product_name") or "").strip()
        if not valid_gtin(code) or len(name) < 2 or not any(char.isalpha() for char in name):
            continue
        if name.casefold() in PLACEHOLDERS or name.casefold().startswith("fake product "):
            continue
        yield {
            **row, "barcode": code, "name": name,
            "category": display_tag(row.get("category") or ""),
            "country": ", ".join(filter(None, map(display_tag, (row.get("origins") or "").split(",")))),
        }


def main() -> None:
    parser = argparse.ArgumentParser(description="Open Food Facts CSV'sinden yeni Türkiye kataloğu oluştur.")
    parser.add_argument("input", type=Path)
    parser.add_argument("--db", required=True, type=Path)
    args = parser.parse_args()
    target = args.db.resolve()
    if target.exists():
        parser.error("Yeni katalog için başka bir dosya yolu girin.")
    target.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=target.parent) as directory:
        db = Database(Path(directory) / "catalog.db")
        db.initialize()
        with source(str(args.input)) as stream:
            rows = list(csv.DictReader(stream))
        added, duplicate, _ = import_rows(db, turkey_products(rows), label=SOURCE)
        if not added:
            parser.error("CSV'de Türkiye satış etiketli, adı ve geçerli GTIN'i olan ürün bulunamadı.")
        SettingsRepository(db).set("catalog_market", "TR")
        db.path.replace(target)
    print(f"Kaynak satır: {len(rows)} | Katalog: {added} | Tekrar: {duplicate} | Ayıklanan: {len(rows) - added - duplicate}")


if __name__ == "__main__":
    main()
