"""One SQLite connection shared by the server's worker threads, used one at a time.

FastAPI runs requests in a thread pool, and the phone asks for several things at
once (today's totals and a new conversation, say). Two threads reading the same
sqlite3 connection together can get each other's rows, so every statement runs
under one lock and its rows are read before the lock is released.
"""
import sqlite3
import threading


class Rows:
    """What a cursor gave back, already read: fetchone(), fetchall(), iteration, lastrowid."""

    def __init__(self, rows, lastrowid):
        self._rows, self.lastrowid = rows, lastrowid

    def fetchone(self):
        return self._rows[0] if self._rows else None

    def fetchall(self):
        return list(self._rows)

    def __iter__(self):
        return iter(self._rows)


class Database:
    def __init__(self, path: str, lock=None):
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self.lock = lock or threading.RLock()

    def execute(self, sql: str, params=()) -> Rows:
        with self.lock:
            cur = self._conn.execute(sql, params)
            return Rows(cur.fetchall(), cur.lastrowid)

    def executescript(self, sql: str) -> None:
        with self.lock:
            self._conn.executescript(sql)

    def commit(self) -> None:
        with self.lock:
            self._conn.commit()
