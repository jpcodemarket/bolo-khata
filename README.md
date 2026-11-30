# बोलो खाता · Bolo Khata

**"Speak the ledger."** A voice-first udhaar (credit) khata for kirana shops.

The shopkeeper says *"Sharma ji ko do kilo atta aur ek tel, 340 udhaar"* while weighing atta. Bolo Khata asks *"Kaunse Sharma ji? Gali 4 wale ya medical wale?"*, reads the entry back with the new total, and writes it only after he says **"haan"**. The voice is kept as proof, and the customer can get a receipt on WhatsApp from the shopkeeper's own phone.

> **Status:** working prototype for *Build for Bharat* (Round 2, Nov 2026). Runs with **no keys and no `.env`**. Pilot plan: 50 shops in Indore, in Hindi and English.

---

## Try it in one minute

```bash
docker compose up --build
```

Open **http://localhost:8000**. The home page comes first: **शुरू करें / Get started** leads to the mobile number and PIN; **या पहले डेमो दुकान देखिए** opens the demo shop, *Gupta Kirana, Indore*, with 12 customers and six weeks of entries, with no number and no PIN.

- **Get started → your own khata:** the home page's **शुरू करें** button asks for the **mobile number** (step 1), then the **4-digit PIN** (step 2): a known number enters its PIN, a new number creates one and gets an empty khata of its own, then a short shop setup. Each shop's ledger and voice recordings are kept apart: one shop's login can never open another's. The demo shop stays one tap away on both screens.

- **With a mic:** tap the 🎤 at the end of the bar at the bottom and speak (Chrome or Edge; on `localhost` no https is needed). It listens right there: the 🎤 turns red, your words appear in the bar, tap it again to stop. The reply screen opens only once there are words. Or type in the same bar.
- **Six languages:** हिन्दी, English, मराठी, ગુજરાતી, বাংলা and ಕನ್ನಡ, from the 🌐 picker at the top of every page (landing page, login and app). It changes everything: labels, customer names in that script (*शर्मा जी*, *શર્મા જી*, *শর্মা জী*, *ಶರ್ಮಾ ಜೀ*), dates, item names, the assistant's questions and voice, the listening language, amounts in words (*ત્રણસો ચાલીસ*, *তিনশো চল্লিশ*, *ಮುನ್ನೂರ ನಲವತ್ತು*), receipts, reminders and the demo sentences. Each language has its own number words and shop words (*उधार/जमा*, *ઉધાર/જમા*, *ধার/জমা*, *ಸಾಲ/ಜಮಾ*), including grammar that differs from Hindi: Gujarati *ને* means "to", the opposite of Hindi *ने*. The words a customer said are kept as they were heard.
- **One tap, or none:** tapping the bar's 🎤 starts listening at once; the turn ends about 0.8 s after the last word, the words go to the server straight away and the voice recording uploads in the background. With **हैंड्स-फ़्री** on, no tap at all: just speak.
- **One line at the bottom: type or speak.** The Counter and every conversation screen end in the same bar: a text box and one round button, which is the mic while the box is empty and turns into send once something is typed. Tapping into the box stops the mic. After the app asks a question, the question and its buttons stay on screen while it listens, so you can answer by voice, by tap or by typing.
- **Without a mic:** open **"आज़माइए: डेमो वाक्य"** under the counter and tap a sentence, as if you had said it. You can also type in the box at the bottom of every conversation screen.

Without Docker (Python 3.11 or newer):

```bash
pip install -r requirements.txt
python -m uvicorn khata.main:create_app --factory --port 8000
```

---

## Every kind of entry, and the day it happened

A paper bahi has two sides: **लेना** (they owe you) and **देना** (you owe them). Bolo Khata keeps one balance per person, customer or supplier, and seven kinds of entry move it:

| Said | Kind | Balance |
|---|---|---|
| "शर्मा जी को 340 उधार" | उधार दिया (goods on credit) | they owe you more |
| "वर्मा जी को 2000 नकद उधार दिए" | नकद उधार दिया (cash loan given) | they owe you more |
| "वर्मा जी ने 500 दिए" | पैसे मिले (they paid you) | they owe you less |
| "वर्मा जी ने उधार लौटाया 1000" | उधार वापस मिला (your loan came back) | they owe you less |
| "गुप्ता होलसेल से 5000 उधार लिया" | उधार लिया (you took a loan or goods) | you owe them more |
| "मैंने गुप्ता होलसेल को 3000 का पेमेंट किया" | पैसे दिए (you paid them) | you owe them less |
| "मैंने गुप्ता होलसेल का उधार लौटाया" | उधार लौटाया (you returned their loan) | you owe them less |

