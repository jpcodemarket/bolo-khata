# Bolo Khata — What similar projects built, and what we take

Research notes · 27 Nov 2026

**What I did:** searched GitHub (dozens of related repos turned up, most from November 2026), cloned the 4 most relevant into a scratch folder, and read their code (section 10 has the code-level findings). I didn't install or run anything.

**The rule stays the same:** the hackathon needs **our own code**. We take API facts, design patterns and ideas, never copied code. **Voice Khata, VoiceKhata, AI Voice Khata and DukaanVoice have no licence** (checked 27 Nov), so legally we can't reuse their code anyway. Only hindi-normalize is MIT licensed.

---

## 1. Quick comparison

| Project | Built with | Input | Amount safety | Works without keys? | Most useful idea |
|---|---|---|---|---|---|
| **[Voice Khata](https://github.com/manojkumarv2508-cmyk/voice-khata)** (Gnani challenge, PS2) | Node proxy + plain JS PWA, Gnani Prisma STT + Timbre TTS over WebSocket | Tap or hands-free "Khata…" | ✅ **Two speech-to-text streams compared** (words vs digits) | ❌ Voice needs `GNANI_API_KEY` | Two readings of every amount; rules instead of an LLM |
| **[VoiceKhata](https://github.com/134shubhamyadav/VoiceKhata)** | Next.js, Express, Firebase, **Llama 3.1 8B on Groq** (the code calls it "Gemini"), Web Speech API | Tap mic | ⚠️ A form to confirm; parser bugs (§10.1) | ✅ Rule fallback parser | Hindi/Marathi suffix stripping (रमेशने → रमेश) |
| **[AI Voice Khata](https://github.com/tashfeen786/AI_voice_khata)** (Pakistan) | FastAPI, WhatsApp Business API, Whisper-small (local), Llama 3.1 8B on Groq, Supabase, React | **WhatsApp voice note** | ❌ Saves before confirming (§10.2) | ❌ | The WhatsApp channel; PDF invoices |
| **[DukaanVoice](https://github.com/sadiyasyed28/DukaanVoice)** | Next.js, MCP server, Zod, SQLite, ElevenLabs | Voice or text | ✅ **Preview + explicit approval for every write**; the AI never writes to the database | Demo data | "The model plans, the server validates and executes" |
| **[Hisaab](https://github.com/karwasanjay007/hisaab-docs)** (docs only) | Plain HTML/CSS/JS, localStorage, no server | Typing + quick voice | — | ✅ | 13 languages, a UPI QR for the exact balance, a printable statement |
| **[hindi-normalize](https://github.com/Tushar-9802/hindi-normalize)** | Python library, MIT | — | — | ✅ | Hindi number words → digits, without adding up "do teen din" |
| **Bolo Khata (us)** | Python (FastAPI) + offline-first PWA; Wispr / Sarvam / browser / simulated | Tap once, hands-free, or hold | ✅ **6 layers** (PLAN.md §3) | ✅ **Must** | — |

---

## 2. Voice Khata (Gnani challenge): the strongest one, explained

**What it is:** a voice ledger built for the **BolBharat – Gnani Voice AI Innovation Challenge, track PS2 "Voice Khata for kirana stores"**. It's very close to our idea, so study it carefully and do better.

### How it works
```
Mic → AudioWorklet (16 kHz PCM, 32 ms frames) → WebSocket → Node proxy (holds the API key)
   → the same audio goes to TWO Gnani Prisma sessions:
        1. "transliterate": every language in Latin letters ("teen sau chaalis")
        2. "transcribe": digits ("340")
   → rule-based parser (numbers · names · direction · dates)
   → dialog manager: which customer? · corrections · amount cross-check
   → encrypted ledger in the browser (AES-GCM, key from the PIN via PBKDF2)
   → reply text → Timbre TTS (streamed, first audio in ~0.2–0.4 s)
```

### The clever parts
1. **Two readings of the amount.** If the words stream says 340 and the digits stream says 430, it asks "340 ya 430?" instead of guessing.
2. **Rules, not an LLM:** *"An LLM can invent a digit."* Shop talk is a small, closed vocabulary, so a fixed parser is faster, free, checkable, and never makes up an amount.
3. **A phonetic normaliser** (`nk()`): lowercase, drop accents, fold "aa→a, ee→i, oo→u, w→v", remove double letters. So *chaalis = chalis = chaaliss*.
4. **A number table** in Hindi, English, Tamil and Kannada, including *dedh, dhai, sawa, saade, paune*, and multipliers *sau / hazaar / lakh / crore*.
5. **The direction rule:** "ne … diya" = payment received; "ko … diya" = credit given.
6. **Names:** matches with an edit distance of 1 ("Sharmaa" ≈ "Sharma"); if two customers fit, asks "Ramesh Kumar or Ramesh Sharma?".
7. **Large-amount check** before saving, and **several entries in one sentence**, each handled in turn.
8. **Barge-in:** speaking over the app stops its voice.
9. **Privacy:** the ledger is encrypted on the phone; **transcripts are never stored**.

### Weak points (our chance)
- **Without `GNANI_API_KEY`, voice doesn't work at all.** It only prints a warning. That fails "starts without keys".
- **No audio proof:** it deliberately doesn't store transcripts or audio. Our pitch says the **voice recording is proof** for disputes. A clear difference, as long as we handle privacy properly.
- **No customer SMS/receipt** after each entry (only reminders). Our same-day "second check" is missing there.
- **Lots of extras** (stock, expiry, supplier payables, small talk, "are you in a rush?"). It's impressive, but the brief asks for **one core flow done end to end**. We stay focused on trust.
- It's tied to one vendor (Gnani).

### What we take (as ideas; we write our own code)
- **Compare two readings** of every amount: words → our own number converter vs the digits the speech engine gives.
- **Rules first**, an LLM never decides the amount.
- **A phonetic normaliser** + a number table for Hindi, Hinglish and English (we write ours fresh, starting with Hindi/English for the Indore pilot).
- **The direction rule** ne/ko, plus "jama / diye / de gaye / mile".
- **Edit distance 1** for name matching, with a nickname/place to tell people apart.
- An **encrypted ledger on the phone** (Web Crypto: PBKDF2 + AES-GCM).

---

## 3. VoiceKhata (134shubhamyadav)
- **How:** the browser's Web Speech API → text → Express server → **an LLM (Llama 3.1 8B on Groq, although the code and README call it Gemini)** pulls out customer, amount, type and due date → **a fallback rule parser** if that fails → **a pre-filled form** the shopkeeper confirms. Code-level bugs in §10.1.
- **Good:** works without the AI key (a regex + dictionary parser); handles Devanagari and Marathi suffixes ("रमेशने" → "रमेश"); relative dates ("parso", "next week").
- **Weak:** confirmation is a form to tap, not a spoken read-back. An LLM decides amounts when available.
- **We take:** **suffix stripping** for names (-ne, -ko, -ka, -ki, -se, -ji) and relative dates.

## 4. AI Voice Khata (Pakistan)
- **How:** WhatsApp voice note in Roman Urdu → Meta WhatsApp Business API → FastAPI → Whisper-small run locally (speech) + Llama 3.1 8B on Groq (understanding) → Supabase → React dashboard + PDF invoices. Code-level problems in §10.2.
- **Good:** **no app to install**: the shopkeeper already lives in WhatsApp. One message can hold both credit and payment ("1200 ka chawal liya aur 500 jama karwaye").
- **Weak:** no read-back before saving; needs several paid services; WhatsApp Business API setup is heavy for a prototype.
- **We take:** **WhatsApp voice notes as a later channel** (finale); combined credit + payment in one sentence.

## 5. DukaanVoice
- **How:** voice or text → an AI agent → **MCP tools** (Model Context Protocol, a standard way for AI to call app functions) → business service → **a draft with a hash → shown for approval → committed** → database + an audit receipt.
- **Key principle:** *"The model plans and communicates. The server validates and executes. The AI never writes directly to the database."*
- **We take:** the same principle for any optional AI: it can only **propose** an entry; our code checks it, reads it back, and saves it only after "haan". Each save gets an **audit receipt** (our edit log).

## 6. Hisaab (documentation only; its code is private)
- **How:** plain HTML/CSS/JS, data in the browser's localStorage, no server, 13 languages.
- **We take:** a **UPI QR for the exact balance**, a printable customer statement, CSV export, and "undo after delete/edit/import". It's also proof that a no-build, no-server app can be a complete product.

## 7. hindi-normalize (MIT licence)
- A Python library: Hindi number words → digits, tolerant of spelling variants; **doesn't add up adjacent numbers** ("दो तीन दिन" stays "2 3 दिन"); folds Devanagari digits (५ → 5).
- We're in JavaScript, so we write our own converter, but we follow its two rules: **tolerate spelling variants** and **never sum adjacent numbers**. Its test cases make a good checklist.

---

## 8. How our voice pipeline will work

```
Tap once (or "Khata…" hands-free, or hold)
  → record (MediaRecorder; noise suppression + echo cancellation on)
  → speech-to-text: Wispr Flow → Sarvam (codemix) → browser hi-IN → simulated   (the first one available)
  → normalise: phonetic folding + our number converter (words → digits)
  → compare readings: speech-engine digits vs our converted words  → disagree? ask
  → rules: intent · customer (fuzzy + suffix strip) · amount · items · direction · method
  → state machine: ask only what's missing → READ-BACK (amount in digits + words + new total)
  → "haan" → save to the encrypted phone ledger (+ audio, transcript, edit log) → queue a backup
  → optional: WhatsApp/SMS receipt to the customer (if they consented)
```

**API calls:**
- **Sarvam STT:** `POST https://api.sarvam.ai/speech-to-text`, `model=saaras:v3`, `mode=codemix`, `language_code=hi-IN`. Strip `;codecs=opus` from the file type.
- **Wispr Flow:** `POST …/api/v1/dash/api`, 16 kHz WAV in base64, `language:["hi"]`, **customer names in `context.dictionary_context`** so it spells "Sharma ji", "Fatima didi" right.
- **Sarvam TTS:** `bulbul:v3`, `target_language_code=hi-IN`, `pace≈0.95`.

---

## 9. How we'll stand out from dozens of look-alike "voice khata" repos
1. **It starts and works with no keys:** the browser's own voice + simulated mode + recorded prompts. Most look-alikes need a key to do anything.
2. **Six-layer amount safety** with confusable-number checks and the new total in every read-back.
3. **Audio proof + edit log + customer receipt** for same-day dispute catching.
4. **A hands-free counter mode**, solving "his hands are busy".
5. **Real shopkeeper testing** in the video (the brief asks for it; few will do it).
6. **Focus:** one core flow done perfectly, not 15 half-features.

---

## 10. Code deep-dive: what goes wrong in the other builds (27 Nov)

I read the actual code, not just the READMEs, of the three repos that had only been skimmed: VoiceKhata, AI Voice Khata and hindi-normalize. The bugs below are exactly the mistakes a shopkeeper would notice, and our test suite should check for each one.

### 10.1 VoiceKhata ([134shubhamyadav/VoiceKhata](https://github.com/134shubhamyadav/VoiceKhata)): Next.js + Express + Firebase
**How it really works:** `server/services/voiceService.js` (647 lines) runs two tiers.
1. **"Gemini" tier:** despite the name, it calls **Llama 3.1 8B on Groq** (`llama-3.1-8b-instant`, temperature 0, JSON mode) with a long prompt full of Hindi, Marathi, English and Gujarati examples. The model decides the customer, the amount, credit or payment, and the due date.
2. **Rule tier,** if there's no key or the call fails: word lists plus number dictionaries.

**What's good**
- A rich example list in the prompt: "Ramesh**ne**" → "Ramesh" suffix stripping; Marathi "kadun aale" = payment; relative dates in 6 languages (kal, parso, udya, naalai…).
- The number reader **stops at the first non-number word**, so a date after an amount doesn't get added to it.
- It works without a key (the rule tier).

**What's wrong (our lessons)**
| Problem | Example | What it does | What Bolo Khata must do |
|---|---|---|---|
| **Payment read as credit** | "Suresh **ne** 1000 diya" (Suresh paid) | `diya` is in the credit word list, which is checked **before** the payment patterns, so it's saved as **credit** | Decide direction from the **ne / ko** marker first, and always say "udhaar" or "jama" in the read-back |
| **Wrong amount from item quantities** | "Sharma ji ko **2** kilo atta, 340 udhaar" | `extractAmount` takes the **first number** → ₹2 | Ignore numbers followed by kilo, litre, packet, dozen; prefer the number next to udhaar/jama/total; if unsure, ask |
| **Unsure means credit** | anything unclear | "Priority 6: Default = credit" | Never default; ask "udhaar ya jama?" |
| **Made-up confidence** | — | Starts at 0.60 and adds points just because fields exist. A second file, `geminiService.js`, is a stub that always returns "confidence 0.95" | Don't show a confidence we didn't measure; use the two-reading check (PLAN §3) |
| **The LLM decides the amount** | — | An 8B model can mis-copy a digit, and nothing checks it | Our code reads the number; any AI only suggests, and the read-back confirms |
| **No dedh / dhai / saade / paune** | "dedh sau" | Not in the dictionaries | Support all four (RESEARCH §5) |

### 10.2 AI Voice Khata ([tashfeen786/AI_voice_khata](https://github.com/tashfeen786/AI_voice_khata)): WhatsApp, FastAPI, Supabase (Pakistan)
**How it really works:** `voice_khata_backend/app/main.py`:
1. A Meta WhatsApp webhook receives a voice note and downloads it as `.ogg`.
2. **Whisper-small runs locally** (Hugging Face transformers; ~1 GB model; slow on CPU).
3. A **9-line prompt** to Llama 3.1 8B on Groq returns `{customer, debit, credit, item}`.
4. It finds or creates the customer **by exact name**, writes the entry, updates the balance.
5. Only then does it reply "✓ Recorded … Balance: Rs …".

The repo also contains a large React POS dashboard (inventory, invoices, roles).

**What's good**
- **It proves the WhatsApp voice-note path works end to end**: webhook → download → transcribe → reply. This is the channel we plan for later.
- Converts audio with ffmpeg to 16 kHz mono WAV, the same format Wispr Flow needs.
- One message can hold both udhaar and a payment (debit and credit together).

**What's wrong (our lessons)**
| Problem | Effect | Bolo Khata's rule |
|---|---|---|
| **Saves first, tells later** | A misheard amount is already in the ledger before the shopkeeper sees it | On WhatsApp too: reply with the read-back and **two buttons (हाँ / नहीं)**; save only on हाँ |
| **Unknown names become new customers** | "Unknown", or "Sharma" vs "Sharma ji", creates duplicate accounts | Fuzzy match + "Kaunse Sharma ji?"; new customers only after confirmation |
| **Customer's phone = shopkeeper's phone** | Receipts would go to the wrong person | Store the customer's own number, with consent |
| **No webhook signature check** | Anyone who finds the URL could post fake entries | Verify Meta's `X-Hub-Signature-256` on every webhook |
| **Errors are only printed** | If anything fails, the shopkeeper hears nothing and thinks it was saved | Always reply: "Save nahi hua, dobara boliye" |
| **Heavy local model** | Whisper-small needs a GPU or a lot of patience | Use a speech API (Wispr/Sarvam) or the phone's own recogniser |

### 10.3 hindi-normalize ([Tushar-9802/hindi-normalize](https://github.com/Tushar-9802/hindi-normalize)): Python library, MIT
**How it really works:** `numbers.py` (273 lines) maps Hindi number words in Devanagari, with spelling variants (सौ/सो), to digits, using the pattern `[1-9] सौ [1-99]`. A test suite of 192 lines comes with it.

**What's good**
- **Never sums neighbours:** "दो तीन दिन" stays "2 3 दिन".
- **Splits words the speech engine glued together:** "एकसो दस" → 110, "दोसो पचास" → 250. Speech engines really do this.
- Clean, tested, MIT licensed.

**Limits for a shop**
- **Devanagari only:** no Latin spellings ("teen sau chaalis"), which is what most speech engines return for Hinglish.
- **Stops at 999:** no हज़ार / लाख, so ₹1,240 or ₹2,450 can't be read.
- No डेढ़, ढाई, साढ़े, पौने, सवा.

**We take:** the "never sum neighbours" and "split glued words" rules, plus its test cases as a starting checklist. We extend to Latin spellings, thousands and lakhs, and the shop fractions in our own Python parser. It's MIT licensed, so we could even depend on it for the Devanagari part, with credit.

### 10.4 Test cases these bugs give us
Our number and intent parser must pass all of these before the demo:

| Said | Must give |
|---|---|
| "Suresh ne 1000 diya" | **jama** ₹1,000 (not udhaar) |
| "Suresh ko 1000 diya" | **udhaar** ₹1,000 |
| "Sharma ji ko 2 kilo atta, 340 udhaar" | ₹340 (not ₹2) |
| "Verma ji 3 packet biscuit" (no amount) | asks "Kitna hua?" |
| "teen sau chaalis" / "तीन सौ चालीस" / "three forty" | 340, and confirm "three forty" (340 or 3.40?) |
| "dedh sau" / "dhai hazaar" / "saade teen sau" / "paune do sau" | 150 / 2,500 / 350 / 175 |
| "दोसो पचास" (glued by the speech engine) | 250 |
| "do teen din baad" | a date phrase, not an amount of 5 |
| "Ramesh 500" (no direction word) | asks "udhaar ya jama?" |
| "sattar" | always asks "sattar ya saath?" |
| An unclear sentence | no default; ask, and save nothing |
