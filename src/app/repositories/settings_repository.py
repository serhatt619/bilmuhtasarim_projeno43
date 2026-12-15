from app.database.connection import Database


class SettingsRepository:
    def __init__(self, db: Database):
        self.db = db

    def get(self, key: str, default: str = "") -> str:
        with self.db.connect() as connection:
            row = connection.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
            return row["value"] if row else default

    def set(self, key: str, value: str) -> None:
        with self.db.connect() as connection:
            connection.execute(
                """INSERT INTO settings VALUES (?, ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value""", (key, value),
            )

