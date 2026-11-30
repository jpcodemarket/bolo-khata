# Bolo Khata ("Speak the ledger") — Analysis and plan

Status: planned 27 Nov 2026 · **prototype built 29 Nov 2026** (see the README and [ARCHITECTURE.md](ARCHITECTURE.md); differences from this plan are listed under the README's *Honest limits*).

> A kirana shopkeeper says *"Sharma ji ko 340 udhaar"* while weighing atta. Bolo Khata reads it back, saves it only on "haan", keeps the voice as proof, and tells the customer by SMS.

---

## Contents
1. [What the idea gets right](#1-what-the-idea-gets-right)
2. [Gaps and contradictions in the spec](#2-gaps-and-contradictions-in-the-spec)
3. [The amount-safety system](#3-the-amount-safety-system-the-heart-of-the-product)
4. [The conversation engine](#4-the-conversation-engine)
5. [Screens](#5-screens)
6. [Design direction](#6-design-direction)
7. [Voice integration: options](#7-voice-integration-options)
8. [Messages to customers: SMS, WhatsApp, UPI](#8-messages-to-customers-sms-whatsapp-upi)
9. [Data model](#9-data-model)
10. [Technical architecture](#10-technical-architecture)
11. [Demo data](#11-demo-data)
12. [Build plan](#12-build-plan)
13. [Pilot metrics: how we measure them](#13-pilot-metrics-how-we-measure-them)
14. [Decisions needed from you](#14-decisions-needed-from-you)

---

## 1. What the idea gets right
- **A real, daily, money-losing problem.** Every forgotten udhaar entry is money the shop never recovers.
- **Voice is the only way in.** The shopkeeper already says "likh do, 340" out loud. Typing with a customer waiting doesn't happen.
- **Trust first:** every entry is read back, nothing saves without "haan", the audio is kept as proof, there's an edit log, and the customer gets an SMS as a second check. That's exactly the right instinct for money.
- **The shopkeeper controls every customer message.** Reminders are never automatic. This respects that udhaar runs on relationships.

---

## 2. Gaps and contradictions in the spec

| # | Issue | Why it matters | Proposal |
|---|---|---|---|
| 1 | **"Hold-to-speak" while "hands busy weighing and packing"** | Holding a button needs a free hand, which is the very thing he doesn't have | **Three ways to start talking:** (a) tap once, and it stops listening when he goes quiet; (b) **hands-free wake word "Khata…"** when the phone sits on the counter; (c) hold-to-speak for a very noisy shop. Default: tap once. Wake word is optional. |
| 2 | **Wispr Flow "handles the entire voice pipeline"** | Wispr only turns speech into text; it doesn't speak. API access needs approval. No confidence score. No published list of Indian languages. | Wispr for speech-to-text where available, Sarvam (or the browser) for speech, and our own number cross-check instead of a confidence score (section 3) |
| 3 | **"Works offline and syncs later" + "nothing saved without confirmation"** | Cloud speech-to-text doesn't work offline, so it can't read back the amount | Offline: use the phone's own offline speech recognition (Android Chrome has an offline Hindi pack) if available. Otherwise record the audio and save it as **"Pending: not yet confirmed"**: it never touches the balance until he hears it read back and says "haan" once online. |
| 4 | **"Ko diya" vs "ne diya"** | "Sharma ji **ko** 500 diye" = gave goods on credit. "Sharma ji **ne** 500 diye" = Sharma paid. One letter flips the meaning. | Direction rules + **the read-back always says the direction in words**: "udhaar diya" / "jama hua". If the direction is unclear, ask: "Udhaar ya jama?" |
| 5 | **Numbers that sound alike** (saath 60 / sattar 70, satrah 17 / sattar 70, chaalis 40 / chauda 14, "three forty" = 340 or 3.40) | The main risk named in the pitch | The **amount-safety system** (section 3) |
| 6 | **Item prices vs a spoken total** ("atta 80, tel 260, 340 udhaar") | They may not add up | Add the item prices; if they ≠ the spoken total, ask "Items ka total 340, aapne 340 bola — sahi?" or point out the gap |
| 7 | **"Unusually large amounts need a second confirmation"**, with no rule for "large" | — | Large = more than ₹2,000, or more than 3× that customer's usual entry, or above the customer's credit limit if one is set. Each is a setting. |
| 8 | **Two screens only** (Counter + Ledger) | First-time setup, customer pages and settings are also needed | Keep 2 main tabs; first-run setup, the customer page and settings open from them (section 5) |
| 9 | **SMS needs DLT registration**, a cost per message, and consent | Sending SMS in India needs a registered sender ID + templates (takes weeks) | **The prototype sends through the shopkeeper's own phone:** a WhatsApp share link or an `sms:` link with the text pre-filled. Free, no DLT, and it comes from *his* number, which customers trust more. A platform SMS gateway comes later. |
| 10 | **"Keep the voice recording as proof"** vs privacy | Audio holds personal data (names, debts). DPDP Act 2023 applies. | Audio is stored **only on the shopkeeper's phone, encrypted**, kept for e.g. 180 days, and deletable. The customer's consent to SMS is recorded with a date. |
| 11 | **UPI link in reminders** | A UPI link needs the shopkeeper's UPI ID (VPA). Some UPI apps limit person-to-person links with an amount. | Ask for his UPI ID during setup (spoken or scanned from his QR). The reminder holds `upi://pay?pa=…&pn=…&am=…&cu=INR&tn=…`, **plus a QR image** as a fallback. |
| 12 | **Not lending** | If the app adds interest, credit scores or loan offers, it could fall under RBI's Digital Lending Directions 2025 | Bolo Khata only *records* the shopkeeper's own trade credit. No interest, no lending, no credit score in the prototype. Noted as a boundary for later. |
| 13 | **"All 22 scheduled languages"** | Not testable in 3 days; not every speech engine supports them | Prototype: Hindi, English, Hinglish (+ Indore's Malwi accent). The architecture allows more. Honest claim: "designed for any Indian language, validated in Hindi and English". |
| 14 | **Pitch numbers** | "1.3–1.4 crore kirana stores" is supported by recent reports (~1.27–1.4 crore). "Only 14 lakh digitised" **I couldn't verify** (older estimates say ~3%). | Cite sources in the deck; soften the "14 lakh" figure or find its source |
| 15 | **Undo** | "Never silently deleted" | Undo = a **reversing entry** (the original stays, marked "reversed by #…"), with a reason and the audio |

---

## 3. The amount-safety system (the heart of the product)

A wrong amount is the one failure that kills trust. Six layers:

1. **Two readings of every number.** Speech-to-text gives words ("teen sau chaalis") and/or digits ("340"). We convert the words to a number ourselves (Hindi, Hinglish and English, including *dedh sau 150, dhai sau 250, saade teen sau 350, paune do sau 175, sawa sau 125*). If two readings disagree → ask: "340 ya 430?"
2. **A confusable-number table:** pairs that are often misheard (60/70, 17/70, 14/40, 13/30, 50/15 in English, "fifteen/fifty", 340/430, 1,200/2,100). If the amount contains one of them, **the read-back says it in two forms**: "teen sau chaalis, yaani 3-4-0". In English: "three hundred and forty".
3. **The read-back always gives the new total:** "Sharma ji, 340 udhaar. Total baaki 1,240. Theek hai?" A wrong total sounds wrong to a shopkeeper who knows his customers.
4. **A second confirmation for large or unusual amounts** (section 2, item 7): "Bada amount hai — 4,500. Pakka?"
5. **Nothing saves without "haan".** Silence, "hmm" or noise = not saved. After 8 seconds: "Save nahi hua. Dobara boliye."
6. **Afterwards:** the audio + transcript + edit log stay with every entry. The customer's SMS is a second check, so a dispute surfaces the same day.

**Corrections:** "nahi, 430" changes **only the amount** and reads back again. "Nahi, Verma ji" changes only the customer. "Nahi, jama tha" changes only the direction.

---

## 4. The conversation engine

**The code owns the flow; rules (and optionally an AI model) own understanding.** Like the strongest similar project (see TECH_NOTES.md), we parse shop talk with **deterministic rules**: the vocabulary is small and closed, and **a language model can invent a digit**. An LLM is optional, only for odd sentences, and never decides an amount on its own.

### States for every command
| State | Done when | Notes |
|---|---|---|
| **INTENT** | One of CREDIT, PAYMENT, BALANCE, REMINDER, UNDO, DAILY SUMMARY, (later: SALE, SUPPLIER) | "ko … udhaar/diya/likh do" = CREDIT; "ne … diye/jama/de gaye" = PAYMENT; "kitna baaki" = BALANCE; "yaad dilao" = REMINDER; "galat tha / hata do" = UNDO; "aaj ka hisaab" = SUMMARY |
| **CUSTOMER** | Exactly one customer | Fuzzy match on the name, ignoring "ji/bhai/didi/aunty". Several matches → ask using a nickname or place: "Gali 4 wale ya medical wale?" None → "Naya customer, Sharma ji? Phone number boliye, ya skip." |
| **AMOUNT** | One amount | Required. Items are optional. Items with prices → add them up and say the total. Items with no prices → "Kitna hua?" |
| **READ-BACK** | "haan" | Always. A correction changes one field only |
| **SAVE + NOTIFY** | Saved | Timestamp + audio + transcript. If the customer opted in → prepare the SMS/WhatsApp text and send it (one tap or "bhej do") |

### Other commands
- **PAYMENT:** "Verma ji ne 500 diye, UPI se" → same states; the balance goes down; the method (cash/UPI) is recorded.
- **BALANCE:** "Sharma ji ka kitna baaki hai?" → "Sharma ji ka 1,240 baaki, sabse purana 2 November ka."
- **REMINDER:** "Sharma ji ko yaad dilao" → reads the polite message aloud → sends only after "haan".
- **UNDO:** "Last wala galat tha" → "Sharma ji ka 340 udhaar hata doon?" → a reversing entry.
- **DAILY SUMMARY:** "Aaj ka hisaab" → credit given, payments received, number of accounts unpaid for more than 30 days (names on request).
- **Several in one breath:** "Sharma ji 340, Verma ji 200 diye" → split into 2 entries and **read back each separately**, so each one gets its own "haan".
- **Old udhaar from paper:** "Sharma ji ka purana 2,000 baaki hai" → an opening-balance entry, so he can move his paper register over gradually.

### At any step
| Situation | Behaviour |
|---|---|
| Empty or unclear speech | "Samajh nahi aaya, phir se boliye." After 3 tries → number pad + customer list (tap mode) |
| A customer walks up mid-entry | Pause. "Ruk jao / baad mein" parks the entry as a draft at the top of the Counter screen |
| Switching language | Follows him; offers to switch the reply language after 2 turns |
| No network | Offline mode (section 2, item 3) |

---

## 5. Screens

The spec asks for 2 main screens. We keep 2 **tabs** (Counter, Ledger), plus small pages that open from them.

| # | Screen | What's on it |
|---|---|---|
| K0 | **First-run setup** (once) | Language · shop name (spoken) · UPI ID (spoken or scan QR) · a PIN to protect the ledger · microphone permission · "Try saying: Sharma ji ko 340 udhaar" |
| K1 | **Counter** (main tab) | Today's credit given, payments received and total outstanding at the top · **one large mic** · the last 5 entries below with a ✓ status · a "Pending" draft strip · a hands-free toggle |
| K2 | **Listening / understanding** | Live transcript, then chips appear: Sharma ji · ₹340 · Udhaar |
| K3 | **Which customer?** | 2–3 large cards with a nickname/place and the last entry · "Naya customer" card |
| K4 | **New customer** *(not designed yet)* | Name as spoken · phone (spoken digits, read back) · "SMS bhejein?" consent · a nickname/place ("gali 4 wale") |
| K5 | **Read-back** | Big: name, **₹340 in large digits + words**, Udhaar/Jama in colour, the new total. Yes/No buttons. For confusable numbers, the digits appear one by one |
| K6 | **Saved** | ✓ saved · "SMS: Gupta Kirana: aaj 340 udhaar, total baaki 1,240" · Send / Skip · an undo for 10 seconds |
| K7 | **Several entries** | A list of split entries, each with its own ✓ / ✗ |
| K8 | **Balance answer** | Customer, total due, oldest unpaid date, last 3 entries, a "Yaad dilao" button |
| K9 | **Reminder preview** | The polite Hindi message, UPI link + QR, "Bhej doon?" |
| K10 | **Daily summary** | Credit, payments, net, overdue list (>30 days) |
| L1 | **Ledger** (second tab) | Customers sorted by amount due or by oldest; search by voice; overdue in amber |
| L2 | **Customer page** | Balance, every entry with ▶ audio, the edit log, "Statement bhejo" |
| S1 | **Settings** *(not designed yet; engine states are shown on K0 for now)* | Language, voice engines and their state ("key not set"), large-amount limit, hands-free, PIN, export/backup, delete data |

---

## 6. Design direction
- **"Bahi notebook" identity:** the screen looks like a clean, modern bahi-khata page. Cream paper with faint ruled lines and a red margin rule; ink-navy text; flat cards with **solid 2px ink borders and hard offset shadows** (like stickers on a notebook). No gradients, glows or glass. Readable in bright shop light; a dark "night ledger" mode later.
- **Type:** **Baloo 2** for headings and big amounts (rounded, Devanagari-native), **Hind** for body text; tabular digits everywhere.
- **The "stamp" button:** the voice button is a big **square saffron stamp** (#F59E0B with an ink border and a hard shadow) labelled "बोलिए", pressed like a rubber stamp. It's the one saffron element on most screens.
- **Palette:** paper #FFFBEF, ink #1B2A4A, saffron #F59E0B, udhaar red #B42318, jama green #067647, muted #5B6478.
- **Colour means money direction:** **Udhaar (credit given) = warm red/coral**, **Jama (payment received) = green**, totals = deep ink. Never colour alone: also an arrow and a word.
- **Numbers are the hero:** amounts at 56–72px in tabular digits, always with the amount in words underneath ("teen sau chaalis").
- **The mic sits within thumb reach,** and the whole screen is readable at arm's length from the counter.

---

## 7. Voice integration: options

| Option | Speech-to-text | Speech | Notes |
|---|---|---|---|
| **A. Wispr Flow + Sarvam** (hackathon partner) | Wispr Flow (REST or WebSocket; 16 kHz WAV; place customer names in `dictionary_context`) | Sarvam Bulbul | Needs Wispr access approval |
| **B. Sarvam only** | Saaras v3, `mode=codemix` for Hinglish | Bulbul v3 | One vendor, Indian languages |
| **C. Two-reading safety** (from the strongest similar project) | One recording sent **twice**: once for words, once for digits; we compare | — | The best guard against misheard amounts; doubles the cost of speech-to-text |
| **D. Phone's own** (no key, offline-capable) | Web Speech API, `hi-IN` | `speechSynthesis` Hindi voice | Works with no key; quality varies |
| **E. Simulated** | Scripted sentences | Pre-recorded audio | Tests, judges, demo |

**Recommendation:** D + E always on (so it starts with no keys), A or B when keys are set, and C's cross-check using our own word-to-number converter on whatever text comes back.

---

## 8. Messages to customers: SMS, WhatsApp, UPI

| Message | Text (Hindi) | Sent when |
|---|---|---|
| Entry receipt | "Gupta Kirana: aaj ₹340 udhaar, total baaki ₹1,240. Galti ho to bataiye." | After save, if the customer opted in |
| Payment receipt | "Gupta Kirana: ₹500 jama hua, dhanyavaad. Baaki ₹740." | After save, if opted in |
| Reminder | "Namaste Sharma ji, Gupta Kirana se. Aapka ₹1,240 baaki hai. Suvidha ho to UPI se de dijiye: [link]. Dhanyavaad 🙏" | Only when the shopkeeper asks, after "haan" |

- **Prototype channel:** a WhatsApp share link (`https://wa.me/91XXXXXXXXXX?text=…`) or `sms:` with the text pre-filled, opened on *his* phone. Free, no DLT, and it comes from his own number.
- **Later:** an SMS gateway with a DLT-registered "Service Implicit" template (consent implied by an existing customer relationship, recorded).
- **UPI link:** `upi://pay?pa=<shop VPA>&pn=<shop name>&am=<amount>&cu=INR&tn=Gupta%20Kirana%20baaki`, plus a QR with the same content.

---

## 9. Data model

```json
{
  "shop": { "id": "s1", "name": "Gupta Kirana", "owner": "Ramesh Gupta", "upi_vpa": "guptakirana@upi",
            "language": "hi", "large_amount_limit": 2000 },
  "customer": { "id": "c12", "name": "Sharma ji", "aliases": ["Sharma", "Sharma uncle"], "tag": "gali 4 wale",
                "phone": "+91…", "sms_consent": { "given": true, "at": "2026-11-20T10:02:00+05:30" },
                "balance": 1240, "oldest_unpaid_at": "2026-11-02" },
  "entry": { "id": "e507", "customer_id": "c12", "type": "credit | payment | opening | reversal",
             "amount": 340, "method": "cash | upi | null", "items": [{"name":"atta","qty":"2 kg","price":80}, {"name":"tel","price":260}],
             "spoken": "Sharma ji ko do kilo atta aur ek tel, 340 udhaar",
             "amount_readings": { "words": 340, "digits": 340, "agreed": true },
             "confirmed_by": "voice:haan", "confirmed_at": "…", "audio": "local://e507.webm",
             "balance_after": 1240, "reverses": null, "reversed_by": null,
             "notify": { "channel": "whatsapp", "status": "sent", "at": "…" } },
  "edit_log": [{ "entry_id": "e507", "action": "amount_corrected", "from": 430, "to": 340, "at": "…", "audio": "…" }]
}
```

---

## 10. Technical architecture
- **Python (FastAPI) server + an offline-first PWA** (plain JavaScript, no build step), one Docker service on port 8000, starts with **no `.env` and no keys**. Python also suits the number parser and its test suite.
- **The ledger lives on the phone** (IndexedDB, encrypted with a key from his PIN), and syncs to the server as a backup when online. *His data belongs to him.*
- The server only: proxies the voice APIs (keys stay on the server), serves the app, holds an encrypted backup.
- **Offline-first PWA:** a service worker caches the app; entries queue locally.
- Tests: the number parser (hundreds of spoken forms), intent and direction rules, the multi-entry split, the read-back texts, and that nothing saves without "haan".

---

## 11. Demo data
- **Shop:** "Gupta Kirana", Indore, owner Ramesh Gupta (Hindi).
- **12 customers**, including **two Sharma ji** ("gali 4 wale" and "medical wale"), Verma ji, Fatima didi, Ramu bhaiya (a daily-wage household), Patel uncle…
- **~60 entries over 6 weeks:** a few unpaid for more than 30 days, one corrected entry (430→340 in the edit log), one reversed entry.
- **Demo script (3 minutes):**
  1. "Sharma ji ko do kilo atta aur ek tel, 340 udhaar" → "Kaunse Sharma ji?" → "gali 4 wale" → read-back → "haan" → SMS.
  2. "Verma ji ne 500 diye UPI se".
  3. A misheard number: "sattar" → "70 ya 60?"
  4. "Sharma ji ka kitna baaki?"
  5. "Fatima didi ko yaad dilao" → UPI link.
  6. "Last wala galat tha".
  7. "Aaj ka hisaab".

---

## 12. Build plan
Hackathon rules: a public GitHub repo, `docker compose up`, no keys needed, our own code, a YouTube demo ≤3 minutes, a pitch deck PDF.

1. Number parser + intent/direction rules + tests
2. Conversation state machine (all commands, corrections, split entries)
3. Counter + Ledger screens ("bahi notebook" look, see §6)
4. Voice: browser + simulated; Sarvam/Wispr adapters when keys exist
5. Local encrypted ledger + offline + backup sync
6. WhatsApp/SMS share links + UPI link and QR
7. Settings with engine states, `.env.example`, README, `REAL_VS_SIMULATED.md`
8. Test with 2–3 real shopkeepers; record the video
---

## 13. Pilot metrics: how we measure them
| Target | Measured by |
|---|---|
| ≥70% of shops use it weekly after 8 weeks | Weekly active shops (on-device count, synced) |
| ≥80% of credit entries by voice | Voice vs typed entries + weekly paper spot audits |
| Median time to log < 10 s | From the first word to "saved" (logged per entry) |
| ≥98% of amounts correct | Weekly audit against the shopkeeper's own count; corrections in the edit log |
| Disputes down 50% | A weekly 1-question voice check-in with the shopkeeper |
| Credit unpaid >30 days down 25% | The ledger's overdue total, week by week |

---

## 14. Decisions needed from you
| # | Decision | Options | My suggestion |
|---|---|---|---|
| 1 | How to stand out from the many look-alike "voice khata" entries (see RESEARCH.md) | Trust features / hands-free / real shopkeeper testing | All three, led by the amount-safety system |
| 2 | Default way to start talking | Tap once / hands-free "Khata" / hold | Tap once, hands-free optional |
| 3 | Customer messages in the prototype | Via his phone (WhatsApp/SMS link) / SMS gateway | His phone |
| 4 | Keep audio as proof? | Yes on the phone, 180 days / no audio | Yes, encrypted on the phone |
| 5 | Theme | ✅ Decided: "bahi notebook" (cream ruled paper, ink borders, saffron stamp button); dark "night ledger" mode later | — |
