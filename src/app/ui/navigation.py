import flet as ft

DESTINATIONS = (
    ("home", "Ana sayfa", ft.Icons.HOME_OUTLINED),
    ("scan", "Barkod okut", ft.Icons.QR_CODE_SCANNER),
    ("search", "Katalog", ft.Icons.SEARCH),
    ("stock", "Stok", ft.Icons.INVENTORY_2_OUTLINED),
    ("history", "Geçmiş", ft.Icons.HISTORY),
    ("favorites", "Favoriler", ft.Icons.BOOKMARK_BORDER),
    ("stats", "İstatistikler", ft.Icons.BAR_CHART),
    ("settings", "Ayarlar", ft.Icons.TUNE),
)


def brand() -> ft.Row:
    return ft.Row([
        ft.Image(src="icon.png", width=37, height=37),
        ft.Text("Okıyıcı", size=23, weight=ft.FontWeight.BOLD, color="#F3FBFC"),
    ], spacing=11)


def sidebar(active: str, go, shared: bool = False) -> ft.Container:
    return ft.Container(
        width=216, padding=ft.padding.only(left=17, right=17, top=28, bottom=22),
        bgcolor="#0C151C",
        content=ft.Column([
            brand(), ft.Container(height=22),
            *[ft.Container(
                bgcolor="#17665F" if active == key else None,
                border_radius=9, padding=12, on_click=go(key),
                content=ft.Row([ft.Icon(icon, size=20, color="#E1F2F1"),
                                ft.Text(label, color="#E1F2F1", weight=ft.FontWeight.W_500)]),
            ) for key, label, icon in DESTINATIONS],
            ft.Container(expand=True),
            ft.Row([ft.Icon(ft.Icons.WIFI if shared else ft.Icons.WIFI_OFF, size=16, color="#5EEAD4"),
                    ft.Text("Ortak veritabanı" if shared else "Çevrimdışı", color="#B2CACD", size=13)]),
        ], spacing=5),
    )


def mobile_menu(go) -> ft.PopupMenuButton:
    return ft.PopupMenuButton(
        icon=ft.Icons.MENU, icon_color="#E1F2F1", tooltip="Menüyü aç",
        items=[ft.PopupMenuItem(text=label, icon=icon, on_click=go(key))
               for key, label, icon in DESTINATIONS],
    )

