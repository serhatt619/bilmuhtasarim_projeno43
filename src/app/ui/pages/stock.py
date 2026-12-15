from __future__ import annotations

import asyncio
import sqlite3
from datetime import datetime, timezone
from typing import TYPE_CHECKING
from uuid import uuid4

import flet as ft

from app.models import Search
from app.repositories.product_repository import PAGE_SIZE
from app.repositories.stock_repository import StockError, StockRepository
from app.services.stock_service import StockService
from app.services.shared_connection import SharedConnectionError
from app.ui.components.cards import heading, panel

if TYPE_CHECKING:
    from app.ui.application import Application


class StockPage:
    def __init__(self, app: Application, repository: StockRepository):
        self.app = app
        self.repository = repository
        self.service = StockService(repository)

    async def content(self, query: str = "", tracked: bool = True, offset: int = 0) -> list[ft.Control]:
        app = self.app
        filters = Search(query=query, stock_tracked=tracked, sort="stock", offset=offset)
        rows = await asyncio.to_thread(app.products.search, filters)
        query_field = ft.TextField(label="Ürün adı veya barkod", value=query, expand=True)
        tracked_only = ft.Checkbox(label="Takip edilen ürünler", value=tracked)

        async def search(event):
            await app.show("stock", query=(query_field.value or "").strip(), tracked=bool(tracked_only.value))

        query_field.on_submit = app.action(search)
        tracked_only.on_change = app.action(search)
        results = ft.Column(spacing=16, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)

        def render():
            results.controls = [panel(*[
                app.product_row(row, "stock", {"query": query, "tracked": tracked, "offset": offset})
                for row in rows[:PAGE_SIZE]
            ] or [ft.Text("Ürün bulunamadı. Stok takibine başlamak için bir barkod okutun.")]), app.pager(
                offset, len(rows) > PAGE_SIZE,
                lambda index: app.go("stock", query=query, tracked=tracked, offset=index),
            )]

        async def refresh():
            nonlocal rows
            while True:
                await asyncio.sleep(3)
                async with app.lock:
                    if results not in app.body.controls:
                        return
                    try:
                        current = await asyncio.to_thread(app.products.search, filters)
                    except sqlite3.Error:
                        continue
                    if current != rows:
                        rows = current
                        render()
                        results.update()

        render()
        if app.host:
            app.page.run_task(refresh)
        return [
            heading("Stok yönetimi", "Ürün adetlerini ve stok hareketlerini takip edin."),
            panel(
                ft.Row([query_field, ft.IconButton(ft.Icons.SEARCH, tooltip="Ara", on_click=app.action(search))]),
                tracked_only,
            ),
            results,
        ]

    async def edit(self, product: sqlite3.Row, refreshed) -> None:
        page = self.app.page
        quantity, movements = await asyncio.to_thread(self.repository.state, product["id"])
        amount = ft.TextField(
            label="İşlem adedi", value="1", keyboard_type=ft.KeyboardType.NUMBER,
            autofocus=True, max_length=19,
        )
        error = ft.Text(color=ft.Colors.ERROR, visible=False)
        busy = False
        request_id = uuid4().hex

        def record(incoming: bool):
            async def submit(event):
                nonlocal busy, request_id
                if busy or not dialog.open:
                    return
                busy = True
                remove.disabled = add.disabled = True
                error.visible = False
                page.update()
                try:
                    updated = await asyncio.to_thread(
                        self.service.record, product["id"], amount.value or "", incoming=incoming, request_id=request_id,
                    )
                except SharedConnectionError as exc:
                    error.value = f"{exc} Aynı işlemi yeniden deneyebilir veya stok hareketlerini kontrol edebilirsiniz."
                    error.visible = True
                    amount.read_only = True
                    busy = False
                    remove.disabled, add.disabled = incoming, not incoming
                    page.update()
                    return
                except (StockError, sqlite3.Error) as exc:
                    error.value = str(exc) if isinstance(exc, StockError) else "Stok işlemi kaydedilemedi."
                    error.visible = True
                    busy = False
                    request_id = uuid4().hex
                    amount.read_only = False
                    remove.disabled = add.disabled = False
                    page.update()
                    return
                page.close(dialog)
                page.open(ft.SnackBar(ft.Text(f"Stok kaydedildi · {updated} adet")))
                await refreshed()
            return self.app.action(submit)

        remove = ft.OutlinedButton("Stok çıkışı", icon=ft.Icons.REMOVE, on_click=record(False))
        add = ft.FilledButton("Stok girişi", icon=ft.Icons.ADD, on_click=record(True))
        entries = []
        for movement in movements:
            date = datetime.fromisoformat(movement["created_at"]).replace(tzinfo=timezone.utc).astimezone()
            change = movement["delta"]
            entries.append(ft.Text(
                f"{date:%d.%m.%Y %H:%M} · {'Giriş' if change > 0 else 'Çıkış'} "
                f"{abs(change)} adet · Kalan {movement['quantity_after']}",
                size=13,
            ))
        dialog = ft.AlertDialog(
            modal=True, scrollable=True, title=ft.Text("Stok düzenle"),
            content=ft.Column([
                ft.Text(product["name"], weight=ft.FontWeight.BOLD),
                ft.Text(f"{product['barcode']} · Mevcut stok {quantity} adet"),
                amount, error, ft.Divider(),
                ft.Text("Son stok hareketleri", weight=ft.FontWeight.BOLD),
                *(entries or [ft.Text("Henüz hareket yok.")]),
            ], tight=True, width=400),
            actions=[ft.TextButton("Kapat", on_click=lambda event: page.close(dialog)), remove, add],
        )
        page.open(dialog)
