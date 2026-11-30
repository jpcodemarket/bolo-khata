"""Side steps of the conversation: a new customer, sending the receipt, and the
non-entry commands (balance, reminder, undo, daily summary).

A mixin of dialog.Session, kept apart so the entry flow stays readable.
A reminder and an undo also wait for "haan"; balance and summary only answer.
"""
from datetime import timedelta

from . import names, nlu
from .langs import in_script
from .say import DIR, balance_text, person, rupees, who, words
from .numbers import find_numbers
from .text import has_any
from .views import balance_view, entry_view, reminder_view, saved_view, summary_view


class Commands:
    def _on_new_customer(self, text, toks, alts, choice, audio_id):
        d = self.draft
        phone = phone_from(toks)
        if phone:
            d.phone = phone
            self.stage = "new_consent"
            name = self._new_name()
            return self.reply(self._t("new_consent", name=name), "newcustomer", "yes_no", name=name, phone=phone)
        direction = nlu.direction_of(toks)
        if nlu.is_skip(toks) or nlu.is_yes(toks) or choice == "skip" or direction:
            if direction and not d.direction:
                d.direction = direction       # "udhaar" here also answers the next question
            return self._create_customer(consent=False)
        if nlu.is_no(toks) or choice == "no":
            self.reset()
            return self._next_or(self.reply(self._t("cancelled"), "counter"))
        return self._unclear()

    def _on_new_consent(self, text, toks, alts, choice, audio_id):
        if nlu.is_yes(toks) or choice == "yes":
            return self._create_customer(consent=True)
        if nlu.is_no(toks) or choice == "no":
            return self._create_customer(consent=False)
        return self._unclear()

    def _new_name(self):
        """A new customer's name as the page shows it: as said in Devanagari on the Hindi page."""
        d = self.draft
        hi = names.native_name(d.spoken[0], len((d.new_name or "").split())) if d.spoken else None
        return (in_script(hi, self.lang) if self.lang != "en" else None) or names.as_said(d.new_name, d.spoken[0] if d.spoken else None)

    def _spoken_amount(self, v):
        return words(v, self.lang) if v < 100 else rupees(v)

    def _card(self, c):
        return {**person(c, self.lang), "balance": self.ledger.balance(c["id"]),
                "last": entry_view(self.ledger.entries_for(c["id"])[0], self.lang) if self.ledger.entries_for(c["id"]) else None}

    def _new_total(self):
        d = self.draft
        return self.ledger.balance(d.customer["id"]) + nlu.KINDS.get(d.direction, 1) * d.amount

    # ---- a loan: when will it be returned? -------------------------------------------
    def _due_ask(self):
        d = self.draft
        self.stage = "ask_due"
        key = "due_q_me" if d.direction == "borrowed" else "due_q_them"
        if d.promise and d.direction not in ("lent", "borrowed"):
            key = "due_q_promise"                     # "salary aane pe dega": by when? (then remind)
        return self.reply(self._t(key, who=who(d.customer, self.lang), amt=rupees(d.amount), note=d.note or ""), "due", "answer",
                          customer=self._card(d.customer), amount=d.amount, kind=d.direction)

    def _on_ask_due(self, text, toks, alts, choice, audio_id):
        from .dates import due_of
        from .ledger import now
        d = self.draft
        d.due_asked = True
        if choice and choice.startswith("d") and choice[1:].isdigit():   # a button: d7, d15, d30, d90
            d.due = now() + timedelta(days=int(choice[1:]))
        elif choice == "skip" or nlu.is_skip(toks) or nlu.is_no(toks):
            d.due = None
        else:
            d.due = due_of(toks)
            if not d.due:
                d.due_asked = False
                return self._unclear()
        return self._advance()

    def _due_text(self) -> str:
        d = self.draft
        if not d.due:
            return ""
        from .views import date_label
        key = "due_by" if d.direction in ("credit", "lent", "borrowed") else "due_note"
        return ", " + self._t(key, date=date_label(d.due.isoformat(), self.lang))

    # ---- Sarvam's LLM: fills only what the rules left open ----------------------------
    def _ai_read(self, text, p, matches):
        """Ask the LLM only when the rules are unsure, or the sentence is long enough to hide more."""
        if not self.llm or p.intent not in ("entry", "opening"):
            return None
        unsure = not matches or p.direction is None or (p.amount is None and p.item_total is None) or len(p.toks) > 12
        return self.llm(text, [c["name"] for c in self.ledger.customers()], self.lang) if unsure else None

    def _ai_fill(self, ai: dict, p):
        """Take the model's answer where the draft is still empty. Money only if it was said."""
        from datetime import datetime
        from .ledger import now
        from .numbers import expand
        from .text import tokens
        d, used = self.draft, False
        said = {n.value for n in find_numbers(p.toks)}
        if d.amount is None and isinstance(ai.get("amount"), (int, float)) and float(ai["amount"]) in said:
            d.amount, used = float(ai["amount"]), True        # a number really in the sentence
        # "maine X ko 1000 diye": the rules know the money went TO them but not as what (udhaar, loan
        # or payment), so the app asks with only the "you gave" kinds. The model tends to answer
        # "payment" here, the opposite side, so once a side was heard its kind is never taken.
        if not d.direction and not d.side and ai.get("kind") in nlu.KINDS:
            d.direction, used = ai["kind"], True
        if not d.direction and ai.get("kind") == "opening":
            d.direction, used = "opening", True
        # A new name the rules heard ("Ramesh") stands: the model may swap it for a known
        # customer who sounds alike ("Ramu bhaiya"), and names.find already searched the sentence.
        if not d.customer and not d.candidates and not d.new_name and ai.get("customer"):
            found = names.find(expand(tokens(ai["customer"])), self.ledger.customers())
            if len(found) == 1:
                d.customer = found[0].customer
            elif found:
                d.candidates = [m.customer for m in found]
            else:
                d.new_name = str(ai["customer"]).strip()[:40]
            used = True
        today = now()
        for field, keep in (("date", lambda x: today.date().replace(year=today.year - 1) < x <= today.date()),
                            ("due_date", lambda x: x >= today.date())):
            try:
                day = datetime.fromisoformat(str(ai.get(field))).date() if ai.get(field) else None
            except ValueError:
                day = None
            if day and keep(day):
                stamp = today.replace(year=day.year, month=day.month, day=day.day)
                if field == "date" and not d.at:
                    d.at, used = stamp, True
                if field == "due_date" and not d.due:
                    d.due, used = stamp, True
        if not d.note and ai.get("note"):
            d.note = str(ai["note"]).strip()[:140]
            d.promise = nlu.is_promise(d.note)
            used = True
        d.ai = used

    def _hear_side(self, text):
        """"I gave 1000": the money went to them, so only the "you gave" kinds are offered. Said at any
        step (first, with the amount, or at "which kind?"); the latest one counts. "Verma ji gave" is theirs."""
        from .numbers import expand
        from .text import tokens
        from .words import words as vocab
        d, toks = self.draft, expand(tokens(text or ""))
        said = lambda concept: has_any(toks, vocab(concept))
        gave, got = said("side_to"), said("side_from")
        side = None
        if said("side_me") and (gave or got):
            side = "from"
        elif gave and not got:
            own = [i for i, t in enumerate(toks) if t in vocab("side_own")]
            named = [m.start for m in names.find(toks, self.ledger.customers())]
            named += [i for i, t in enumerate(toks) if d.new_name and t == tokens(d.new_name)[:1][0]]
            if said("me"):
                side = "to"
            elif own and named and min(named) < own[0]:
                side = "from"                    # "Verma ji gave 1000"
            elif own or said("to"):
                side = "to"
        elif got and not gave:
            side = "from"
        d.side = side or d.side
        return side

    def _take_note(self, text):
        """Keep the shopkeeper's description; a promise with a time ("agle hafte") sets the reminder day."""
        from .dates import due_of
        from .numbers import expand
        from .text import tokens
        d = self.draft
        customers = self.ledger.customers()
        new = set(tokens(d.new_name or ""))           # a new customer's own name is not a description
        d.note = nlu.note_of(text, lambda toks: bool(names.find(toks, customers)) or (bool(new) and set(toks) <= new | {"ji"}))
        if d.note and nlu.is_promise(d.note):
            d.promise = True
            d.due = due_of(expand(tokens(d.note)))

    def attach_audio(self, audio_id: str) -> str:
        """A recording uploaded in the background, after its words were already sent."""
        if self.draft is not None and self.draft.target is None:      # still being said: it joins the draft
            self.draft.audio_ids.append(audio_id)
            return "draft"
        if self.last_saved and not self.last_saved.get("audio_id"):
            self.ledger.set_audio(self.last_saved["id"], audio_id)
            self.last_saved["audio_id"] = audio_id
            return "entry"
        return "none"

    def _create_customer(self, consent: bool):
        d = self.draft
        hi = names.native_name(d.spoken[0], len((d.new_name or "").split())) if d.spoken else None
        name = names.as_said(d.new_name, d.spoken[0] if d.spoken else None)
        d.customer = self.ledger.add_customer(name, name_hi=hi, phone=d.phone, consent=consent)
        d.new_name = None
        return self._advance()

    def _on_send_receipt(self, text, toks, alts, choice, audio_id):
        d = self.draft
        view = saved_view(self, d.target, d.customer)
        self.reset()
        if choice in ("yes", "whatsapp", "sms") or (choice is None and nlu.is_yes(toks)):
            channel = "sms" if (choice == "sms" or has_any(toks, ["sms", "message"])) else "whatsapp"
            out = self.reply(self._t("sent"), "saved", "none", **view)
            out["action"] = {"open": view["receipt"][channel]}
            return self._next_or(out)
        return self._next_or(self.reply(self._t("done"), "saved", "none", **view))

    def _balance(self, customer):
        c = self.ledger.customer(customer["id"])
        if c["balance"] < 0:                       # the shop owes them (a supplier, a loan taken)
            return self.reply(self._t("balance_owe", who=who(c, self.lang), total=rupees(-c["balance"])), "balance", "none",
                              **balance_view(self, c))
        if c["balance"] == 0:
            return self.reply(self._t("balance_zero", who=who(c, self.lang)), "balance", "none", **balance_view(self, c))
        view = balance_view(self, c)
        since = self._t("balance_since", date=view["oldest_label"]) if view["oldest_label"] else ""
        return self.reply(self._t("balance", who=who(c, self.lang), total=rupees(c["balance"]), since=since),
                          "balance", "none", **view)

    def _reminder_ask(self, customer):
        c = self.ledger.customer(customer["id"])
        if c["balance"] <= 0:
            self.reset()
            return self.reply(self._t("reminder_none", who=who(c, self.lang)), "balance", "none", **balance_view(self, c))
        view = reminder_view(self, c)
        self.stage, self.draft = "send_reminder", self.new_draft(kind="reminder", customer=c)
        return self.reply(self._t("reminder", who=who(c, self.lang), total=rupees(c["balance"])), "reminder", "yes_no", **view)

    def _on_send_reminder(self, text, toks, alts, choice, audio_id):
        c = self.draft.customer
        view = reminder_view(self, c)
        self.reset()
        if choice in ("yes", "whatsapp", "sms") or (choice is None and nlu.is_yes(toks)):
            channel = "sms" if (choice == "sms" or has_any(toks, ["sms"])) else "whatsapp"
            out = self.reply(self._t("sent"), "reminder", "none", **view, sent=True)
            out["action"] = {"open": view["message"][channel]}
            return out
        return self.reply(self._t("cancelled"), "counter")

    def _undo_ask(self):
        target = self.ledger.last_undoable()
        if not target:
            self.reset()
            return self.reply(self._t("undo_none"), "counter")
        self.stage = "confirm_undo"
        self.draft.target = target
        return self.reply(self._t("undo_ask", who=entry_view(target, self.lang)["customer_name"], amt=rupees(target["amount"]),
                                  dir=DIR[self.lang][target["type"]]), "undo", "yes_no", entry=entry_view(target, self.lang))

    def _on_confirm_undo(self, text, toks, alts, choice, audio_id):
        d = self.draft
        if choice == "yes" or (choice is None and nlu.is_yes(toks)):
            rev = self.ledger.reverse(d.target["id"], "voice: " + " · ".join(d.spoken),
                                      audio_id=d.audio_ids[0] if d.audio_ids else None)
            self.reset()
            if not rev:
                return self.reply(self._t("undo_none"), "counter")
            left = self.ledger.balance(rev["customer_id"])
            return self.reply(self._t("undo_done", balance=balance_text(left, self.lang, entry_view(rev, self.lang)["customer_name"])), "counter", entry=entry_view(rev, self.lang))
        self.reset()
        return self.reply(self._t("cancelled"), "counter")

    def _summary(self):
        view = summary_view(self)
        s = view["stats"]
        overdue = self._t("overdue", n=len(view["overdue"])) if view["overdue"] else ""
        return self.reply(self._t("summary", credit=rupees(s["credit"]), paid=rupees(s["payment"]),
                                  total=rupees(s["outstanding"]), overdue=overdue), "summary", "none", **view)


def phone_from(toks: list[str]) -> str | None:
    """Spoken or typed digits: "98260 12345", "nau aath do chhe ..." -> "9826012345"."""
    digits = ""
    for tok in toks:
        if tok.isdigit():
            digits += tok
        elif tok in ("jiro", "jero", "shunya", "sunya", "sifar", "o"):
            digits += "0"
        else:
            nums = find_numbers([tok])
            if nums and nums[0].value < 100:
                digits += str(int(nums[0].value))
    return digits[-10:] if len(digits) >= 10 else None
