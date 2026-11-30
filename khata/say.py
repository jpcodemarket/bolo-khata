"""Everything the app says: Hindi (default) and English here, the other languages in say_langs.py.

Read-backs always say three things a shopkeeper can check by ear: the name,
the amount with its direction in words ("udhaar" / "jama"), and the new total.
A wrong total sounds wrong to someone who knows their customers.
"""
from . import say_langs
from .langs import in_script, norm
from .numbers import _KN_HUNDREDS, NATIVE, _HI_DEV

_EN_ONES = ("zero one two three four five six seven eight nine ten eleven twelve thirteen "
            "fourteen fifteen sixteen seventeen eighteen nineteen").split()
_EN_TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def rupees(x: float) -> str:
    """Indian grouping: 120000 -> 1,20,000."""
    neg, x = x < 0, abs(x)
    whole = int(round(x))
    s = str(whole)
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        s = ",".join(([head] if head else []) + groups + [tail])
    frac = round(x - int(x), 2)
    if frac and whole == int(x):
        s += f"{frac:.2f}"[1:]
    return ("-" if neg else "") + s


def hindi_words(n: float) -> str:
    """340 -> "तीन सौ चालीस"; 2500 -> "दो हज़ार पांच सौ"."""
    n = int(round(n))
    if n == 0:
        return "शून्य"
    parts = []
    for size, word in ((10**7, "करोड़"), (10**5, "लाख"), (1000, "हज़ार"), (100, "सौ")):
        if n >= size:
            parts.append(f"{hindi_words(n // size)} {word}")
            n %= size
    if n:
        parts.append(_HI_DEV[n - 1])
    return " ".join(parts)


