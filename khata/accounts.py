"""Shopkeeper accounts: phone number + 4-digit PIN, one khata per shop.

Why a PIN and not an OTP: an OTP needs an SMS gateway and its keys, and the app
must run with none. A PIN is what shopkeepers already use for UPI. OTP can be
added later as a second step without changing anything else.

- Every shop has its own SQLite file and audio folder (runtime/shops/<id>/), so
  one shop's ledger can never be read through another shop's login.
- PINs are stored as scrypt hashes with a per-account salt, never as digits.
- Five wrong PINs lock the phone number for 10 minutes.
- A login is a random token in an HttpOnly cookie, valid for 30 days.
- "demo" is the Gupta Kirana demo shop: one tap, no PIN, for judges and first looks.
"""
import hashlib
import hmac
import re
import secrets
import threading
import time
import uuid
from dataclasses import dataclass
from pathlib import Path

from .db import Database
from .ledger import Ledger, now
from .seed import seed

COOKIE = "khata_login"
LOGIN_HOURS = 12         # the cookie also ends when the browser closes
MAX_TRIES, LOCK_SECONDS = 5, 600
DEMO = "demo"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS accounts (id INTEGER PRIMARY KEY, phone TEXT UNIQUE NOT NULL, pin_hash TEXT,
  salt TEXT, shop TEXT NOT NULL, created_at TEXT, failed INTEGER DEFAULT 0, locked_until REAL DEFAULT 0);
CREATE TABLE IF NOT EXISTS logins (token TEXT PRIMARY KEY, account_id INTEGER NOT NULL, expires REAL NOT NULL);
"""


class AuthError(Exception):
    def __init__(self, code: str, status: int = 400, wait: int = 0):
        super().__init__(code)
        self.code, self.status, self.wait = code, status, wait


def clean_phone(raw: str) -> str | None:
    """"+91 98260 12345" / "098260-12345" -> "9826012345"; None if it isn't an Indian mobile."""
    digits = re.sub(r"\D", "", raw or "")
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    return digits if re.fullmatch(r"[6-9]\d{9}", digits) else None


def _hash(pin: str, salt: str) -> str:
    return hashlib.scrypt(pin.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1).hex()


@dataclass
class Shop:
    id: str
    ledger: Ledger
    audio: Path


class Accounts:
    def __init__(self, data_dir: Path, demo_db: str, demo_data: bool = True):
        self.dir = Path(data_dir)
        self.lock = threading.RLock()
        self.db = Database(str(self.dir / "accounts.db"), self.lock)
        with self.lock:
            self.db.executescript(_SCHEMA)
            self.db.execute("INSERT OR IGNORE INTO accounts (phone, shop, created_at) VALUES (?, ?, ?)",
                            (DEMO, DEMO, now().isoformat()))
            self.db.commit()
        demo = Ledger(demo_db)
        if demo_data:
            seed(demo)
        self.demo_db = demo_db
        self.shops: dict[str, Shop] = {DEMO: Shop(DEMO, demo, self._folder(self.dir / "audio"))}

    # ---- shops ---------------------------------------------------------------
    @staticmethod
    def _folder(path: Path) -> Path:
        path.mkdir(parents=True, exist_ok=True)
        return path

    def shop(self, shop_id: str) -> Shop:
        with self.lock:
            if shop_id not in self.shops:
                if not re.fullmatch(r"[a-f0-9]{32}", shop_id):
                    raise AuthError("no_shop", 404)
                folder = self._folder(self.dir / "shops" / shop_id)
                self.shops[shop_id] = Shop(shop_id, Ledger(str(folder / "khata.db")), self._folder(folder / "audio"))
            return self.shops[shop_id]

    # ---- sign up, log in, log out ----------------------------------------------
    def exists(self, phone_raw: str) -> bool:
        """Step 1 of "Get started": is this number already a shop? (Then ask its PIN, else make one.)"""
        phone = clean_phone(phone_raw)
        if not phone:
            raise AuthError("bad_phone")
        return bool(self.db.execute("SELECT 1 FROM accounts WHERE phone = ?", (phone,)).fetchone())

    def signup(self, phone_raw: str, pin: str, lang: str = "hi") -> str:
        phone = clean_phone(phone_raw)
        if not phone:
            raise AuthError("bad_phone")
        if not re.fullmatch(r"\d{4}", pin or ""):
            raise AuthError("bad_pin")
        salt = secrets.token_hex(16)
        shop_id = uuid.uuid4().hex
        with self.lock:
            if self.db.execute("SELECT 1 FROM accounts WHERE phone = ?", (phone,)).fetchone():
                raise AuthError("phone_taken", 409)
            cur = self.db.execute("INSERT INTO accounts (phone, pin_hash, salt, shop, created_at) VALUES (?,?,?,?,?)",
                                  (phone, _hash(pin, salt), salt, shop_id, now().isoformat()))
            self.db.commit()
        self.shop(shop_id).ledger.update_shop(language=lang)
        return self._token(cur.lastrowid)

    def login(self, phone_raw: str, pin: str) -> str:
        phone = clean_phone(phone_raw)
        with self.lock:
            row = self.db.execute("SELECT * FROM accounts WHERE phone = ?", (phone or "",)).fetchone()
            if not row or not row["pin_hash"]:
                _hash(pin or "0000", "00" * 16)              # same time whether or not the number exists
                raise AuthError("wrong_login", 401)
            wait = int(row["locked_until"] - time.time())
            if wait > 0:
                raise AuthError("locked", 429, wait)
            if not hmac.compare_digest(_hash(pin or "", row["salt"]), row["pin_hash"]):
                failed = row["failed"] + 1
                locked = time.time() + LOCK_SECONDS if failed >= MAX_TRIES else 0
                self.db.execute("UPDATE accounts SET failed = ?, locked_until = ? WHERE id = ?",
                                (0 if locked else failed, locked, row["id"]))
                self.db.commit()
                raise AuthError("locked" if locked else "wrong_login", 429 if locked else 401, LOCK_SECONDS if locked else 0)
            self.db.execute("UPDATE accounts SET failed = 0, locked_until = 0 WHERE id = ?", (row["id"],))
            self.db.commit()
            return self._token(row["id"])

    def demo(self) -> str:
        row = self.db.execute("SELECT id FROM accounts WHERE phone = ?", (DEMO,)).fetchone()
        return self._token(row["id"])

    def _token(self, account_id: int) -> str:
        token = secrets.token_urlsafe(32)
        with self.lock:
            self.db.execute("DELETE FROM logins WHERE expires < ?", (time.time(),))
            self.db.execute("INSERT INTO logins (token, account_id, expires) VALUES (?, ?, ?)",
                            (hashlib.sha256(token.encode()).hexdigest(), account_id, time.time() + LOGIN_HOURS * 3600))
            self.db.commit()
        return token

    def account(self, token: str | None) -> dict | None:
        if not token:
            return None
        row = self.db.execute(
            "SELECT a.id, a.phone, a.shop FROM logins l JOIN accounts a ON a.id = l.account_id "
            "WHERE l.token = ? AND l.expires > ?", (hashlib.sha256(token.encode()).hexdigest(), time.time())).fetchone()
        return dict(row) if row else None

    def logout(self, token: str | None) -> None:
        if token:
            with self.lock:
                self.db.execute("DELETE FROM logins WHERE token = ?", (hashlib.sha256(token.encode()).hexdigest(),))
                self.db.commit()
