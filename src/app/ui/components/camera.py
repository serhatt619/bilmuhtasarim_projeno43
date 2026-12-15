from collections.abc import Awaitable, Callable

import flet as ft


class CameraScanner(ft.Container):
    """Android Flet extension. The event carries only the decoded barcode text."""

    def __init__(self, on_detect: Callable[[ft.ControlEvent], Awaitable[None]]):
        super().__init__()
        self._add_event_handler("detect", on_detect)

    def _get_control_name(self) -> str:
        return "okiyici_camera"
