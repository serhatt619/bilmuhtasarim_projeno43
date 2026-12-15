import argparse
import csv
import gzip
import io
import json
import sys
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, TextIO
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from app.database.connection import Database
from app.services.barcode_service import validate_barcode
from app.services.product_service import price_in_cents

OFF_URL = "https://static.openfoodfacts.org/data/en.openfoodfacts.org.products.csv.gz"


@contextmanager
def source(file: str) -> Iterator[TextIO]:
    if file == "open-food-facts":
        request = Request(OFF_URL, headers={"User-Agent": "Okiyici academic dataset importer/1.0"})
        with urlopen(request, timeout=30) as response:
            with io.TextIOWrapper(gzip.GzipFile(fileobj=response), encoding="utf-8-sig") as stream:
                yield stream
    else:
        opener = gzip.open if file.endswith(".gz") else open
        with opener(file, "rt", encoding="utf-8-sig", newline="") as stream:
            yield stream


def records(stream: TextIO, format_name: str) -> Iterator[dict]:
    if format_name in ("csv", "tsv"):
        csv.field_size_limit(10_000_000)
        yield from csv.DictReader(stream, delimiter="\t" if format_name == "tsv" else ",")
    elif format_name == "jsonl":
        for line in stream:
            if line.strip():
                yield json.loads(line)
    else:
        data = json.load(stream)
        yield from data["products"] if isinstance(data, dict) else data


def clean(record: dict, *keys: str) -> str | None:
    for key in keys:
        value = record.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def import_rows(db: Database, rows: Iterator[dict], limit: int = 0,
                label: str = "Yerel veri seti") -> tuple[int, int, int]:
    inserted = duplicate = invalid = 0
    with db.connect() as connection:
        connection.execute("BEGIN IMMEDIATE")
        for row in rows:
            if not isinstance(row, dict):
                invalid += 1
                continue
            try:
                barcode = validate_barcode(clean(row, "barcode", "code") or "")
                name = clean(row, "product_name_tr", "name", "product_name")
                if not name:
                    raise ValueError("Ürün adı eksik")
                price = price_in_cents(str(row["price"])) if row.get("price") is not None else None
            except ValueError:
                invalid += 1
                continue
            if connection.execute("SELECT 1 FROM products WHERE barcode = ?", (barcode,)).fetchone():
                duplicate += 1
                continue
            category = clean(row, "category", "main_category_en", "main_category", "categories")
            category_id = None
            if category:
                category = category.split(",")[0].removeprefix("en:").strip()
                if category:
                    connection.execute("INSERT OR IGNORE INTO categories(name) VALUES (?)", (category,))
                    category_id = connection.execute(
                        "SELECT id FROM categories WHERE name = ?", (category,),
                    ).fetchone()[0]
            connection.execute("""
                INSERT INTO products(barcode, name, brand, category_id, price, description, manufacturer, country)
                VALUES(?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                barcode, name, clean(row, "brand", "brands"), category_id, price,
                clean(row, "description", "generic_name_tr", "generic_name"), clean(row, "manufacturer"),
                clean(row, "country", "origins"),
            ))
            inserted += 1
            if inserted == limit:
                break
        if inserted:
            connection.execute("""
                INSERT INTO settings VALUES ('catalog_source', ?)
                ON CONFLICT(key) DO UPDATE SET value =
                    CASE WHEN value = excluded.value THEN value ELSE value || ' + ' || excluded.value END
            """, (label,))
    return inserted, duplicate, invalid


def main() -> None:
    parser = argparse.ArgumentParser(description="CSV, TSV veya JSON dosyasından ürün aktar.")
    parser.add_argument("source", help="Veri dosyası veya open-food-facts")
    parser.add_argument("--format", choices=("csv", "tsv", "json", "jsonl"))
    parser.add_argument("--db", type=Path, default=Path("src/assets/catalog.db"))
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--label", default="Yerel veri seti")
    args = parser.parse_args()
    remote = args.source == "open-food-facts"
    format_name = args.format or ("tsv" if remote else Path(args.source.removesuffix(".gz")).suffix[1:])
    if format_name not in ("csv", "tsv", "json", "jsonl") or args.limit < 0:
        parser.error("Desteklenen bir biçim ve negatif olmayan bir sınır girin.")
    db = Database(args.db)
    db.initialize()
    with source(args.source) as stream:
        added, duplicate, invalid = import_rows(
            db, records(stream, format_name), args.limit,
            "Open Food Facts · ODbL 1.0" if remote else args.label,
        )
    print(f"Eklenen: {added} | Tekrar: {duplicate} | Geçersiz: {invalid}")


if __name__ == "__main__":
    main()

