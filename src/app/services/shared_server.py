import base64
import json
import secrets
import socket
import sqlite3
import ssl
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from hmac import compare_digest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from ipaddress import IPv4Address
from pathlib import Path
from threading import Thread

from app.models import Search
from app.repositories.stock_repository import StockError
from app.services.barcode_service import validate_barcode
from app.services.data_access import DataAccess
from app.services.shared_connection import PORT, TOKEN_SIZE


def host_identity(directory: Path):
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID

    key_path = directory / "shared-host.pem"
    token_path = directory / "shared-key.txt"
    if not key_path.exists():
        key = ec.generate_private_key(ec.SECP256R1())
        name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Okıyıcı")])
        now = datetime.now(timezone.utc)
        cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
                .serial_number(x509.random_serial_number()).not_valid_before(now - timedelta(days=1))
                .not_valid_after(now + timedelta(days=3650)).sign(key, hashes.SHA256()))
        temporary = key_path.with_suffix(".tmp")
        temporary.write_bytes(cert.public_bytes(serialization.Encoding.PEM) + key.private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption(),
        ))
        temporary.replace(key_path)
    if not token_path.exists():
        temporary = token_path.with_suffix(".tmp")
        temporary.write_text(secrets.token_hex(TOKEN_SIZE), encoding="ascii")
        temporary.replace(token_path)
    token = bytes.fromhex(token_path.read_text(encoding="ascii"))
    cert = x509.load_pem_x509_certificate(key_path.read_bytes()).public_bytes(serialization.Encoding.DER)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(str(key_path))
    code = base64.urlsafe_b64encode(token + sha256(cert).digest()).decode("ascii")
    return context, f"Bearer {token.hex()}", code


def addresses(port: int) -> list[str]:
    infos = socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)
    ips = {IPv4Address(info[4][0]) for info in infos}
    return [f"{ip}:{port}" for ip in sorted(ips) if ip.is_private and not ip.is_loopback and not ip.is_link_local]


class SharedServer(ThreadingHTTPServer):
    def __init__(self, data: DataAccess, directory: Path, bind: str = "", port: int = PORT):
        super().__init__((bind, port), SharedHandler)
        try:
            self.context, self.authorization, self.code = host_identity(directory)
        except BaseException:
            self.server_close()
            raise
        self.operations = {
            "ping": lambda: True,
            "products/get": data.products.get,
            "products/categories": data.products.categories,
            "products/search": lambda filters: data.products.search(Search(**filters)),
            "history/record": lambda barcode: data.history.record(validate_barcode(barcode)),
            "history/list": data.history.list,
            "history/delete": data.history.delete,
            "favorites/list": data.favorites.list,
            "favorites/set": data.favorites.set,
            "settings/get": data.settings.get,
            "settings/set": data.settings.set,
            "stock/state": data.stock.state,
            "stock/adjust": data.stock.adjust,
            "statistics": lambda charts: asdict(data.statistics(charts)),
        }

    def get_request(self):
        connection, peer = super().get_request()
        connection.settimeout(8)
        try:
            return self.context.wrap_socket(connection, server_side=True, do_handshake_on_connect=False), peer
        except OSError:
            connection.close()
            raise

    def start(self):
        Thread(target=self.serve_forever, daemon=True, name="okiyici-shared").start()


class SharedHandler(BaseHTTPRequestHandler):
    def handle(self):
        try:
            super().handle()
        except (ConnectionError, TimeoutError, ssl.SSLError):
            pass

    def do_POST(self):
        auth = self.headers.get("Authorization", "").encode("latin-1")
        if not compare_digest(auth, self.server.authorization.encode("ascii")):
            self.reply(401, None)
            return
        operation = self.server.operations.get(self.path.removeprefix("/v1/")) if self.path.startswith("/v1/") else None
        if operation is None:
            self.reply(404, None)
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= 4096:
                raise ValueError
            args = json.loads(self.rfile.read(length))
            if not isinstance(args, list):
                raise ValueError
            result = operation(*args)
        except StockError as error:
            self.reply(409, {"error": str(error)})
        except (TypeError, OverflowError, ValueError):
            self.reply(400, None)
        except sqlite3.Error:
            self.reply(500, None)
        else:
            self.reply(200, result)

    def reply(self, code, data):
        payload = json.dumps(data, default=dict, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, *_):
        pass
