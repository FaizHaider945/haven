"""Encrypted local storage.

Everything the user writes (chat and journal) is encrypted with a key derived
from their passphrase (scrypt -> Fernet, i.e. AES-128-CBC + HMAC-SHA256). The
passphrase and key are never written to disk. Only row ids, timestamps and a
random session id are stored in the clear.

Forgotten passphrase = unrecoverable data. That is the point.
"""

import base64
import json
import os
import sqlite3
import threading
import time
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

_VERIFIER = b"haven-vault-ok"
# scrypt cost. 2**17 (about 128 MB, ~0.4 s) follows current OWASP guidance and makes
# offline passphrase guessing expensive. Vaults made by Haven 0.1-0.3 used 2**15; they are
# upgraded automatically the next time they are unlocked.
SCRYPT_N = 2 ** 17
_LEGACY_N = 2 ** 15


def _derive_key(passphrase: str, salt: bytes, n: int | None = None) -> bytes:
    kdf = Scrypt(salt=salt, length=32, n=n or SCRYPT_N, r=8, p=1)
    return base64.urlsafe_b64encode(kdf.derive(passphrase.encode("utf-8")))


def _private(path: Path) -> None:
    """Make the database readable only by this user (Windows %APPDATA% already is)."""
    if os.name != "nt":
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass


ENCRYPTED_TABLES = ("messages", "moods", "practice", "checkins")


class VaultLocked(Exception):
    pass


