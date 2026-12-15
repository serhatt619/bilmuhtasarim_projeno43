import io
import socket
import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest

from app.config import ASSETS
from app.database import connection as database_module
from app.database.connection import Database
from app.models import Search
from app.repositories.favorite_repository import FavoriteRepository
from app.repositories.history_repository import HistoryRepository
from app.repositories.product_repository import ProductRepository
from app.repositories.settings_repository import SettingsRepository
from app.services.barcode_service import BarcodeService
from app.services.product_service import price_in_cents, search_parameters
from app.services.statistics_service import statistics
from scripts.import_products import import_rows, records
from scripts.import_turkey import turkey_products


@pytest.fixture
def db(tmp_path):
    database = Database(tmp_path / "test.db")
    database.initialize()
    rows = iter([
        {"barcode": "00001234", "name": "İçecek", "brand": "A", "category": "Sıvı", "price": "15,50"},
        {"barcode": "12345678", "name": "Çay", "brand": "B", "category": "Sıvı", "price": "25"},
        {"barcode": "33333333", "name": "Un", "brand": "B", "category": "Gıda"},
    ])
    assert import_rows(database, rows) == (3, 0, 0)
    return database


@pytest.mark.parametrize("barcode", ["", " ", "123", "１２３４５６７８", "34AB", "' OR 1=1 --"])
def test_invalid_barcode(db, barcode):
    history = HistoryRepository(db)
    with pytest.raises(ValueError):
        BarcodeService(history).scan(barcode)
    assert history.list() == []


def test_product_facts_upgrade_matches_barcode_and_keeps_stock(tmp_path):
    db = Database(tmp_path / "existing.db")
    db.initialize()
    with db.connect() as connection:
        connection.execute("DROP TABLE product_facts")
        connection.execute("PRAGMA user_version = 5")
        connection.execute("INSERT INTO products(id, barcode, name) VALUES (9999, '8690766086473', 'Rulokat')")
        connection.execute("INSERT INTO stock_levels(product_id, quantity) VALUES (9999, 7)")
    db.initialize(ASSETS / "catalog.db")
    product = ProductRepository(db).get(9999)
    assert (product["energy_kcal"], product["sugars_g"], product["stock_quantity"]) == (499, 42, 7)


