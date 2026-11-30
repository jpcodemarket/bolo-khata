# Bolo Khata — how a sentence becomes an entry

Code walkthrough · 29 Nov 2026. For the product plan see [PLAN.md](PLAN.md); for the folder map see the [README](../README.md#how-its-built).

---

## 1. One turn, end to end

Example: the shopkeeper says *"शर्मा जी को तीन सौ चालीस उधार"*.

| Step | Where | What happens |
|---|---|---|
| 1 | `web/js/voice.js` | The browser's recogniser (`hi-IN`, 3 alternatives) returns the words; a `MediaRecorder` records the same speech. With a Wispr or Sarvam key, the page records 16 kHz WAV instead, stops after ~1.2 s of quiet, and posts it to `/api/stt`. |
| 2 | `web/js/voice.js` | The recording is uploaded to `/api/audio` and gets an id: the proof for this entry. |
| 3 | `web/js/talk.js` | `POST /api/session/{id}/turn` with `{ text, alternatives, audio_id }`. |
| 4 | `khata/text.py` | Devanagari becomes Latin (*sharmaa jii ko tiin sau chaaliis udhaar*), then each word is folded (*sharma ji ko tin sau chalis udhar*), so every spelling of a word meets the same key. |
| 5 | `khata/numbers.py` | `find_numbers` reads *tin sau chalis* as 340 and notes whether any word is a sounds-alike (*sattar*, *fifty*…). |
| 6 | `khata/nlu.py` | Intent = entry; direction = credit (*udhar*); 340 is money, not a quantity; no items. |
| 7 | `khata/names.py` | *sharma* matches two customers; neither tag (*gali 4*, *medical*) was said, so both are returned. |
| 8 | `khata/dialog.py` | The draft has an amount and a direction but two candidates → stage `which`, reply "Kaunse Sharma ji? Gali 4 wale ya medical wale?". |
| 9 | `web/js/screens.js` | Renders the two cards; `voice.js` speaks the question; because the turn started by voice, the mic opens again. |
| 10 | next turn | "Gali 4 wale" → `names.tag_matches` picks one → stage `confirm` → the read-back with the new total. |
| 11 | next turn | "Haan" → `ledger.add_entry` writes the entry with the words heard, the readings, the audio id and any corrections → stage `send_receipt` if the customer consented, else back to `idle`. |

Nothing reaches the ledger before step 11.

---

## 2. The conversation states

```
idle ──command──▶ (which | ask_customer) ──▶ new_customer ──▶ new_consent
                        │                          │
                        ▼                          ▼
                  choose_amount ──▶ ask_amount ──▶ ask_direction ──▶ confirm ──haan──▶ save
                                                                    │   ▲   │
                                                       "nahi, 430" ─┘   │   └─ large? ──▶ confirm_large ──haan──▶ save
                                                       (one field)      │
                                                                        └── reads back again
save ──▶ send_receipt (single entry, consent given) ──▶ idle / next entry of the batch
idle ──"yaad dilao"──▶ send_reminder ──haan──▶ open WhatsApp
idle ──"galat tha"──▶ confirm_undo ──haan──▶ reversing entry
idle ──"kitna baaki" / "aaj ka hisaab"──▶ answer, stay idle
any ──"ruko" / "baad mein"──▶ idle, sentence kept on the counter as a draft
any ──"chhodo" / "cancel"──▶ idle, nothing saved
```

`Session._advance()` is the one place that decides what to ask next, always in the same order: customer → amount (and sounds-alike choice) → direction → read-back. Each `_on_<stage>` handler fills one field and calls `_advance()` again, so a correction never skips a check.

---

## 3. Decisions and why

| Decision | Why |
|---|---|
| **Rules first; Sarvam's LLM only to fill gaps** | The vocabulary is small and closed; rules are instant, free and testable. With a key, `llm.py` asks `sarvam-105b-conversations` (JSON schema) only when the rules are unsure, and only empty fields are filled. An amount from the model is used only if that number was said, so it can't invent a digit; the read-back and "haan" are unchanged. |
| **Transliterate first, then match** | Speech engines return Devanagari, Latin or both. One folded Latin form means one number table, one name matcher, one keyword list. |
| **Direction from *ne* / *ko*, never a default** | "Suresh **ne** 1000 diya" (paid) vs "Suresh **ko** 1000 diya" (credit) differ by one word. Unclear → ask. |
| **The read-back says the new total** | A shopkeeper may not notice 340 vs 430, but he knows Sharma ji doesn't owe ₹1,600. |
| **Undo is a reversing entry** | "Never silently deleted": the original stays, linked both ways, with the reason. |
| **The server says what to show and say** | The phone stays thin and the whole conversation is testable in Python without a browser. |
| **Messages via the shopkeeper's phone** | WhatsApp / SMS links need no DLT registration or gateway, cost nothing, and come from a number the customer knows. |
| **SQLite in a volume** | One file, no database server, works in `docker compose up` with nothing else. |
| **Plain JS modules, no build** | Nothing to install for the front end; the service worker can cache every file as is. |

---

## 4. Data

```
shop       (name, owner, city, upi, language, large_limit, setup_done)
customers  (id, name, name_hi, aliases[], tag, phone, sms_consent_at)
entries    (id, customer_id, type: credit | payment | opening | reversal, amount, delta,
            method, items[], spoken, readings{heard, second, chosen, agreed}, confirmed_by,
            audio_id, balance_after, reverses, reversed_by, note, created_at)
edit_log   (entry_id, action: amount_corrected | customer_corrected | direction_corrected | reversed,
            from_val, to_val, note, at)
```

A balance is the sum of `delta`. "Oldest unpaid" applies payments to the oldest credits first, so it answers "since when has Sharma ji owed this?".

---

## 5. Adding things

- **A new spoken form of a number:** add the spelling to `_HI_LATIN` in `numbers.py` and a case to `tests/test_numbers.py`.
- **A new grocery item:** add it to `ITEMS` in `nlu.py`.
- **A new command:** a phrase list in `nlu.intent_of`, a handler in `commands.py`, a screen in `web/js/screens.js`, sentences in `say.py`.
- **Another language:** the sentence table in `say.py`, page labels in `web/js/i18n.js`, number words in `numbers.py`.
