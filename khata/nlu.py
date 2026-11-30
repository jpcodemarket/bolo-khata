"""What a shopkeeper's sentence means: rules, not an AI model.

Shop talk is a small, closed vocabulary, and a language model can invent a
digit. So intent, direction (udhaar or jama), amount, items and payment method
come from these rules. The customer is matched in names.py.

Lessons from other builds (docs/TECH_NOTES.md §10) that these rules encode:
- "Suresh ne 1000 diya" is a PAYMENT: the ne/ko marker decides, not "diya".
- "Sharma ji ko 2 kilo atta, 340 udhaar" is ₹340: quantities are not amounts.
- Unclear direction is never guessed: the dialog asks "udhaar ya jama?".
"""
import re
from dataclasses import dataclass, field

from .dates import date_of
from .numbers import Number, expand, find_numbers
from .text import has_any, tokens
from .words import items as native_items
from .words import words

_QTY_UNITS = ["kilo", "kg", "kilogram", "gram", "gm", "g", "litre", "liter", "ltr", "l",
              "packet", "packets", "pkt", "paket", "dozen", "darjan", "piece", "pc", "pcs",
              "bori", "bottle", "botal", "dabba", "box", "pav", "paav", "ml", "meter", "mitar",
              "din", "baje", "tarikh", "date", "minute", "ghanta", "saal", "mahina", "hafta",
              "january", "february", "march", "april", "june", "july", "august", "september", "october",
              "november", "december", "number", "gali"]
_AMOUNT_HINTS = ["rs", "rupaye", "rupay", "rupee", "rupees", "rupya", "rupiya", "udhar", "udhaar",
                 "jama", "total", "kul", "diye", "diya", "die", "de", "likh", "baki", "baaki",
                 "credit", "paid", "mile", "mila", "ka", "ke", "ki", "upi", "cash", "nakad"]
ITEMS = {"ata": "atta", "atta": "atta", "aata": "atta", "flour": "atta", "biscuits": "biscuit",
         "chaval": "chawal", "rice": "chawal",
         "dal": "dal", "daal": "dal", "tel": "tel", "oil": "tel", "chini": "cheeni",
         "sugar": "cheeni", "dudh": "doodh", "milk": "doodh", "bred": "bread", "bread": "bread",
         "sabun": "sabun", "soap": "sabun", "chai": "chai", "chaypati": "chai", "tea": "chai",
         "namak": "namak", "salt": "namak", "biskut": "biscuit", "biscuit": "biscuit",
         "magi": "maggi", "maggi": "maggi", "ghi": "ghee", "ghee": "ghee", "anda": "anda",
         "ande": "anda", "egg": "anda", "eggs": "anda", "panir": "paneer", "dahi": "dahi",
         "masala": "masala", "haldi": "haldi", "mirchi": "mirchi", "surf": "surf",
         "sarf": "surf", "detergent": "surf", "colgate": "colgate", "paste": "paste",
         "makhan": "makhan", "butter": "makhan", "poha": "poha", "suji": "suji", "besan": "besan",
         "kurkure": "kurkure", "chips": "chips", "cold": "cold drink", "pani": "pani"}


# How a heard unit is written on screen, whatever language it was said in.
_UNIT_SHOWN = {"kilo": "kg", "kg": "kg", "kilogram": "kg", "keji": "kg", "kiji": "kg", "gram": "g", "gm": "g", "g": "g",
               "litre": "l", "liter": "l", "ltr": "l", "l": "l", "litar": "l", "ml": "ml",
               "packet": "pkt", "packets": "pkt", "pkt": "pkt", "paket": "pkt", "dozen": "dozen", "darjan": "dozen"}


def _money_words() -> set[str]:
    """Single words that follow an amount: "340 ઉધાર", "500 জমা", "₹70 টাকা"."""
    return {w for c in ("credit", "payment") for w in words(c) if " " not in w} | {"taka", "rupiya", "rupaye", "rupayi"}


def _units() -> set[str]:
    return set(_QTY_UNITS) | {w for w in words("units") if " " not in w}


@dataclass
class Parsed:
    intent: str                         # entry | balance | reminder | undo | summary | opening | unknown
    direction: str | None = None        # credit (udhaar) | payment (jama) | None (ask)
    amount: float | None = None
    amount_num: Number | None = None
    item_total: float | None = None     # sum of item prices, if every item had one
    items: list[dict] = field(default_factory=list)
    method: str | None = None           # cash | upi
    toks: list[str] = field(default_factory=list)
    at: object = None                   # dates.Said when a day was said ("kal", "15 tarikh")


def intent_of(toks: list[str]) -> str:
    for intent in ("reminder", "undo", "summary", "opening_first", "balance", "opening"):
        if has_any(toks, words(intent)):
            return "opening" if intent == "opening_first" else intent   # "old balance 2000" before "balance"
    return "entry"


