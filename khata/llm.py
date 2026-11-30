"""Sarvam's LLM, as a helper to the rules, never in place of them.

Used only when SARVAM_API_KEY is set, and only when the rules are not sure
(no customer, no kind of entry, no amount, or a long sentence with more in it).
The model reads the sentence and returns one entry as JSON in a fixed schema.

What it may not do:
- invent money: an amount is used only if that number was really said (the
  rules' own number reader must find it in the sentence);
- save anything: its answer fills the same draft the rules fill, and the
  read-back and "haan" stay exactly as they are;
- slow the counter down for long: 6 seconds, then the rules' answer stands.
"""
import json
import logging
from datetime import date

import httpx

log = logging.getLogger("khata.llm")
URL = "https://api.sarvam.ai/v1/chat/completions"
MODEL = "sarvam-105b-conversations"       # Sarvam's model for real-time voice use
KINDS = ["credit", "lent", "paid", "repaid_by_me", "payment", "repaid_to_me", "borrowed", "opening", "unknown"]

SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["kind", "customer", "amount", "date", "due_date", "note"],
    "properties": {
        "kind": {"type": "string", "enum": KINDS},
        "customer": {"type": ["string", "null"]},
        "amount": {"type": ["number", "null"]},
        "date": {"type": ["string", "null"], "description": "YYYY-MM-DD when it happened, if said"},
        "due_date": {"type": ["string", "null"], "description": "YYYY-MM-DD when money is promised back, if said"},
        "note": {"type": ["string", "null"], "description": "the shopkeeper's own description, as said"},
    },
}