When the kind isn't clear ("वर्मा जी 500"), the app asks with all seven as buttons, in two columns: *you gave* and *you got*. If the words said which way the money went ("I have given 1000", "मिले"), only that side is offered, with *show all* in case. A plain "मैंने … दिए" / "I gave" is asked, not assumed: it could be udhaar, a loan or a payment. A day can be said too: "कल का", "परसों", "3 दिन पहले", "15 तारीख को", "15 November"; no day means today. The read-back says the day ("गोपाल जी, 28 नवंबर, ₹200 उधार…"), the entry is saved on that day, and the receipt carries it. What the shop owes shows in blue as **देना** in the khata book, on the customer page and on the Counter.

## Sarvam AI: listening, speaking and understanding (one optional key)

Put `SARVAM_API_KEY` in `.env` (see `.env.example`) and restart. Settings then shows three engines on:

| Job | Sarvam model | What it adds | Without the key |
|---|---|---|---|
| Listening | `saaras:v4` (code-mix for Hinglish) | Better Indian-language speech; the shop's customer names are sent as key terms so they come back spelled right | The phone's own recogniser |
| Speaking | `bulbul:v3` (voice `SARVAM_SPEAKER`, default *shubh*) | A natural voice in all six languages | The phone's own voice |
| Understanding | `sarvam-105b-conversations`, JSON schema | Reads messy or long sentences when the rules are unsure: who, which kind, the day, the due date, the description | Rules only, which already cover the demo |

The LLM never decides money on its own: an amount it returns is used only if that number was really said, the read-back still says it in words and digits, and nothing is saved without "haan". A read-back it helped with carries a ✨ **AI** tag. If Sarvam is slow (6 s) or down, the rules' answer stands.

## The Counter asks first, and remembers what was promised

