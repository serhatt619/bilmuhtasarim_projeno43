"""Add barcode-matched nutrition and archived cigarette emissions to a catalog."""

import argparse
import csv
import re
import sqlite3
import sys
from math import isfinite
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from app.database.connection import Database

NUTRIENTS = (
    "energy_kcal", "fat_g", "saturated_fat_g", "carbohydrates_g",
    "sugars_g", "fiber_g", "protein_g", "salt_g",
)
EMISSIONS = ("nicotine_mg", "tar_mg", "carbon_monoxide_mg")
TOBACCO_CODES = {"8691693041030", "86918091", "86935258"}
CHOCOLATE_TAGS = {"en:chocolates", "en:chocolate-spreads", "en:chocolate-biscuits", "en:wafers"}
NON_SOLIDS = {"en:beverages", "en:beverages-and-beverages-preparations", "en:milks", "en:frozen-desserts", "en:ice-creams"}


def read_rows(path: Path, key: str) -> dict:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return {row[key]: row for row in csv.DictReader(stream)}


def number(text: str, maximum: int) -> float | None:
    if not text.strip():
        return None
    value = float(text)
    return round(value, 4) if isfinite(value) and 0 <= value <= maximum else None


def nutrition_values(row: dict) -> dict:
    if row.get("no_nutrition_data", "").lower() in {"1", "true", "yes", "on"}:
        return {}
    result = {key: number(row.get(key, ""), 900 if key == "energy_kcal" else 100) for key in NUTRIENTS}
    energy = result["energy_kcal"]
    if energy is not None and energy < 200:
        return {}
    if sum(result[key] or 0 for key in ("fat_g", "carbohydrates_g", "protein_g")) > 105:
        return {}
    for part, total in (("sugars_g", "carbohydrates_g"), ("saturated_fat_g", "fat_g")):
        if result[part] is not None and result[total] is not None and result[part] > result[total] + 0.5:
            result[part] = None
    return {key: value for key, value in result.items() if value is not None}


def enrich_catalog(db: Path, open_food_facts: Path, tobacco_csv: Path) -> None:
    nutrition = read_rows(open_food_facts, "code")
    tobacco = read_rows(tobacco_csv, "barcode")
    fields = ("product_id", "kind", *NUTRIENTS, *EMISSIONS, "package_year", "source_url")
    insert = f"INSERT INTO product_facts ({', '.join(fields)}) VALUES ({', '.join('?' for _ in fields)})"
    records = []
    if not db.is_file():
        raise FileNotFoundError(db)
    Database(db).initialize()
    with sqlite3.connect(db.resolve().as_uri() + "?mode=rw", uri=True) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        products = connection.execute("""
            SELECT products.id, barcode, products.name, COALESCE(categories.name, '')
            FROM products LEFT JOIN categories ON categories.id = products.category_id
        """).fetchall()
        for product_id, code, name, category in products:
            row = nutrition.get(code, {})
            tags = set(row.get("categories", "").lower().split(","))
            if code in tobacco or code in TOBACCO_CODES or "en:cigarettes" in tags:
                label = tobacco.get(code, {})
                values = {key: number(label.get(key, ""), 100) for key in EMISSIONS}
                records.append({"product_id": product_id, "kind": "tobacco", **values,
                                "package_year": label.get("package_year"), "source_url": label.get("source_url")})
            elif not (tags & NON_SOLIDS or re.search(r"\bkakaolu süt\b", name.lower())) and (
                tags & CHOCOLATE_TAGS or "çikolata" in category.lower() or "gofret" in category.lower()
            ):
                values = nutrition_values(row)
                records.append({"product_id": product_id, "kind": "nutrition", **values,
                                "source_url": f"https://world.openfoodfacts.org/product/{code}" if values else None})

        connection.executemany(insert + " ON CONFLICT(product_id) DO UPDATE SET " + ", ".join(
            f"{field} = excluded.{field}" for field in fields[1:]
        ), (tuple(row.get(field) for field in fields) for row in records))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("open_food_facts", type=Path, help="CSV export with the code and per-100-g nutrient columns")
    parser.add_argument("--tobacco", type=Path, default=ROOT / "data/tobacco-emissions.csv")
    parser.add_argument("--db", type=Path, required=True, help="Seed catalog SQLite database")
    args = parser.parse_args()
    enrich_catalog(args.db, args.open_food_facts, args.tobacco)


if __name__ == "__main__":
    main()
