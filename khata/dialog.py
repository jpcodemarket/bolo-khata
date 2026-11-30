"""The conversation: one state machine per counter session.

The code owns the flow; the rules in nlu.py own understanding. For an entry it
asks only what is missing, in this order: which customer -> how much (and
"70 ya 60?" when a number is easy to mishear) -> udhaar or jama -> the
read-back. Nothing is written to the ledger without "haan". A correction
("nahi, 430" / "nahi, Verma ji" / "nahi, jama tha") changes one field only and
reads back again; every correction is kept in the entry's edit log.

Other commands (balance, reminder, undo, daily summary) are in commands.py;
an old balance from the paper register ("purana 2000 baaki") is an entry.
"""
import uuid
from dataclasses import dataclass, field

from . import langs, names, nlu
from .commands import Commands
from .ledger import Ledger
from .dates import date_of
from .numbers import digits_of, expand, find_numbers
from .say import balance_text, name_of, rupees, said, t, tag_of, who, words
from .text import has_any, tokens
from .words import words as vocab
from .views import readback_view, saved_view


@dataclass
class Draft:
    kind: str = "entry"                 # entry | opening | reminder | undo
    spoken: list[str] = field(default_factory=list)
    side: str | None = None                 # "to" / "from": which way the money went, if said
    customer: dict | None = None
    candidates: list[dict] = field(default_factory=list)
    new_name: str | None = None
    phone: str | None = None
    amount: float | None = None
    amount_options: list[float] = field(default_factory=list)
    amount_reason: str = ""             # confusable | readings | items
    readings: dict = field(default_factory=dict)
    direction: str | None = None
    items: list[dict] = field(default_factory=list)
    method: str | None = None
    edits: list[tuple] = field(default_factory=list)
    audio_ids: list[str] = field(default_factory=list)
    large_ok: bool = False
    at: object = None                     # the day it happened, when one was said (datetime)
    due: object = None                    # a loan: the day it should be back (datetime)
    due_asked: bool = False
    note: str | None = None               # the shopkeeper's own words about it: "shaadi ke liye"
    promise: bool = False                 # the note promises something later: ask when, remind then
    ai: bool = False                      # Sarvam's LLM filled something in (shown as "✨ AI" on the read-back)
    target: dict | None = None          # the entry an undo will reverse