PROMPT = """You are the ledger clerk of a small kirana shop in India. The shopkeeper (the SHOP) speaks ONE sentence about money with ONE person (the customer, or a supplier). The sentence may be Hindi, Hinglish (Hindi in Latin letters), English, Marathi, Gujarati, Bengali, Kannada, or a mix, and it came from speech-to-text, so spelling can be rough. Return the one ledger entry in it as JSON, nothing else.

STEP 1. Who did it? Find the doer before you look at the verb.
- The SHOP is the doer when the sentence says: maine, mainne, mene, main, humne, hamne, hum, I, we, मैंने, मैं, हमने, मी, आम्ही, મેં, આমি, ನಾನು.
- The CUSTOMER is the doer when the name comes with "ne" / ने (Hindi), नी (Marathi), એ (Gujarati), or is the English subject ("Verma ji gave", "Verma paid").
- "X ko" / को / ला / ને (Gujarati ને means TO) / কে means TO X: X received.
- "X se" / से means FROM X: the shop received from X.
The marker beats the verb: "diya/diye/de" (gave) can go either way. "maine Verma ji ko 1000 diye" = the shop gave TO Verma. "Verma ji ne 1000 diye" = Verma gave to the shop.

STEP 2. Which way did the money or goods go?
- To the customer (shop gave): credit, lent, paid, repaid_by_me.
- To the shop (customer gave): payment, repaid_to_me, borrowed.
NEVER answer payment or repaid_to_me when the shop is the doer of giving ("maine ... diye", "I gave", "maine ... lauta diya"). NEVER answer credit, lent or paid when the customer is the doer of giving ("X ne ... diye").

STEP 3. kind, from the SHOP's point of view:
- credit: the customer took goods/saamaan on udhaar ("X ko 340 udhaar", "X ne saaman liya", "X ko 2 kilo atta 340 likh do").
- lent: the shop gave CASH as a loan ("X ko 2000 udhaar diye cash", "X ko 5000 karz diya", "lent").
- paid: the shop paid someone for something (a bill, salary, a supplier: "maine X ko payment kiya", "I paid X").
- repaid_by_me: the shop returned money it had borrowed ("maine X ka udhaar lauta diya", "maine X ko 1500 wapas kiye").
- payment: the customer paid the shop, jama ("X ne 500 diye", "X ne 500 jama kiye", "X se 500 mile", "X ka 500 aaya", "received from X").
- repaid_to_me: the customer returned a loan the shop gave ("X ne udhaar lauta diya", "X ne 300 wapas kiye").
- borrowed: the shop took a loan or goods on credit FROM someone ("X se 5000 udhaar liya", "X se maal udhaar liya").
- opening: an old balance copied from the paper register ("X ka purana 2000 baaki", "opening balance").
- unknown: the direction is clear but not which of its kinds, or nothing is clear. When the shop gave and you cannot tell udhaar, loan or payment apart ("maine X ko 1000 diye", "I gave 1000 to X"), answer unknown: the app then asks the shopkeeper. Unknown is always better than a wrong guess.

STEP 4. customer: the person's name only, as said, with an honorific if one was said (ji, bhai, bhaiya, didi, aunty, uncle, seth).
- Leave out every word that is not the name: it's, its, it is, this is, he is, name is, for, naam, mera naam, uska naam, unka naam, ye, yeh, vo, hai, maine, I, ko, ne, se, ka, udhaar, jama, amounts, items.
  "It's Arnold, 500 udhaar" -> "Arnold". "uska naam Suresh hai" -> "Suresh". "I gave 1000 to Arnold" -> "Arnold".
- Use a name from the known customers ONLY when that same name was said (any script or spelling: "Sharma ji" = "शर्मा जी"). A name that only sounds close is a NEW person: "Ramesh" is not "रामू भैया", "Mahesh" is not "Mukesh". Then return the name as said.
- null when no name was said.

STEP 5. amount: the rupee amount said, as a number. Words count: "teen sau chaalis" = 340, "dedh hazaar" = 1500, "dhai sau" = 250, "ek hazaar" = 1000.
- A quantity is not an amount: "2 kilo", "3 packet", "1 litre", "gali 4", dates and times.
- If several numbers are rupees, the amount is the total that was said ("udhaar", "kul", "total"), else the last rupee number.
- null when no rupee amount was said. NEVER invent, add up or round an amount.

STEP 6. date: YYYY-MM-DD only if a day was said ("aaj" = today, "kal" with a past verb = yesterday, "parson" with a past verb = 2 days ago, "15 tarikh"). due_date: YYYY-MM-DD only if a time to pay back was said ("agle hafte" = 7 days after today, "kal dega" = tomorrow, "1 tarikh ko"). Today is {today}. Otherwise null.

STEP 7. note: the shopkeeper's own description of the entry, in the words said, e.g. items ("2 kilo atta"), a purpose ("shaadi ke liye"), a promise ("agle hafte lautayenge"). Leave out the name, the amount, and bare words like udhaar, jama, cash, upi, diye. null if nothing is left.

Examples (today 2026-01-10):
"maine Verma ji ko 1000 diye" -> {{"kind":"unknown","customer":"Verma ji","amount":1000,"date":null,"due_date":null,"note":null}}
"I gave 1000 to Arnold" -> {{"kind":"unknown","customer":"Arnold","amount":1000,"date":null,"due_date":null,"note":null}}
"Verma ji ne 500 diye" -> {{"kind":"payment","customer":"Verma ji","amount":500,"date":null,"due_date":null,"note":null}}
"It's Arnold, 500 udhaar" -> {{"kind":"credit","customer":"Arnold","amount":500,"date":null,"due_date":null,"note":null}}
"Sharma ji ko do kilo atta, teen sau chaalis udhaar" -> {{"kind":"credit","customer":"Sharma ji","amount":340,"date":null,"due_date":null,"note":"do kilo atta"}}
"Patel uncle ko 2000 cash udhaar diye, agle hafte lautayenge" -> {{"kind":"lent","customer":"Patel uncle","amount":2000,"date":null,"due_date":"2026-01-17","note":"agle hafte lautayenge"}}
"maine Joshi ji ka 1500 ka udhaar lauta diya" -> {{"kind":"repaid_by_me","customer":"Joshi ji","amount":1500,"date":null,"due_date":null,"note":null}}
"Meena aunty ne kal 300 wapas kiye" -> {{"kind":"repaid_to_me","customer":"Meena aunty","amount":300,"date":"2026-01-09","due_date":null,"note":null}}
"Gupta wholesale se 5000 ka maal udhaar liya" -> {{"kind":"borrowed","customer":"Gupta wholesale","amount":5000,"date":null,"due_date":null,"note":"maal"}}

Known customers: {names}"""


def understand(api_key: str, text: str, customers: list[str], lang: str, today: date | None = None) -> dict | None:
    """The entry in `text` as a dict (see SCHEMA), or None when the model can't be reached."""
    today = today or date.today()
    body = {
        "model": MODEL,
        "temperature": 0,
        "max_tokens": 300,
        "messages": [
            {"role": "system", "content": PROMPT.format(today=today.isoformat(), names=", ".join(customers[:120]) or "none")},
            {"role": "user", "content": text[:500]},
        ],
        "response_format": {"type": "json_schema", "json_schema": {"name": "entry", "schema": SCHEMA, "strict": True}},
    }
    try:
        res = httpx.post(URL, json=body, timeout=6,
                         headers={"Authorization": f"Bearer {api_key}", "api-subscription-key": api_key})
        res.raise_for_status()
        content = res.json()["choices"][0]["message"]["content"] or ""
        start, end = content.find("{"), content.rfind("}")
        data = json.loads(content[start:end + 1])
        return data if isinstance(data, dict) else None
    except Exception as err:                       # network, quota, a bad answer: the rules' answer stands
        log.warning("sarvam llm skipped: %s", err)
        return None