# Every kind of entry, and which way it moves the balance (+ they owe me more, - less).
KINDS = {"credit": 1, "lent": 1, "paid": 1, "repaid_by_me": 1,           # to them
         "payment": -1, "repaid_to_me": -1, "borrowed": -1}              # from them


def direction_of(toks: list[str]) -> str | None:
    """Which kind of entry: the four money words first, then udhaar (credit) / jama (payment).

    A loan coming back: "maine ... lautaya" is mine going back (repaid_by_me),
    "Verma ji ne ... lautaya" is theirs (repaid_to_me). Taking a loan or goods
    from someone ("X se udhaar liya") is borrowed; cash lent is lent; "maine X ko
    3000 diye" / "payment kiya" is paid. Then the old rules.
    The ne/ko marker beats the verb "diya".

    The markers are the language's own: Hindi को/ने, Marathi ला/नी, Gujarati ને/એ
    (Gujarati ને means "to", the opposite of Hindi ने), Bengali কে.
    """
    mine = has_any(toks, words("me"))
    if has_any(toks, words("returned")) and (has_any(toks, words("loan")) or mine):
        return "repaid_by_me" if mine else "repaid_to_me"
    if has_any(toks, words("borrowed")):
        return "borrowed"
    if has_any(toks, words("lent")):
        return "lent"
    if has_any(toks, words("credit")) and not has_any(toks, words("payment")):
        return "credit"                 # "I gave Sharma ji 340 udhaar": udhaar given, not "paid out"
    if has_any(toks, words("paid_out")):
        return "paid"                   # "I gave 1000" alone stays unclear: the app asks, offering the "you gave" side
    if has_any(toks, words("payment")):
        return "payment"
    if has_any(toks, words("credit")):
        return "credit"
    gave, took = has_any(toks, words("gave")), has_any(toks, words("took"))
    to, by = has_any(toks, words("to")), has_any(toks, words("from"))
    if by and gave:
        return "payment"            # "Verma ji ne 500 diye": Verma paid
    if by and took or took and not to:
        return "credit"             # "Sharma ji ne saaman liya": took on credit
    if to and gave and not mine:
        return "credit"             # "Sharma ji ko 340 diya": gave goods on credit
    # "maine X ko 3000 diye" / "I gave 1000": money went to them, but as udhaar, a loan or a payment?
    # Left unclear: the app asks, offering only the "you gave" kinds.
    return None


def method_of(toks: list[str]) -> str | None:
    if has_any(toks, ["upi", "phonepe", "fonpe", "gpay", "google pay", "paytm", "online", "qr", "scan"]):
        return "upi"
    if has_any(toks, ["cash", "nakad", "nakd", "nagad", "kesh"]):
        return "cash"
    return None


def _is_quantity(toks: list[str], num: Number) -> bool:
    nxt = toks[num.end] if num.end < len(toks) else ""
    return nxt in _units() or (num.start > 0 and toks[num.start - 1] in ("gali", "number", "no"))


def pick_amount(toks: list[str], nums: list[Number]) -> tuple[Number | None, list[dict], float | None]:
    """The rupee amount, the items (with qty/price), and the sum of item prices.

    Quantities first: a number right before an item ("ek tel") or before a unit
    ("2 kilo atta") is a quantity. Then prices: a number right after an item
    ("atta 80") that isn't itself followed by udhaar/jama/total. The rest is money.
    """
    units, all_items = _units(), {**ITEMS, **native_items()}
    item_at = [i for i, tok in enumerate(toks) if tok in all_items]
    qty_of: dict[int, Number] = {}
    quantities: list[Number] = []
    for n in nums:
        unit = n.end < len(toks) and toks[n.end] in units
        if unit or (n.start > 0 and toks[n.start - 1] in ("gali", "number", "no")):
            quantities.append(n)
            item = next((i for i in item_at if i in (n.end + 1, n.end + 2)), None)
            if item is not None and unit:
                qty_of[item] = n
        elif n.end in item_at and n.value < 20:
            quantities.append(n)                 # "ek tel", "do packet"
            qty_of[n.end] = n
    money = [n for n in nums if n not in quantities]
    items, prices = [], []
    for idx in item_at:
        item = {"name": all_items[toks[idx]]}
        if idx in qty_of:
            q = qty_of[idx]
            unit = toks[q.end] if q.end < len(toks) and toks[q.end] in units else ""
            item["qty"] = f"{q.value:g} {_UNIT_SHOWN.get(unit, unit)}".strip()
        price = next((n for n in money if n.start in (idx + 1, idx + 2) and n not in prices), None)
        after = toks[price.end:price.end + 2] if price else []
        money_word = after[:1] and (after[0] in _AMOUNT_HINTS[:12] or after[0] in _money_words())
        if price and not money_word and after != ["on", "credit"]:
            item["price"] = price.value
            prices.append(price)
        items.append(item)
    rest = [n for n in money if n not in prices]
    hinted = [n for n in rest if (n.end < len(toks) and (toks[n.end] in _AMOUNT_HINTS or toks[n.end] in _money_words())) or
              (n.start > 0 and toks[n.start - 1] in ("rs", "total", "kul", "ka", "ke"))]
    amount = hinted[-1] if hinted else (rest[-1] if rest else None)
    item_total = sum(p.value for p in prices) if prices and len(prices) == len(items) else None
    return amount, items, item_total


