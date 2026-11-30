# Bolo Khata — Market, competition and rules

Research notes · 27 Nov 2026

---

## 1. Market size (for the pitch deck)

| Claim in the pitch | What sources say | Verdict |
|---|---|---|
| "1.3–1.4 crore kirana stores" | DPIIT / ONDC's DigiDukaan expansion (June 2026) puts India's general trade at **over 1.4 crore kirana stores**, contributing ~75–80% of FMCG sales ([Tribune](https://www.tribuneindia.com/news/business/india-prepares-for-digidukaan-expansion-to-digitise-1-4-crore-kirana-stores/), [Swarajya](https://swarajyamag.com/amp/story/business/dpiit-ondc-push-digidukaan-to-digitise-indias-14-crore-kirana-stores)). A Sattva report citing USDA 2021 gives **~1.27 crore** ([Sattva PDF](https://www.sattva.co.in/wp-content/uploads/2022/10/Unlocking-the-Potential-of-Kirana-Stores-with-ONDC.pdf)). Other estimates range from 1.2 to 2 crore ([CB Insights](https://www.cbinsights.com/research/kirana-store-india-retail)). | ✅ Supported. Say "about 1.3–1.4 crore" and cite DPIIT/ONDC. |
| "Only about 14 lakh are digitised" | I found **no source** for 14 lakh. Older figures say **~3%** were tech-enabled in 2018 ([Invest India](https://investindia.gov.in/team-india-blogs/modernization-kirana-stores-india)), and khata apps claim crores of "businesses" (unverified). | ⚠️ Unverified. Either find the source, or say "only a small share use a digital ledger for credit". |

**Why that matters to judges:** the deck is scored on text. Every number should have a source line.

---

## 2. Existing products (the direct competition)

| Product | What it does | Voice? | Gap Bolo Khata fills |
|---|---|---|---|
| **Khatabook** | The best-known digital udhaar ledger: customers, entries, reminders | Typing first. Some articles mention voice entry, but **I couldn't confirm it** from Khatabook itself | Typing a name and amount with a customer waiting |
| **OkCredit** | Udhaar ledger in 11 languages incl. Hindi/Hinglish; free; SMS/WhatsApp reminders ([okcredit.in](https://okcredit.in/en/)) | Not confirmed | Same: typing, no read-back, no audio proof |
| **Vyapar** | Billing + inventory + GST invoices | No | Built for billing, heavy for a one-person counter |
| **Kadai Book**, **Hisaab** and many others | Simple credit books, WhatsApp reminders, UPI links | Hisaab has a typed/voice quick entry ("Sunita 500 udhaar") | No conversation, no confirmation flow |
| **munshiG** (MicroSave, 2019) | An early **voice-enabled bookkeeping app for kirana stores** ([MicroSave](https://www.microsave.net/2019/07/12/munshig-digital-assistant-for-grocery-stores/)) | Yes | Shows the idea is old. What's new is reliable Indian-language speech AI, plus our trust design |

**What this means:** the ledger itself is a solved, crowded market. **Our edge is not "a khata app"**, it's:
1. **Hands-free, voice-only entry in about 3 seconds** at the counter.
2. **The amount-safety system:** two readings, confusable-number checks, read-back with the new total, a second confirmation for large amounts.
3. **Audio proof + edit log + customer SMS** to end month-end disputes.

---

## 3. Similar competitions and builds

| Event / project | What happened | Why it matters to us |
|---|---|---|
| **BolBharat – Gnani Voice AI Innovation Challenge, Track PS2: "Voice Khata for kirana stores"** | A whole hackathon problem statement on exactly this idea. Many GitHub entries in Nov 2026 (voice-khata, KiranaVoice, DukaanVoice…), on Gnani's Prisma (speech-to-text) and Timbre (speech) | **Judges in voice-AI circles have seen many "voice khata" builds this month.** We must stand out on trust, the confusable-number handling, the hands-free counter, and real shopkeeper testing. I couldn't find the official PS2 page or any winners. |
| [VyapaarSathi (Devfolio)](https://devfolio.co/projects/vyapar-saathi-c136) | Hindi-first voice agent for shops; voice udhaar + WhatsApp reminders | Same space |
| [DukaanVoice AI (dev.to)](https://dev.to/gautammax/dukaanvoice-ai-408h) | Local-first shop POS with udhaar | Same space |
| [UdhaarOS (dev.to)](https://dev.to/balabhadra520/udhaaros-hacktoberfest-week2-4hc8) | Open-source privacy-first credit ledger | Privacy angle |
| [AI Voice Khata (Pakistan)](https://github.com/tashfeen786/AI_voice_khata) | WhatsApp voice notes in Roman Urdu → ledger | Proves the WhatsApp voice-note channel |

**No published winners found** for a voice-khata contest. Treat it as a crowded idea, where execution and trust decide.

---

## 4. Rules and standards that apply

### 4.1 UPI payment link (for reminders)
- Format from NPCI's UPI Linking Specification: `upi://pay?pa=<VPA>&pn=<payee name>&am=<amount>&cu=INR&tn=<note>` ([NPCI spec copy](https://www.labnol.org/files/linking.pdf), [Google Pay India docs](https://developers.google.com/pay/india/api/android/in-app-payments)).
- `pa` (the shopkeeper's UPI ID) is mandatory; `pn` is mandatory in the spec; `am`, `cu` and `tn` are optional.
- UPI apps implement it unevenly ([Medium](https://medium.com/@thinksantosh/upi-deep-linking-specification-app-developers-mustnt-expect-consistency-of-implementation-across-90b919e077cb)), and links usually only open on a phone with a UPI app. **So also show a QR code** with the same content, and the plain UPI ID as text.
- We **never handle money**; the link opens the customer's own UPI app.

### 4.2 SMS in India (TRAI DLT)
- Business SMS needs **DLT registration**: entity, sender ID ("header") and **every message template**, in one of these categories: Transactional (banks/OTP only), **Service Implicit** (messages from an existing customer relationship), Service Explicit (needs recorded consent), Promotional ([TRAI](https://trai.gov.in/advice-to-senders), [Plivo](https://plivo.com/docs/messaging/concepts/dlt-registration-process), [Infobip](https://www.infobip.com/docs/essentials/asia-registration/dlt-templates)).
- Entry receipts and reminders fit **Service Implicit**, with the shop name and amounts as variables. Registration takes time and money.
- **Prototype choice:** send from **the shopkeeper's own phone** (a WhatsApp share link or an `sms:` link with the text filled in). No DLT needed, no cost, and the message comes from a number the customer knows.

### 4.3 Privacy (DPDP Act 2023)
- Customer names, phone numbers and debts are personal data. The **shopkeeper decides** what's recorded (he's the "data fiduciary"); Bolo Khata **processes it for him**.
- Collect the customer's **consent before sending SMS**, and record when it was given.
- Data stays **on the shopkeeper's phone, encrypted**; the server backup is encrypted too. Offer export and full deletion.
- Voice recordings: kept for a fixed time (proposed 180 days), on the phone, deletable.

### 4.4 Not a lender (RBI)
- **RBI (Digital Lending) Directions, 2025** (8 May 2025) apply to banks, NBFCs and their lending service providers' apps ([RBI](https://www.rbi.org.in/scripts/BS_ViewMasDirections.aspx?id=12848)).
- A shopkeeper's own trade credit (udhaar) recorded in a ledger is **not digital lending by us**. To stay clearly outside these rules: **no interest, no loans, no credit scores, no lender tie-ups in the prototype.**
- Later (finale or after): the clean ledger could help the shopkeeper show his business history for **his own** loan applications. That needs a regulated partner, and is out of scope for now.

---

## 5. Spoken numbers in Indian languages (the hardest technical part)
- Speech engines often write Hindi numbers as **words** ("तीन सौ चालीस", "teen sau chaalis") rather than digits, and spellings vary (पाँच/पांच/पाच; सत्तर/सतर) ([dev.to](https://dev.to/tushar9802/whisper-transcribes-spoken-hindi-numbers-as-words-not-digits-so-i-made-a-library-to-convert-them-3m95), [hindi-normalize](https://github.com/Tushar-9802/hindi-normalize)).
- **Adjacent numbers must not be added up:** "do teen din" = "2–3 days", not 5.
- Research recommends **rule-based "inverse text normalization"** (words → digits) built on a small table of units, teens, tens and multipliers ([arXiv 2203.16825](https://export.arxiv.org/pdf/2203.16825)).
- Shop-specific forms we must handle: **dedh** (1.5×), **dhai** (2.5×), **saade** (+½), **paune** (−¼), **sawa** (+¼). For example: dedh sau 150, dhai hazaar 2,500, saade teen sau 350, paune do sau 175, sawa sau 125.
- **Confusable pairs** to always double-confirm: saath/sattar (60/70), satrah/sattar (17/70), chaudah/chaalis (14/40), terah/tees (13/30), and English fifteen/fifty, thirteen/thirty.

---

## 6. Sources
- Market: [Tribune (DigiDukaan)](https://www.tribuneindia.com/news/business/india-prepares-for-digidukaan-expansion-to-digitise-1-4-crore-kirana-stores/), [Sattva report](https://www.sattva.co.in/wp-content/uploads/2022/10/Unlocking-the-Potential-of-Kirana-Stores-with-ONDC.pdf), [Invest India](https://investindia.gov.in/team-india-blogs/modernization-kirana-stores-india), [CB Insights](https://www.cbinsights.com/research/kirana-store-india-retail), [The Ken](https://the-ken.com/story/keys-to-the-kirana-store/?searchTerm=jumbotail)
- Competitors: [OkCredit](https://okcredit.in/en/), [Khatabook vs OkCredit (Techjockey)](https://www.techjockey.com/compare/khatabook-vs-okcredit), [2026 comparison article](https://thekedarai.pages.dev/articles/digital-billing-for-kirana-khatabook-vyapar-okcredit/), [MicroSave munshiG](https://www.microsave.net/2019/07/12/munshig-digital-assistant-for-grocery-stores/)
- Rules: [NPCI UPI linking spec (copy)](https://www.labnol.org/files/linking.pdf), [TRAI advice to senders](https://trai.gov.in/advice-to-senders), [RBI Digital Lending Directions 2025](https://www.rbi.org.in/scripts/BS_ViewMasDirections.aspx?id=12848)
