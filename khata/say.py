"""Everything the app says: Hindi (default) and English here, the other languages in say_langs.py.

Read-backs always say three things a shopkeeper can check by ear: the name,
the amount with its direction in words ("udhaar" / "jama"), and the new total.
A wrong total sounds wrong to someone who knows their customers.
"""
from . import say_langs, sentences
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


def balance_text(x: float, lang: str, name: str) -> str:
    """"Verma ji now owes you ₹1,275", "You now owe Verma ji ₹500" or "Nothing is pending with Verma ji now"."""
    them, me, settled = sentences.BALANCE[norm(lang)]
    return (settled if abs(x) < 0.005 else them if x > 0 else me).format(who=name, x=rupees(abs(x)))


def said(kind: str, lang: str, name: str, amount: float, at=None) -> str:
    """"On 28 Nov, you gave Verma ji ₹340 on udhaar": one whole sentence per kind of entry."""
    when, what = when_text(at, lang), sentences.SAID[norm(lang)][kind].format(who=name, amt=rupees(amount))
    if when and norm(lang) == "en":
        return "On " + when + (what[0].lower() + what[1:] if what.startswith("You ") else what)
    return when + what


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
        "readback": "{what}{note}{due}. {balance}. सही है?",
        "large": "₹{amt} बड़ी रकम है. पक्का लिखूं?",
        "saved": "लिख दिया. {balance}.",
        "saved_receipt": "लिख दिया. {who} को रसीद भेजूं?",
        "which": "कौनसे {name}? {options}?",
        "which_or": " या ",
        "new_customer": "नया ग्राहक: {name}? उनका फ़ोन नंबर बताइए, या 'स्किप' बोलिए.",
        "new_consent": "क्या {name} को व्हाट्सऐप पर रसीद भेज सकते हैं? हाँ या नहीं बोलिए.",
        "who": "यह एंट्री किसके नाम लिखूं? ग्राहक का नाम बताइए.",
        "amount": "कितने रुपये?",
        "direction": "{who} के साथ ₹{amt}: आपने दिए या आपको मिले? किस बात के?",
        "direction_to": "आपने {who} को ₹{amt} दिए. किस बात के?",
        "direction_from": "आपको {who} से ₹{amt} मिले. किस बात के?",
        "choose_amount": "आपने {a} बोला या {b}?",
        "items_mismatch": "सामान का जोड़ ₹{sum} होता है, पर आपने ₹{said} बोला. कौनसी रकम लिखूं?",
        "what_change": "क्या बदलना है? सही नाम या सही रकम बताइए, या बताइए कि पैसे दिए या मिले.",
        "say_yes": "सही हो तो 'हाँ' बोलिए, नहीं तो बताइए क्या बदलना है.",
        "not_saved": "अभी नहीं लिखा. कृपया फिर से बोलिए.",
        "unclear": "माफ़ कीजिए, समझ नहीं आया. फिर से बोलिए.",
        "unclear_tap": "माफ़ कीजिए, अब भी समझ नहीं आया. नीचे लिखिए या बटन दबाइए.",
        "cancelled": "ठीक है, कुछ नहीं लिखा.",
        "parked": "इसे अलग रख लिया है. बाद में पूरा कर सकते हैं.",
        "balance": "{who} से ₹{total} लेना है{since}.",
        "balance_since": ". सबसे पुराना {date} का है",
        "balance_owe": "{who} को आपको ₹{total} देना है.",
        "due_q_them": "{who} ये ₹{amt} कब तक लौटाएंगे? जैसे '1 महीने में' या '15 तारीख तक'. पता न हो तो 'स्किप' बोलिए.",
        "due_q_me": "आप ये ₹{amt} कब तक लौटाएंगे? जैसे '1 महीने में' या '15 तारीख तक'. पता न हो तो 'स्किप' बोलिए.",
        "due_by": "{date} तक लौटाना है",
        "due_q_promise": "{who} के लिए आपने कहा: '{note}'. किस तारीख तक? जैसे '1 हफ़्ते में' या '15 तारीख तक'. मैं याद दिलाऊँगा.",
        "due_note": "{date} को मैं याद दिलाऊँगा",
        "unclear_start": "समझ नहीं आया. ऐसे बोलिए: 'शर्मा जी को 340 उधार दिया' या 'वर्मा जी ने 500 दिए'.",
        "balance_zero": "{who} का हिसाब बराबर है, कुछ बाकी नहीं.",
        "reminder": "{who} से ₹{total} लेना है. UPI लिंक के साथ याद दिलाने का मैसेज भेजूं?",
        "reminder_none": "{who} का कुछ बाकी नहीं है, इसलिए याद दिलाने की ज़रूरत नहीं.",
        "sent": "मैसेज आपके फ़ोन पर खुल रहा है. वहाँ 'भेजें' दबाइए.",
        "undo_ask": "यह एंट्री रद्द करूं: {who}, ₹{amt}, {dir}?",
        "undo_done": "एंट्री रद्द कर दी. वह इतिहास में दिखती रहेगी. {balance}.",
        "undo_none": "रद्द करने के लिए कोई एंट्री नहीं है.",
        "summary": "आज आपने ₹{credit} उधार दिया और ₹{paid} मिले. ग्राहकों से कुल ₹{total} लेना है. {overdue}",
        "overdue": "{n} ग्राहकों ने 30 दिन से ज़्यादा से पैसे नहीं दिए.",
        "multi": "मैंने {n} एंट्री सुनीं. एक-एक करके आपसे पूछता हूँ.",
        "done": "हो गया.",
        "receipt": "{shop}: {day} ₹{amt} उधार, कुल बाकी ₹{total}. गलती हो तो बताइए.",
        "receipt_pay": "{shop}: {day} ₹{amt} जमा हुआ, धन्यवाद. बाकी ₹{total}.",
        "remind_text": "नमस्ते {name}, {shop} से. आपका ₹{total} बाकी है. सुविधा हो तो UPI से दे दीजिए: {link} धन्यवाद.",
    },
    "en": {
        "readback": "{what}{note}{due}. {balance}. Is this right?",
        "large": "₹{amt} is a large amount. Are you sure?",
        "saved": "Saved. {balance}.",
        "saved_receipt": "Saved. Should I send {who} a receipt?",
        "which": "Which {name}? {options}?",
        "which_or": " or ",
        "new_customer": "New customer: {name}? Tell me their phone number, or say 'skip'.",
        "new_consent": "Can we send {name} receipts on WhatsApp? Say yes or no.",
        "who": "For whom is this entry? Say the customer's name.",
        "amount": "How many rupees?",
        "direction": "₹{amt} with {who}: did you give it or receive it? What was it for?",
        "direction_to": "You gave {who} ₹{amt}. What was it for?",
        "direction_from": "You received ₹{amt} from {who}. What was it for?",
        "choose_amount": "Did you say {a} or {b}?",
        "items_mismatch": "The item prices add up to ₹{sum}, but you said ₹{said}. Which one should I save?",
        "what_change": "What should I change? Say the right name, the right amount, or whether you gave or received it.",
        "say_yes": "Say 'yes' and I'll save it, or tell me what to change.",
        "not_saved": "I didn't save it. Please say it again.",
        "unclear": "Sorry, I didn't understand. Please say it again.",
        "unclear_tap": "Sorry, I still didn't understand. Please type it below or use the buttons.",
        "cancelled": "Okay, nothing was saved.",
        "parked": "I've kept it aside. You can finish it later.",
        "balance": "{who} owes you ₹{total}{since}.",
        "balance_since": ". The oldest amount is from {date}",
        "balance_owe": "You owe {who} ₹{total}.",
        "due_q_them": "When will {who} return this ₹{amt}? For example, 'in 1 month' or 'by the 15th'. If you don't know, say 'skip'.",
        "due_q_me": "When will you return this ₹{amt}? For example, 'in 1 month' or 'by the 15th'. If you don't know, say 'skip'.",
        "due_by": "to be returned by {date}",
        "due_q_promise": "{who} said: '{note}'. By which date? For example, 'in a week' or 'by the 15th'. I'll remind you.",
        "due_note": "I'll remind you on {date}",
        "unclear_start": "Sorry, I didn't understand. Say it like this: 'I gave Sharma ji 340 udhaar' or 'Verma ji paid 500'.",
        "balance_zero": "{who} owes you nothing.",
        "reminder": "{who} owes you ₹{total}. Should I send a reminder with a UPI payment link?",
        "reminder_none": "{who} owes you nothing, so there is nothing to remind about.",
        "sent": "The message is opening on your phone. Press send there.",
        "undo_ask": "Should I cancel this entry: {who}, ₹{amt}, {dir}?",
        "undo_done": "The entry is cancelled. It still shows in the history. {balance}.",
        "undo_none": "There is no entry to cancel.",
        "summary": "Today you gave ₹{credit} on udhaar and received ₹{paid}. In all, customers owe you ₹{total}. {overdue}",
        "overdue": "{n} customers have not paid for more than 30 days.",
        "multi": "I heard {n} entries. I'll check them with you one by one.",
        "done": "Done.",
        "receipt": "{shop}: you took ₹{amt} on udhaar {day}; you now owe ₹{total} in all. Tell us if this is wrong.",
        "receipt_pay": "{shop}: ₹{amt} received {day}, thank you. Still to pay: ₹{total}.",
        "remind_text": "Namaste {name}, from {shop}. ₹{total} is due. Please pay by UPI when convenient: {link} Thank you.",
    },
}


T.update(say_langs.T)


def t(lang: str, key: str, **kw) -> str:
    return T.get(lang, T["hi"])[key].format(**kw)
