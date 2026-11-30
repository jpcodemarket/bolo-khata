"""The ledger: shop, customers, entries and the edit log, in SQLite.

Nothing here is ever silently deleted. A mistake is undone with a reversing
entry that points at the original; amount, name and direction corrections made
during the read-back are kept in the edit log with the entry.
"""
import csv
import io
import json
import threading
from datetime import datetime, timedelta, timezone

from .db import Database

IST = timezone(timedelta(hours=5, minutes=30))
# + they owe the shop more (or the shop owes them less); - the other way.
SIGN = {"credit": 1, "lent": 1, "paid": 1, "repaid_by_me": 1, "opening": 1,
        "payment": -1, "repaid_to_me": -1, "borrowed": -1}

_SCHEMA = """
CREATE TABLE IF NOT EXISTS shop (id INTEGER PRIMARY KEY CHECK (id = 1), name TEXT, owner TEXT,
  city TEXT, upi TEXT, language TEXT DEFAULT 'hi', large_limit INTEGER DEFAULT 2000,
  setup_done INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS customers (id INTEGER PRIMARY KEY, name TEXT NOT NULL, name_hi TEXT,
  aliases TEXT DEFAULT '[]', tag TEXT, tag_hi TEXT, phone TEXT, sms_consent_at TEXT, created_at TEXT);
CREATE TABLE IF NOT EXISTS entries (id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL,
  type TEXT NOT NULL, amount REAL NOT NULL, delta REAL NOT NULL, method TEXT, items TEXT DEFAULT '[]',
  spoken TEXT, readings TEXT, confirmed_by TEXT, audio_id TEXT, balance_after REAL,
  reverses INTEGER, reversed_by INTEGER, note TEXT, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS edit_log (id INTEGER PRIMARY KEY, entry_id INTEGER, action TEXT,
  from_val TEXT, to_val TEXT, note TEXT, at TEXT);
"""


def now() -> datetime:
    return datetime.now(IST)


