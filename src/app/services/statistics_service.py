from dataclasses import dataclass

from app.database.connection import Database


@dataclass(frozen=True)
class Statistics:
    products: int
    categories: int
    scans: int
    successful: int
    failed: int
    favorites: int
    distribution: list[tuple[str, int]]
    popular: list[tuple[str, int]]


def statistics(db: Database, charts: bool = True) -> Statistics:
    with db.connect() as connection:
        connection.execute("BEGIN")
        products, categories, favorites = connection.execute("""
            SELECT (SELECT count(*) FROM products), (SELECT count(*) FROM categories),
                   (SELECT count(*) FROM favorites)
        """).fetchone()
        scans, successful = connection.execute("""
            SELECT count(*), coalesce(sum(is_successful), 0) FROM scan_history
        """).fetchone()
        distribution, popular = [], []
        if charts:
            distribution = [tuple(row) for row in connection.execute("""
                SELECT coalesce(c.name, 'Kategorisiz'), count(*)
                FROM products p LEFT JOIN categories c ON c.id = p.category_id
                GROUP BY p.category_id ORDER BY count(*) DESC, 1
            """)]
            popular = [tuple(row) for row in connection.execute("""
                SELECT p.name || ' · ' || p.barcode, count(*)
                FROM scan_history h JOIN products p ON p.id = h.product_id
                WHERE h.is_successful = 1 GROUP BY p.id ORDER BY count(*) DESC, p.id LIMIT 10
            """)]
    return Statistics(products, categories, scans, successful, scans - successful,
                      favorites, distribution, popular)

