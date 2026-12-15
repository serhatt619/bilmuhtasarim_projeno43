import sqlite3

from app.database.connection import Database


class HistoryRepository:
    def __init__(self, db: Database):
        self.db = db

    def record(self, barcode: str) -> int | None:
        with self.db.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute("SELECT id, name FROM products WHERE barcode = ?", (barcode,)).fetchone()
            product_id = row["id"] if row else None
            connection.execute(
                """INSERT INTO scan_history(barcode, product_id, is_successful, product_name)
                VALUES (?, ?, ?, ?)""",
                (barcode, product_id, int(row is not None), row["name"] if row else None),
            )
            return product_id

    def list(self, offset: int = 0, limit: int = 31, successful: bool = False) -> list[sqlite3.Row]:
        where = " WHERE h.is_successful = 1" if successful else ""
        with self.db.connect() as connection:
            return connection.execute(
                """SELECT h.*, coalesce(p.name, h.product_name) AS name FROM scan_history h
                LEFT JOIN products p ON p.id = h.product_id"""
                + where + " ORDER BY h.id DESC LIMIT ? OFFSET ?", (limit, offset),
            ).fetchall()

    def delete(self, record_id: int | None = None) -> None:
        with self.db.connect() as connection:
            if record_id is None:
                connection.execute("DELETE FROM scan_history")
            else:
                connection.execute("DELETE FROM scan_history WHERE id = ?", (record_id,))

