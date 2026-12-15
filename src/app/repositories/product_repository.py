import sqlite3

from app.database.connection import Database
from app.models import Search

COLUMNS = """p.*, c.name AS category,
    EXISTS(SELECT 1 FROM favorites f WHERE f.product_id = p.id) AS favorite,
    COALESCE(s.quantity, 0) AS stock_quantity"""
PRODUCTS = """FROM products p LEFT JOIN categories c ON c.id = p.category_id
    LEFT JOIN stock_levels s ON s.product_id = p.id"""
FIELDS = f"SELECT {COLUMNS} {PRODUCTS}"
SORTS = {
    "name": "p.name COLLATE NOCASE", "reverse": "p.name COLLATE NOCASE DESC",
    "barcode": "p.barcode", "price": "p.price IS NULL, p.price",
    "price_desc": "p.price IS NULL, p.price DESC",
    "stock": "s.quantity DESC, p.name COLLATE NOCASE",
}
PAGE_SIZE = 30


class ProductRepository:
    def __init__(self, db: Database):
        self.db = db

    def get(self, product_id: int) -> sqlite3.Row | None:
        with self.db.connect() as connection:
            return connection.execute(f"""
                SELECT {COLUMNS}, facts.* {PRODUCTS}
                LEFT JOIN product_facts facts ON facts.product_id = p.id WHERE p.id = ?
            """, (product_id,)).fetchone()

    def categories(self) -> list[sqlite3.Row]:
        with self.db.connect() as connection:
            return connection.execute("SELECT * FROM categories ORDER BY name").fetchall()

    def search(self, filters: Search) -> list[sqlite3.Row]:
        conditions = []
        parameters = []
        if filters.stock_tracked:
            conditions.append("s.product_id IS NOT NULL")
        if filters.query:
            conditions.append("(instr(fold(p.name), fold(?)) > 0 OR instr(p.barcode, ?) > 0)")
            parameters.extend((filters.query, filters.query))
        for clause, value in (
            ("p.brand = ? COLLATE NOCASE", filters.brand or None),
            ("p.category_id = ?", filters.category),
            ("p.price >= ?", filters.minimum),
            ("p.price <= ?", filters.maximum),
        ):
            if value is not None:
                conditions.append(clause)
                parameters.append(value)
        where = " WHERE " + " AND ".join(conditions) if conditions else ""
        order = SORTS.get(filters.sort, SORTS["name"])
        with self.db.connect() as connection:
            return connection.execute(
                FIELDS + where + f" ORDER BY {order}, p.id LIMIT ? OFFSET ?",
                (*parameters, PAGE_SIZE + 1, filters.offset),
            ).fetchall()