def test_offline_scan_and_history(db, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Çevrimdışı işlem ağ soketi açtı")

    monkeypatch.setattr(socket, "socket", forbidden)
    history = HistoryRepository(db)
    service = BarcodeService(history)
    found = service.scan("00001234")
    missing = service.scan("99999999")
    again = service.scan(found.barcode)
    assert found == again and found.product_id == 1
    assert missing.product_id is None
    rows = history.list()
    assert [row["is_successful"] for row in rows] == [1, 0, 1]
    assert rows[0]["scanned_at"]
    history.delete(rows[1]["id"])
    assert len(history.list()) == 2
    history.delete()
    assert history.list() == []


@pytest.mark.parametrize(("filters", "barcodes"), [
    (Search(query="içecek"), ["00001234"]),
    (Search(query="0000"), ["00001234"]),
    (Search(brand="b", category=1), ["12345678"]),
    (Search(minimum=1550, maximum=1550), ["00001234"]),
    (Search(sort="price_desc"), ["12345678", "00001234", "33333333"]),
    (Search(query="%' OR 1=1 --"), []),
    (Search(sort="'; DROP TABLE products;--", offset=1), ["12345678", "00001234"]),
])
def test_search(db, filters, barcodes):
    assert [row["barcode"] for row in ProductRepository(db).search(filters)] == barcodes


@pytest.mark.parametrize("value", ["nan", "inf", "-1", "1,001", "1e1000000"])
def test_invalid_price(value):
    with pytest.raises(ValueError):
        price_in_cents(value)


def test_price_range():
    with pytest.raises(ValueError):
        search_parameters("", "", "", "2", "1", "name", 0)


def test_favorites_statistics_and_integrity(db):
    favorites = FavoriteRepository(db)
    with ThreadPoolExecutor(max_workers=5) as executor:
        list(executor.map(lambda _: favorites.set(1, True), range(5)))
    assert [row["id"] for row in favorites.list()] == [1]
    with pytest.raises(sqlite3.IntegrityError):
        favorites.set(999, True)
    barcode = BarcodeService(HistoryRepository(db))
    barcode.scan("00001234")
    barcode.scan("00001234")
    barcode.scan("99999999")
    counts = statistics(db)
    assert (counts.products, counts.categories, counts.scans, counts.successful,
            counts.failed, counts.favorites) == (3, 2, 3, 2, 1, 1)
    assert counts.distribution == [("Sıvı", 2), ("Gıda", 1)]
    assert counts.popular == [("İçecek · 00001234", 2)]
    favorites.set(1, False)
    assert favorites.list() == []


def test_seed_and_settings_persist(db, tmp_path):
    path = tmp_path / "user.db"
    target = Database(path)
    target.initialize(db.path)
    settings = SettingsRepository(target)
    settings.set("theme", "dark")
    settings.set("auto", "0")
    FavoriteRepository(target).set(1, True)
    BarcodeService(HistoryRepository(target)).scan("00001234")
    reopened = Database(path)
    reopened.initialize(db.path)
    assert SettingsRepository(reopened).get("theme") == "dark"
    assert SettingsRepository(reopened).get("auto") == "0"
    assert statistics(reopened).favorites == 1
    assert statistics(reopened).scans == 1
    assert statistics(reopened).products == 3


def test_migrate_v1_preserves_data(tmp_path):
    db = Database(tmp_path / "v1.db")
    with db.connect() as connection:
        connection.executescript((database_module.SCHEMA / "schema.sql").read_text(encoding="utf-8"))
        connection.execute("INSERT INTO products(barcode, name) VALUES ('00001234', 'Eski ürün')")
        connection.execute(
            "INSERT INTO scan_history(barcode, product_id, is_successful) VALUES ('00001234', 1, 1)"
        )
        connection.execute("PRAGMA user_version = 1")
    db.initialize()
    assert ProductRepository(db).get(1)["barcode"] == "00001234"
    with db.connect() as connection:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == 6
        assert connection.execute("SELECT product_name FROM scan_history").fetchone()[0] == "Eski ürün"


def test_replacing_stock_catalog_preserves_history_and_matching_favorites(db, tmp_path, monkeypatch):
    import hashlib

    user = Database(tmp_path / "user.db")
    user.initialize(db.path)
    settings = SettingsRepository(user)
    settings.set("catalog_source", "Open Food Facts · ODbL 1.0")
    settings.set("theme", "dark")
    scanner = BarcodeService(HistoryRepository(user))
    scanner.scan("00001234")
    scanner.scan("12345678")
    FavoriteRepository(user).set(1, True)
    FavoriteRepository(user).set(2, True)
    monkeypatch.setattr(
        database_module, "LEGACY_CATALOG",
        hashlib.sha256(b"00001234\n12345678\n33333333").hexdigest(),
    )

    seed = Database(tmp_path / "turkey.db")
    seed.initialize()
    import_rows(seed, iter([
        {"barcode": "12345678", "name": "Çay", "brand": "Yerel"},
        {"barcode": "8691381000486", "name": "Maden suyu", "category": "İçecek"},
    ]), label="Türkiye")
    SettingsRepository(seed).set("catalog_market", "TR")

    user.initialize(seed.path)
    user.initialize(seed.path)
    assert settings.get("theme") == "dark"
    assert settings.get("catalog_source") == "Türkiye"
    assert [row["barcode"] for row in ProductRepository(user).search(Search(sort="barcode"))] == [
        "12345678", "8691381000486",
    ]
    assert [row["id"] for row in FavoriteRepository(user).list()] == [2]
    history = HistoryRepository(user).list()
    assert [(row["product_id"], row["is_successful"], row["name"]) for row in history] == [
        (2, 1, "Çay"), (None, 1, "İçecek"),
    ]


def test_connection_failure(tmp_path):
    with pytest.raises(sqlite3.OperationalError):
        with Database(tmp_path / "missing" / "file.db").connect():
            pytest.fail("Geçersiz dizinde bağlantı açıldı")


def test_turkey_import_uses_country_tag_and_valid_gtins():
    rows = [
        {"code": "0000105000011", "product_name_tr": "Çay", "countries_tags": "en:france,en:turkey"},
        {"code": "8690766086473", "product_name_tr": "Gofret", "countries_tags": "en:germany"},
        {"code": "8690766086474", "product_name_tr": "Gofret", "countries_tags": "en:turkey"},
        {"code": "8690766086473", "product_name_tr": "Deneme", "countries_tags": "en:turkey"},
    ]
    assert [(row["barcode"], row["name"]) for row in turkey_products(rows)] == [("0000105000011", "Çay")]


@pytest.mark.parametrize(("format_name", "payload"), [
    ("csv", "barcode,name\n00009999,İrmik\n00009999,İrmik\nabc,Hatalı\n"),
    ("json", '[{"barcode":"00009999","name":"İrmik"},{"barcode":"00009999","name":"İrmik"},{"barcode":1234,"name":"Hatalı"}]'),
])
def test_import(db, format_name, payload):
    assert import_rows(db, records(io.StringIO(payload), format_name)) == (1, 1, 1)
    assert ProductRepository(db).search(Search(query="00009999"))[0]["name"] == "İrmik"

