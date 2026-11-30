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

PROMPT = """You read one sentence a kirana shopkeeper in India said (Hindi, Hinglish, English, Marathi, Gujarati, Bengali or Kannada) and return the ledger entry in it.

kind (from the SHOP's point of view):
- credit: the customer took goods on udhaar
- lent: the shop gave cash as a loan
- payment: the customer paid the shop (jama, "ne diye")
- repaid_to_me: the customer returned a loan
- borrowed: the shop took a loan or goods on credit from someone (a supplier)
- paid: the shop paid someone
- repaid_by_me: the shop returned a loan it had taken
- opening: an old balance moved from the paper register
- unknown: not clear. Never guess between paying and receiving.

customer: the person's name as said, with ji/bhai/didi etc. Pick from the known customers when it is one of them.
amount: the rupee amount said, as a number ("teen sau chaalis" = 340). Not quantities like "2 kilo". null if no amount was said. Never invent one.
date: only if a day was said ("kal" = yesterday). due_date: only if a return time was said. Today is {today}.
note: any description ("shaadi ke liye", "baaki agle hafte denge"), in the words said; null if none.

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
