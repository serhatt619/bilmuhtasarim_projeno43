import flet as ft

ACCENT = "#14B8A6"
DARK = "#0C151C"
MUTED = "#778C98"


def configure(page: ft.Page) -> None:
    page.title = "Okıyıcı"
    page.padding = 0
    page.theme = ft.Theme(color_scheme_seed="#00877C")
    page.dark_theme = ft.Theme(color_scheme_seed=ACCENT)

