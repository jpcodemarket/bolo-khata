# Bolo Khata: Round 2 submission checklist

Checked 27 Nov 2026, updated 29 Nov after the build. Deadline: **30 Nov, 11:59 pm IST, one submission only.** Score = 90% build + 10% Round 1.

## Status of each required piece

| # | Required | Status | What's left |
|---|---|---|---|
| 1 | **Public GitHub repo** | ❌ Not created | Create a repo for this team only (never shared with any other team's project) |
| 2 | `docker-compose.yml`, opens on a port, shows the app | ✅ Built 29 Nov | One service on 8000; checked with `docker compose up --build` |
| 3 | Starts with **no `.env` and no keys** | ✅ | Phone's own voice + demo sentences; Settings shows "key not set" for Wispr/Sarvam |
| 4 | `.env.example` with placeholders | ✅ | `WISPR_API_KEY=`, `SARVAM_API_KEY=` and others, all optional |
| 5 | ~300+ lines written during the hackathon | ✅ | ~3,200 lines of code + 400 lines of tests (102 tests) |
| 6 | **YouTube demo ≤ 3 min** (public/unlisted) | ❌ | Script in PLAN.md §11; show a real shopkeeper using it |
| 7 | **Pitch deck PDF** (≤30 pages, ≤10 MB; only text is read) | ✅ Draft in `deck/` | Must cover: problem + solution, users + market, dependencies + cost/availability risks, launch plan |
| 8 | Live link (optional bonus) | ❌ | Must stay up until 2 Dec |
| — | Design | ✅ 12 screens + flow, own identity | K4 "New customer" and S1 "Settings" built in the app without a separate design |
| — | Research and plan | ✅ | — |

## What the judges look for (from the brief) and how we answer it

| Judging point | Our answer | Evidence to show |
|---|---|---|
| Is the problem real and frequent? | Udhaar entries are made dozens of times a day; forgotten ones are lost money | 1.3–1.4 crore kirana stores (DPIIT/ONDC, cite it) |
| Does voice make it better? | His hands are full and a customer is waiting; typing never happens | A 3-second entry on video |
| People finish the main flow by speaking | Every step works by voice, read-back + "haan" | Unedited video take |
| One narrow use case works end to end | Credit → read-back → save → receipt | Live demo |
| A few real users finish unaided | **Not done yet** | 2–3 shopkeepers on video. **This is the single biggest differentiator: most entries won't have it.** |
| Built with a coding tool + Wispr Flow | The team dictates with Wispr Flow | Show it briefly in the video; mention it in the deck |

## How to beat the dozens of look-alike "voice khata" entries
Lead with what the others get wrong (TECH_NOTES §10). In the video and deck, show the same sentences failing elsewhere and working here:
1. **"Suresh ne 1000 diya"** → Bolo Khata says **"jama"**. A look-alike saves it as udhaar.
2. **"Sharma ji ko 2 kilo atta, 340 udhaar"** → ₹340, not ₹2.
3. **"sattar"** → "Sattar ya saath?"
4. **Nothing saves without "haan"**; the voice is kept as proof; the customer gets a receipt the same day.
5. **It works with no keys at all**, which many look-alikes can't.

## Claims to fix before the deck
- ⚠️ "Only about 14 lakh are digitised": **no source found.** Replace with "only a small share use a digital credit ledger" or find the source.
- ✅ "1.3–1.4 crore kirana stores": cite DPIIT / ONDC DigiDukaan (June 2026).
- Don't claim "all 22 languages work": say "designed for any Indian language; validated in Hindi and English".
- Don't call it lending; it records the shopkeeper's own credit (RESEARCH §4.4).

## Suggested order (3 days)
1. **27–28 Nov:** number + intent parser with the 11 test cases (TECH_NOTES §10.4), conversation state machine, FastAPI + Docker skeleton that starts with no keys.
2. **28–29 Nov:** Counter, read-back, saved, ledger and customer screens from the designs; browser voice + simulated mode; WhatsApp/SMS share links; UPI link + QR.
3. **29 Nov:** test with 2–3 real shopkeepers; record the video; write the deck.
4. **30 Nov:** fresh-clone test (`git clone` → `docker compose up` on another machine), fix, submit well before 11:59 pm.
