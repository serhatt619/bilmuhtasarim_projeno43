import base64

import pytest

from app.config import ASSETS
from app.database.connection import Database
from app.models import Search
from app.repositories.stock_repository import StockError
from app.services.barcode_service import BarcodeService
from app.services.data_access import DataAccess
from app.services.shared_connection import SharedConnection, SharedConnectionError, SharedTransportError
from app.services.shared_server import SharedServer


@pytest.fixture
def shared(tmp_path):
    db = Database(tmp_path / "okiyici.db")
    db.initialize(ASSETS / "catalog.db")
    windows = DataAccess.local(db)
    server = SharedServer(windows, tmp_path, bind="127.0.0.1", port=0)
    server.start()
    connection = SharedConnection(f"127.0.0.1:{server.server_port}", server.code)
    try:
        yield windows, connection
    finally:
        server.shutdown()
        server.server_close()


def test_shared_stock_and_catalog(shared):
    windows, connection = shared
    phone = connection.data_access()
    scan = BarcodeService(phone.history).scan("8690766086473")
    product_id = scan.product_id
    assert windows.history.list()[0]["product_id"] == product_id
    product = phone.products.get(product_id)
    assert product["category"] == "Dolgulu gofretler"
    assert (product["kind"], product["energy_kcal"], product["sugars_g"]) == ("nutrition", 499, 42)
    assert phone.statistics(False).products == 10276

    request_id = "f" * 32
    assert phone.stock.adjust(product_id, 3, request_id) == 3
    assert phone.stock.adjust(product_id, 3, request_id) == 3
    assert windows.stock.state(product_id)[0] == 3
    assert windows.stock.adjust(product_id, -1) == 2
    assert phone.stock.adjust(product_id, -2) == 0
    assert windows.products.search(Search(stock_tracked=True))[0]["stock_quantity"] == 0
    assert phone.stock.state(product_id)[0] == 0
    assert [row["delta"] for row in windows.stock.state(product_id)[1]] == [-2, -1, 3]
    with pytest.raises(StockError, match="Yetersiz stok"):
        phone.stock.adjust(product_id, -1)

    phone.favorites.set(product_id, True)
    assert windows.favorites.list()[0]["id"] == product_id
    windows.settings.set("theme", "dark")
    assert phone.settings.get("theme") == "dark"


def test_phone_retries_stock_when_response_is_lost(shared, monkeypatch):
    windows, connection = shared
    product_id = BarcodeService(windows.history).scan("8690766086473").product_id
    original_call = SharedConnection.call
    attempts = 0

    def lose_first_response(client, operation, *args):
        nonlocal attempts
        result = original_call(client, operation, *args)
        attempts += 1
        if attempts == 1:
            raise SharedTransportError("Response lost after commit")
        return result

    monkeypatch.setattr(SharedConnection, "call", lose_first_response)
    assert connection.data_access().stock.adjust(product_id, 1, "a" * 32) == 1
    assert attempts == 2
    quantity, movements = windows.stock.state(product_id)
    assert quantity == 1
    assert [row["delta"] for row in movements] == [1]


@pytest.mark.parametrize(("index", "message"), [(0, "Bağlantı kodu"), (-1, "Sunucu kimliği")])
def test_shared_requires_pairing_credentials(shared, index, message):
    _, connection = shared
    data = bytearray(base64.urlsafe_b64decode(connection.code))
    data[index] ^= 1
    invalid = SharedConnection(connection.address, base64.urlsafe_b64encode(data).decode("ascii"))
    with pytest.raises(SharedConnectionError, match=message):
        invalid.call("ping")
