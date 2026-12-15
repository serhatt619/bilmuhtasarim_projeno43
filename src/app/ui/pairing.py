import asyncio
from pathlib import Path

import flet as ft

from app.services.shared_connection import SharedConnection, SharedConnectionError
from app.ui.application import Application
from app.ui.components.cards import heading, panel
from app.ui.theme import configure


async def start_android(page: ft.Page, config_path: Path):
    config = SharedConnection.load(config_path)

    async def open_app(connection):
        async def change(event):
            show_form(connection)

        def connection_panel():
            return panel(
                ft.Text("Ortak veritabanı", weight=ft.FontWeight.BOLD),
                ft.Text(connection.address, selectable=True),
                ft.OutlinedButton("Bağlantıyı değiştir", on_click=change),
            )

        page.clean()
        await Application(page, connection.data_access(), connection_panel, shared=True).start()

    def show_form(saved=None, message=""):
        page.on_resized = None
        page.clean()
        configure(page)
        address = ft.TextField(label="Windows adresi", hint_text="192.168.1.10:8765", value=saved.address if saved else "")
        code = ft.TextField(label="Bağlantı kodu", password=True, can_reveal_password=True,
                            value=saved.code if saved else "")
        status = ft.Text(message, color=ft.Colors.ERROR, visible=bool(message))

        async def connect(event):
            if button.disabled:
                return
            button.disabled = True
            status.visible = False
            page.update()
            connection = saved
            try:
                connection = SharedConnection((address.value or "").strip(), (code.value or "").strip())
                await asyncio.to_thread(connection.call, "ping")
                await asyncio.to_thread(connection.save, config_path)
                await open_app(connection)
            except (SharedConnectionError, ValueError, OSError) as error:
                button.disabled = False
                if button.page:
                    status.value, status.visible = str(error), True
                    page.update()
                else:
                    show_form(connection, str(error))

        button = ft.FilledButton("Bağlan", icon=ft.Icons.LINK, on_click=connect)
        code.on_submit = connect
        page.add(ft.Container(padding=ft.padding.only(top=42, left=16, right=16), expand=True, content=ft.Column([
            heading("Ortak veritabanına bağlan", "Windows’ta Okıyıcı → Ayarlar ekranındaki adresi ve kodu girin."),
            panel(address, code, button, status),
        ], scroll=ft.ScrollMode.AUTO, spacing=16)))

    if config is None:
        show_form()
    else:
        try:
            await open_app(config)
        except SharedConnectionError as error:
            show_form(config, str(error))
