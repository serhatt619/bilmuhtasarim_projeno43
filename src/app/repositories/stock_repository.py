import sqlite3

from app.database.connection import Database

MAX_QUANTITY = 2**63 - 1


class StockError(ValueError):
    pass


class StockRepository:
    def __init__(self, db: Database):
        self.db = db

    def state(self, product_id: int) -> tuple[int, list[sqlite3.Row]]:
        with self.db.connect() as connection:
            connection.execute("BEGIN")
            row = connection.execute(
                "SELECT quantity FROM stock_levels WHERE product_id = ?", (product_id,),
            ).fetchone()
            movements = connection.execute(
                """SELECT delta, quantity_after, created_at FROM stock_movements
                WHERE product_id = ? ORDER BY id DESC LIMIT 10""", (product_id,),
            ).fetchall()
        return (row[0] if row else 0), movements

    def adjust(self, product_id: int, delta: int, request_id: str | None = None) -> int:
        if type(delta) is not int or not delta or abs(delta) > MAX_QUANTITY:
            raise StockError("Geçerli bir işlem adedi girin.")

        with self.db.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            if request_id is not None:
                if not isinstance(request_id, str) or len(request_id) != 32:
                    raise StockError("Stok işlemi kimliği geçersiz.")
                previous = connection.execute(
                    "SELECT product_id, delta, quantity_after FROM stock_movements WHERE request_id = ?", (request_id,),
                ).fetchone()
                if previous is not None:
                    if (previous["product_id"], previous["delta"]) != (product_id, delta):
                        raise StockError("Bu işlem kimliği başka bir stok hareketine ait.")
                    return previous["quantity_after"]
            row = connection.execute("""
                SELECT COALESCE(s.quantity, 0)
                FROM products p LEFT JOIN stock_levels s ON s.product_id = p.id
                WHERE p.id = ?
            """, (product_id,)).fetchone()
            if row is None:
                raise StockError("Ürün katalogda bulunamadı.")
            quantity = row[0] + delta
            if quantity < 0:
                raise StockError(f"Yetersiz stok. Mevcut stok {row[0]} adet.")
            if quantity > MAX_QUANTITY:
                raise StockError("İşlem sonucunda stok adedi kayıt sınırını aşıyor.")

            connection.execute("""
                INSERT INTO stock_levels(product_id, quantity) VALUES (?, ?)
                ON CONFLICT(product_id) DO UPDATE SET quantity = excluded.quantity
            """, (product_id, quantity))
            connection.execute("""
                INSERT INTO stock_movements(product_id, delta, quantity_after, request_id) VALUES (?, ?, ?, ?)
            """, (product_id, delta, quantity, request_id))
        return quantity