class Vault:
    def __init__(self, path: Path):
        self.path = Path(path)
        self._conn: sqlite3.Connection | None = None
        self._fernet: Fernet | None = None
        self._lock = threading.Lock()   # the UI and the model worker share one connection
        self.failures = 0               # wrong passphrases in a row (for slowing down guessing)

    # ------------------------------------------------------------ lifecycle

    def exists(self) -> bool:
        return self.path.exists()

    def _open(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path, check_same_thread=False)
        conn.execute("PRAGMA secure_delete = ON")
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value BLOB NOT NULL);
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY, session TEXT NOT NULL, ts REAL NOT NULL, body BLOB NOT NULL);
            CREATE INDEX IF NOT EXISTS idx_messages_session ON messages(session, id);
            CREATE TABLE IF NOT EXISTS moods (
                id INTEGER PRIMARY KEY, ts REAL NOT NULL, body BLOB NOT NULL);
            CREATE TABLE IF NOT EXISTS practice (
                id INTEGER PRIMARY KEY, ts REAL NOT NULL, body BLOB NOT NULL);
            CREATE TABLE IF NOT EXISTS checkins (
                id INTEGER PRIMARY KEY, ts REAL NOT NULL, body BLOB NOT NULL);
            """
        )
        return conn

    def create(self, passphrase: str) -> None:
        if self.exists():
            raise FileExistsError(self.path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        salt = os.urandom(16)
        fernet = Fernet(_derive_key(passphrase, salt))
        conn = self._open()
        with conn:
            conn.execute("INSERT INTO meta VALUES ('salt', ?)", (salt,))
            conn.execute("INSERT INTO meta VALUES ('kdf_n', ?)", (str(SCRYPT_N).encode(),))
            conn.execute("INSERT INTO meta VALUES ('verifier', ?)", (fernet.encrypt(_VERIFIER),))
        _private(self.path)
        self._conn, self._fernet = conn, fernet

    def unlock(self, passphrase: str) -> bool:
        """Check the passphrase. After 3 wrong tries in a row, each try waits longer
        (2 s, 4 s, 8 s ... up to 30 s) so guessing by hand or by script is slow."""
        if self.failures >= 3:
            time.sleep(min(2 ** (self.failures - 2), 30))
        conn = self._open()
        row = dict(conn.execute("SELECT key, value FROM meta").fetchall())
        n = int(row["kdf_n"].decode()) if "kdf_n" in row else _LEGACY_N
        fernet = Fernet(_derive_key(passphrase, row["salt"], n))
        try:
            if fernet.decrypt(row["verifier"]) != _VERIFIER:
                raise InvalidToken
        except InvalidToken:
            conn.close()
            self.failures += 1
            return False
        self.failures = 0
        self._conn, self._fernet = conn, fernet
        if n < SCRYPT_N:
            self._rekey(passphrase)
        return True

    def _rekey(self, passphrase: str) -> None:
        """Re-encrypt everything with a fresh salt and the stronger scrypt setting.
        One transaction: if anything fails, the old data stays exactly as it was."""
        salt = os.urandom(16)
        new = Fernet(_derive_key(passphrase, salt))
        old = self._fernet
        with self._lock, self._conn:
            c = self._conn
            for table in ENCRYPTED_TABLES:
                for rid, body in c.execute(f"SELECT id, body FROM {table}").fetchall():
                    c.execute(f"UPDATE {table} SET body = ? WHERE id = ?",
                              (new.encrypt(old.decrypt(body)), rid))
            settings = c.execute("SELECT value FROM meta WHERE key = 'settings'").fetchone()
            if settings:
                c.execute("UPDATE meta SET value = ? WHERE key = 'settings'",
                          (new.encrypt(old.decrypt(settings[0])),))
            c.execute("UPDATE meta SET value = ? WHERE key = 'salt'", (salt,))
            c.execute("INSERT OR REPLACE INTO meta (key, value) VALUES ('kdf_n', ?)",
                      (str(SCRYPT_N).encode(),))
            c.execute("UPDATE meta SET value = ? WHERE key = 'verifier'", (new.encrypt(_VERIFIER),))
        self._fernet = new

    @property
    def unlocked(self) -> bool:
        return self._fernet is not None

    def close(self) -> None:
        if self._conn:
            self._conn.close()
        self._conn, self._fernet = None, None

    def wipe(self) -> None:
        """Delete the whole database. Irreversible."""
        self.close()
        for suffix in ("", "-journal", "-wal", "-shm"):
            p = Path(str(self.path) + suffix)
            if p.exists():
                p.unlink()

    # -------------------------------------------------------------- helpers

    def _enc(self, obj) -> bytes:
        if not self._fernet:
            raise VaultLocked
        return self._fernet.encrypt(json.dumps(obj).encode("utf-8"))

    def _dec(self, blob: bytes):
        if not self._fernet:
            raise VaultLocked
        return json.loads(self._fernet.decrypt(blob))

    # ------------------------------------------------------------- messages

    def add_message(self, session: str, role: str, text: str) -> None:
        with self._lock, self._conn:
            self._conn.execute(
                "INSERT INTO messages (session, ts, body) VALUES (?, ?, ?)",
                (session, time.time(), self._enc({"role": role, "text": text})),
            )

    def recent_messages(self, session: str, limit: int) -> list[dict]:
        """Oldest-first list of {"role", "text"} for the session's last `limit` messages."""
        with self._lock:
            rows = self._conn.execute(
                "SELECT body FROM messages WHERE session = ? ORDER BY id DESC LIMIT ?",
                (session, limit),
            ).fetchall()
        return [self._dec(r[0]) for r in reversed(rows)]

    # ------------------------------------------------------------- settings

    def get_settings(self) -> dict:
        """Character, wallpaper and other preferences (encrypted like everything else)."""
        with self._lock:
            row = self._conn.execute("SELECT value FROM meta WHERE key = 'settings'").fetchone()
        return self._dec(row[0]) if row else {}

    def save_settings(self, settings: dict) -> None:
        with self._lock, self._conn:
            self._conn.execute(
                "INSERT OR REPLACE INTO meta (key, value) VALUES ('settings', ?)",
                (self._enc(settings),),
            )

    # ---------------------------------------------------------------- moods

    def add_mood(self, score: int, note: str = "", habits=None, ts: float | None = None) -> None:
        if not 1 <= int(score) <= 10:
            raise ValueError("score must be 1-10")
        body = {"score": int(score), "note": note, "habits": list(habits or [])}
        self._insert("moods", body, ts)

    def moods(self, limit: int = 60) -> list[dict]:
        """Newest-first list of {"ts", "score", "note", "habits"}."""
        rows = self._rows("moods", limit)
        for r in rows:
            r.setdefault("habits", None)   # None = entry from before habits existed
        return rows

    # ------------------------------------------------------------ practice

    def add_practice(self, exercise: str, helpful: int | None = None,
                     ts: float | None = None) -> None:
        self._insert("practice", {"exercise": exercise, "helpful": helpful}, ts)

    def practice(self, limit: int = 2000) -> list[dict]:
        """Newest-first list of {"ts", "exercise", "helpful"}."""
        return self._rows("practice", limit)

    # ------------------------------------------------------------ check-ins

    def add_checkin(self, kind: str, answers: list[int], total: int,
                    ts: float | None = None) -> None:
        self._insert("checkins", {"kind": kind, "answers": answers, "total": total}, ts)

    def checkins(self, limit: int = 200) -> list[dict]:
        """Newest-first list of {"ts", "kind", "answers", "total"}."""
        return self._rows("checkins", limit)

    # --------------------------------------------------------------- shared

    def _insert(self, table: str, body: dict, ts: float | None) -> None:
        assert table in ENCRYPTED_TABLES
        with self._lock, self._conn:
            self._conn.execute(f"INSERT INTO {table} (ts, body) VALUES (?, ?)",
                               (ts if ts is not None else time.time(), self._enc(body)))

    def _rows(self, table: str, limit: int) -> list[dict]:
        assert table in ENCRYPTED_TABLES
        with self._lock:
            rows = self._conn.execute(
                f"SELECT ts, body FROM {table} ORDER BY ts DESC, id DESC LIMIT ?", (int(limit),)
            ).fetchall()
        return [{"ts": ts, **self._dec(body)} for ts, body in rows]
