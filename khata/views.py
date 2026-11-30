"""What each screen needs, as plain dicts for the web app.

The dialog decides *which* screen; these functions gather *what is on it*
(amount in digits and words, the new total, the receipt text, the last entries).
"""
from datetime import datetime

from . import messages, say_langs
from .numbers import digits_of
from .say import name_of, person, tag_of, words

_MONTHS_HI = "जनवरी फ़रवरी मार्च अप्रैल मई जून जुलाई अगस्त सितंबर अक्टूबर नवंबर दिसंबर".split()
_MONTHS_EN = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def date_label(iso: str | None, lang: str) -> str | None:
    if not iso:
        return None
    d = datetime.fromisoformat(iso)
    months = {"hi": _MONTHS_HI, "en": _MONTHS_EN, **say_langs.MONTHS}.get(lang, _MONTHS_HI)
    return f"{d.day} {months[d.month - 1]}"


def entry_view(e: dict, lang: str = "hi") -> dict:
    out = {k: e.get(k) for k in ("id", "customer_id", "type", "amount",
                                 "delta", "method", "items", "spoken", "balance_after", "created_at",
                                 "audio_id", "reverses", "reversed_by", "note", "edits", "readings")}
    c = {"name": e.get("customer_name") or "", "name_hi": e.get("customer_name_hi"),
         "tag": e.get("customer_tag"), "tag_hi": e.get("customer_tag_hi")}
    out.update(customer_name=name_of(c, lang), customer_tag=tag_of(c, lang))
    return out


def readback_view(s, partial: bool = False) -> dict:
    d = s.draft
    c = d.customer
    before = s.ledger.balance(c["id"]) if c else 0
    view = {"customer": person(c, s.lang) if c else None,
            "direction": d.direction, "items": d.items, "method": d.method, "before": before,
            "amount": d.amount, "partial": partial, "edits": [list(e) for e in d.edits]}
    if d.amount is not None and c:
        view.update(digits=digits_of(d.amount), words=words(d.amount, s.lang),
                    after=before + (-d.amount if d.direction in ("payment", "repaid_to_me", "borrowed") else d.amount))
    view["date"] = date_label(d.at.isoformat(), s.lang) if d.at else None
    view["due"] = date_label(d.due.isoformat(), s.lang) if getattr(d, "due", None) else None
    view["note"] = getattr(d, "note", None)
    view["ai"] = getattr(d, "ai", False)
    return view


def saved_view(s, entry: dict, customer: dict) -> dict:
    return {"entry": entry_view(entry, s.lang), "customer": {**person(customer, s.lang), "balance": customer["balance"]},
            "receipt": messages.receipt(s.ledger.shop(), customer, entry, s.lang)}


def balance_view(s, c: dict) -> dict:
    entries = s.ledger.entries_for(c["id"])
    oldest = s.ledger.oldest_unpaid(c["id"]) if c["balance"] > 0 else None
    return {"customer": {**person(c, s.lang), "balance": c["balance"], "phone": bool(c.get("phone"))},
            "oldest": oldest, "oldest_label": date_label(oldest, s.lang),
            "days": s.ledger.days_unpaid(c["id"]) if oldest else 0,
            "last": [entry_view(e, s.lang) for e in entries[:3]]}


def reminder_view(s, c: dict) -> dict:
    return {"customer": {**person(c, s.lang), "balance": c["balance"]},
            "message": messages.reminder(s.ledger.shop(), c, s.lang)}


def summary_view(s) -> dict:
    return {"stats": s.ledger.day_stats(),
            "overdue": [{**person(c, s.lang), "balance": c["balance"],
                         "days": c["days"]} for c in s.ledger.overdue(30)]}
