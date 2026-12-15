import sqlite3

from app.database.connection import Database
from app.repositories.product_repository import FIELDS


class FavoriteRepository:
    def __init__(self, db: Database):
        self.db = db

    def set(self, product_id: int, active: bool) -> None:
        with self.db.connect() as connection:
            if active:
                connection.execute(
                    "INSERT INTO favorites(product_id) VALUES (?) ON CONFLICT(product_id) DO NOTHING",
                    (product_id,),
                )
            else:
                connection.execute("DELETE FROM favorites WHERE product_id = ?", (product_id,))

    def list(self, offset: int = 0) -> list[sqlite3.Row]:
        with self.db.connect() as connection:
            return connection.execute(
                FIELDS + " JOIN favorites f ON f.product_id = p.id ORDER BY f.id DESC LIMIT 31 OFFSET ?",
                (offset,),
            ).fetchall()

