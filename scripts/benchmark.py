import argparse
import sqlite3
import statistics as timing
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter_ns

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from app.database.connection import Database
from app.models import Search
from app.repositories.history_repository import HistoryRepository
from app.repositories.product_repository import ProductRepository
from app.services.barcode_service import BarcodeService
from app.services.statistics_service import statistics

COUNT = 10_000


def measure(label, operation, repeats):
    values = []
    for _ in range(repeats):
        start = perf_counter_ns()
        operation()
        values.append((perf_counter_ns() - start) / 1_000_000)
    p95 = sorted(values)[(95 * len(values) + 99) // 100 - 1]
    print(f"{label}: medyan {timing.median(values):.3f} ms | p95 {p95:.3f} ms (n={repeats})")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=Path, help="Hazır katalog kullanılacaksa dosya yolu")
    args = parser.parse_args()
    with TemporaryDirectory() as directory:
        root = Path(directory)
        seed = args.seed or root / "synthetic.db"
        if args.seed is None:
            db = Database(seed)
            db.initialize()
            with db.connect() as connection:
                connection.execute("INSERT INTO categories(name) VALUES ('Benchmark')")
                connection.executemany("""
                    INSERT INTO products(barcode, name, brand, category_id, price)
                    VALUES (?, ?, 'Benchmark', 1, ?)
                """, ((f"{index:013d}", f"Sentetik ürün {index:04}", index) for index in range(COUNT)))
        db = Database(root / "benchmark.db")
        db.initialize(seed)
        with db.connect() as connection:
            products = connection.execute("SELECT barcode, name, brand, category_id FROM products LIMIT 100").fetchall()
            total = connection.execute("SELECT count(*) FROM products").fetchone()[0]
            print(f"SQLite {sqlite3.sqlite_version} | {total} ürün | "
                  + ("gerçek katalog" if args.seed else "sentetik benchmark verisi"))
        repo = ProductRepository(db)
        scanner = BarcodeService(HistoryRepository(db))
        sample = products[0]
        start = perf_counter_ns()
        scanner.scan(sample["barcode"])
        print(f"İlk tekil sorgu: {(perf_counter_ns() - start) / 1_000_000:.3f} ms")
        measure("Tekil barkod + geçmiş kaydı", lambda: scanner.scan(sample["barcode"]), 50)

        def batch():
            for product in products:
                scanner.scan(product["barcode"])

        def startup():
            target = root / "startup.db"
            Database(target).initialize(seed)
            target.unlink()

        measure("Ardışık 100 barkod", batch, 8)
        measure("Ada göre arama", lambda: repo.search(Search(query=sample["name"][:6])), 30)
        measure("Marka ve kategori filtresi", lambda: repo.search(
            Search(brand=sample["brand"] or "", category=sample["category_id"])), 30)
        measure("İstatistikler", lambda: statistics(db), 30)
        measure("İlk başlangıç ve katalog kopyalama", startup, 10)
        measure("Mevcut veritabanı başlangıcı", lambda: db.initialize(seed), 30)


if __name__ == "__main__":
    main()