- **The question box.** Every time the Counter opens, a box at the top greets the shopkeeper in his language and asks: *"नमस्ते! आपका ₹8,705 लेना है, ₹160 देना है. आज कुछ उधार या जमा लिखना है?"* It speaks once the phone allows sound (after the first tap; 🔊 repeats it). Two buttons answer it: **🎤 बोलकर बताइए** and **⌨ लिखकर**.
- **Udhaar and loans ask when they come back.** Udhaar given, a cash loan given or a loan taken asks *"कब तक लौटाएंगे?"* ("1 महीने में", "15 तारीख तक", or a button: 1 week, 15 days, 1 month, 3 months, don't know).
- **Descriptions are kept.** *"शर्मा जी को 500 उधार, शादी के लिए"* saves "शादी के लिए" with the entry; it is read back and shown in every list. If the description promises something later, the app sets a reminder: *"बाकी अगले हफ़्ते देंगे"* on its own, or, with no time in it (*"सैलरी आने पर देगा"*), it asks *"कब तक?"* first.
- **Reminders start at two-thirds of the time** (a 1-month loan from day 20) and show in the question box until what came back after it covers it: *"वर्मा जी को ₹1,000 5 दिसंबर तक लौटाने हैं · 5 दिन बाकी"*, late ones in red.
- **Every transaction, on its own page.** The Counter shows only the last 5; **लेन-देन** (the middle tab, or *सभी देखें*) lists all of them by day (*आज, कल, 28 नव॰*), 40 at a time, filtered by kind. Every row says its day as well as its time.
- **A name alone starts an entry**: *"Arnold"* asks whether he is a new customer, then the amount and the kind; when the app asks *"किसका?"*, a new name works too. When a sentence isn't understood, the reply shows how to say it.
- **Whole sentences, not labels**: *"You gave Arnold ₹1,000 on udhaar, to be returned by 30 Dec. Arnold now owes you ₹1,000. Is this right?"* English never says "credit", which many read as money already received (`khata/sentences.py`).
- **Days left**: the Ledger counts down to each return date (30 days left, 29, … today, 2 days late). Once the date passes, the customer moves from **On time** to the **Overdue** tab. With no date, a balance is overdue after 30 days. A repayment closes the nearest date first.
- **Several entries at once** still work with all of this: *"गोपाल जी 340 उधार, कल वर्मा जी ने 500 दिए, जोशी जी को 1000 नकद उधार दिए"* gives three read-backs, the second dated yesterday, the third asking when the loan comes back.
- **Signs out after 3 minutes without use.** A shop phone lies on the counter; after three quiet minutes the app logs out and goes to the home page, which says why. Closing the tab or the phone sleeping counts too; a half-finished entry is dropped, never saved. Opening the app again always starts logged out; only a refresh of the same tab stays in.

## A day at the counter

| He says | Bolo Khata | Screen |
|---|---|---|
| "Sharma ji ko do kilo atta aur ek tel, 340 udhaar" | "Kaunse Sharma ji? Gali 4 wale ya medical wale?" | Two big cards with each one's balance and last entry |
| "Gali 4 wale" | "Sharma ji, ₹340 udhaar. Kul baaki ₹1,275. Theek hai?" | **Read-back:** ₹340 in large digits, *तीन सौ चालीस* in words, then **3 · 4 · 0** one digit at a time, the items, and *₹935 + ₹340 = ₹1,275* |
| "Haan" | "Likh diya. Sharma ji ko parchi bhejun?" | A green **लिख दिया** stamp, the receipt text, WhatsApp / SMS buttons, and **Undo · 10 s** |
| "Verma ji ne 500 diye UPI se" | "Verma ji, ₹500 jama…" | *ne* means he paid (jama); *ko* means credit (udhaar) |
| "Patel uncle ko sattar udhaar" | "Sattar ya saath?" | **70** or **60**, the two numbers people mishear most |
| "Nahi, 430" (at a read-back) | reads back again with ₹430 | Only the amount changes. The correction is kept in the entry's history |
| "Sharma ji 340, Verma ji ne sattar diye" | "2 entry suni…" | Each entry gets its own read-back and its own "haan" |
| "Medical wale Sharma ji ka kitna baaki?" | "₹2,190 baaki, sabse purana 16 October ka" | Balance, oldest unpaid date, last 3 entries, **Yaad dilao** |
| "Fatima didi ko yaad dilao" | "Yaad dilaun? ₹400 baaki, UPI link ke saath. Bhej doon?" | The polite message, a UPI link and a **UPI QR for the exact amount** |
| "Last wala galat tha" | "Patel uncle ka ₹60 udhaar hata doon?" | Undo adds a *reversing* entry; the original stays, struck through |
| "Aaj ka hisaab" | "Aaj ₹380 udhaar diya, ₹100 jama hua…" | Today's credit and payments, total due, and who is unpaid for 30+ days |
| "Joshi ji ka purana 2000 baaki hai" | read-back as *purana baaki* | Moving the paper register over, one customer at a time |
| "Suresh ne 1000 diya" (unknown name) | "Naya grahak: Suresh? Phone number boliye, ya skip." | Then asks consent for WhatsApp receipts |
| "Ruko" / "baad mein" | "Rakh liya." | The half-said entry waits on the counter as **अधूरा · पूरा करें** |

Every step works by voice, and every step can also be tapped. After three misunderstood answers it hands over to typing and buttons.

---

## Why a wrong amount is hard to miss

A wrong amount is the one failure that kills trust in a khata. Six checks stand between a misheard number and the ledger:

1. **Our own number reader, not an AI model.** It understands *teen sau chaalis*, *तीन सौ चालीस*, *340*, *₹1,240*, *three forty*, *dedh sau* (150), *dhai hazaar* (2,500), *saade teen sau* (350), *paune do sau* (175), *sawa sau* (125), and glued words like *दोसो पचास* (250). It never adds up neighbours: *"do teen din"* is 2–3 days, not 5.
2. **Two readings.** The browser's recogniser returns up to three guesses. If the second guess has a different amount (340 vs 430), it asks "340 ya 430?" instead of picking one.
3. **Sounds-alike numbers are always asked:** *sattar/saath* (70/60), *satrah/sattar* (17/70), and English *fifteen/fifty*, *thirteen/thirty* and the rest of the teens and tens.
4. **The read-back always says the new total.** "Kul baaki ₹1,275" sounds wrong to a shopkeeper who knows his customers, even when ₹340 sounded right. The amount is also shown digit by digit.
5. **A second "pakka?" for large amounts:** above ₹2,000 (a setting), or more than 3× that customer's usual credit.
6. **Nothing is saved without "haan".** Silence, "hmm" or noise saves nothing. Afterwards, the voice, the words heard, the edit history and the customer's receipt make any mistake visible the same day.

Quantities are never read as amounts: *"2 kilo atta, 340 udhaar"* is ₹340, not ₹2. If the item prices don't add up to the amount said, it asks which is right.

---

## Running it

### On a phone (https)

Phones allow the microphone only on https pages. On the computer:

```bash
./scripts/https.sh
```

It prints an address like `https://192.168.1.5:8443`. Open it on a phone on the same Wi-Fi, tap **Advanced → Proceed** once (the certificate was made on your computer), and allow the microphone. The certificate is kept in `runtime/certs/` and never committed. If the phone can't connect, allow port 8443 in the computer's firewall.

### On Render

New Web Service from this repository, Docker, free plan, health check `/healthz`, and
`FORWARDED_ALLOW_IPS=*` (or use `render.yaml` as a Blueprint). The free plan has no disk, so entries are
lost on every restart; mount a disk at `/app/runtime` to keep them.

### Settings (all optional)

Copy `.env.example` to `.env`, or set these in the environment. Docker Compose passes them through.

| Setting | What it does | Without it |
|---|---|---|
| `WISPR_API_KEY` | Wispr Flow listens (16 kHz WAV, with the customer names as dictionary context so it spells "Fatima didi" right). Access needs approval from Wispr. | — |
| `SARVAM_API_KEY` | Sarvam listens (`saaras:v3`, code-mix Hinglish) and speaks (`bulbul:v3`) | — |
| `SARVAM_SPEAKER` | Sarvam voice name | Sarvam's default |
| `DEMO_DATA` | `off` starts with an empty ledger | the demo shop |
| `AUDIO_KEEP_DAYS` | Days each entry's voice is kept | 180 |
| `DATA_DIR` | Where the ledger and audio live | `./runtime` (a Docker volume) |

**Voice engines in order:** Wispr Flow → Sarvam → the phone's own recogniser (needs no key and no server call). If a cloud service fails, the next one takes over. **Speaking:** Sarvam if set, otherwise the phone's own Hindi or English voice. Keys stay on the server. The Settings screen shows each engine as **चालू** or **key not set**.

The shop's name, UPI ID, language and large-amount limit are set on the first-run screen (or Settings) and stored in the ledger, not in `.env`.

---

## How it's built

```
 phone (PWA, plain JS, no build step)                 server (Python · FastAPI · SQLite)
 ┌──────────────────────────────────┐   text +        ┌───────────────────────────────────────────┐
 │ mic → browser recogniser         │   2nd guess     │ text.py     Devanagari → Latin, folding    │
 │   (or record WAV → /api/stt) ────┼──────────────▶  │ numbers.py  spoken numbers, sounds-alikes  │
 │ recorder → /api/audio (proof)    │   + audio id    │ nlu.py      intent · ne/ko · amount · items│
 │                                  │                 │ names.py    which customer (fuzzy, tags)   │
 │ screens: which · read-back ·     │  ◀──────────────┤ dialog.py   ask only what's missing → haan │
 │   choice · saved · reminder ·    │  screen + data  │ commands.py balance · reminder · undo · day│
 │   balance · summary              │  + what to say  │ ledger.py   entries, reversals, edit log   │
 │ phone voice / Sarvam speaks      │                 │ messages.py WhatsApp / SMS / UPI link + QR │
 └──────────────────────────────────┘                 └───────────────────────────────────────────┘
```

**The code owns the flow; rules understand first, and Sarvam's LLM helps.** Shop talk is a small, closed vocabulary, so fast, free, testable rules read every sentence. With a Sarvam key, the LLM (`sarvam-105b-conversations`) is asked only when the rules are unsure (who, which kind, the day, a description, or a long sentence) and fills only those gaps. A language model can invent a digit, so it can never add an amount that was not said, and the read-back and "haan" still decide. The server keeps one conversation per counter session and replies with the screen to show, its data, and the sentence to speak.

```
khata/                 the server (Python)
  main.py                app start-up, static files, security headers
  config.py              settings from the environment (all optional)
  accounts.py            log in with phone + PIN; one SQLite ledger and audio folder per shop
  langs.py               the six languages; moving names between Indic scripts
  text.py                any Indic script → Latin, spelling folding, honorifics
  numbers.py             spoken numbers in each language, Hinglish and English; sounds-alike words
  words.py               shop words per language: yes/no, udhaar/jama, to/by markers, commands, items
  nlu.py                 intent, udhaar or jama, amount vs quantity, items, cash or UPI
  names.py               customer matching: honorifics, spellings, "gali 4 wale"
  dialog.py              the conversation state machine for an entry
  commands.py            new customer, receipts, balance, reminder, undo, daily summary
  views.py               what each screen needs
  say.py                 every sentence the app says, in Hindi and English; amounts in words
  say_langs.py           the same sentences in Marathi, Gujarati, Bengali and Kannada
  ledger.py              SQLite: shop, customers, entries, reversals, edit log
  messages.py            receipts and reminders: WhatsApp, SMS and UPI links, QR code
  speech.py              Sarvam saaras:v4 listening (customer names as key terms), bulbul:v3 speaking; Wispr Flow
  llm.py                 Sarvam's LLM (JSON schema): helps the rules when unsure, never adds money
  seed.py                the demo shop
  routes/                the API: auth · counter · khata_book · shop · voice
web/                   the phone app (plain JS modules, no build)
  landing.html (/)  index.html (/app)  css/app.css  css/landing.css  sw.js (offline shell)  manifest.webmanifest
  js/main.js             start-up, Counter and Khata book tabs, drafts
  js/talk.js             the conversation loop: listen → send → show → speak → listen
  js/screens.js          one render function per conversation screen
  js/voice.js            listening (fast end-of-speech), hands-free VAD, recorder, WAV for cloud speech, speaking
  js/customer.js         one customer's page, with ▶ for each entry's voice
  js/settings.js         first-run setup and settings, account and log out
  js/login.js            log in, create a khata, the one-tap demo shop
  js/i18n.js             language picker; loads js/lang/<code>.js (labels, item names, demo sentences)
  js/landing.js          the landing page in the chosen language (texts in js/landing-text.js)
tests/                 275 tests (pytest), no network, no keys
scripts/https.sh       https for testing on a phone
docs/                  plan, research, technical notes, architecture, submission checklist
design/                the 12 screen designs and the flow diagram (PNG + source)
```

Every code file starts with a comment saying what it does and why, and none is longer than 400 lines. More detail: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

### API

| Method and path | What it does |
|---|---|
| `GET /` · `GET /app` | The landing page · the app |
| `POST /api/auth/check` `{ phone }` | Get started, step 1: is this number a shop already? (then enter PIN, else create one) |
| `POST /api/auth/login` · `/signup` `{ phone, pin, lang? }` | Log in or create a shop; sets an HttpOnly session cookie |
| `POST /api/auth/demo` · `/logout` · `GET /api/auth/me` | The demo shop, log out, who is logged in. Every other `/api/` call needs a login (401 otherwise) |
| `GET /api/config` | Shop, live voice engines, customer names |
| `POST /api/session` | Start a conversation `{ lang }` |
| `POST /api/session/{id}/turn` | One turn `{ text, alternatives?, audio_id?, choice? }` → `{ say, screen, expect, data, batch?, action? }` |
| `GET /api/today` | Today's credit, payments, total due, last 5 entries |
| `GET /api/customers?sort=due\|oldest\|az&q=` | The Khata book |
| `GET /api/customers/{id}` | One customer: entries, edit log, oldest unpaid date |
| `GET /api/customers/{id}/reminder` · `/statement` | Reminder text with UPI link and QR; plain-text statement |
| `PATCH /api/customers/{id}` | Phone, tag, consent |
| `POST /api/entries/{id}/reverse` | Undo (a reversing entry, never a delete) |
| `POST /api/audio` · `GET /api/audio/{id}` | Store and play an entry's voice |
| `POST /api/stt` · `POST /api/tts` | Cloud listening and speaking (503 "key not set" without keys) |
| `POST /api/shop` | Shop name, UPI ID, language, large-amount limit |
| `GET /api/export.csv` · `POST /api/data/wipe` · `POST /api/demo/reset` | Export, delete everything, restore the demo shop |
| `GET /api/docs` | Interactive API docs |

---

## Tests

```bash
pip install pytest
python -m pytest -q
```

275 tests, offline and without keys:

- **Numbers:** 25 spoken forms in three scripts, the shop fractions, glued words, "never add neighbours", sounds-alike words, amounts in Hindi and English words, Indian digit grouping.
- **Understanding:** every mistake we found in other voice-khata builds while researching (docs/TECH_NOTES.md §10.4): *"Suresh ne 1000 diya"* is a payment; *"2 kilo atta, 340"* is ₹340; no amount means ask; no direction means ask.
- **Conversation:** nothing saves without "haan"; "which Sharma ji"; corrections change one field and are logged; large amounts ask twice; new customers with spoken phone numbers and consent; several entries in one breath; undo is a reversal; three misses hand over to typing.
- **API:** starts without keys, serves the page, full entry over HTTP, audio proof, "key not set", input checks, export and wipe.
- **Languages:** spoken numbers in all six languages and every script's digits; each language's amount-in-words reads back as the same number; every sentence exists in every language; a whole entry by voice, payments and commands in each language.
- **Log in:** every khata call needs a login; sign-up gives an empty khata; two shops can't see each other's customers, conversations or recordings; five wrong PINs lock; PINs are stored only as hashes.

---

## Privacy, money and the rules

- **The shopkeeper's data is his.** Export to CSV or delete everything from Settings. Voice recordings are kept for 180 days (a setting) and then deleted automatically. Phone numbers are masked on screen.
- **Customers say yes first.** Receipts and reminders are offered only for customers whose consent is recorded, with its date (India's DPDP Act 2023).
- **Messages go from his own phone** as WhatsApp or SMS links with the text filled in, so there is no SMS gateway, no DLT registration and no cost, and the customer sees a number they know. Reminders are never automatic: he says "yaad dilao" and then "haan".
- **We never touch money.** The UPI link (`upi://pay?pa=…&am=…`, NPCI's linking format) and the QR open the customer's own UPI app.
- **Not lending.** Bolo Khata records the shopkeeper's own trade credit: no interest, no loans, no credit scores (so RBI's Digital Lending Directions don't apply).

---

## Honest limits

- **The ledger lives on the server** (one SQLite file per shop in a Docker volume), not yet encrypted on the phone as planned in docs/PLAN.md §10.
- **Log in is phone + PIN, not OTP.** An OTP needs an SMS gateway and keys, which the app must run without. PINs are scrypt hashes and five wrong tries lock the number for 10 minutes; a 4-digit PIN is still a small secret, so OTP or device binding should come before real money decisions rest on it. "Forgot PIN" isn't built yet.
- **Offline:** the app opens without a network and keeps what was said as a draft (**अधूरा**), but understanding needs the server, so the draft is finished when the network is back. Nothing touches a balance until it is read back and confirmed.
- **Voice quality depends on the engine.** The phone's own recogniser varies by phone and noise; Sarvam handles Hinglish better. The Wispr Flow API needs approval and hasn't been tested with a real key.
- **Recording and recognising at once** works in desktop Chrome; on phones where the two fight over the mic, the app keeps recognising and skips the recording.
- **UPI links in WhatsApp text** are not clickable in every app, so the QR and the plain UPI ID are shown too.
- **Languages:** six of India's 22 scheduled languages. The Marathi, Gujarati, Bengali and Kannada words and sentences were written for this prototype and tested by rule, not yet by native-speaking shopkeepers; each file says so. Names are shown in each script by letter mapping, so a Hindi name in Bengali can read slightly off (*মেডিকল* for *মেডিকেল*). Adding a language: a row in `khata/langs.py`, its words in `numbers.py`, `words.py` and `say_langs.py`, and `web/js/lang/<code>.js`.
- **Hands-free** (the green switch on the Counter) keeps the mic open with a voice-activity detector that learns the shop's background noise; only real speech counts, and sentences that aren't a khata command are ignored silently. It is off by default, runs only on the Counter, and pauses while a conversation is on. On phones where the recogniser and the recorder can't share the mic, it keeps recognising and skips the recording.

---

## Research and design

| Where | What |
|---|---|
| [docs/PLAN.md](docs/PLAN.md) | Spec analysis, the amount-safety system, conversation engine, screens, data model, pilot metrics |
| [docs/RESEARCH.md](docs/RESEARCH.md) | Market size, existing khata apps, UPI / SMS (DLT) / DPDP / RBI rules, spoken-number research |
| [docs/TECH_NOTES.md](docs/TECH_NOTES.md) | What similar voice-khata projects built and got wrong, and the test cases that came out of it |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | How a sentence becomes an entry, module by module |
| [docs/SUBMISSION_CHECKLIST.md](docs/SUBMISSION_CHECKLIST.md) | What's left for the submission |
| [design/png/](design/png/) | All 12 screens and the entry flow, as images |
| [deck/](deck/) | The pitch deck (PPTX and PDF) |

Design canvas: [Bolo Khata app design](https://claude.ai/artifact/2jnWoB1Hu7QF7ttNzEHDB2). Fonts: Baloo 2 and Hind (Google Fonts, SIL Open Font License). QR codes: [segno](https://github.com/heuer/segno) (BSD).

Code licence: MIT. Add a `LICENSE` file before publishing.
