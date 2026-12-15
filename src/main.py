import asyncio
import sqlite3
import sys

import flet as ft

from app.config import ASSETS, storage_path
from app.database.connection import Database
from app.services.data_access import DataAccess
from app.ui.application import Application
from app.ui.components.cards import panel
from app.ui.pairing import start_android


async def main(page: ft.Page) -> None:
    path = storage_path()
    if page.platform == ft.PagePlatform.ANDROID and not page.web:
        await start_android(page, path.with_name("shared-connection.json"))
        return

    database = Database(path)
    try:
        await asyncio.to_thread(database.initialize, ASSETS / "catalog.db")
        data = DataAccess.local(database)
        if sys.platform == "win32":
            from app.services.shared_server import SharedServer, addresses

            try:
                server = await asyncio.to_thread(SharedServer, data, path.parent)
                server.start()
            except (OSError, ValueError) as error:
                message = f"Yerel ağ sunucusu açılamadı. Windows’ta Okıyıcı’nın tek kopyasını çalıştırın. ({error})"
                def connection_panel():
                    return panel(ft.Text("Ortak veritabanı"), ft.Text(message))
                await Application(page, data, connection_panel).start()
            else:
                def connection_panel():
                    try:
                        endpoints = addresses(server.server_port)
                    except OSError:
                        endpoints = []
                    return panel(
                        ft.Text("Ortak veritabanı", weight=ft.FontWeight.BOLD),
                        ft.Text("Telefonu aynı Wi-Fi ağına bağlayın ve aşağıdaki adresi ve kodu girin."),
                        *[ft.Text(endpoint, selectable=True) for endpoint in endpoints],
                        *([] if endpoints else [ft.Text("Windows’un Wi-Fi IPv4 adresini kontrol edin.")]),
                        ft.Text("Bağlantı kodu"), ft.Text(server.code, selectable=True),
                        ft.OutlinedButton("Kodu kopyala", on_click=lambda _: page.set_clipboard(server.code)),
                    )
                await Application(page, data, connection_panel, shared=True, host=True).start()
        else:
            await Application(page, data).start()
    except (OSError, sqlite3.Error):
        page.clean()
        page.add(ft.Text("Okıyıcı veritabanını açamadı. Uygulama veri dizinini kontrol edin."))


if __name__ == "__main__":
    ft.app(target=main, assets_dir=str(ASSETS), view=ft.AppView.FLET_APP)

