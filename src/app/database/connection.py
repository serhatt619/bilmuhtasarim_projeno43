import sqlite3
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from typing import Iterator

SCHEMA = Path(__file__).parent
MIGRATIONS = (
    SCHEMA / "schema.sql",
    SCHEMA / "migrations/002.sql",
    SCHEMA / "migrations/003.sql",
    SCHEMA / "migrations/004.sql",
    SCHEMA / "migrations/005.sql",
    SCHEMA / "migrations/006.sql",
)
LEGACY_CATALOG = "0e7a60eadd7f32f59aca5c4acd030ee3bd1a565e4b05c19ab8671519bb446846"


def replace_legacy_catalog(connection: sqlite3.Connection) -> None:
    existing = connection.execute(
        "SELECT value FROM main.settings WHERE key = 'catalog_source'"
    ).fetchone()
    incoming = connection.execute(
        "SELECT value FROM catalog.settings WHERE key = 'catalog_market'"
    ).fetchone()
    if not existing or existing[0] != "Open Food Facts · ODbL 1.0" or not incoming or incoming[0] != "TR":
        return
    barcodes = connection.execute("SELECT barcode FROM products ORDER BY barcode")
    if sha256("\n".join(row[0] for row in barcodes).encode("ascii")).hexdigest() != LEGACY_CATALOG:
        return
    if not connection.execute("SELECT 1 FROM catalog.products LIMIT 1").fetchone():
        raise sqlite3.DatabaseError("Türkiye kataloğu boş.")

    connection.execute("""
        INSERT INTO categories(name)
        SELECT name FROM catalog.categories WHERE 1
        ON CONFLICT(name) DO NOTHING
    """)
    connection.execute("""
        INSERT INTO products(barcode, name, brand, category_id, price, description, manufacturer, country)
        SELECT p.barcode, p.name, p.brand, c.id, p.price, p.description, p.manufacturer, p.country
        FROM catalog.products p
        LEFT JOIN catalog.categories original ON original.id = p.category_id
        LEFT JOIN main.categories c ON c.name = original.name
        WHERE 1
        ON CONFLICT(barcode) DO UPDATE SET
            name = excluded.name,
            brand = excluded.brand,
            category_id = excluded.category_id,
            price = excluded.price,
            description = excluded.description,
            manufacturer = excluded.manufacturer,
            country = excluded.country,
            updated_at = CURRENT_TIMESTAMP
    """)
    connection.execute("DELETE FROM main.products WHERE barcode NOT IN (SELECT barcode FROM catalog.products)")
    connection.execute("DELETE FROM main.categories WHERE id NOT IN (SELECT category_id FROM products WHERE category_id IS NOT NULL)")
    connection.execute("""
        INSERT INTO settings
        SELECT * FROM catalog.settings WHERE key IN ('catalog_source', 'catalog_market', 'catalog_locale')
        ON CONFLICT(key) DO UPDATE SET value = excluded.value
    """)


def localize_installed_categories(connection: sqlite3.Connection) -> None:
    settings = dict(connection.execute("SELECT key, value FROM main.settings"))
    incoming = connection.execute(
        "SELECT value FROM catalog.settings WHERE key = 'catalog_locale'"
    ).fetchone()
    if settings.get("catalog_market") != "TR" or not incoming or settings.get("catalog_locale") == incoming[0]:
        return

    connection.execute("""
        INSERT INTO main.categories(name)
        SELECT name FROM catalog.categories WHERE 1
        ON CONFLICT(name) DO NOTHING
    """)
    connection.execute("""
        UPDATE main.products
        SET category_id = (
            SELECT translated.id FROM catalog.products AS seed
            JOIN catalog.categories AS original ON original.id = seed.category_id
            JOIN main.categories AS translated ON translated.name = original.name
            WHERE seed.barcode = products.barcode
        )
        WHERE barcode IN (SELECT barcode FROM catalog.products)
    """)
    connection.execute("""
        DELETE FROM main.categories
        WHERE NOT EXISTS (SELECT 1 FROM main.products WHERE category_id = categories.id)
    """)
    connection.execute("""
        INSERT INTO main.settings(key, value) VALUES ('catalog_locale', ?)
        ON CONFLICT(key) DO UPDATE SET value = excluded.value
    """, (incoming[0],))


class Database:
    def __init__(self, path: Path):
        self.path = path

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path, timeout=8)
        try:
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys = ON")
            connection.create_function(
                "fold", 1, lambda value: value.replace("İ", "i").casefold() if value else "",
                deterministic=True,
            )
            with connection:
                yield connection
        finally:
            connection.close()

    def initialize(self, seed: Path | None = None) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as connection:
            if seed and seed.is_file():
                connection.execute("ATTACH DATABASE ? AS catalog", (str(seed),))
            connection.execute("BEGIN IMMEDIATE")
            version = connection.execute("PRAGMA user_version").fetchone()[0]
            if version > len(MIGRATIONS):
                raise sqlite3.DatabaseError("Veritabanı daha yeni bir uygulama sürümü gerektiriyor.")
            for index, migration in enumerate(MIGRATIONS[version:], version + 1):
                for statement in migration.read_text(encoding="utf-8").split(";"):
                    if statement.strip():
                        connection.execute(statement)
                connection.execute(f"PRAGMA user_version = {index}")
            if not seed or not seed.is_file():
                return
            if version == 0:
                connection.execute("INSERT INTO categories SELECT * FROM catalog.categories")
                connection.execute("INSERT INTO products SELECT * FROM catalog.products")
                connection.execute(
                    """INSERT INTO settings SELECT * FROM catalog.settings
                    WHERE key IN ('catalog_source', 'catalog_market', 'catalog_locale')"""
                )
            else:
                replace_legacy_catalog(connection)
                localize_installed_categories(connection)
            if connection.execute(
                "SELECT 1 FROM catalog.sqlite_master WHERE type = 'table' AND name = 'product_facts'"
            ).fetchone():
                connection.execute("""
                    INSERT INTO main.product_facts (
                        product_id, kind, energy_kcal, fat_g, saturated_fat_g, carbohydrates_g,
                        sugars_g, fiber_g, protein_g, salt_g, nicotine_mg, tar_mg,
                        carbon_monoxide_mg, package_year, source_url
                    )
                    SELECT installed.id, facts.kind, facts.energy_kcal, facts.fat_g, facts.saturated_fat_g,
                           facts.carbohydrates_g, facts.sugars_g, facts.fiber_g, facts.protein_g,
                           facts.salt_g, facts.nicotine_mg, facts.tar_mg, facts.carbon_monoxide_mg,
                           facts.package_year, facts.source_url
                    FROM catalog.product_facts facts
                    JOIN catalog.products seed ON seed.id = facts.product_id
                    JOIN main.products installed ON installed.barcode = seed.barcode
                    WHERE 1 ON CONFLICT(product_id) DO NOTHING
                """)

