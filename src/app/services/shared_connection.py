import base64
import binascii
import hmac
import http.client
import json
import sqlite3
import ssl
from dataclasses import asdict, dataclass
from functools import partial
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlsplit

from app.repositories.stock_repository import StockError
from app.services.data_access import DataAccess
from app.services.statistics_service import Statistics

PORT = 8765
TOKEN_SIZE = 16
CERT_HASH_SIZE = 32
MAX_RESPONSE_SIZE = 2 * 1024 * 1024


class SharedConnectionError(sqlite3.OperationalError):
    pass


class SharedTransportError(SharedConnectionError):
    pass


@dataclass(frozen=True)
class SharedConnection:
    address: str
    code: str

    def __post_init__(self):
        try:
            address = urlsplit(f"//{self.address}")
            if (not address.hostname or address.username or address.password or address.path
                    or address.query or address.fragment or any(c.isspace() for c in self.address)):
                raise ValueError
            if address.port == 0:
                raise ValueError
        except ValueError:
            raise ValueError("Windows adresini IP:port biçiminde girin.") from None
        try:
            secret = base64.b64decode(self.code, altchars=b"-_", validate=True)
            if len(secret) != TOKEN_SIZE + CERT_HASH_SIZE:
                raise ValueError
        except (ValueError, binascii.Error):
            raise ValueError("Windows'taki bağlantı kodunu eksiksiz girin.") from None
        object.__setattr__(self, "host", address.hostname)
        object.__setattr__(self, "port", address.port or PORT)
        object.__setattr__(self, "token", secret[:TOKEN_SIZE].hex())
        object.__setattr__(self, "fingerprint", secret[TOKEN_SIZE:])

    @classmethod
    def load(cls, path: Path):
        try:
            return cls(**json.loads(path.read_text(encoding="utf-8")))
        except (OSError, TypeError, ValueError):
            return None

    def save(self, path: Path):
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(asdict(self)), encoding="utf-8")
        temporary.replace(path)

    def call(self, operation: str, *args):
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        connection = http.client.HTTPSConnection(self.host, self.port, timeout=6, context=context)
        try:
            connection.connect()
            certificate = connection.sock.getpeercert(binary_form=True)
            if not hmac.compare_digest(sha256(certificate).digest(), self.fingerprint):
                raise SharedConnectionError("Sunucu kimliği eşleşmiyor. Windows'taki bağlantı bilgilerini kontrol edin.")
            connection.request("POST", f"/v1/{operation}", json.dumps(args), headers={
                "Authorization": f"Bearer {self.token}", "Content-Type": "application/json",
            })
            with connection.getresponse() as response:
                if response.status == 401:
                    raise SharedConnectionError("Bağlantı kodu eşleşmiyor. Windows'taki güncel kodu girin.")
                if response.status not in (200, 409):
                    raise SharedConnectionError("Ortak veritabanı işlemi tamamlayamadı.")
                payload = json.loads(response.read(MAX_RESPONSE_SIZE))
                if response.status == 409:
                    raise StockError(payload["error"])
                return payload
        except SharedConnectionError:
            raise
        except (OSError, http.client.HTTPException, json.JSONDecodeError) as error:
            raise SharedTransportError(
                "Windows'a ulaşılamadı. Uygulamayı açık tutun ve Wi-Fi bağlantısını kontrol edin."
            ) from error
        finally:
            connection.close()

    def adjust_stock(self, product_id: int, delta: int, request_id: str | None = None) -> int:
        try:
            return self.call("stock/adjust", product_id, delta, request_id)
        except SharedTransportError:
            if request_id is None:
                raise
            return self.call("stock/adjust", product_id, delta, request_id)

    def data_access(self):
        call = self.call

        def repository(prefix, *methods):
            return SimpleNamespace(**{name: partial(call, f"{prefix}/{name}") for name in methods})

        products = repository("products", "get", "categories")
        products.search = lambda filters: call("products/search", asdict(filters))
        return DataAccess(
            products, repository("history", "record", "list", "delete"),
            repository("favorites", "list", "set"), repository("settings", "get", "set"),
            SimpleNamespace(state=partial(call, "stock/state"), adjust=self.adjust_stock),
            lambda charts=True: Statistics(**call("statistics", charts)),
        )
