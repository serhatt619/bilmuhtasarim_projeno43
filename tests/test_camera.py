import asyncio
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from app.database.connection import Database
from app.repositories.history_repository import HistoryRepository
from app.repositories.product_repository import ProductRepository
from app.services.barcode_service import BarcodeService
from app.ui.pages.scan import ScanPage
from scripts.import_products import import_rows


@pytest.fixture
def android_scan(tmp_path, monkeypatch):
    db = Database(tmp_path / "catalog.db")
    db.initialize()
    import_rows(db, iter([{"barcode": "0000105000011", "name": "Papatya çayı"}]))
    history = HistoryRepository(db)
    ui = SimpleNamespace(current="scan", products=ProductRepository(db), page=Mock(), product_card=Mock())
    scan = ScanPage(ui, BarcodeService(history), camera_enabled=True)
    monkeypatch.setattr(scan.field, "blur", Mock())
    monkeypatch.setattr(scan.field, "update", Mock())
    monkeypatch.setattr(scan.field, "focus", Mock())
    return scan, history


def test_camera_and_manual_use_same_catalog(android_scan):
    scan, history = android_scan

    async def run():
        await scan.open_camera(SimpleNamespace())
        assert scan.camera_panel.visible
        event = SimpleNamespace(control=scan.camera, data="0000105000011")
        await asyncio.gather(scan.camera_detected(event), scan.camera_detected(event))
        assert scan.status.value == "Ürün bulundu."
        assert scan.camera is None
        assert not scan.camera_panel.visible
        assert not scan.camera_button.disabled
        assert len(history.list()) == 1

        scan.field.value = event.data
        await scan.enter(SimpleNamespace(control=scan.field))
        assert len(history.list()) == 2

    scan.auto = False
    scan.terminator = "#"
    asyncio.run(run())
    assert [(row["barcode"], row["product_id"]) for row in history.list()] == [
        ("0000105000011", 1), ("0000105000011", 1),
    ]
    scan.field.focus.assert_not_called()


def test_old_callbacks_after_camera_closed_and_reopened(android_scan):
    scan, history = android_scan

    async def run():
        await scan.open_camera(SimpleNamespace())
        old = SimpleNamespace(control=scan.camera, data="0000105000011")
        await scan.cancel_camera(SimpleNamespace())
        await scan.open_camera(SimpleNamespace())
        await scan.camera_detected(old)
        assert history.list() == []

        await scan.camera_detected(SimpleNamespace(control=scan.camera, data="9999999999999"))
        assert scan.status.value == "9999999999999 için ürün bulunamadı."
        assert history.list()[0]["is_successful"] == 0

    asyncio.run(run())
