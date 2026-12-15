import re

from app.models import ScanResult
from app.repositories.history_repository import HistoryRepository

TERMINATORS = ("Enter", ";", "#", "*")


def validate_barcode(value: str) -> str:
    barcode = value.strip()
    if not barcode:
        raise ValueError("Barkod numarasını girin.")
    if not re.fullmatch(r"[0-9]{4,24}", barcode):
        raise ValueError("Barkod 4–24 rakamdan oluşmalıdır.")
    return barcode


def terminated(value: str, terminator: str) -> bool:
    return terminator != "Enter" and value.endswith(terminator)


class BarcodeService:
    def __init__(self, history: HistoryRepository):
        self.history = history

    def scan(self, value: str) -> ScanResult:
        barcode = validate_barcode(value)
        return ScanResult(barcode, self.history.record(barcode))

