from concurrent.futures import ThreadPoolExecutor

import pytest

from app.database.connection import Database
from app.models import Search
from app.repositories.product_repository import ProductRepository
from app.repositories.stock_repository import MAX_QUANTITY, StockError, StockRepository
from app.services.stock_service import StockService
from scripts.import_products import import_rows
from scripts.localize_categories import localize


@pytest.fixture
def stock_db(tmp_path):
    db = Database(tmp_path / "test.db")
    db.initialize()
    import_rows(db, iter([
        {"barcode": "8690766086473", "name": "Rulokat", "category": "filled wafers"},
        {"barcode": "00001234", "name": "Çay", "category": "iced teas"},
    ]), label="Türkiye")
    return db


def test_stock_movements_and_tracking(stock_db):
    repo = StockRepository(stock_db)
    service = StockService(repo)
    assert repo.state(1) == (0, [])
    assert service.record(1, "12", incoming=True) == 12
    assert service.record(1, "5", incoming=False) == 7
    with pytest.raises(StockError, match="Yetersiz stok"):
        service.record(1, "8", incoming=False)
    assert service.record(1, "7", incoming=False) == 0
    quantity, changes = StockRepository(Database(stock_db.path)).state(1)
    assert quantity == 0
    assert [(row["delta"], row["quantity_after"]) for row in changes] == [(-7, 0), (-5, 7), (12, 12)]
    tracked = ProductRepository(stock_db).search(Search(stock_tracked=True))
    assert [(row["barcode"], row["stock_quantity"]) for row in tracked] == [("8690766086473", 0)]


@pytest.mark.parametrize("amount", ("", "0", "-3", "1.2", "٣", "99999999999999999999"))
def test_invalid_quantity_leaves_database_unchanged(stock_db, amount):
    repo = StockRepository(stock_db)
    with pytest.raises(StockError):
        StockService(repo).record(1, amount, incoming=True)
    assert repo.state(1) == (0, [])


def test_concurrent_stock_updates(stock_db):
    repo = StockRepository(stock_db)
    with ThreadPoolExecutor(max_workers=4) as executor:
        list(executor.map(lambda _: repo.adjust(1, 1), range(12)))
    assert repo.state(1)[0] == 12
    with stock_db.connect() as connection:
        assert connection.execute("SELECT count(*) FROM stock_movements").fetchone()[0] == 12


def test_stock_range_and_unknown_products(stock_db):
    repo = StockRepository(stock_db)
    assert repo.adjust(1, MAX_QUANTITY) == MAX_QUANTITY
    with pytest.raises(StockError):
        repo.adjust(1, 1)
    with pytest.raises(StockError):
        repo.adjust(999, 1)
    assert repo.state(1)[0] == MAX_QUANTITY


def test_category_upgrade_preserves_ids_and_stock(stock_db, tmp_path):
    with stock_db.connect() as connection:
        connection.execute("INSERT INTO settings VALUES ('catalog_market', 'TR')")
    repo = StockRepository(stock_db)
    repo.adjust(1, 6)

    seed = Database(tmp_path / "catalog.db")
    seed.initialize(stock_db.path)
    localize(seed, {"8690766086473": "en:Filled wafers", "00001234": "en:iced-teas"}, {})

    stock_db.initialize(seed.path)
    stock_db.initialize(seed.path)
    product = ProductRepository(stock_db).get(1)
    assert product["barcode"] == "8690766086473"
    assert product["category"] == "Dolgulu gofretler"
    assert product["stock_quantity"] == 6
    assert repo.state(1)[1][0]["delta"] == 6
    assert {row["name"] for row in ProductRepository(stock_db).categories()} == {
        "Dolgulu gofretler", "Soğuk çaylar",
    }