def parse(text: str) -> Parsed:
    toks = expand(tokens(text))
    when = date_of(toks)
    money_toks = toks if not when else toks[:when.start] + ["."] * (when.end - when.start) + toks[when.end:]
    nums = find_numbers(money_toks)                 # "15 tarikh" is a day, not ₹15
    amount, items, item_total = pick_amount(money_toks, nums)
    return Parsed(
        intent=intent_of(toks), direction=direction_of(toks),
        amount=amount.value if amount else None, amount_num=amount,
        item_total=item_total, items=items, method=method_of(toks), toks=toks, at=when,
    )


def is_yes(toks: list[str]) -> bool:
    return has_any(toks, words("yes")) and not has_any(toks, words("no_strict"))


def is_no(toks: list[str]) -> bool:
    return has_any(toks, words("no"))


def is_skip(toks: list[str]) -> bool:
    return has_any(toks, words("skip"))


def split_commands(text: str) -> list[str]:
    """"Sharma ji 340, Verma ji ne sattar diye" -> two commands. Merging into whole
    commands happens in the dialog, which knows the customer names."""
    import re
    parts = re.split(r"[,;।|]|\s(?:aur|and|phir|fir|और|फिर|आणि|अने|ane|এবং|আর|ಮತ್ತು)\s", text)
    return [p.strip() for p in parts if p and p.strip()]


# ---- the shopkeeper's own words about an entry: "shaadi ke liye", "baaki agle hafte denge" ----
_W = r"[^\s,;।]+"                                # a word, never across a comma
_FOR = re.compile(rf"(?:{_W}\s+){{0,2}}{_W}\s+(?:के\s*लिए|ke\s+liye|ke\s+liya|साठी|માટે|জন্য|ಗಾಗಿ|ಕ್ಕಾಗಿ)", re.I)
_FOR_EN = re.compile(rf"\bfor\s+(?:the\s+|a\s+|his\s+|her\s+|my\s+)?{_W}(?:\s+{_W}){{0,2}}", re.I)
_FUTURE_ENDINGS = ("enge", "ega", "egi", "unga", "ungi", "oge", "ogi", "ige", "inga")
_LATER = ["agle", "agla", "agli", "baad me", "bad me", "later", "will", "next", "salary", "sailari", "selari", "pagar", "tankha",
          "vada", "promise",
          "pudhchya", "agami", "parat", "pachi", "pore", "mundina", "amele"]


def _filler() -> set[str]:
    out = set(_AMOUNT_HINTS) | set(_QTY_UNITS) | {"ji", "ko", "ne", "ka", "ki", "ke", "se", "aur", "and", "on", "by", "the", "a"}
    for concept in ("credit", "payment", "gave", "took", "to", "from", "yes", "no", "lent", "borrowed", "paid_out", "returned", "loan", "me"):
        for phrase in words(concept):
            out.update(phrase.split())
    return out


def note_of(text: str, is_name) -> str | None:
    """Words that describe the entry, kept as said: a part of the sentence with no amount and
    no customer name in it, or a "... ke liye" / "for ..." phrase."""
    notes = []
    filler = _filler()
    for seg in re.split(r"[,;।]", text or ""):
        seg = seg.strip()
        toks = expand(tokens(seg))
        if not toks or find_numbers(toks) or date_of(toks) and len(toks) <= 3 or is_name(toks):
            continue
        if all(t in filler or not t.isalpha() for t in toks):
            continue                                   # only "udhaar", "UPI se", "haan"...
        notes.append(seg)
    m = _FOR.search(text or "") or _FOR_EN.search(text or "")
    if m:
        phrase = m.group(0).split()
        while len(phrase) > 2 and (any(c.isdigit() for c in phrase[0]) or all(t in filler for t in tokens(phrase[0]))):
            phrase.pop(0)                              # "500 उधार शादी के लिए" -> "शादी के लिए"
        phrase = " ".join(phrase)
        if not any(phrase in n for n in notes):
            notes.append(phrase)
    return "; ".join(notes)[:140] or None


def is_promise(note: str) -> bool:
    """Does the note promise something later ("baaki agle hafte denge", "salary aane pe dega")?"""
    toks = expand(tokens(note))
    return any(t.endswith(_FUTURE_ENDINGS) and len(t) >= 4 for t in toks) or has_any(toks, _LATER)
