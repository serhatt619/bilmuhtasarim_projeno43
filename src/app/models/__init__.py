from dataclasses import dataclass


@dataclass(frozen=True)
class Search:
    query: str = ""
    brand: str = ""
    category: int | None = None
    minimum: int | None = None
    maximum: int | None = None
    sort: str = "name"
    offset: int = 0
    stock_tracked: bool = False


@dataclass(frozen=True)
class ScanResult:
    barcode: str
    product_id: int | None

