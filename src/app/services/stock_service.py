from app.repositories.stock_repository import MAX_QUANTITY, StockError, StockRepository


class StockService:
    def __init__(self, repository: StockRepository):
        self.repository = repository

    def record(self, product_id: int, amount: str, *, incoming: bool, request_id: str | None = None) -> int:
        digits = amount.strip()
        if not digits.isascii() or not digits.isdecimal() or len(digits) > len(str(MAX_QUANTITY)):
            raise StockError("Adet için 1 veya daha büyük bir tam sayı girin.")
        quantity = int(digits)
        if not 1 <= quantity <= MAX_QUANTITY:
            raise StockError("Adet için 1 veya daha büyük bir tam sayı girin.")
        return self.repository.adjust(product_id, quantity if incoming else -quantity, request_id)
