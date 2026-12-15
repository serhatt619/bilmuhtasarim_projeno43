import asyncio
import sqlite3
from datetime import datetime, timezone

import flet as ft

from app.config import VERSION
from app.repositories.product_repository import PAGE_SIZE
from app.services.barcode_service import BarcodeService, TERMINATORS
from app.services.data_access import DataAccess
from app.services.product_service import search_parameters
from app.services.shared_connection import SharedConnectionError
from app.ui.components.cards import bars, heading, metrics, money, panel
from app.ui.components.product_facts import product_facts_section
from app.ui.navigation import brand, mobile_menu, sidebar
from app.ui.pages.scan import ScanPage
from app.ui.pages.stock import StockPage
from app.ui.theme import configure

THEMES = {"system": "Sistem", "light": "Açık", "dark": "Koyu"}
SORT_OPTIONS = {
    "name": "Ada göre (A–Z)", "reverse": "Ada göre (Z–A)", "barcode": "Barkoda göre",
    "price": "En düşük fiyat", "price_desc": "En yüksek fiyat",
}


class Application:
    def __init__(self, page: ft.Page, data: DataAccess, connection_panel=None, *, shared=False, host=False):
        self.page = page
        self.products = data.products
        self.history = data.history
        self.favorites = data.favorites
        self.settings = data.settings
        self.statistics = data.statistics
        self.stock = StockPage(self, data.stock)
        self.connection_panel = connection_panel
        self.shared, self.host = shared, host
        self.scan = ScanPage(
            self, BarcodeService(self.history),
            camera_enabled=page.platform == ft.PagePlatform.ANDROID and not page.web,
        )
        self.current = ""
        self.body = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, spacing=16,
                              horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
        self.shell = ft.Row(expand=True, spacing=0, vertical_alignment=ft.CrossAxisAlignment.STRETCH)
        self.mobile = False
        self.lock = asyncio.Lock()
        self.pages = {
            "home": self.home, "scan": self.scan_screen, "search": self.search,
            "stock": self.stock.content,
            "history": self.history_screen, "favorites": self.favorites_screen,
            "stats": self.stats, "settings": self.settings_screen, "about": self.about,
        }

    async def start(self):
        configure(self.page)
        value = await asyncio.to_thread(self.settings.get, "theme", "system")
        self.page.theme_mode = ft.ThemeMode(value if value in THEMES else "system")
        self.scan.auto = await asyncio.to_thread(self.settings.get, "auto", "1") == "1"
        self.scan.terminator = await asyncio.to_thread(self.settings.get, "terminator", "Enter")
        self.page.on_resized = self.resize
        self.page.add(self.shell)
        await self.show("home")

    async def resize(self, event):
        if self.mobile != self.is_mobile():
            self.render_shell()
            self.page.update()

    def is_mobile(self) -> bool:
        return (self.page.width or 960) < 760

    def render_shell(self):
        self.mobile = self.is_mobile()
        if self.mobile:
            header = ft.Container(
                bgcolor="#0C151C", padding=ft.padding.symmetric(horizontal=14, vertical=8),
                content=ft.Row([brand(), mobile_menu(self.go)], alignment=ft.MainAxisAlignment.SPACE_BETWEEN),
            )
            self.shell.controls = [ft.Column(
                [header, ft.Container(content=self.body, padding=16, expand=True)],
                expand=True, spacing=0, horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            )]
        else:
            self.shell.controls = [
                sidebar(self.current, self.go, self.shared),
                ft.Container(content=self.body, padding=ft.padding.symmetric(horizontal=32, vertical=26), expand=True),
            ]

    def action(self, callback):
        async def handle(event):
            try:
                await callback(event)
            except SharedConnectionError as error:
                self.page.open(ft.SnackBar(ft.Text(str(error))))
            except sqlite3.Error:
                self.page.open(ft.SnackBar(ft.Text("Veritabanı işlemi tamamlanamadı.")))
        return handle

    def go(self, target, **params):
        async def navigate(event):
            await self.show(target, **params)
        return self.action(navigate)

    async def show(self, target, **params):
        async with self.lock:
            previous = self.current
            self.current = target
            try:
                if target == "detail":
                    controls = await self.detail(**params)
                else:
                    controls = await self.pages[target](**params)
            except sqlite3.Error:
                self.current = previous
                raise
            if previous == "scan" and target != "scan":
                self.scan.close_camera()
            self.body.controls = controls
            self.render_shell()
            self.page.update()
            if target == "scan" and not self.scan.camera_enabled:
                self.scan.field.focus()

    async def home(self):
        data = await asyncio.to_thread(self.statistics, False)
        recent = await asyncio.to_thread(self.history.list, 0, 5, True)
        return [
            ft.Container(
                border_radius=20, padding=25, bgcolor="#123832",
                content=ft.Column([
                    ft.Row([ft.Icon(ft.Icons.WIFI if self.shared else ft.Icons.WIFI_OFF, color="#5EEAD4", size=17),
                            ft.Text("Ortak veritabanı" if self.shared else "Çevrimdışı", color="#ACF1E6")]),
                    ft.Text("Ürünü barkodundan bulun", color="#F2FFFC", size=30,
                            weight=ft.FontWeight.BOLD),
                    ft.Text(
                        "Telefonun kamerasını kullanın veya barkodu elle girin."
                        if self.scan.camera_enabled else "USB okuyucuyu kullanın veya barkodu elle girin.",
                        color="#C4E5E0",
                    ),
                    ft.FilledButton("Barkod okut", icon=ft.Icons.QR_CODE_SCANNER, on_click=self.go("scan")),
                ], spacing=11),
            ),
            metrics([
                ("Katalogdaki ürün", data.products, ft.Icons.INVENTORY_2_OUTLINED),
                ("Toplam sorgu", data.scans, ft.Icons.HISTORY),
                ("Favori ürün", data.favorites, ft.Icons.BOOKMARK_BORDER),
            ]),
            panel(ft.Text("Son sorgulanan ürünler", size=19, weight=ft.FontWeight.BOLD),
                  *([self.history_row(row, False) for row in recent] or [ft.Text("Henüz ürün sorgulanmadı.")])),
        ]

    async def scan_screen(self):
        description = (
            "Telefon kamerasıyla okutun veya barkodu elle girin."
            if self.scan.camera_enabled else "Manuel giriş ve USB HID klavye desteği"
        )
        return [heading("Barkod sorgulama", description), *self.scan.content()]

    def product_row(self, product, back, back_params=None):
        stock_text = f"Stok {product['stock_quantity']} adet" if back == "stock" else None
        return ft.ListTile(
            leading=ft.Icon(ft.Icons.INVENTORY_2_OUTLINED),
            title=ft.Text(product["name"]),
            subtitle=ft.Text(" · ".join(filter(None, (product["barcode"], product["brand"], stock_text)))),
            trailing=ft.Icon(ft.Icons.CHEVRON_RIGHT),
            on_click=self.go("detail", product_id=product["id"], back=back, back_params=back_params),
        )

    def product_card(self, product, destination=None):
        favorite = bool(product["favorite"])

        async def toggle(event):
            await asyncio.to_thread(self.favorites.set, product["id"], not favorite)
            await refresh()

        async def refresh():
            async with self.lock:
                updated = await asyncio.to_thread(self.products.get, product["id"])
                if updated is None:
                    return
                if destination is not None and self.current == "scan":
                    if destination.controls and destination.controls[0].data == product["id"]:
                        destination.controls = [self.product_card(updated, destination)]
                        self.page.update()
                elif destination is None and self.current == "detail":
                    if self.body.controls[-1].data == product["id"]:
                        self.body.controls[-1] = self.product_card(updated)
                        self.page.update()

        async def edit_stock(event):
            await self.stock.edit(product, refresh)

        values = [
            ("Barkod", product["barcode"]), ("Marka", product["brand"]),
            ("Kategori", product["category"]), ("Fiyat", money(product["price"])),
            ("Üretici", product["manufacturer"]), ("Menşei", product["country"]),
            ("Stok", f"{product['stock_quantity']} adet"),
            ("Açıklama", product["description"]),
        ]
        card = panel(
            ft.Text(product["name"], size=24, weight=ft.FontWeight.BOLD),
            ft.ResponsiveRow([
                ft.Column([ft.Text(label, size=12, color="#778C98"),
                           ft.Text(value or "Bilgi yok", selectable=True)],
                          col={"xs": 12, "sm": 6} if label != "Açıklama" else 12, spacing=3)
                for label, value in values
            ], run_spacing=14),
            ft.Row([
                ft.FilledButton("Stok düzenle", icon=ft.Icons.INVENTORY_2_OUTLINED,
                                on_click=self.action(edit_stock)),
                ft.OutlinedButton(
                    "Favorilerden çıkar" if favorite else "Favorilere ekle",
                    icon=ft.Icons.BOOKMARK if favorite else ft.Icons.BOOKMARK_BORDER, on_click=self.action(toggle),
                ),
            ], wrap=True),
            *product_facts_section(product),
        )
        card.data = product["id"]
        return card

    async def detail(self, product_id: int, back: str, back_params=None):
        product = await asyncio.to_thread(self.products.get, product_id)
        return [
            ft.TextButton("Geri", icon=ft.Icons.ARROW_BACK, on_click=self.go(back, **(back_params or {}))),
            heading("Ürün detayları"),
            self.product_card(product) if product else ft.Text("Ürün bulunamadı."),
        ]

    def pager(self, offset, more, load):
        return ft.Row([
            ft.IconButton(ft.Icons.CHEVRON_LEFT, tooltip="Önceki", disabled=offset == 0,
                          on_click=load(max(0, offset - PAGE_SIZE))),
            ft.Text(f"Sayfa {offset // PAGE_SIZE + 1}"),
            ft.IconButton(ft.Icons.CHEVRON_RIGHT, tooltip="Sonraki", disabled=not more,
                          on_click=load(offset + PAGE_SIZE)),
        ], alignment=ft.MainAxisAlignment.CENTER)

    async def search(self, values=("", "", "", "", "", "name"), offset=0):
        categories = await asyncio.to_thread(self.products.categories)
        query = ft.TextField(label="Ürün adı veya barkod", value=values[0], col={"xs": 12, "md": 6})
        brand_field = ft.TextField(label="Marka (tam ad)", value=values[1], col={"xs": 12, "md": 6})
        category = ft.Dropdown(
            label="Kategori", value=values[2], col={"xs": 12, "md": 4},
            options=[ft.dropdown.Option("", "Tümü")] +
            [ft.dropdown.Option(str(row["id"]), row["name"]) for row in categories],
        )
        minimum = ft.TextField(label="En düşük fiyat (₺)", value=values[3], col={"xs": 6, "md": 4})
        maximum = ft.TextField(label="En yüksek fiyat (₺)", value=values[4], col={"xs": 6, "md": 4})
        sort = ft.Dropdown(label="Sıralama", value=values[5], col={"xs": 12, "md": 6},
                           options=[ft.dropdown.Option(key, name) for key, name in SORT_OPTIONS.items()])
        controls = (query, brand_field, category, minimum, maximum, sort)
        result = ft.Column()
        generation = 0

        async def update(index):
            nonlocal generation
            generation += 1
            request = generation
            current = tuple(field.value or "" for field in controls)
            try:
                filters = search_parameters(*current, offset=index)
                rows = await asyncio.to_thread(self.products.search, filters)
                if generation != request or self.current != "search":
                    return
                result.controls = [
                    panel(*([self.product_row(row, "search", {"values": current, "offset": index})
                             for row in rows[:PAGE_SIZE]] or [ft.Text("Eşleşen ürün bulunamadı.")])),
                    self.pager(index, len(rows) > PAGE_SIZE, page_handler),
                ]
            except ValueError as error:
                result.controls = [ft.Text(str(error))]
            if result.page:
                self.page.update()

        def page_handler(index):
            async def handler(event):
                await update(index)
            return self.action(handler)

        apply = page_handler(0)
        query.on_submit = apply
        brand_field.on_submit = apply
        await update(offset)
        return [
            heading("Ürün kataloğu", "Katalogda arayın ve sonuçları filtreleyin."),
            panel(ft.ResponsiveRow(list(controls), run_spacing=10), ft.Row([
                ft.FilledButton("Ara", icon=ft.Icons.SEARCH, on_click=apply),
                ft.TextButton("Temizle", on_click=self.go("search")),
            ], wrap=True)),
            result,
        ]

    def history_row(self, row, removable: bool, offset: int = 0):
        async def remove(event):
            await asyncio.to_thread(self.history.delete, row["id"])
            await self.show("history", offset=offset)

        date = datetime.fromisoformat(row["scanned_at"]).replace(tzinfo=timezone.utc).astimezone()
        return ft.ListTile(
            leading=ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINE if row["is_successful"] else ft.Icons.ERROR_OUTLINE),
            title=ft.Text(row["name"] or "Ürün bulunamadı"),
            subtitle=ft.Text(f"{row['barcode']} · {date:%d.%m.%Y %H:%M:%S}"),
            trailing=ft.IconButton(ft.Icons.DELETE_OUTLINE, tooltip="Kaydı sil",
                                   on_click=self.action(remove)) if removable else None,
            on_click=self.go("detail", product_id=row["product_id"], back=self.current,
                             back_params={"offset": offset} if removable else None) if row["product_id"] else None,
        )

    def clear_history(self, target):
        async def confirm(event):
            self.page.close(dialog)
            await asyncio.to_thread(self.history.delete)
            await self.show(target)
            self.page.open(ft.SnackBar(ft.Text("Sorgulama geçmişi temizlendi.")))

        dialog = ft.AlertDialog(
            modal=True, title=ft.Text("Sorgulama geçmişi temizlensin mi?"),
            content=ft.Text("Tüm sorgu kayıtları kalıcı olarak silinecek."),
            actions=[
                ft.TextButton("Vazgeç", on_click=lambda e: self.page.close(dialog)),
                ft.FilledButton("Geçmişi temizle", on_click=self.action(confirm)),
            ],
        )
        return ft.OutlinedButton("Geçmişi temizle", icon=ft.Icons.DELETE_SWEEP_OUTLINED,
                                 on_click=lambda e: self.page.open(dialog))

    async def history_screen(self, offset=0):
        rows = await asyncio.to_thread(self.history.list, offset)
        if not rows and offset:
            return await self.history_screen(max(0, offset - PAGE_SIZE))
        return [
            heading("Sorgulama geçmişi"),
            self.clear_history("history"),
            panel(*([self.history_row(row, True, offset) for row in rows[:PAGE_SIZE]]
                    or [ft.Text("Henüz sorgu kaydı yok.")])),
            self.pager(offset, len(rows) > PAGE_SIZE, lambda index: self.go("history", offset=index)),
        ]

    async def favorites_screen(self, offset=0):
        rows = await asyncio.to_thread(self.favorites.list, offset)
        if not rows and offset:
            return await self.favorites_screen(max(0, offset - PAGE_SIZE))
        return [
            heading("Favoriler"),
            panel(*([self.product_row(row, "favorites", {"offset": offset}) for row in rows[:PAGE_SIZE]]
                    or [ft.Text("Henüz favori ürün yok.")])),
            self.pager(offset, len(rows) > PAGE_SIZE, lambda index: self.go("favorites", offset=index)),
        ]

    async def stats(self):
        data = await asyncio.to_thread(self.statistics)
        top_categories = data.distribution[:12]
        if remaining := data.distribution[12:]:
            top_categories.append(("Diğer kategoriler", sum(count for _, count in remaining)))
        return [
            heading("İstatistikler", "Katalog ve sorgu kayıtlarından hesaplanır."),
            metrics([
                ("Ürün", data.products, ft.Icons.INVENTORY_2_OUTLINED),
                ("Kategori", data.categories, ft.Icons.CATEGORY_OUTLINED),
                ("Toplam sorgu", data.scans, ft.Icons.HISTORY),
                ("Başarılı sorgu", data.successful, ft.Icons.CHECK_CIRCLE_OUTLINE),
                ("Başarısız sorgu", data.failed, ft.Icons.ERROR_OUTLINE),
                ("Favori", data.favorites, ft.Icons.BOOKMARK_BORDER),
            ]),
            bars("Kategori dağılımı", top_categories),
            bars("En çok sorgulanan ürünler", data.popular),
        ]

    async def settings_screen(self):
        async def theme(event):
            value = event.control.value
            await asyncio.to_thread(self.settings.set, "theme", value)
            self.page.theme_mode = ft.ThemeMode(value)
            self.page.update()

        async def automatic(event):
            value = event.control.value
            await asyncio.to_thread(self.settings.set, "auto", "1" if value else "0")
            self.scan.auto = value

        async def terminator(event):
            value = event.control.value
            await asyncio.to_thread(self.settings.set, "terminator", value)
            self.scan.terminator = value

        return [
            heading("Ayarlar"),
            *([self.connection_panel()] if self.connection_panel else []),
            panel(ft.Dropdown(label="Tema", value=self.page.theme_mode.value, on_change=self.action(theme),
                              options=[ft.dropdown.Option(key, label) for key, label in THEMES.items()])),
            *([] if self.scan.camera_enabled else [panel(
                ft.Switch(label="Otomatik barkod sorgulama", value=self.scan.auto,
                          on_change=self.action(automatic)),
                ft.Dropdown(label="Okuyucu sonlandırıcısı", value=self.scan.terminator,
                            options=[ft.dropdown.Option(key) for key in TERMINATORS],
                            on_change=self.action(terminator)),
            )]),
            panel(self.clear_history("settings"),
                  ft.TextButton("Uygulama hakkında", icon=ft.Icons.INFO_OUTLINE, on_click=self.go("about"))),
        ]

    async def about(self):
        source = await asyncio.to_thread(self.settings.get, "catalog_source", "Katalog boş")
        return [
            ft.TextButton("Ayarlar", icon=ft.Icons.ARROW_BACK, on_click=self.go("settings")),
            heading("Uygulama hakkında"),
            panel(
                ft.Text(f"Okıyıcı {VERSION}", size=23, weight=ft.FontWeight.BOLD),
                ft.Text("Ürün Etiketlerinden Otomatik Bilgi Okuma Uygulaması"),
                ft.Text("Fırat Üniversitesi · Mühendislik Fakültesi · Bilgisayar Mühendisliği"),
                ft.Text("Bilgisayar Mühendisliği Tasarım · Okıyıcı ekibi"),
                ft.Text("Ahmet Mert Kumcu · Doğan Sonar · Serhat Özgan"),
                ft.Text(f"Katalog · {source}"),
                ft.Text("Open Food Facts veritabanı · https://world.openfoodfacts.org · ODbL 1.0",
                        selectable=True),
            ),
        ]

