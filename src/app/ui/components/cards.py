import flet as ft


def panel(*controls: ft.Control, col=None) -> ft.Card:
    return ft.Card(
        col=col, elevation=0, margin=0,
        content=ft.Container(
            padding=20, border_radius=16, border=ft.border.all(1, "#26778C98"),
            content=ft.Column(list(controls), spacing=12),
        ),
    )


def heading(title: str, description: str = "") -> ft.Column:
    controls = [ft.Text(title, size=31, weight=ft.FontWeight.BOLD)]
    if description:
        controls.append(ft.Text(description, color="#778C98", size=14))
    return ft.Column(controls, spacing=4)


def metrics(items: list[tuple[str, int, str]]) -> ft.ResponsiveRow:
    return ft.ResponsiveRow([
        panel(
            ft.Icon(icon, size=21, color="#14B8A6"),
            ft.Text(f"{value:,}".replace(",", "."), size=30, weight=ft.FontWeight.BOLD),
            ft.Text(label, size=13), col={"xs": 6, "md": 4},
        ) for label, value, icon in items
    ], spacing=12, run_spacing=12)


def bars(title: str, items: list[tuple[str, int]]) -> ft.Card:
    peak = max((count for _, count in items), default=1)
    rows = [
        ft.Column([
            ft.Row([ft.Text(name, expand=True), ft.Text(str(count), weight=ft.FontWeight.BOLD)]),
            ft.ProgressBar(value=count / peak, color="#14B8A6", bgcolor="#20778C98", bar_height=7),
        ], spacing=6) for name, count in items
    ]
    return panel(ft.Text(title, size=18, weight=ft.FontWeight.BOLD),
                 *(rows or [ft.Text("Henüz veri yok.")]))


def money(value: int | None) -> str:
    if value is None:
        return "Bilgi yok"
    return f"{value // 100:,}".replace(",", ".") + f",{value % 100:02d} ₺"

