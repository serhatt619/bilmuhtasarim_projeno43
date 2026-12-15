import asyncio
from types import SimpleNamespace
from unittest.mock import Mock

from app.database.connection import Database
from app.repositories.history_repository import HistoryRepository
from app.repositories.product_repository import ProductRepository
from app.services.barcode_service import BarcodeService
from app.ui.pages.scan import ScanPage


def test_hid_callbacks(tmp_path, monkeypatch):
    database = Database(tmp_path / "hid.db")
    database.initialize()
    history = HistoryRepository(database)
    app = SimpleNamespace(current="scan", products=ProductRepository(database),
                          page=Mock())
    scan = ScanPage(app, BarcodeService(history))
    monkeypatch.setattr(scan.field, "update", Mock())
    focus = Mock()
    monkeypatch.setattr(scan.field, "focus", focus)

    async def events():
        event = SimpleNamespace(control=scan.field)
        scan.field.value = "00001234"
        await asyncio.gather(scan.enter(event), scan.enter(event))
        scan.field.value = "00001234"
        await scan.enter(event)
        scan.terminator = "#"
        for digit in "00001111#":
            scan.field.value += digit
            await scan.change(event)
        scan.auto = False
        scan.field.value = "00002222"
        await scan.enter(event)
        await scan.submit(SimpleNamespace(control=Mock()))
        app.current = "settings"
        scan.auto = True
        scan.field.value = "00003333#"
        await scan.change(event)

    asyncio.run(events())
    assert [row["barcode"] for row in reversed(history.list())] == [
        "00001234", "00001234", "00001111", "00002222",
    ]
    assert focus.call_count == 4

