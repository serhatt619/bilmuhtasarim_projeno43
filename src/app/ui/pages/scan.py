import asyncio
import sqlite3

import flet as ft

from app.services.barcode_service import BarcodeService, terminated
from app.services.shared_connection import SharedConnectionError
from app.ui.components.camera import CameraScanner
from app.ui.components.cards import panel


class ScanPage:
    def __init__(self, app, service: BarcodeService, *, camera_enabled: bool = False):
        self.app = app
        self.service = service
        self.camera_enabled = camera_enabled
        self.camera: CameraScanner | None = None
        self.camera_panel = ft.Column(visible=False)
        self.camera_button = ft.FilledButton(
            "Kamerayla okut", icon=ft.Icons.CAMERA_ALT_OUTLINED, on_click=self.open_camera,
        )
        self.auto = True
        self.terminator = "Enter"
        self.lock = asyncio.Lock()
        self.field = ft.TextField(
            label="Barkod numarası",
            hint_text="Numarayı yazın" if camera_enabled else "Barkodu okutun veya numarayı yazın",
            prefix_icon=ft.Icons.QR_CODE_SCANNER, autofocus=not camera_enabled, max_length=32,
            keyboard_type=ft.KeyboardType.NUMBER if camera_enabled else ft.KeyboardType.TEXT,
            on_submit=self.enter, on_change=self.change, expand=True,
        )
        self.status = ft.Text()
        self.result = ft.Column()

    async def enter(self, event: ft.ControlEvent):
        if self.camera_enabled or (self.auto and self.terminator == "Enter"):
            await self.submit(event)

    async def change(self, event: ft.ControlEvent):
        if not self.camera_enabled and self.auto and terminated(self.field.value or "", self.terminator):
            await self.submit(event)

    async def open_camera(self, event: ft.ControlEvent) -> None:
        if not self.camera_enabled or self.camera is not None or self.app.current != "scan":
            return
        self.camera = CameraScanner(self.camera_detected)
        self.camera_panel.controls = [panel(
            ft.Text("Arka kamerayı barkoda doğrultun."),
            self.camera,
            ft.OutlinedButton("Kamerayı kapat", icon=ft.Icons.CLOSE, on_click=self.cancel_camera),
        )]
        self.camera_panel.visible = True
        self.camera_button.disabled = True
        self.field.blur()
        self.app.page.update()

    def close_camera(self) -> None:
        self.camera = None
        self.camera_panel.controls = []
        self.camera_panel.visible = False
        self.camera_button.disabled = False

    async def cancel_camera(self, event: ft.ControlEvent) -> None:
        self.close_camera()
        self.app.page.update()

    async def camera_detected(self, event: ft.ControlEvent) -> None:
        if self.app.current != "scan" or self.camera is None or event.control is not self.camera:
            return
        self.close_camera()
        self.app.page.update()
        await self.lookup(event.data)

    async def submit(self, event: ft.ControlEvent) -> None:
        if self.app.current != "scan":
            return
        value = self.field.value or ""
        if not value and (self.lock.locked() or event.control is self.field):
            return
        if not self.camera_enabled and terminated(value, self.terminator):
            value = value[:-1]
        if self.camera is not None:
            self.close_camera()
            self.app.page.update()
        self.field.value = ""
        self.field.update()
        if not self.camera_enabled:
            self.field.focus()
        await self.lookup(value)

    async def lookup(self, value: str) -> None:
        async with self.lock:
            try:
                result = await asyncio.to_thread(self.service.scan, value)
                product = await asyncio.to_thread(self.app.products.get, result.product_id) if result.product_id else None
                message = "Ürün bulundu." if product else f"{result.barcode} için ürün bulunamadı."
                accent = "#149787" if product else "#C86437"
            except ValueError as error:
                message, accent, product = str(error), "#C86437", None
            except SharedConnectionError as error:
                message, accent, product = str(error), "#C86437", None
            except sqlite3.Error:
                message, accent, product = "Veritabanına erişilemedi. Tekrar deneyin.", "#C86437", None
            if self.app.current == "scan":
                self.status.value, self.status.color = message, accent
                self.result.controls = [self.app.product_card(product, self.result)] if product else []
                self.app.page.update()

    def content(self) -> list[ft.Control]:
        action = ft.FilledButton("Sorgula", icon=ft.Icons.ARROW_FORWARD, on_click=self.submit)
        controls = [ft.ResponsiveRow([
            ft.Container(content=self.field, col={"xs": 12, "sm": 9}),
            ft.Container(content=action, col={"xs": 12, "sm": 3}),
        ])]
        if self.camera_enabled:
            controls.insert(0, self.camera_button)
        else:
            controls.append(ft.Text(
                f"Otomatik sorgulama açık · {self.terminator}" if self.auto
                else "Otomatik sorgulama kapalı · Sorgula düğmesini kullanın.", size=13,
            ))
        return [panel(*controls, self.status), self.camera_panel, self.result]