class Ledger:
    def __init__(self, path: str):
        self.lock = threading.RLock()
        self.db = Database(path, self.lock)       # every read and write under the one lock
        with self.lock:
            self.db.executescript(_SCHEMA)
            cols = {r[1] for r in self.db.execute("PRAGMA table_info(customers)")}
            if "tag_hi" not in cols:       # ledgers made before the Hindi/English switch
                self.db.execute("ALTER TABLE customers ADD COLUMN tag_hi TEXT")
            if "due_at" not in {r[1] for r in self.db.execute("PRAGMA table_info(entries)")}:
                self.db.execute("ALTER TABLE entries ADD COLUMN due_at TEXT")    # when a loan should be back
            self.db.execute("INSERT OR IGNORE INTO shop (id, name, owner, city, upi) VALUES (1, '', '', '', '')")
            self.db.commit()

    # ---- shop --------------------------------------------------------------
    def shop(self) -> dict:
        return dict(self.db.execute("SELECT * FROM shop WHERE id = 1").fetchone())

    def update_shop(self, **fields) -> dict:
        allowed = {"name", "owner", "city", "upi", "language", "large_limit", "setup_done"}
        with self.lock:
            for key, val in fields.items():
                if key in allowed and val is not None:
                    self.db.execute(f"UPDATE shop SET {key} = ? WHERE id = 1", (val,))
            self.db.commit()
        return self.shop()

    # ---- customers -----------------------------------------------------------
    def _cust(self, row) -> dict:
        c = dict(row)
        c["aliases"] = json.loads(c["aliases"] or "[]")
        c["balance"] = self.balance(c["id"])
        return c

    def customers(self) -> list[dict]:
        return [self._cust(r) for r in self.db.execute("SELECT * FROM customers ORDER BY id")]

    def customer(self, cid: int) -> dict | None:
        row = self.db.execute("SELECT * FROM customers WHERE id = ?", (cid,)).fetchone()
        return self._cust(row) if row else None

    def add_customer(self, name: str, *, name_hi=None, aliases=(), tag=None, tag_hi=None, phone=None,
                     consent=False, at: datetime | None = None) -> dict:
        at = (at or now()).isoformat()
        with self.lock:
            cur = self.db.execute(
                "INSERT INTO customers (name, name_hi, aliases, tag, tag_hi, phone, sms_consent_at, created_at)"
                " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (name, name_hi, json.dumps(list(aliases)), tag, tag_hi, phone, at if consent and phone else None, at))
            self.db.commit()
        return self.customer(cur.lastrowid)

    def balance(self, cid: int) -> float:
        row = self.db.execute("SELECT COALESCE(SUM(delta), 0) FROM entries WHERE customer_id = ?", (cid,)).fetchone()
        return round(row[0], 2)

    def oldest_unpaid(self, cid: int) -> str | None:
        """Date of the oldest credit not yet covered by payments (payments clear the oldest first)."""
        open_credits: list[list] = []
        for e in self.db.execute("SELECT delta, created_at FROM entries WHERE customer_id = ? ORDER BY created_at, id", (cid,)):
            if e["delta"] > 0:
                open_credits.append([e["delta"], e["created_at"]])
            else:
                pay = -e["delta"]
                while pay > 0 and open_credits:
                    take = min(pay, open_credits[0][0])
                    open_credits[0][0] -= take
                    pay -= take
                    if open_credits[0][0] <= 0.001:
                        open_credits.pop(0)
        return open_credits[0][1] if open_credits else None

    def days_unpaid(self, cid: int) -> int:
        oldest = self.oldest_unpaid(cid)
        return (now() - datetime.fromisoformat(oldest)).days if oldest else 0

    def usual_credit(self, cid: int) -> float | None:
        row = self.db.execute("SELECT AVG(amount), COUNT(*) FROM entries WHERE customer_id = ? AND type = 'credit' "
                              "AND reversed_by IS NULL", (cid,)).fetchone()
        return row[0] if row[1] >= 3 else None

    # ---- entries -------------------------------------------------------------
    def add_entry(self, cid: int, etype: str, amount: float, *, method=None, items=(), spoken=None,
                  readings=None, confirmed_by="voice:haan", audio_id=None, note=None,
                  at: datetime | None = None, edits=(), due_at: datetime | None = None) -> dict:
        delta = SIGN[etype] * amount
        with self.lock:
            after = self.balance(cid) + delta
            cur = self.db.execute(
                "INSERT INTO entries (customer_id, type, amount, delta, method, items, spoken, readings,"
                " confirmed_by, audio_id, balance_after, note, created_at, due_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (cid, etype, amount, delta, method, json.dumps(list(items)), spoken,
                 json.dumps(readings) if readings else None, confirmed_by, audio_id, round(after, 2), note,
                 (at or now()).isoformat(), due_at.isoformat() if due_at else None))
            eid = cur.lastrowid
            for action, old, new in edits:
                self.log(eid, action, old, new, at=at)
            self.db.commit()
        return self.entry(eid)

    def reverse(self, eid: int, reason: str, *, audio_id=None, at: datetime | None = None) -> dict | None:
        """Undo = a new entry with the opposite effect. The original stays, marked."""
        with self.lock:
            orig = self.entry(eid)
            if not orig or orig["reversed_by"] or orig["type"] == "reversal":
                return None
            after = self.balance(orig["customer_id"]) - orig["delta"]
            cur = self.db.execute(
                "INSERT INTO entries (customer_id, type, amount, delta, spoken, confirmed_by, audio_id,"
                " balance_after, reverses, note, created_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (orig["customer_id"], "reversal", orig["amount"], -orig["delta"], reason, "voice:haan",
                 audio_id, round(after, 2), eid, reason, (at or now()).isoformat()))
            self.db.execute("UPDATE entries SET reversed_by = ? WHERE id = ?", (cur.lastrowid, eid))
            self.log(eid, "reversed", None, cur.lastrowid, note=reason, at=at)
            self.db.commit()
        return self.entry(cur.lastrowid)

    def log(self, eid, action, old, new, note=None, at: datetime | None = None):
        self.db.execute("INSERT INTO edit_log (entry_id, action, from_val, to_val, note, at) VALUES (?,?,?,?,?,?)",
                        (eid, action, None if old is None else str(old), None if new is None else str(new),
                         note, (at or now()).isoformat()))

    def set_audio(self, eid: int, audio_id: str) -> None:
        """The voice proof arrived after the "haan" (it uploads while the app answers)."""
        with self.lock:
            self.db.execute("UPDATE entries SET audio_id = ? WHERE id = ? AND audio_id IS NULL", (audio_id, eid))
            self.db.commit()

    def entry(self, eid: int) -> dict | None:
        row = self.db.execute("SELECT e.*, c.name AS customer_name, c.tag AS customer_tag, c.name_hi AS customer_name_hi, c.tag_hi AS customer_tag_hi FROM entries e "
                              "JOIN customers c ON c.id = e.customer_id WHERE e.id = ?", (eid,)).fetchone()
        return _entry(row) if row else None

    def entries_for(self, cid: int) -> list[dict]:
        rows = self.db.execute("SELECT e.*, c.name AS customer_name, c.tag AS customer_tag, c.name_hi AS customer_name_hi, c.tag_hi AS customer_tag_hi FROM entries e "
                               "JOIN customers c ON c.id = e.customer_id WHERE customer_id = ? "
                               "ORDER BY created_at DESC, e.id DESC", (cid,))
        out = [_entry(r) for r in rows]
        logs = {}
        for lg in self.db.execute("SELECT l.* FROM edit_log l JOIN entries e ON e.id = l.entry_id "
                                  "WHERE e.customer_id = ? ORDER BY l.id", (cid,)):
            logs.setdefault(lg["entry_id"], []).append(dict(lg))
        for e in out:
            e["edits"] = logs.get(e["id"], [])
        return out

    def recent(self, limit: int = 5) -> list[dict]:
        rows = self.db.execute("SELECT e.*, c.name AS customer_name, c.tag AS customer_tag, c.name_hi AS customer_name_hi, c.tag_hi AS customer_tag_hi FROM entries e "
                               "JOIN customers c ON c.id = e.customer_id ORDER BY created_at DESC, e.id DESC LIMIT ?",
                               (limit,))
        return [_entry(r) for r in rows]

    def page(self, before: int | None = None, limit: int = 40, kind: str | None = None) -> list[dict]:
        """All entries, newest first, a page at a time (for the Transactions screen)."""
        sql = ("SELECT e.*, c.name AS customer_name, c.tag AS customer_tag, c.name_hi AS customer_name_hi, "
               "c.tag_hi AS customer_tag_hi FROM entries e JOIN customers c ON c.id = e.customer_id WHERE 1=1")
        args: list = []
        if before:
            sql += " AND (e.created_at, e.id) < (SELECT created_at, id FROM entries WHERE id = ?)"
            args.append(before)
        if kind:
            sql += " AND e.type = ?"
            args.append(kind)
        sql += " ORDER BY e.created_at DESC, e.id DESC LIMIT ?"
        args.append(limit)
        return [_entry(r) for r in self.db.execute(sql, tuple(args))]

    def last_undoable(self) -> dict | None:
        row = self.db.execute("SELECT id FROM entries WHERE type != 'reversal' AND reversed_by IS NULL "
                              "ORDER BY created_at DESC, id DESC LIMIT 1").fetchone()
        return self.entry(row[0]) if row else None

    # ---- reports ---------------------------------------------------------------
    def day_stats(self, day: datetime | None = None) -> dict:
        start = (day or now()).replace(hour=0, minute=0, second=0, microsecond=0)
        end = start + timedelta(days=1)
        rows = self.db.execute("SELECT type, amount, method, reversed_by FROM entries "
                               "WHERE created_at >= ? AND created_at < ?", (start.isoformat(), end.isoformat())).fetchall()
        live = [r for r in rows if r["reversed_by"] is None]
        credit = [r["amount"] for r in live if r["type"] in ("credit", "lent")]
        paid = [r for r in live if r["type"] in ("payment", "repaid_to_me")]
        out = [r["amount"] for r in live if r["type"] in ("paid", "repaid_by_me")]
        taken = [r["amount"] for r in live if r["type"] == "borrowed"]
        corrected = self.db.execute("SELECT COUNT(*) FROM edit_log WHERE at >= ? AND at < ? AND action LIKE '%corrected'",
                                    (start.isoformat(), end.isoformat())).fetchone()[0]
        return {"credit": sum(credit), "credit_count": len(credit),
                "payment": sum(r["amount"] for r in paid), "payment_count": len(paid),
                "payment_upi": sum(1 for r in paid if r["method"] == "upi"),
                "paid_out": sum(out), "borrowed": sum(taken),
                "outstanding": self.total_outstanding(), "payable": self.total_payable(), "corrected": corrected}

    def _balances(self) -> list[float]:
        return [r[0] for r in self.db.execute("SELECT SUM(delta) FROM entries GROUP BY customer_id")]

    def total_outstanding(self) -> float:
        """लेना: what everyone who owes the shop owes, together."""
        return round(sum(b for b in self._balances() if b > 0), 2)

    def open_dues(self, today: datetime | None = None) -> list[dict]:
        """Udhaar, loans and promises with a return date that are still open, nearest first, with the days
        left (counted by calendar day, so it goes down by one every midnight; below zero means late).

        Money that came back after an entry closes the dated entries in order of their dates, each rupee once."""
        today = today or now()
        rows = [dict(r) for r in self.db.execute(
            "SELECT e.*, c.name AS customer_name, c.name_hi AS customer_name_hi, c.tag AS customer_tag, "
            "c.tag_hi AS customer_tag_hi FROM entries e JOIN customers c ON c.id = e.customer_id "
            "WHERE e.due_at IS NOT NULL AND e.reversed_by IS NULL ORDER BY e.due_at, e.id")]
        out = []
        for cid in {r["customer_id"] for r in rows}:
            bal = self.balance(cid)
            for kinds, back, owed in ((("credit", "lent"), ("payment", "repaid_to_me"), bal > 0.005),
                                      (("borrowed",), ("paid", "repaid_by_me"), bal < -0.005)):
                mine = [r for r in rows if r["customer_id"] == cid and r["type"] in kinds]
                for r in mine:
                    r["left"] = r["amount"]
                for pay in self.db.execute(f"SELECT amount, created_at FROM entries WHERE customer_id = ? AND reversed_by IS NULL "
                                           f"AND type IN ({','.join('?' * len(back))}) ORDER BY created_at, id", (cid, *back)):
                    money = pay["amount"]
                    for r in mine:
                        if _aware(r["created_at"]) <= _aware(pay["created_at"]):
                            used = min(money, r["left"])
                            r["left"], money = r["left"] - used, money - used
                out += [{**r, "left": round(min(r["left"], abs(bal)), 2)} for r in mine if owed and r["left"] > 0.005]
            out += [{**r, "left": abs(bal)} for r in rows      # a promise ("baaki agle hafte"): open while money is due
                    if r["customer_id"] == cid and r["type"] not in ("credit", "lent", "borrowed") and bal != 0]
        for e in out:
            e.update(days_left=(_aware(e["due_at"]).astimezone(IST).date() - today.astimezone(IST).date()).days,
                     balance=self.balance(e["customer_id"]))
        return sorted(out, key=lambda e: e["due_at"])

    def due_reminders(self, today: datetime | None = None) -> list[dict]:
        """The open dues to remind about: from two-thirds of the time, until the money is back."""
        today = today or now()
        return [e for e in self.open_dues(today)
                if today >= (c := _aware(e["created_at"])) + (_aware(e["due_at"]) - c) * 2 / 3]

    def total_payable(self) -> float:
        """देना: what the shop owes (suppliers, loans taken, advances), together."""
        return round(-sum(b for b in self._balances() if b < 0), 2)

    def rows(self, sort: str = "due", query: str = "", today: datetime | None = None) -> list[dict]:
        out, dues = [], {}
        for e in self.open_dues(today):
            dues.setdefault(e["customer_id"], e)               # the nearest (or most late) date
        for c in self.customers():
            if query and query.lower() not in " ".join(c.get(k) or "" for k in ("name", "tag", "name_hi", "tag_hi")).lower():
                continue
            c["days"] = self.days_unpaid(c["id"]) if c["balance"] > 0 else 0
            due = dues.get(c["id"])
            c["due_at"], c["days_left"] = (due["due_at"], due["days_left"]) if due and c["balance"] else (None, None)
            late = c["days_left"] < 0 if c["days_left"] is not None else c["days"] > 30     # no date set: late after 30 days
            c["status"] = "settled" if abs(c["balance"]) < 0.005 else "late" if late else "open"
            out.append(c)
        key = {"due": lambda c: -c["balance"], "oldest": lambda c: -c["days"],
               "soon": lambda c: (c["days_left"] is None, c["days_left"] or 0, -c["days"]), "az": lambda c: c["name"].lower()}
        return sorted(out, key=key.get(sort, key["due"]))

    def overdue(self, days: int = 30) -> list[dict]:
        return [c for c in self.rows("oldest") if c["balance"] > 0 and c["days"] > days]

    def export_csv(self) -> str:
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["entry", "date", "customer", "type", "amount", "balance_after", "method", "spoken", "reverses"])
        for r in self.db.execute("SELECT e.*, c.name AS customer_name FROM entries e JOIN customers c "
                                 "ON c.id = e.customer_id ORDER BY created_at, e.id"):
            w.writerow([r["id"], r["created_at"], r["customer_name"], r["type"], r["amount"], r["balance_after"],
                        r["method"] or "", r["spoken"] or "", r["reverses"] or ""])
        return buf.getvalue()

    def wipe(self):
        with self.lock:
            self.db.executescript("DELETE FROM edit_log; DELETE FROM entries; DELETE FROM customers;")
            self.db.commit()


def _aware(iso: str) -> datetime:
    """A stored time, in India time even if it was written without a zone."""
    d = datetime.fromisoformat(iso)
    return d if d.tzinfo else d.replace(tzinfo=IST)


def _entry(row) -> dict:
    e = dict(row)
    e["items"] = json.loads(e["items"] or "[]")
    e["readings"] = json.loads(e["readings"]) if e.get("readings") else None
    return e
