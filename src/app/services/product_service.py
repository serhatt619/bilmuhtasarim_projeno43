from decimal import Decimal, InvalidOperation

from app.models import Search


def price_in_cents(value: str) -> int | None:
    if not value.strip():
        return None
    try:
        amount = Decimal(value.strip().replace(",", "."))
        if amount.is_finite() and 0 <= amount <= 1_000_000_000 and amount.as_tuple().exponent >= -2:
            return int(amount * 100)
    except InvalidOperation:
        pass
    raise ValueError("Fiyatı iki ondalık basamağa kadar, pozitif veya sıfır olarak girin.")


def search_parameters(query: str, brand: str, category: str, minimum: str, maximum: str,
                      sort: str, offset: int) -> Search:
    lower, upper = price_in_cents(minimum), price_in_cents(maximum)
    if lower is not None and upper is not None and lower > upper:
        raise ValueError("En düşük fiyat, en yüksek fiyattan büyük olamaz.")
    return Search(query.strip(), brand.strip(), int(category) if category else None,
                  lower, upper, sort, offset)

