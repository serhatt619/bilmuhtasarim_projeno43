from dataclasses import dataclass
from functools import partial
from typing import Callable

from app.database.connection import Database
from app.repositories.favorite_repository import FavoriteRepository
from app.repositories.history_repository import HistoryRepository
from app.repositories.product_repository import ProductRepository
from app.repositories.settings_repository import SettingsRepository
from app.repositories.stock_repository import StockRepository
from app.services.statistics_service import statistics


@dataclass(frozen=True)
class DataAccess:
    products: ProductRepository
    history: HistoryRepository
    favorites: FavoriteRepository
    settings: SettingsRepository
    stock: StockRepository
    statistics: Callable

    @classmethod
    def local(cls, db: Database):
        return cls(
            ProductRepository(db), HistoryRepository(db), FavoriteRepository(db),
            SettingsRepository(db), StockRepository(db), partial(statistics, db),
        )