def english_words(n: float) -> str:
    n = int(round(n))
    if n < 20:
        return _EN_ONES[n]
    if n < 100:
        return _EN_TENS[n // 10] + ("" if n % 10 == 0 else "-" + _EN_ONES[n % 10])
    for size, word in ((10**7, "crore"), (10**5, "lakh"), (1000, "thousand"), (100, "hundred")):
        if n >= size:
            rest = n % size
            head = f"{english_words(n // size)} {word}"
            if not rest:
                return head
            return head + (" and " if rest < 100 else " ") + english_words(rest)
    return str(n)


def native_words(n: float, lang: str) -> str:
    """340 -> "तीनशे चाळीस" (mr), "ત્રણસો ચાલીસ" (gu), "তিনশো চল্লিশ" (bn), "ಮುನ್ನೂರ ನಲವತ್ತು" (kn)."""
    n = int(round(n))
    if n == 0:
        return say_langs.ZERO[lang]
    ones = NATIVE[lang]
    parts = []
    for size, word in zip((10**7, 10**5, 1000), reversed(say_langs.BIG[lang])):
        if n >= size:
            parts.append(f"{native_words(n // size, lang)} {word}")
            n %= size
    if n >= 100:
        h, n = divmod(n, 100)
        if lang == "kn":
            word = _KN_HUNDREDS[h - 1]
            parts.append(word[:-1] if n else word)        # "ಮುನ್ನೂರ ನಲವತ್ತು" / "ಮುನ್ನೂರು"
        else:
            rule = say_langs.HUNDREDS[lang]
            if h == 1 and n and "one_more" in rule:
                parts.append(rule["one_more"])              # Marathi "एकशे चाळीस" but "शंभर"
            else:
                parts.append(rule.get(h) or ones[h - 1] + rule["suffix"])
    if n:
        parts.append(ones[n - 1])
    return " ".join(parts)


def total(x: float, lang: str) -> str:
    """A balance for speech: "₹1,240", or "₹460 एडवांस" when the customer has paid ahead."""
    if x < 0:
        return f"₹{rupees(-x)} " + DIR[norm(lang)]["advance"]
    return f"₹{rupees(x)}"


def balance_text(x: float, lang: str) -> str:
    """"कुल बाकी ₹1,275" when they owe you; "आपको ₹500 देना है" when you owe them."""
    lang = norm(lang)
    if x < 0:
        return say_langs.OWE[lang].format(x=rupees(-x))
    return f"{say_langs.TOTAL_DUE[lang]} ₹{rupees(x)}"


def when_text(at, lang: str) -> str:
    """"" for today; "28 नवंबर, " for another day (said before the amount in a read-back)."""
    from .views import date_label           # here: views imports say
    from .ledger import now
    if not at or at.date() == now().date():
        return ""
    return date_label(at.isoformat(), norm(lang)) + ", "


def words(n: float, lang: str) -> str:
    lang = norm(lang)
    if lang == "hi":
        return hindi_words(n)
    if lang == "en":
        return english_words(n)
    return native_words(n, lang)


def name_of(c: dict, lang: str) -> str:
    """The customer's name in the page's script: "शर्मा जी", "શર્મા જી", "Sharma ji"..."""
    if norm(lang) == "en" or not c.get("name_hi"):
        return c["name"]
    return in_script(c["name_hi"], lang)


def tag_of(c: dict, lang: str) -> str | None:
    if norm(lang) == "en" or not c.get("tag_hi"):
        return c.get("tag")
    return in_script(c["tag_hi"], lang)


def person(c: dict, lang: str) -> dict:
    """The name and tag a screen shows, in the page's language."""
    return {"id": c["id"], "name": name_of(c, lang), "tag": tag_of(c, lang)}


def who(c: dict, lang: str = "hi") -> str:
    """"शर्मा जी (गली 4 वाले)" / "Sharma ji (gali 4 wale)" when a tag exists."""
    tag = tag_of(c, lang)
    return f"{name_of(c, lang)} ({tag})" if tag else name_of(c, lang)


DIR = {"hi": {"credit": "उधार", "payment": "जमा", "opening": "पुराना बाकी", "advance": "देना है", **{"lent": "नकद उधार दिया", "repaid_to_me": "उधार वापस मिला", "borrowed": "उधार लिया", "paid": "पैसे दिए", "repaid_by_me": "उधार लौटाया"}},
       "en": {"credit": "given (udhaar)", "payment": "received", "opening": "old balance", "advance": "you owe", **{"lent": "lent in cash", "repaid_to_me": "loan returned to you", "borrowed": "borrowed", "paid": "paid out", "repaid_by_me": "loan returned by you"}},
       **say_langs.DIR}

T = {
    "hi": {
        "readback": "{who}, {when}₹{amt} {dir}. {balance}. ठीक है?",
        "large": "बड़ी रकम है: ₹{amt}. पक्का?",
        "saved": "लिख दिया. {who}: {balance}.",
        "saved_receipt": "लिख दिया. {who} को पर्ची भेजूं?",
        "which": "कौनसे {name}? {options}?",
        "which_or": " या ",
        "new_customer": "नया ग्राहक: {name}? फ़ोन नंबर बोलिए, या 'स्किप' बोलिए.",
        "new_consent": "{name} को व्हाट्सऐप पर पर्ची भेजें? हाँ या नहीं.",
        "who": "किसका? ग्राहक का नाम बोलिए.",
        "amount": "कितना हुआ?",
        "direction": "{who}: ₹{amt} किस बात के? नीचे से चुनिए या बोलिए.",
        "choose_amount": "{a} या {b}?",
        "items_mismatch": "सामान का जोड़ ₹{sum}, आपने ₹{said} बोला. कौनसा लिखूं?",
        "what_change": "क्या बदलूं? नाम, रकम, या उधार/जमा बोलिए.",
        "say_yes": "'हाँ' बोलिए तो लिख दूं, या बदलना हो तो बोलिए.",
        "not_saved": "सेव नहीं हुआ. दोबारा बोलिए.",
        "unclear": "समझ नहीं आया, फिर से बोलिए.",
        "unclear_tap": "समझ नहीं आया. नीचे लिखकर या बटन दबाकर कर दीजिए.",
        "cancelled": "ठीक है, नहीं लिखा.",
        "parked": "रख लिया. बाद में पूरा कर लेंगे.",
        "balance": "{who} का ₹{total} बाकी है{since}.",
        "balance_since": ", सबसे पुराना {date} का",
        "balance_owe": "{who} को आपको ₹{total} देना है.",
        "due_q_them": "{who} ये ₹{amt} कब तक लौटाएंगे? जैसे '1 महीने में' या '15 तारीख तक'. पता न हो तो 'स्किप'.",
        "due_q_me": "आप ये ₹{amt} कब तक लौटाएंगे? जैसे '1 महीने में' या '15 तारीख तक'. पता न हो तो 'स्किप'.",
        "due_by": "{date} तक लौटाना है",
        "due_q_promise": "{who}: '{note}'. कब तक? जैसे '1 हफ़्ते में' या '15 तारीख तक'. मैं याद दिलाऊँगा.",
        "due_note": "{date} को याद दिलाऊँगा",
        "unclear_start": "समझ नहीं आया. ऐसे बोलिए: 'शर्मा जी को 340 उधार' या 'वर्मा जी ने 500 दिए'.",
        "balance_zero": "{who} का कुछ बाकी नहीं है.",
        "reminder": "{who} को याद दिलाऊं? ₹{total} बाकी, UPI लिंक के साथ. भेज दूं?",
        "reminder_none": "{who} का कुछ बाकी नहीं, याद दिलाने की ज़रूरत नहीं.",
        "sent": "भेज रहा हूँ, आपके फ़ोन से.",
        "undo_ask": "{who} का ₹{amt} {dir} हटा दूं?",
        "undo_done": "हटा दिया. पुरानी एंट्री इतिहास में रखी है. {balance}.",
        "undo_none": "हटाने के लिए कोई एंट्री नहीं है.",
        "summary": "आज ₹{credit} उधार दिया, ₹{paid} जमा हुआ. कुल बाकी ₹{total}. {overdue}",
        "overdue": "{n} ग्राहकों का 30 दिन से ज़्यादा बाकी है.",
        "multi": "{n} एंट्री सुनीं. एक-एक करके पूछता हूँ.",
        "done": "हो गया.",
        "receipt": "{shop}: {day} ₹{amt} उधार, कुल बाकी ₹{total}. गलती हो तो बताइए.",
        "receipt_pay": "{shop}: {day} ₹{amt} जमा हुआ, धन्यवाद. बाकी ₹{total}.",
        "remind_text": "नमस्ते {name}, {shop} से. आपका ₹{total} बाकी है. सुविधा हो तो UPI से दे दीजिए: {link} धन्यवाद.",
    },
    "en": {
        "readback": "{who}, {when}₹{amt} {dir}. {balance}. Correct?",
        "large": "That's a large amount: ₹{amt}. Sure?",
        "saved": "Saved. {who}: {balance}.",
        "saved_receipt": "Saved. Send {who} a receipt?",
        "which": "Which {name}? {options}?",
        "which_or": " or ",
        "new_customer": "New customer: {name}? Say a phone number, or say 'skip'.",
        "new_consent": "Send {name} receipts on WhatsApp? Yes or no.",
        "who": "For whom? Say the customer's name.",
        "amount": "How much?",
        "direction": "{who}: ₹{amt}, which kind? Pick below or say it.",
        "choose_amount": "{a} or {b}?",
        "items_mismatch": "The items add up to ₹{sum}, you said ₹{said}. Which one?",
        "what_change": "What should change? Say the name, the amount, or credit/paid.",
        "say_yes": "Say 'yes' to save, or say what to change.",
        "not_saved": "Not saved. Please say it again.",
        "unclear": "Sorry, I didn't get that. Please say it again.",
        "unclear_tap": "Sorry, I didn't get that. Type it below or use the buttons.",
        "cancelled": "Okay, not saved.",
        "parked": "Kept aside. Finish it later.",
        "balance": "{who} owes ₹{total}{since}.",
        "balance_since": ", oldest from {date}",
        "balance_owe": "You owe {who} ₹{total}.",
        "due_q_them": "When will {who} return this ₹{amt}? Like 'in 1 month' or 'by the 15th'. Say 'skip' if not known.",
        "due_q_me": "When will you return this ₹{amt}? Like 'in 1 month' or 'by the 15th'. Say 'skip' if not known.",
        "due_by": "to be returned by {date}",
        "due_q_promise": "{who}: '{note}'. By when? Like 'in a week' or 'by the 15th'. I'll remind you.",
        "due_note": "reminder on {date}",
        "unclear_start": "Sorry, I didn't get that. Try: 'Sharma ji, 340 on credit' or 'Verma ji paid 500'.",
        "balance_zero": "{who} owes nothing.",
        "reminder": "Remind {who}? ₹{total} due, with a UPI link. Send it?",
        "reminder_none": "{who} owes nothing, no reminder needed.",
        "sent": "Opening it on your phone.",
        "undo_ask": "Remove {who}'s ₹{amt} {dir}?",
        "undo_done": "Removed. The old entry stays in the history. {balance}.",
        "undo_none": "There's no entry to remove.",
        "summary": "Today you gave ₹{credit} on udhaar and received ₹{paid}. To collect in all: ₹{total}. {overdue}",
        "overdue": "{n} customers are unpaid for more than 30 days.",
        "multi": "I heard {n} entries. I'll check each one.",
        "done": "Done.",
        "receipt": "{shop}: you took ₹{amt} on udhaar {day}; you now owe ₹{total} in all. Tell us if this is wrong.",
        "receipt_pay": "{shop}: ₹{amt} received {day}, thank you. Still to pay: ₹{total}.",
        "remind_text": "Namaste {name}, from {shop}. ₹{total} is due. Please pay by UPI when convenient: {link} Thank you.",
    },
}


T.update(say_langs.T)


def t(lang: str, key: str, **kw) -> str:
    return T.get(lang, T["hi"])[key].format(**kw)