class Session(Commands):
    ASK_DUE_ON_UDHAAR = True                 # udhaar given asks "kab tak lautayenge?" (tests about other things turn it off)

    def __init__(self, ledger: Ledger, lang: str = "hi", llm=None):
        self.id = uuid.uuid4().hex
        self.ledger, self.lang = ledger, lang
        self.llm = llm                       # optional: Sarvam's LLM, a helper when the rules are unsure
        self.passive = False                 # this turn was heard hands-free (a lone word is then not a name)
        self.stage, self.draft, self.queue, self.misses = "idle", None, [], 0
        self.done_in_batch: list[dict] = []
        self.batch_size = 0
        self.last_saved: dict | None = None

    # ---- helpers ------------------------------------------------------------
    def _t(self, key, **kw):
        return t(self.lang, key, **kw)

    def reply(self, say, screen, expect="none", **data):
        out = {"say": say, "screen": screen, "expect": expect, "stage": self.stage, "data": data}
        if self.batch_size > 1:
            out["batch"] = {"total": self.batch_size, "done": self.done_in_batch,
                            "current": len(self.done_in_batch) + 1}
        return out

    def new_draft(self, **kw) -> Draft:
        return Draft(**kw)

    def reset(self):
        self.stage, self.draft, self.misses = "idle", None, 0

    # ---- entry point ----------------------------------------------------------
    def handle(self, text: str = "", alternatives=(), audio_id: str | None = None, choice=None) -> dict:
        token = langs.use(self.lang)          # numbers and words of the shopkeeper's language
        try:
            return self._handle(text, alternatives, audio_id, choice)
        finally:
            langs.reset(token)

    def _handle(self, text, alternatives, audio_id, choice) -> dict:
        text = (text or "").strip()
        if audio_id and self.draft:
            self.draft.audio_ids.append(audio_id)
        toks = expand(tokens(text))
        if not text and choice is None:
            return self._unclear()
        if self.stage != "idle" and has_any(toks, vocab("hold")):
            parked = " ".join(self.draft.spoken) if self.draft else text
            self.reset()
            self.queue.clear()
            return self.reply(self._t("parked"), "counter", parked=parked)
        if self.stage != "idle" and has_any(toks, vocab("cancel")):
            self.reset()
            return self._next_or(self.reply(self._t("cancelled"), "counter"))
        handler = getattr(self, f"_on_{self.stage}")
        result = handler(text, toks, list(alternatives or []), choice, audio_id)
        if result.get("screen") != "error":
            self.misses = 0
        return result

    def _unclear(self):
        self.misses += 1
        key = ("unclear_tap" if self.misses >= 3 else "not_saved" if self.stage.startswith("confirm")
               else "unclear_start" if self.stage == "idle" else "unclear")      # a new command: show how to say it
        out = self.reply(self._t(key), "error", "command" if self.stage == "idle" else "answer",
                         fallback=self.misses >= 3)
        return out

    # ---- idle: a new command --------------------------------------------------
    def _on_idle(self, text, toks, alts, choice, audio_id):
        commands = self._group(text)
        if len(commands) > 1:
            self.queue = commands[1:]
            self.batch_size, self.done_in_batch = len(commands), []
            first = self._start(commands[0], alts=[], audio_id=audio_id)
            first["say"] = self._t("multi", n=len(commands)) + " " + first["say"]
            first["data"]["commands"] = commands
            return first
        self.batch_size, self.done_in_batch = 0, []
        return self._start(text, alts, audio_id)

    def _group(self, text: str) -> list[str]:
        """Split "Sharma ji 340, Verma ji ne sattar diye" into one command per customer."""
        if nlu.intent_of(expand(tokens(text))) != "entry":
            return [text]
        groups: list[str] = []
        has_customer = False
        for seg in nlu.split_commands(text):
            seg_toks = expand(tokens(seg))
            names_here = names.find(seg_toks, self.ledger.customers()) or (
                names.guess_new_name(seg_toks) if ("ne" in seg_toks or "ko" in seg_toks) else None)
            if names_here and has_customer and find_numbers(seg_toks):
                groups.append(seg)
            elif groups:
                groups[-1] += ", " + seg
            else:
                groups.append(seg)
            has_customer = has_customer or bool(names_here)
            if names_here and groups[-1] == seg:
                has_customer = True
        return groups

    def _start(self, text, alts, audio_id):
        p = nlu.parse(text)
        d = Draft(kind="opening" if p.intent == "opening" else p.intent, spoken=[text])
        if audio_id:
            d.audio_ids.append(audio_id)
        self.draft = d
        matches = names.find(p.toks, self.ledger.customers())
        if len(matches) == 1:
            d.customer = matches[0].customer
        elif matches:
            d.candidates = [m.customer for m in matches]
        if p.intent == "summary":
            self.reset()
            return self._summary()
        if p.intent == "undo":
            return self._undo_ask()
        if p.intent in ("balance", "reminder"):
            if not d.customer and not d.candidates:
                if not text or not p.toks:
                    return self._unclear()
                self.stage = "ask_customer"
                return self.reply(self._t("who"), "which", "answer", candidates=[])
            return self._advance()
        # entry / opening
        ai = self._ai_read(text, p, matches)
        just_a_name = (not self.passive and len(p.toks) <= 3 and names.guess_new_name(p.toks))   # "Arnold": start his entry
        if not matches and not p.amount and not p.item_total and not p.direction and not ai and not just_a_name:
            self.draft = None
            return self._unclear()
        if not matches:
            d.new_name = names.guess_new_name(p.toks)
        d.amount, d.items, d.method = p.amount, p.items, p.method
        d.direction = "opening" if p.intent == "opening" else p.direction
        self._hear_side(text)
        d.at = p.at.at if p.at else None
        self._take_note(text)
        d.readings = {"heard": p.amount}
        if p.amount_num and p.amount_num.confusable:
            heard, maybe = p.amount_num.confusable[-1]
            d.amount_options, d.amount_reason = [p.amount, p.amount - heard + maybe], "confusable"
        elif p.amount is not None and alts:
            other = nlu.parse(alts[0]).amount
            d.readings["second"] = other
            if other is not None and other != p.amount:
                d.amount_options, d.amount_reason = [p.amount, other], "readings"
        if p.item_total is not None:
            if d.amount is None:
                d.amount = p.item_total
            elif abs(p.item_total - d.amount) > 0.01 and not d.amount_options:
                d.amount_options, d.amount_reason = [d.amount, p.item_total], "items"
        d.readings["agreed"] = not d.amount_options
        if ai:
            self._ai_fill(ai, p)
        return self._advance()

    # ---- ask only what is missing --------------------------------------------
    def _advance(self):
        d = self.draft
        if not d.customer:
            if d.candidates:
                self.stage = "which"
                opts = self._t("which_or").join(tag_of(c, self.lang) or name_of(c, self.lang) for c in d.candidates)
                return self.reply(self._t("which", name=name_of(d.candidates[0], self.lang), options=opts), "which", "answer",
                                  candidates=[self._card(c) for c in d.candidates], new_name=d.new_name)
            if d.new_name and d.kind in ("entry", "opening"):
                self.stage = "new_customer"
                name = self._new_name()
                return self.reply(self._t("new_customer", name=name), "newcustomer", "answer", name=name)
            self.stage = "ask_customer"
            return self.reply(self._t("who"), "which", "answer", candidates=[])
        if d.kind == "balance":
            self.reset()
            return self._balance(d.customer)
        if d.kind == "reminder":
            return self._reminder_ask(d.customer)
        if d.amount_options:
            self.stage = "choose_amount"
            a, b = d.amount_options
            say = (self._t("items_mismatch", sum=rupees(b), said=rupees(a)) if d.amount_reason == "items"
                   else self._t("choose_amount", a=self._spoken_amount(a), b=self._spoken_amount(b)))
            return self.reply(say, "choice", "answer", reason=d.amount_reason, customer=self._card(d.customer),
                              options=[{"value": v, "digits": digits_of(v), "words": words(v, self.lang)} for v in (a, b)])
        if d.amount is None:
            self.stage = "ask_amount"
            return self.reply(self._t("amount"), "readback", "answer", **readback_view(self, partial=True))
        if not d.direction:
            self.stage = "ask_direction"
            return self.reply(self._t("direction" + (f"_{d.side}" if d.side else ""), who=who(d.customer, self.lang), amt=rupees(d.amount)), "direction",
                              "answer", customer=self._card(d.customer), amount=d.amount, side=d.side)
        asks = ("credit", "lent", "borrowed") if self.ASK_DUE_ON_UDHAAR else ("lent", "borrowed")
        if (d.direction in asks or d.promise) and not d.due and not d.due_asked:
            return self._due_ask()               # udhaar or a loan: "when will it be returned?" (then a reminder)
        self.stage = "confirm"
        return self._readback()

    def _readback(self):
        d = self.draft
        say = self._t("readback", what=said(d.direction, self.lang, who(d.customer, self.lang), d.amount, d.at),
                      note=f" ({d.note})" if d.note else "", due=self._due_text(),
                      balance=balance_text(self._new_total(), self.lang, name_of(d.customer, self.lang)))
        return self.reply(say, "readback", "yes_no", **readback_view(self))

    # ---- answers to questions ------------------------------------------------
    def _on_which(self, text, toks, alts, choice, audio_id):
        d = self.draft
        picked = None
        if choice is not None:
            if choice == "new":
                d.candidates = []
                d.new_name = d.new_name or (d.spoken and names.guess_new_name(expand(tokens(d.spoken[0])))) or "Naya grahak"
                return self._advance()
            picked = next((c for c in d.candidates if str(c["id"]) == str(choice)), None)
        if picked is None and has_any(toks, vocab("new")):
            d.candidates = []
            return self._advance()
        if picked is None:
            tagged = [c for c in d.candidates if names.tag_matches(toks, c)]
            if len(tagged) == 1:
                picked = tagged[0]
        if picked is None:
            nums = find_numbers(toks)
            ordinal = 1 if has_any(toks, vocab("first")) else 2 if has_any(toks, vocab("second")) else None
            idx = ordinal or (int(nums[0].value) if nums and nums[0].value <= len(d.candidates) else None)
            if idx:
                picked = d.candidates[idx - 1]
        if picked is None:
            found = names.find(toks, self.ledger.customers())
            if len(found) == 1:
                picked = found[0].customer
            elif len(found) > 1:                       # "Sharma ji": which one?
                d.candidates = [m.customer for m in found]
                return self._advance()
        if picked is None and not d.candidates and not nlu.is_skip(toks):      # asked "whose?" and heard a name not in the khata: a new customer
            new = names.guess_new_name(toks)
            if new:
                d.new_name = names.as_said(new, text)
                return self._advance()
        if picked is None:
            return self._unclear()
        d.customer, d.candidates = picked, []
        return self._advance()

    _on_ask_customer = _on_which

    def _on_choose_amount(self, text, toks, alts, choice, audio_id):
        d = self.draft
        value = float(choice) if choice is not None else None
        if value is None:
            nums = find_numbers(toks)
            heard = nums[-1].value if nums else None
            if heard in d.amount_options:
                value = heard
            elif heard is not None and len(d.amount_options) == 2 and d.amount_reason == "confusable":
                # "sattar" when the options are 370/360: match the last two digits
                value = next((o for o in d.amount_options if o % 100 == heard), None)
            if value is None and has_any(toks, vocab("first")):
                value = d.amount_options[0]
            if value is None and has_any(toks, vocab("second")):
                value = d.amount_options[1]
        if value is None:
            return self._unclear()
        if value != d.amount and d.amount is not None:
            d.edits.append(("amount_corrected", d.amount, value))
        d.amount, d.amount_options = value, []
        d.readings["chosen"] = value
        return self._advance()

    def _on_ask_amount(self, text, toks, alts, choice, audio_id):
        nums = [n for n in find_numbers(toks)]
        if not nums:
            return self._unclear()
        d = self.draft
        d.amount = nums[-1].value
        d.readings = {"heard": d.amount}
        if nums[-1].confusable:
            heard, maybe = nums[-1].confusable[-1]
            d.amount_options, d.amount_reason = [d.amount, d.amount - heard + maybe], "confusable"
        self._hear_side(text)
        if not d.direction:
            d.direction = nlu.direction_of(toks)
        return self._advance()

    def _on_ask_direction(self, text, toks, alts, choice, audio_id):
        d = self.draft
        direction = choice or nlu.direction_of(toks)
        if not direction:
            if self._hear_side(text):
                return self._advance()               # "I gave": ask again, only that side
            if d.side != "to" and has_any(toks, ["diye", "diya", "die"]):
                direction = "payment"
        if direction not in nlu.KINDS:
            return self._unclear()
        d.direction = direction
        d.method = d.method or nlu.method_of(toks)
        return self._advance()

    def _on_confirm(self, text, toks, alts, choice, audio_id):
        d = self.draft
        if choice == "yes" or (choice is None and nlu.is_yes(toks)):
            limit = self.ledger.shop()["large_limit"] or 2000
            usual = self.ledger.usual_credit(d.customer["id"])
            large = d.amount > limit or (usual and d.direction in ("credit", "lent") and d.amount > 3 * usual)
            if large and not d.large_ok:
                self.stage = "confirm_large"
                return self.reply(self._t("large", amt=rupees(d.amount)), "readback", "yes_no",
                                  **readback_view(self), large=True)
            return self._save()
        if choice == "no":
            return self.reply(self._t("what_change"), "readback", "answer", **readback_view(self))
        changed = self._apply_correction(toks)
        if changed:
            return self._advance()
        if nlu.is_no(toks):
            return self.reply(self._t("what_change"), "readback", "answer", **readback_view(self))
        return self.reply(self._t("say_yes"), "readback", "yes_no", **readback_view(self))

    def _on_confirm_large(self, text, toks, alts, choice, audio_id):
        if choice == "yes" or (choice is None and nlu.is_yes(toks)):
            self.draft.large_ok = True
            return self._save()
        self.stage = "confirm"
        changed = self._apply_correction(toks)
        if changed:
            return self._advance()
        return self.reply(self._t("what_change"), "readback", "answer", **readback_view(self))

    def _apply_correction(self, toks) -> bool:
        """"nahi, 430" -> amount only; "nahi, Verma ji" -> customer only; "nahi, jama tha" -> direction only."""
        d, changed = self.draft, False
        found = names.find(toks, self.ledger.customers())
        if found and all(m.customer["id"] != d.customer["id"] for m in found):
            d.edits.append(("customer_corrected", d.customer["name"], found[0].customer["name"]))
            d.customer = found[0].customer if len(found) == 1 else None
            d.candidates = [m.customer for m in found] if len(found) > 1 else []
            changed = True
        said_day = date_of(toks)
        if said_day:                                   # "nahi, kal ka tha": the day changes, never the amount
            if not d.at or d.at.date() != said_day.at.date():
                d.edits.append(("date_corrected", d.at.date().isoformat() if d.at else "today", said_day.at.date().isoformat()))
                d.at = said_day.at
                changed = True
            toks = toks[:said_day.start] + ["."] * (said_day.end - said_day.start) + toks[said_day.end:]
        nums = [n for n in find_numbers(toks) if not (found and n.start < found[0].end and n.start >= found[0].start)]
        if nums and nums[-1].value != d.amount:
            d.edits.append(("amount_corrected", d.amount, nums[-1].value))
            d.amount = nums[-1].value
            if nums[-1].confusable:
                heard, maybe = nums[-1].confusable[-1]
                d.amount_options, d.amount_reason = [d.amount, d.amount - heard + maybe], "confusable"
            changed = True
        direction = nlu.direction_of(toks)
        if direction and direction != d.direction and d.direction != "opening":
            d.edits.append(("direction_corrected", d.direction, direction))
            d.direction = direction
            changed = True
        return changed

    def _save(self):
        d = self.draft
        entry = self.ledger.add_entry(
            d.customer["id"], d.direction, d.amount, method=d.method, items=d.items,
            spoken=" · ".join(d.spoken), readings=d.readings, audio_id=d.audio_ids[0] if d.audio_ids else None,
            edits=d.edits, note=d.note or ("kaagaz register se" if d.direction == "opening" else None),
            at=_on_day(d.at), due_at=d.due)
        self.last_saved = entry
        customer = self.ledger.customer(d.customer["id"])
        if self.batch_size > 1:
            self.done_in_batch.append({"name": name_of(customer, self.lang), "amount": entry["amount"], "type": entry["type"]})
        view = saved_view(self, entry, customer)
        # Ask about the receipt only for a single entry: in a batch, go straight to the next one.
        if customer.get("phone") and customer.get("sms_consent_at") and entry["type"] in ("credit", "payment") \
                and not self.queue:
            self.stage, self.draft = "send_receipt", Draft(customer=customer, target=entry)
            return self.reply(self._t("saved_receipt", who=name_of(customer, self.lang)), "saved", "yes_no", **view)
        self.reset()
        return self._next_or(self.reply(self._t("saved", who=name_of(customer, self.lang), balance=balance_text(customer["balance"], self.lang, who(customer, self.lang))),
                                        "saved", "none", **view))

    def _next_or(self, out: dict) -> dict:
        """After one entry of a batch, go straight to the next one."""
        if self.queue and self.stage == "idle":
            nxt = self._start(self.queue.pop(0), alts=[], audio_id=None)
            nxt["say"] = out["say"] + " " + nxt["say"]
            nxt["previous"] = {"screen": out["screen"], "data": out["data"]}
            return nxt
        if not self.queue and self.stage == "idle":
            self.batch_size = 0          # the batch is finished; this reply already lists it
        return out


def _on_day(at):
    """A said day ("kal") at the time of saving; None means now."""
    if not at:
        return None
    from .ledger import now
    n = now()
    return at.replace(hour=n.hour, minute=n.minute, second=n.second, microsecond=n.microsecond)
