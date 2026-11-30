"""The Khata book: customers, their entries with audio and edit log, statements, undo."""
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

from .. import langs, messages, say_langs
from ..say import DIR, name_of, tag_of
from ..views import date_label, entry_view
from .auth import current_shop

router = APIRouter()


class Reverse(BaseModel):
    reason: str = Field("undo button", max_length=200)


class CustomerEdit(BaseModel):
    phone: str | None = Field(None, max_length=20)
    tag: str | None = Field(None, max_length=60)
    consent: bool | None = None


@router.get("/customers")
def customers(request: Request, sort: str = "due", q: str = "", lang: str = "hi"):
    lang = langs.norm(lang)
    ledger = current_shop(request).ledger
    rows = ledger.rows(sort, q.strip()[:60])
    return {"customers": [{"id": c["id"], "name": name_of(c, lang), "tag": tag_of(c, lang),
                           "balance": c["balance"], "days": c["days"], "status": c["status"],
                           "days_left": c["days_left"], "due_label": date_label(c["due_at"], lang)} for c in rows],
            "total": ledger.total_outstanding(), "payable": ledger.total_payable(), "count": len(rows)}


@router.get("/customers/{cid}")
def customer(cid: int, request: Request, lang: str = "hi"):
    lang = langs.norm(lang)
    ledger = current_shop(request).ledger
    c = ledger.customer(cid)
    if not c:
        raise HTTPException(404, "no such customer")
    oldest = ledger.oldest_unpaid(cid) if c["balance"] > 0 else None
    due = next((e for e in ledger.open_dues() if e["customer_id"] == cid), None)
    phone = c.get("phone") or ""
    return {"customer": {"id": c["id"], "name": name_of(c, lang), "tag": tag_of(c, lang),
                         "balance": c["balance"], "phone_masked": (phone[:2] + "•••••" + phone[-3:]) if phone else None,
                         "consent_at": c["sms_consent_at"]},
            "oldest": oldest, "oldest_label": date_label(oldest, lang),
            "due_label": date_label(due["due_at"], lang) if due else None, "days_left": due["days_left"] if due else None,
            "entries": [entry_view(e, lang) for e in ledger.entries_for(cid)]}


@router.patch("/customers/{cid}")
def edit_customer(cid: int, body: CustomerEdit, request: Request):
    ledger = current_shop(request).ledger
    if not ledger.customer(cid):
        raise HTTPException(404, "no such customer")
    with ledger.lock:
        if body.phone is not None:
            ledger.db.execute("UPDATE customers SET phone = ? WHERE id = ?", (body.phone or None, cid))
        if body.tag is not None:
            ledger.db.execute("UPDATE customers SET tag = ? WHERE id = ?", (body.tag or None, cid))
        if body.consent is not None:
            ledger.db.execute("UPDATE customers SET sms_consent_at = CASE WHEN ? THEN datetime('now') END "
                              "WHERE id = ?", (1 if body.consent else 0, cid))
        ledger.db.commit()
    return ledger.customer(cid)


@router.get("/customers/{cid}/reminder")
def reminder(cid: int, request: Request, lang: str = "hi"):
    lang = langs.norm(lang)
    ledger = current_shop(request).ledger
    c = ledger.customer(cid)
    if not c:
        raise HTTPException(404, "no such customer")
    return messages.reminder(ledger.shop(), c, lang)


@router.get("/customers/{cid}/statement", response_class=PlainTextResponse)
def statement(cid: int, request: Request, lang: str = "hi"):
    lang = langs.norm(lang)
    """A plain-text statement the shopkeeper can share ("pura hisaab bhejo")."""
    ledger = current_shop(request).ledger
    c = ledger.customer(cid)
    if not c:
        raise HTTPException(404, "no such customer")
    shop = ledger.shop()
    tag = tag_of(c, lang)
    lines = [f"{shop['name']} — {name_of(c, lang)}" + (f" ({tag})" if tag else ""), ""]
    for e in reversed(ledger.entries_for(cid)):
        sign = "+" if e["delta"] > 0 else "-"
        kind = DIR[lang].get(e["type"], "↺")
        lines.append(f"{e['created_at'][:10]}  {kind}  {sign}{e['amount']:.0f}  = {e['balance_after']:.0f}")
    lines += ["", f"{say_langs.TOTAL_DUE[lang]}: ₹{c['balance']:.0f}"]
    return "\n".join(lines)


@router.post("/entries/{eid}/reverse")
def reverse(eid: int, body: Reverse, request: Request, lang: str = "hi"):
    lang = langs.norm(lang)
    """The 10-second undo on the Saved screen: a reversing entry, never a delete."""
    rev = current_shop(request).ledger.reverse(eid, body.reason)
    if not rev:
        raise HTTPException(409, "already reversed or not found")
    return entry_view(rev, lang)


@router.get("/entries")
def entries(request: Request, before: int | None = None, limit: int = 40, kind: str | None = None, lang: str = "hi"):
    """Every transaction, newest first, 40 at a time; `before` is the last id already shown."""
    lang = langs.norm(lang)
    rows = current_shop(request).ledger.page(before, min(max(limit, 1), 100), kind)
    return {"entries": [entry_view(e, lang) for e in rows], "more": len(rows) == min(max(limit, 1), 100)}


@router.get("/export.csv", response_class=PlainTextResponse)
def export(request: Request):
    return PlainTextResponse(current_shop(request).ledger.export_csv(), media_type="text/csv",
                             headers={"Content-Disposition": 'attachment; filename="bolo-khata.csv"'})
