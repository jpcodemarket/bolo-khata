"""Messages to customers: receipts and reminders, with WhatsApp, SMS and UPI links.

Messages leave from the shopkeeper's own phone (a WhatsApp or SMS link with the
text filled in), so no SMS gateway, DLT registration or cost is needed, and the
customer sees a number they know. We never handle money: the UPI link opens the
customer's own UPI app (NPCI linking spec: upi://pay?pa=&pn=&am=&cu=INR&tn=).
"""
import re
from urllib.parse import quote, urlencode

import segno

from datetime import datetime

from . import say_langs
from .ledger import now
from .say import name_of, rupees, t


def _digits(phone: str | None) -> str:
    d = re.sub(r"\D", "", phone or "")
    return ("91" + d) if len(d) == 10 else d


def upi_link(shop: dict, amount: float) -> str | None:
    if not shop.get("upi"):
        return None
    query = urlencode({"pa": shop["upi"], "pn": shop["name"], "am": f"{amount:.2f}", "cu": "INR",
                       "tn": f"{shop['name']} baaki"}, quote_via=quote)
    return f"upi://pay?{query}"


def qr_svg(data: str) -> str:
    """A QR code as inline SVG (ink on white, matching the app)."""
    return segno.make(data, error="m").svg_inline(scale=4, dark="#1B2A4A", light="#ffffff", border=2)


def links(text: str, phone: str | None) -> dict:
    num = _digits(phone)
    wa = f"https://wa.me/{num}?text={quote(text)}" if num else f"https://wa.me/?text={quote(text)}"
    sms = f"sms:{'+' + num if num else ''}?body={quote(text)}"
    return {"whatsapp": wa, "sms": sms}


def receipt(shop: dict, customer: dict, entry: dict, lang: str) -> dict:
    key = "receipt_pay" if entry["type"] == "payment" else "receipt"
    from .views import date_label            # here: views imports this module
    day = datetime.fromisoformat(entry["created_at"])
    when = say_langs.TODAY[lang] if day.date() == now().date() else date_label(entry["created_at"], lang)
    text = t(lang, key, shop=shop["name"], amt=rupees(entry["amount"]), total=rupees(entry["balance_after"]), day=when)
    return {"text": text, **links(text, customer.get("phone")),
            "consent_at": customer.get("sms_consent_at"), "phone": bool(customer.get("phone"))}


def reminder(shop: dict, customer: dict, lang: str) -> dict:
    total = customer["balance"]
    upi = upi_link(shop, total)
    text = t(lang, "remind_text", name=name_of(customer, lang), shop=shop["name"], total=rupees(total),
             link=upi or shop.get("upi") or "")
    return {"text": text, "upi": upi, "upi_id": shop.get("upi"), "amount": total,
            "qr": qr_svg(upi) if upi else None, **links(text, customer.get("phone")),
            "consent_at": customer.get("sms_consent_at"), "phone": bool(customer.get("phone"))}
