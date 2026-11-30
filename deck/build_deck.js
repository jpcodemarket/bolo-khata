// Builds deck/Bolo_Khata_Deck.pptx (then: soffice → PDF).
// Run: NODE_PATH=<dir with pptxgenjs> node deck/build_deck.js <path to apply_theme.js>
// Visual motif: the app's "stamp" cards (ink border, hard offset shadow), ink + saffron.
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(process.argv[2]);

const THEME = {
  name: "Bolo Khata",
  headFontFace: "Bookman Old Style",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1B2A4A", lt1: "FFFFFF", dk2: "5B6478", lt2: "FFFBEF",
    accent1: "F59E0B", accent2: "B42318", accent3: "067647", accent4: "C2410C",
    accent5: "2563EB", accent6: "D9D2BF", hlink: "2563EB", folHlink: "5B6478",
  },
};
const INK = "1B2A4A";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 x 7.5
pres.title = "Bolo Khata: speak the ledger";
pres.author = "Bolo Khata team";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

pres.defineSlideMaster({
  title: "DARK",
  background: { color: C.text1 },
  objects: [],
  slideNumber: { x: 12.4, y: 7.0, w: 0.6, h: 0.3, color: C.background1, fontSize: 10 },
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: C.background1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.9, fontSize: 32, bold: true,
      color: C.text1, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: "Bolo Khata · Build for Bharat 2026", options: { x: 0.6, y: 7.0, w: 6, h: 0.3, fontSize: 10, color: C.text2, margin: 0 } } },
  ],
  slideNumber: { x: 12.4, y: 7.0, w: 0.6, h: 0.3, color: C.text2, fontSize: 10 },
});

// ---- helpers ----------------------------------------------------------------
const shadow = () => ({ type: "outer", blur: 0, offset: 4, angle: 45, color: INK, opacity: 1 });
function stamp(s, x, y, w, h, fill = C.background1, name = "card") {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.12, fill: { color: fill },
    line: { color: C.text1, width: 1.75 }, shadow: shadow(), objectName: name });
}
function text(s, t, o) { s.addText(t, { isTextBox: true, margin: 0, color: C.text1, fontSize: 15, valign: "top", ...o }); }
function badge(s, label, x, y, fill = C.accent1, color = C.text1, size = 0.55) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: size, h: size, rectRadius: 0.08, fill: { color: fill },
    line: { color: C.text1, width: 1.5 }, objectName: "badge " + label });
  text(s, String(label), { x, y, w: size, h: size, align: "center", valign: "middle", bold: true, fontSize: 18, color,
    fontFace: THEME.headFontFace });
}
let section = "";
function content(title) {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  return s;
}
function sec(t) { section = t; pres.addSection({ title: t }); }

// ---- 1. Title --------------------------------------------------------------
sec("Opening");
{
  const s = pres.addSlide({ masterName: "DARK", sectionTitle: section });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.8, y: 1.2, w: 1.5, h: 1.5, rectRadius: 0.2, fill: { color: C.accent1 },
    line: { color: C.background1, width: 2 }, objectName: "logo stamp" });
  text(s, "ख", { x: 0.8, y: 1.2, w: 1.5, h: 1.5, align: "center", valign: "middle", fontSize: 60, bold: true, fontFace: "Arial" });
  text(s, "Bolo Khata", { x: 0.8, y: 3.0, w: 11, h: 1.1, fontSize: 60, bold: true, color: C.background1, fontFace: THEME.headFontFace });
  text(s, "Speak the ledger: a voice-first udhaar khata for kirana shops", { x: 0.8, y: 4.15, w: 11, h: 0.6, fontSize: 24, color: C.accent1 });
  text(s, "The shopkeeper says \"Sharma ji ko 340 udhaar\" while weighing atta. Bolo Khata reads it back with the new total, writes it only after \"haan\", keeps the voice as proof, and can send the customer a receipt.",
    { x: 0.8, y: 5.0, w: 10.5, h: 1.0, fontSize: 16, color: C.background1 });
  text(s, "Build for Bharat · Round 2 · November 2026 · हिन्दी · मराठी · ગુજરાતી · বাংলা · ಕನ್ನಡ · English · Pilot: 50 shops in Indore", { x: 0.8, y: 6.5, w: 11.8, h: 0.4, fontSize: 12, color: C.accent6, fontFace: "Nirmala UI" });
  s.addNotes("Open with the sentence a shopkeeper actually says. Everything else in the deck explains how that one sentence becomes a trustworthy entry.");
}

// ---- 2. Deck in one slide ------------------------------------------------------
{
  const s = content("The deck in one slide");
  const cards = [
    ["Problem", "Udhaar is written while hands are full and a customer is waiting. Forgotten or wrong entries are money the shop never recovers."],
    ["Solution", "Say it once. Bolo Khata asks only what's missing, reads it back with the new total, and saves on \"haan\"."],
    ["Proof", "Working prototype in 6 Indian languages, each shop behind its own phone + PIN, 292 automated tests, live on Render, starts with no keys."],
    ["Plan", "50 shops in Indore for 8 weeks, measured on weekly use, voice share, time per entry and correct amounts."],
  ];
  cards.forEach(([h, b], i) => {
    const x = 0.6 + i * 3.1;
    stamp(s, x, 1.7, 2.8, 4.6, i === 1 ? C.background2 : C.background1, "summary " + h);
    badge(s, i + 1, x + 0.3, 2.0);
    text(s, h, { x: x + 0.3, y: 2.8, w: 2.3, h: 0.5, fontSize: 22, bold: true, fontFace: THEME.headFontFace });
    text(s, b, { x: x + 0.3, y: 3.45, w: 2.25, h: 2.7, fontSize: 15 });
  });
}

// ---- 3. Problem ---------------------------------------------------------------------
sec("Problem");
{
  const s = content("Problem: the khata is written at the worst moment");
  const stats = [
    ["1.3–1.4 crore", "kirana stores in India", "DPIIT / ONDC DigiDukaan, June 2026"],
    ["75–80%", "of FMCG sales go through general trade", "same source"],
    ["< 10 seconds", "target time to log one entry by voice", "our pilot target (PLAN §13)"],
  ];
  stats.forEach(([n, l, src], i) => {
    const y = 1.55 + i * 1.75;
    stamp(s, 0.6, y, 5.2, 1.45, C.background1, "stat " + l);
    text(s, n, { x: 0.9, y: y + 0.15, w: 4.8, h: 0.7, fontSize: 32, bold: true, color: i === 0 ? C.accent2 : C.text1, fontFace: THEME.headFontFace });
    text(s, l, { x: 0.9, y: y + 0.82, w: 4.8, h: 0.3, fontSize: 15 });
    text(s, src, { x: 0.9, y: y + 1.1, w: 4.8, h: 0.25, fontSize: 10, color: C.text2 });
  });
  text(s, "What goes wrong today", { x: 6.4, y: 1.55, w: 6.3, h: 0.5, fontSize: 20, bold: true, fontFace: THEME.headFontFace });
  text(s, [
    { text: "Typing a name and an amount with a customer waiting doesn't happen, so the entry waits for later and is forgotten.", options: { bullet: true, breakLine: true } },
    { text: "Paper registers are unreadable at month end, and the customer disputes what was written.", options: { bullet: true, breakLine: true } },
    { text: "A misheard number (sattar or saath, 340 or 430) loses money or a customer's trust.", options: { bullet: true, breakLine: true } },
    { text: "Reminders feel rude, so overdue udhaar is never asked for.", options: { bullet: true } },
  ], { x: 6.4, y: 2.15, w: 6.3, h: 3.4, fontSize: 16, paraSpaceAfter: 10 });
  text(s, "Only a small share of shops use a digital credit ledger; we found no reliable source for a precise figure, so we don't quote one.",
    { x: 6.4, y: 5.75, w: 6.3, h: 0.7, fontSize: 12, color: C.text2, italic: true });
}

// ---- 3b. When udhaar happens --------------------------------------------------------------
{
  const s = content("When udhaar happens, hands are already full");
  const moments = [
    ["8 am", "Milk and bread rush", "Five customers at once. The entry waits for \"later\" and is lost."],
    ["Noon", "Helper at the counter", "Can't read the owner's register, so it goes on a loose slip."],
    ["7 pm", "Evening rush", "Weighing atta, packing, giving change: no hand is free to type."],
    ["Month end", "Settling up", "\"I never took that.\" No proof of what was said, by whom, or when."],
  ];
  s.addShape(pres.shapes.LINE, { x: 0.8, y: 2.05, w: 11.7, h: 0, line: { color: C.text1, width: 2 }, objectName: "timeline" });
  moments.forEach(([when, h, b], i) => {
    const x = 0.6 + i * 3.1;
    s.addShape(pres.shapes.OVAL, { x: x + 0.15, y: 1.85, w: 0.4, h: 0.4, fill: { color: i === 3 ? C.accent2 : C.accent1 },
      line: { color: C.text1, width: 1.5 }, objectName: "dot " + when });
    text(s, when, { x: x + 0.7, y: 1.5, w: 2.1, h: 0.4, fontSize: 16, bold: true, color: C.accent4, valign: "middle" });
    stamp(s, x, 2.6, 2.85, 2.6, C.background1, "moment " + h);
    text(s, h, { x: x + 0.25, y: 2.8, w: 2.4, h: 0.8, fontSize: 18, bold: true, fontFace: THEME.headFontFace });
    text(s, b, { x: x + 0.25, y: 3.7, w: 2.4, h: 1.4, fontSize: 14 });
  });
  stamp(s, 0.6, 5.6, 12.1, 0.95, C.background2, "takeaway");
  text(s, "Bolo Khata is built for these four moments: one spoken sentence, a read-back while the hands keep working, and the voice kept as proof for month end.",
    { x: 0.9, y: 5.6, w: 11.5, h: 0.95, fontSize: 16, valign: "middle" });
  s.addNotes("These are the moments when an entry is lost or disputed. Each later slide answers one of them.");
}

// ---- 4. Existing tools ----------------------------------------------------------------
{
  const s = content("Khata apps exist. A khata you can speak to doesn't");
  const head = { bold: true, color: C.background1, fill: { color: C.text1 }, fontSize: 14 };
  const rows = [
    [{ text: "Product", options: head }, { text: "What it does", options: head }, { text: "Gap at the counter", options: head }],
    ["Khatabook, OkCredit", "Digital udhaar ledger, reminders, many languages", "Typing first; no read-back, no voice proof"],
    ["Vyapar", "Billing, inventory, GST invoices", "Built for billing; heavy for a one-person counter"],
    ["munshiG (2019)", "Early voice bookkeeping for kirana stores", "Shows the idea is old; speech AI was not ready"],
    ["Voice-khata hackathon builds", "Voice to ledger, often with an LLM deciding the amount", "Save before confirming, read \"ne diya\" as credit, need keys to run"],
  ];
  s.addTable(rows, { x: 0.6, y: 1.55, w: 12.1, colW: [2.9, 4.4, 4.8], fontSize: 14, color: C.text1, fontFace: THEME.bodyFontFace,
    border: { type: "solid", pt: 1, color: "D9D2BF" }, rowH: 0.62, valign: "middle", margin: 0.1 });
  stamp(s, 0.6, 5.1, 12.1, 1.5, C.background2, "edge");
  text(s, "Our edge is not \"a khata app\". It is: a 3-second spoken entry, a read-back that makes a wrong amount obvious, and voice proof plus a same-day receipt that end month-end disputes.",
    { x: 0.9, y: 5.3, w: 11.5, h: 1.1, fontSize: 17, valign: "middle" });
}

// ---- 5. Solution flow ------------------------------------------------------------------
sec("Solution");
{
  const s = content("Solution: say it once, hear it back, save on \"haan\"");
  const steps = [
    ["Say", "\"Sharma ji ko do kilo atta aur ek tel, 340 udhaar\"", C.accent1],
    ["Asks what's missing", "\"Kaunse Sharma ji? Gali 4 wale ya medical wale?\"", C.background1],
    ["Read back", "\"₹340 udhaar. Kul baaki ₹1,275. Theek hai?\"", C.background1],
    ["\"Haan\"", "Saved with the voice, the words heard and any correction", C.accent3],
    ["Receipt", "WhatsApp or SMS from his own phone, if the customer agreed", C.background1],
  ];
  steps.forEach(([h, b, fill], i) => {
    const x = 0.6 + i * 2.48;
    stamp(s, x, 1.9, 2.15, 3.3, fill, "step " + h);
    const light = fill === C.accent3;
    badge(s, i + 1, x + 0.25, 2.15, light ? C.background1 : C.accent1);
    text(s, h, { x: x + 0.25, y: 2.9, w: 1.75, h: 0.75, fontSize: 18, bold: true, fontFace: THEME.headFontFace, color: light ? C.background1 : C.text1 });
    text(s, b, { x: x + 0.25, y: 3.7, w: 1.75, h: 1.4, fontSize: 13, color: light ? C.background1 : C.text1 });
    if (i < 4) text(s, "→", { x: x + 2.15, y: 3.2, w: 0.33, h: 0.5, fontSize: 22, bold: true, align: "center" });
  });
  text(s, [
    { text: "Every step works by voice and by tap. ", options: { bold: true } },
    { text: "Corrections change one field only: \"nahi, 430\" changes the amount, \"nahi, Verma ji\" the customer, \"nahi, jama tha\" the direction. Three misheard answers hand over to typing and buttons." },
  ], { x: 0.6, y: 5.6, w: 12.1, h: 0.9, fontSize: 16 });
}

// ---- 5b. Seven kinds -------------------------------------------------------------------------
{
  const s = content("Seven kinds of entry, the two sides of a bahi");
  const gave = [["उधार दिया · goods on credit", "Sharma ji ko 340 udhaar"], ["नकद उधार दिया · cash loan given", "Verma ji ko 2000 nakad udhaar diye"],
    ["पैसे दिए · you paid them", "Maine Gupta Wholesale ko 3000 ka payment kiya"], ["उधार लौटाया · you returned their loan", "Maine Gupta Wholesale ka udhaar lautaya"]];
  const got = [["पैसे मिले · they paid you", "Verma ji ne 500 diye"], ["उधार वापस मिला · your loan came back", "Verma ji ne udhaar lautaya 1000"],
    ["उधार लिया · you took a loan or goods", "Gupta Wholesale se 5000 udhaar liya"]];
  const col = (items, x, head, fill) => {
    text(s, head, { x, y: 1.45, w: 5.95, h: 0.45, fontSize: 17, bold: true, fontFace: THEME.headFontFace });
    items.forEach(([h, b], i) => {
      const y = 2.0 + i * 0.97;
      stamp(s, x, y, 5.95, 0.82, fill, "kind " + h);
      text(s, h, { x: x + 0.2, y: y + 0.06, w: 5.55, h: 0.38, fontSize: 15, bold: true, fontFace: "Nirmala UI", valign: "middle" });
      text(s, "\"" + b + "\"", { x: x + 0.2, y: y + 0.42, w: 5.55, h: 0.34, fontSize: 13, italic: true, valign: "middle" });
    });
  };
  col(gave, 0.6, "You gave: money or goods went to them", C.background1);
  col(got, 6.75, "You got: money or goods came to you", C.background1);
  stamp(s, 6.75, 2.0 + 3 * 0.97, 5.95, 0.82, C.background2, "kind unclear");
  text(s, "Unclear? It asks with all seven as buttons. If the words said which way, only that side.",
    { x: 6.95, y: 2.0 + 3 * 0.97, w: 5.55, h: 0.82, fontSize: 14, valign: "middle" });
  text(s, "One balance per person, customer or supplier. A day can be said too (\"kal ka\", \"15 tarikh ko\"); what the shop owes shows in blue as देना.",
    { x: 0.6, y: 6.05, w: 12.1, h: 0.6, fontSize: 13, color: C.text2, fontFace: "Nirmala UI" });
}

// ---- 5c. Who gave to whom ---------------------------------------------------------------------
{
  const s = content("Who gave to whom: one small word decides");
  const rows = [
    ["Verma ji ne 500 diye", "ne = he did it", "Payment: he owes ₹500 less", C.accent3],
    ["Sharma ji ko 340 udhaar", "ko = to him", "Credit: he owes ₹340 more", C.accent1],
    ["Maine Verma ji ko 1000 diye", "maine = I did it", "Asked: udhaar, a loan or a payment?", C.background2],
  ];
  rows.forEach(([said, rule, result, fill], i) => {
    const y = 1.6 + i * 1.35;
    stamp(s, 0.6, y, 4.3, 1.05, C.background1, "said " + said);
    text(s, "\"" + said + "\"", { x: 0.85, y, w: 3.9, h: 1.05, fontSize: 16, italic: true, valign: "middle" });
    text(s, rule, { x: 5.0, y: y + 0.02, w: 2.2, h: 0.45, fontSize: 14, bold: true, align: "center", color: C.accent4 });
    text(s, "→", { x: 5.0, y: y + 0.42, w: 2.2, h: 0.5, fontSize: 24, bold: true, align: "center" });
    stamp(s, 7.3, y, 5.4, 1.05, fill, "result " + result);
    text(s, result, { x: 7.55, y, w: 5.0, h: 1.05, fontSize: 16, bold: true, valign: "middle", color: fill === C.accent3 ? C.background1 : C.text1 });
  });
  text(s, "For \"maine … diye\" only the \"you gave\" side is offered:", { x: 0.6, y: 5.7, w: 6.4, h: 0.4, fontSize: 14, bold: true });
  ["Udhaar", "Cash loan", "Payment", "Loan returned"].forEach((b, i) => {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6 + i * 1.6, y: 6.15, w: 1.45, h: 0.45, rectRadius: 0.08, fill: { color: C.background1 },
      line: { color: C.text1, width: 1.25 }, objectName: "choice " + b });
    text(s, b, { x: 0.6 + i * 1.6, y: 6.15, w: 1.45, h: 0.45, fontSize: 13, bold: true, align: "center", valign: "middle" });
  });
  text(s, "Sarvam's LLM cannot flip this: once the words say who gave, its guess of the kind is ignored and the app asks.",
    { x: 7.3, y: 5.7, w: 5.4, h: 0.9, fontSize: 13, italic: true, color: C.text2 });
}

// ---- 6. Commands ------------------------------------------------------------------------
{
  const s = content("Fourteen things a shopkeeper can say");
  const cmds = [
    ["Credit", "Sharma ji ko 340 udhaar"], ["Payment", "Verma ji ne 500 diye UPI se"],
    ["Which customer", "gali 4 wale / medical wale"], ["Sounds-alike", "sattar → \"70 ya 60?\""],
    ["Correction", "nahi, 430"], ["Several at once", "Sharma ji 340, Verma ji ne sattar diye"],
    ["Balance", "Sharma ji ka kitna baaki?"], ["Reminder", "Fatima didi ko yaad dilao"],
    ["Undo", "last wala galat tha"], ["Day summary", "aaj ka hisaab"],
    ["Old register", "Joshi ji ka purana 2000 baaki"], ["New customer", "Suresh ne 1000 diya → phone, consent"],
    ["Park", "ruko / baad mein"], ["Cancel", "chhodo"],
  ];
  cmds.forEach(([h, b], i) => {
    const col = i % 2, row = Math.floor(i / 2);
    const x = 0.6 + col * 6.15, y = 1.45 + row * 0.75;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: 5.95, h: 0.62, rectRadius: 0.08, fill: { color: row % 2 ? C.background1 : C.background2 },
      line: { color: "D9D2BF", width: 1 }, objectName: "cmd " + h });
    text(s, h, { x: x + 0.2, y, w: 1.9, h: 0.62, fontSize: 14, bold: true, valign: "middle" });
    text(s, "\"" + b + "\"", { x: x + 2.1, y, w: 3.75, h: 0.62, fontSize: 14, valign: "middle", italic: true });
  });
}

// ---- 7. Amount safety ---------------------------------------------------------------------
{
  const s = content("Six checks before a number reaches the ledger");
  const items = [
    ["Our own number reader", "teen sau chaalis, तीन सौ चालीस, dedh sau, dhai hazaar, saade teen sau. Never adds neighbours: \"do teen din\" is not 5."],
    ["Two readings", "If the recogniser's second guess has another amount, it asks \"340 ya 430?\""],
    ["Sounds-alikes always asked", "sattar/saath, satrah/sattar, fifteen/fifty, thirteen/thirty."],
    ["New total in every read-back", "A wrong total sounds wrong to someone who knows the customer. Digits shown one by one."],
    ["Large amounts asked twice", "Above ₹2,000 (a setting) or 3× that customer's usual credit."],
    ["Nothing without \"haan\"", "Silence or noise saves nothing. Voice, words heard and edit history kept with each entry."],
  ];
  items.forEach(([h, b], i) => {
    const col = i % 3, row = Math.floor(i / 3);
    const x = 0.6 + col * 4.1, y = 1.55 + row * 2.6;
    stamp(s, x, y, 3.8, 2.3, C.background1, "check " + h);
    badge(s, i + 1, x + 0.25, y + 0.25, i === 5 ? C.accent3 : C.accent1, i === 5 ? C.background1 : C.text1, 0.5);
    text(s, h, { x: x + 0.9, y: y + 0.25, w: 2.75, h: 0.55, fontSize: 16, bold: true, valign: "middle" });
    text(s, b, { x: x + 0.25, y: y + 0.95, w: 3.35, h: 1.25, fontSize: 13 });
  });
}

// ---- 7a. Read-back ---------------------------------------------------------------------------
{
  const s = content("A read-back you can hear and see");
  text(s, [
    { text: "Said aloud in his language: ", options: { bold: true } }, { text: "the customer, the amount and the new total.", options: { breakLine: true } },
    { text: "Shown three ways: ", options: { bold: true } }, { text: "big digits, words, and one digit per box, so 340 and 430 look different.", options: { breakLine: true } },
    { text: "Before + amount = new total: ", options: { bold: true } }, { text: "a wrong total looks wrong to someone who knows the customer.", options: { breakLine: true } },
    { text: "\"Haan\" saves. ", options: { bold: true } }, { text: "\"Nahi, 430\" changes only the amount, and the correction is kept." },
  ], { x: 0.6, y: 1.6, w: 5.7, h: 4.8, fontSize: 16, paraSpaceAfter: 14 });
  const x0 = 6.8, w0 = 5.9;
  stamp(s, x0, 1.55, w0, 4.95, C.background1, "read-back card");
  text(s, "Sharma ji · gali 4 wale · udhaar", { x: x0 + 0.35, y: 1.75, w: 5.2, h: 0.35, fontSize: 14, color: C.text2 });
  text(s, "₹340", { x: x0 + 0.35, y: 2.1, w: 5.2, h: 0.95, fontSize: 54, bold: true, fontFace: THEME.headFontFace });
  text(s, "तीन सौ चालीस", { x: x0 + 0.35, y: 3.05, w: 5.2, h: 0.45, fontSize: 18, fontFace: "Nirmala UI" });
  ["3", "4", "0"].forEach((d, i) => {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: x0 + 0.35 + i * 0.85, y: 3.6, w: 0.7, h: 0.75, rectRadius: 0.08, fill: { color: C.background2 },
      line: { color: C.text1, width: 1.25 }, objectName: "digit " + i });
    text(s, d, { x: x0 + 0.35 + i * 0.85, y: 3.6, w: 0.7, h: 0.75, fontSize: 26, bold: true, align: "center", valign: "middle" });
  });
  text(s, "₹935 + ₹340 = ₹1,275 baaki", { x: x0 + 0.35, y: 4.55, w: 5.2, h: 0.45, fontSize: 18, bold: true });
  [["Haan", C.accent3, C.background1], ["Nahi", C.background1, C.text1]].forEach(([b, fill, color], i) => {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: x0 + 0.35 + i * 2.6, y: 5.35, w: 2.4, h: 0.7, rectRadius: 0.1, fill: { color: fill },
      line: { color: C.text1, width: 1.5 }, objectName: "button " + b });
    text(s, b, { x: x0 + 0.35 + i * 2.6, y: 5.35, w: 2.4, h: 0.7, fontSize: 18, bold: true, align: "center", valign: "middle", color });
  });
}

// ---- 7b. Languages -----------------------------------------------------------------------
{
  const s = content("One entry, six languages, the same safety");
  const head = { bold: true, color: C.background1, fill: { color: C.text1 }, fontSize: 13 };
  const ind = { fontFace: "Nirmala UI" };
  const rows = [
    [{ text: "Language", options: head }, { text: "The shopkeeper says", options: head }, { text: "Read back in words", options: head }, { text: "Credit / paid", options: head }],
    ["हिन्दी", "शर्मा जी को 340 उधार", "तीन सौ चालीस", "उधार / जमा"],
    ["मराठी", "शर्मा जी ला 340 उधार", "तीनशे चाळीस", "उधार / जमा"],
    ["ગુજરાતી", "શર્મા જી ને 340 ઉધાર", "ત્રણસો ચાલીસ", "ઉધાર / જમા"],
    ["বাংলা", "শর্মা জি কে 340 টাকা ধার", "তিনশো চল্লিশ", "ধার / জমা"],
    ["ಕನ್ನಡ", "ಶರ್ಮಾ ಜೀ 340 ಸಾಲ", "ಮುನ್ನೂರ ನಲವತ್ತು", "ಸಾಲ / ಜಮಾ"],
    ["English", "Sharma ji, 340 on credit", "three hundred forty", "credit / paid"],
  ].map((r, i) => (i === 0 ? r : r.map((c) => ({ text: c, options: ind }))));
  s.addTable(rows, { x: 0.6, y: 1.5, w: 8.1, colW: [1.3, 2.75, 2.45, 1.6], fontSize: 13, color: C.text1, fontFace: THEME.bodyFontFace,
    border: { type: "solid", pt: 1, color: "D9D2BF" }, rowH: 0.56, valign: "middle", margin: 0.08 });
  stamp(s, 9.0, 1.5, 3.7, 4.95, C.background2, "language notes");
  text(s, "Not a translation layer", { x: 9.25, y: 1.7, w: 3.25, h: 0.45, fontSize: 17, bold: true, fontFace: THEME.headFontFace });
  text(s, [
    { text: "Each language has its own 1–99 number words, read through the same rules: ત્રણસો ચાલીસ and ಮುನ್ನೂರ ನಲವತ್ತು become 340.", options: { bullet: true, breakLine: true } },
    { text: "Grammar is per language: Gujarati ને means \"to\", the opposite of Hindi ने.", options: { bullet: true, breakLine: true } },
    { text: "Gujarati સત્તર is 17, Hindi सत्तर is 70: both are asked.", options: { bullet: true, breakLine: true } },
    { text: "Names shown in each script: शर्मा जी · શર્મા જી · ಶರ್ಮಾ ಜೀ.", options: { bullet: true } },
  ], { x: 9.25, y: 2.25, w: 3.25, h: 4.1, fontSize: 13, paraSpaceAfter: 9, fontFace: "Nirmala UI" });
  text(s, "Adding a language is a word list per file, not new code. India has 22 scheduled languages; these six come first. Marathi, Gujarati, Bengali and Kannada still need review by native-speaking shopkeepers.",
    { x: 0.6, y: 5.95, w: 8.1, h: 0.7, fontSize: 12, color: C.text2, italic: true });
  s.addNotes("The same check runs in every language: the amount is read back in that language's words and the new total. The tests read each language's words back as the same number.");
}

// ---- 8. Prototype ---------------------------------------------------------------------------
sec("Product");
{
  const s = content("What already works in the prototype");
  const big = [["292", "automated tests, offline, no keys"], ["0", "keys needed to start: docker compose up"], ["6", "languages, each with its own number words"]];
  big.forEach(([n, l], i) => {
    const y = 1.55 + i * 1.7;
    stamp(s, 0.6, y, 3.6, 1.4, i === 1 ? C.accent1 : C.background1, "big " + l);
    text(s, n, { x: 0.85, y: y + 0.1, w: 3.2, h: 0.75, fontSize: 38, bold: true, fontFace: THEME.headFontFace });
    text(s, l, { x: 0.85, y: y + 0.85, w: 3.2, h: 0.45, fontSize: 13 });
  });
  text(s, [
    { text: "Log in: ", options: { bold: true } }, { text: "mobile number + 4-digit PIN; each shop's ledger and voice kept apart; one-tap demo shop for judges.", options: { breakLine: true } },
    { text: "Counter: ", options: { bold: true } }, { text: "today's totals and last entries; one bar at the bottom to type or tap the mic; hands-free with live voice ring.", options: { breakLine: true } },
    { text: "Read-back: ", options: { bold: true } }, { text: "amount in digits, words and digit boxes; items; before + amount = new total.", options: { breakLine: true } },
    { text: "Khata book: ", options: { bold: true } }, { text: "customers by amount due or by age; 30+ days highlighted; search by voice.", options: { breakLine: true } },
    { text: "Customer page: ", options: { bold: true } }, { text: "every entry with ▶ its voice, the words heard, corrections and reversals.", options: { breakLine: true } },
    { text: "Messages: ", options: { bold: true } }, { text: "WhatsApp or SMS receipts and reminders with a UPI link and QR for the exact amount.", options: { breakLine: true } },
    { text: "Voice: ", options: { bold: true } }, { text: "phone's own recogniser in the chosen language; Wispr Flow and Sarvam when keys are set.", options: { breakLine: true } },
    { text: "Data rights: ", options: { bold: true } }, { text: "CSV export, delete everything, voice deleted after 180 days." },
  ], { x: 4.7, y: 1.5, w: 8.0, h: 5.1, fontSize: 14, paraSpaceAfter: 7 });
}

// ---- 8b. One bar, hands-free ---------------------------------------------------------------------
{
  const s = content("One bar to speak or type, or no tap at all");
  text(s, "One bar at the bottom of every screen", { x: 0.6, y: 1.5, w: 6.0, h: 0.45, fontSize: 18, bold: true, fontFace: THEME.headFontFace });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6, y: 2.1, w: 6.0, h: 0.8, rectRadius: 0.4, fill: { color: C.background1 },
    line: { color: C.text1, width: 1.75 }, objectName: "bar" });
  text(s, "Sharma ji ko 340 udhaar", { x: 0.95, y: 2.1, w: 4.5, h: 0.8, fontSize: 16, italic: true, color: C.text2, valign: "middle" });
  s.addShape(pres.shapes.OVAL, { x: 5.8, y: 2.17, w: 0.66, h: 0.66, fill: { color: C.accent1 }, line: { color: C.text1, width: 1.5 }, objectName: "mic button" });
  text(s, "Mic", { x: 5.8, y: 2.17, w: 0.66, h: 0.66, fontSize: 11, bold: true, align: "center", valign: "middle" });
  text(s, [
    { text: "The round button is the mic while the box is empty, and Send once something is typed.", options: { bullet: true, breakLine: true } },
    { text: "One tap listens at once; the turn ends about 0.8 s after the last word.", options: { bullet: true, breakLine: true } },
    { text: "A question and its buttons stay on screen: answer by voice, tap or typing.", options: { bullet: true, breakLine: true } },
    { text: "Three misheard answers hand over to typing and buttons.", options: { bullet: true } },
  ], { x: 0.6, y: 3.2, w: 6.0, h: 3.3, fontSize: 15, paraSpaceAfter: 10 });
  stamp(s, 7.1, 1.5, 5.6, 3.55, C.background2, "hands-free");
  text(s, "Hands-free (off by default)", { x: 7.4, y: 1.7, w: 5.0, h: 0.45, fontSize: 18, bold: true, fontFace: THEME.headFontFace });
  [0.25, 0.5, 0.8, 0.55, 0.95, 0.4, 0.7, 0.3, 0.6].forEach((h, i) => {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 7.4 + i * 0.28, y: 2.3 + (1 - h) * 0.8, w: 0.16, h: h * 0.8, rectRadius: 0.06,
      fill: { color: C.accent1 }, line: { color: C.accent1, width: 0.5 }, objectName: "voice bar " + i });
  });
  text(s, [
    { text: "Learns the shop's background noise; only real speech counts.", options: { bullet: true, breakLine: true } },
    { text: "Chatter that isn't a khata command is ignored silently.", options: { bullet: true, breakLine: true } },
    { text: "Runs on the Counter only, and pauses during a conversation.", options: { bullet: true } },
  ], { x: 7.4, y: 3.25, w: 5.1, h: 1.7, fontSize: 14, paraSpaceAfter: 6 });
  stamp(s, 7.1, 5.3, 5.6, 1.25, C.text1, "idle sign-out");
  text(s, "Signs out after 3 quiet minutes: a shop phone lies on the counter. A half-said entry is dropped, never saved.",
    { x: 7.4, y: 5.3, w: 5.1, h: 1.25, fontSize: 14, color: C.background1, valign: "middle" });
}

// ---- 8c. Return dates ---------------------------------------------------------------------------
{
  const s = content("Return dates, reminders and days left");
  const xs = [0.6, 4.75, 8.9];
  ["Asks the return date", "Reminds at two-thirds", "Days left, then Overdue"].forEach((h, i) => {
    stamp(s, xs[i], 1.55, 3.8, 4.95, i === 1 ? C.background2 : C.background1, "dates " + h);
    badge(s, i + 1, xs[i] + 0.25, 1.75, C.accent1, C.text1, 0.5);
    text(s, h, { x: xs[i] + 0.9, y: 1.75, w: 2.75, h: 0.5, fontSize: 16, bold: true, valign: "middle" });
  });
  text(s, "कब तक लौटाएंगे?", { x: 0.85, y: 2.45, w: 3.3, h: 0.45, fontSize: 18, bold: true, fontFace: "Nirmala UI" });
  ["1 week", "15 days", "1 month", "3 months", "Don't know"].forEach((b, i) => {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.85, y: 3.0 + i * 0.52, w: 3.3, h: 0.42, rectRadius: 0.08, fill: { color: i === 2 ? C.accent1 : C.background2 },
      line: { color: C.text1, width: 1 }, objectName: "due " + b });
    text(s, b, { x: 0.85, y: 3.0 + i * 0.52, w: 3.3, h: 0.42, fontSize: 13, bold: true, align: "center", valign: "middle" });
  });
  text(s, "Or said: \"15 tarikh tak\", \"1 mahine mein\". Asked for udhaar, cash loans and loans taken.", { x: 0.85, y: 5.65, w: 3.3, h: 0.75, fontSize: 12, color: C.text2 });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 5.0, y: 2.7, w: 3.3, h: 0.35, rectRadius: 0.1, fill: { color: C.background1 }, line: { color: C.text1, width: 1 }, objectName: "loan time" });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 5.0, y: 2.7, w: 2.2, h: 0.35, rectRadius: 0.1, fill: { color: C.accent1 }, line: { color: C.text1, width: 1 }, objectName: "time passed" });
  text(s, "Day 0", { x: 5.0, y: 3.12, w: 0.9, h: 0.3, fontSize: 12 });
  text(s, "Day 20: reminder", { x: 6.3, y: 2.33, w: 1.8, h: 0.3, fontSize: 12, bold: true, align: "center", color: C.accent4 });
  text(s, "Day 30", { x: 7.5, y: 3.12, w: 0.8, h: 0.3, fontSize: 12, align: "right" });
  text(s, "A 1-month loan shows in the Counter's question box from day 20, until what came back covers it. A promise in a note (\"baaki agle hafte denge\") sets a reminder too.",
    { x: 5.0, y: 3.65, w: 3.3, h: 1.85, fontSize: 13 });
  text(s, "वर्मा जी को ₹1,000 5 दिसंबर तक लौटाने हैं · 5 दिन बाकी", { x: 5.0, y: 5.6, w: 3.3, h: 0.75, fontSize: 12, italic: true, fontFace: "Nirmala UI" });
  [["On time", C.accent1], ["Overdue", C.background2]].forEach(([b, fill], i) => {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 9.15 + i * 1.7, y: 2.45, w: 1.55, h: 0.42, rectRadius: 0.08, fill: { color: fill },
      line: { color: C.text1, width: 1 }, objectName: "tab " + b });
    text(s, b, { x: 9.15 + i * 1.7, y: 2.45, w: 1.55, h: 0.42, fontSize: 13, bold: true, align: "center", valign: "middle" });
  });
  [["Joshi ji", "30 days left", C.text1], ["Gopal ji", "due today", C.accent4], ["Patel uncle", "2 days late", C.accent2]].forEach(([n, d, color], i) => {
    const y = 3.1 + i * 0.6;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 9.15, y, w: 3.3, h: 0.5, rectRadius: 0.06, fill: { color: C.background2 }, line: { color: "D9D2BF", width: 1 }, objectName: "row " + n });
    text(s, n, { x: 9.3, y, w: 1.6, h: 0.5, fontSize: 13, bold: true, valign: "middle" });
    text(s, d, { x: 10.85, y, w: 1.5, h: 0.5, fontSize: 13, bold: true, valign: "middle", align: "right", color });
  });
  text(s, "Late moves to Overdue. With no date, a balance is overdue after 30 days. A repayment closes the nearest date first.",
    { x: 9.15, y: 5.0, w: 3.3, h: 1.35, fontSize: 13 });
}

// ---- 8d. Names ------------------------------------------------------------------------------------
{
  const s = content("The right customer, or clearly a new one");
  const cards = [
    ["One customer, many spellings", "Sharma ji, Sharmaa, शर्मा जी and Sharma uncle reach the same customer: honorifics dropped, spellings folded, one slip allowed in longer names.", C.background1],
    ["Two with one name? It asks", "\"Kaunse Sharma ji? Gali 4 wale ya medical wale?\" Two cards, each with its balance and last entry.", C.background1],
    ["The name, not the filler", "\"It's Arnold\" → Arnold. \"Uska naam Suresh hai\" → Suresh. \"I gave 1000 to Arnold\" → Arnold.", C.background2],
    ["Close is not the same", "\"Ramesh\" is a new customer, never \"Ramu bhaiya\". A new name asks for a phone number and consent before any receipt.", C.background1],
  ];
  cards.forEach(([h, b, fill], i) => {
    const col = i % 2, row = Math.floor(i / 2);
    const x = 0.6 + col * 6.15, y = 1.55 + row * 2.3;
    stamp(s, x, y, 5.95, 2.05, fill, "name " + h);
    badge(s, i + 1, x + 0.25, y + 0.25, C.accent1, C.text1, 0.5);
    text(s, h, { x: x + 0.95, y: y + 0.25, w: 4.8, h: 0.5, fontSize: 18, bold: true, valign: "middle", fontFace: THEME.headFontFace });
    text(s, b, { x: x + 0.3, y: y + 0.95, w: 5.4, h: 1.15, fontSize: 14, fontFace: "Nirmala UI" });
  });
  text(s, "Speech engines get the shop's customer names as key terms, so they come back spelled the way the ledger spells them.",
    { x: 0.6, y: 6.2, w: 12.1, h: 0.45, fontSize: 13, color: C.text2, italic: true });
}

// ---- 8e. Receipts ----------------------------------------------------------------------------------
{
  const s = content("Receipts and reminders from his own phone");
  const steps = [
    ["After \"haan\"", "\"Likh diya. Sharma ji ko parchi bhejun?\" One more \"haan\" opens WhatsApp or SMS with the text filled in."],
    ["Reminders only when asked", "\"Fatima didi ko yaad dilao\": the polite message is read out first and goes only after \"haan\"."],
    ["Pay in one tap", "A UPI link and a QR for the exact amount open the customer's own UPI app. We never hold money."],
  ];
  steps.forEach(([h, b], i) => {
    const y = 1.55 + i * 1.65;
    stamp(s, 0.6, y, 6.3, 1.4, C.background1, "message step " + h);
    badge(s, i + 1, 0.85, y + 0.25, i === 2 ? C.accent3 : C.accent1, i === 2 ? C.background1 : C.text1, 0.5);
    text(s, h, { x: 1.55, y: y + 0.2, w: 5.2, h: 0.45, fontSize: 17, bold: true, valign: "middle" });
    text(s, b, { x: 1.55, y: y + 0.68, w: 5.2, h: 0.68, fontSize: 13 });
  });
  stamp(s, 7.3, 1.55, 5.4, 4.95, C.background2, "message example");
  text(s, "An example receipt", { x: 7.6, y: 1.75, w: 4.8, h: 0.4, fontSize: 16, bold: true, fontFace: THEME.headFontFace });
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 7.6, y: 2.3, w: 4.8, h: 2.3, rectRadius: 0.15, fill: { color: C.background1 },
    line: { color: C.text1, width: 1 }, objectName: "message bubble" });
  text(s, [
    { text: "Gupta Kirana", options: { bold: true, breakLine: true } },
    { text: "Sharma ji, 30 Nov: ₹340 udhaar (atta, tel)", options: { breakLine: true } },
    { text: "Kul baaki: ₹1,275", options: { bold: true, breakLine: true } },
    { text: "UPI se dene ke liye link aur QR", options: { italic: true } },
  ], { x: 7.85, y: 2.45, w: 4.3, h: 2.0, fontSize: 14, paraSpaceAfter: 6 });
  text(s, "Sent from the shop's own number: no gateway, no DLT registration, and a number the customer already knows. Only for customers whose consent is recorded with a date (DPDP Act 2023).",
    { x: 7.6, y: 4.8, w: 4.8, h: 1.55, fontSize: 13 });
}

// ---- 9. Architecture -----------------------------------------------------------------------------
{
  const s = content("How a sentence becomes an entry");
  const boxes = [
    ["Phone", "Browser recogniser, or WAV to Wispr / Sarvam. Recording kept as proof."],
    ["Normalise", "Gujarati, Bengali, Kannada → Devanagari → Latin; spellings folded."],
    ["Understand", "Each language's own number and shop words; to/by markers; amount vs quantity."],
    ["Customer", "Fuzzy names, honorifics, \"gali 4 wale\"; ties are asked."],
    ["Dialog", "Ask only what's missing → read-back → \"haan\"."],
    ["Ledger", "SQLite: entries, reversals, edit log; receipts and UPI links."],
  ];
  boxes.forEach(([h, b], i) => {
    const x = 0.6 + i * 2.06;
    stamp(s, x, 1.8, 1.82, 2.6, i === 4 ? C.background2 : C.background1, "arch " + h);
    text(s, h, { x: x + 0.15, y: 1.95, w: 1.55, h: 0.5, fontSize: 16, bold: true, fontFace: THEME.headFontFace });
    text(s, b, { x: x + 0.15, y: 2.5, w: 1.55, h: 1.8, fontSize: 13 });
  });
  stamp(s, 0.6, 5.1, 12.1, 1.4, C.text1, "principle");
  text(s, "Rules decide the amount, the name and the direction: shop talk is a small, closed vocabulary, and a language model can invent a digit. Sarvam's LLM only fills what the rules left open. Python (FastAPI) server, plain-JS offline-first web app, one Docker service.",
    { x: 0.9, y: 5.2, w: 11.5, h: 1.2, fontSize: 15, color: C.background1, valign: "middle" });
}

// ---- 9b. Sarvam -----------------------------------------------------------------------------------
{
  const s = content("Sarvam AI: three jobs, one optional key");
  const head = { bold: true, color: C.background1, fill: { color: C.text1 }, fontSize: 14 };
  const rows = [
    [{ text: "Job", options: head }, { text: "Sarvam model", options: head }, { text: "What it adds", options: head }, { text: "Without the key", options: head }],
    ["Listening", "saaras:v4, code-mix", "Better Indian speech; customer names sent as key terms", "The phone's recogniser"],
    ["Speaking", "bulbul:v3", "A natural voice in all six languages", "The phone's own voice"],
    ["Understanding", "sarvam-105b-conversations", "Reads messy or long sentences when the rules are unsure", "Rules only"],
  ];
  s.addTable(rows, { x: 0.6, y: 1.5, w: 12.1, colW: [2.0, 3.1, 4.4, 2.6], fontSize: 14, color: C.text1, fontFace: THEME.bodyFontFace,
    border: { type: "solid", pt: 1, color: "D9D2BF" }, rowH: 0.6, valign: "middle", margin: 0.1 });
  text(s, "The LLM helps the rules; it never overrules them", { x: 0.6, y: 4.4, w: 12.1, h: 0.4, fontSize: 17, bold: true, fontFace: THEME.headFontFace });
  const guards = [
    ["Money only if said", "An amount from the model is used only if that number was really in the sentence."],
    ["No flipped side, no swapped name", "If the words said who gave, its kind is ignored. A new name the rules heard stays."],
    ["6 seconds, then the rules", "Slow or down? The rules' answer stands. Its read-backs carry an AI tag; \"haan\" still saves."],
  ];
  guards.forEach(([h, b], i) => {
    const x = 0.6 + i * 4.1;
    stamp(s, x, 4.95, 3.8, 1.7, C.background1, "guard " + h);
    badge(s, "✓", x + 0.2, 5.12, C.accent3, C.background1, 0.45);
    text(s, h, { x: x + 0.8, y: 5.05, w: 2.9, h: 0.6, fontSize: 15, bold: true, valign: "middle" });
    text(s, b, { x: x + 0.2, y: 5.68, w: 3.4, h: 0.92, fontSize: 13 });
  });
}

// ---- 9c. Live Sarvam test ----------------------------------------------------------------------------
{
  const s = content("Tested with a real Sarvam key, and what it caught");
  s.addChart(pres.charts.BAR, [{ name: "Read correctly", labels: ["Old prompt", "New prompt", "New, unseen"], values: [71, 100, 100] }], {
    x: 0.6, y: 1.95, w: 5.8, h: 3.95, barDir: "col", showTitle: false,
    chartColors: ["5B6478", "F59E0B", "067647"], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: '0"%"',
    dataLabelFontSize: 14, dataLabelFontBold: true, dataLabelColor: "1B2A4A", dataLabelFontFace: "+mn-lt",
    valAxisMaxVal: 115, valAxisMinVal: 0, valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" },
    catAxisLabelColor: "1B2A4A", catAxisLabelFontSize: 13, catAxisLabelFontFace: "+mn-lt", showLegend: false, barGapWidthPct: 60,
  });
  text(s, "Sarvam LLM: sentences read correctly, live", { x: 0.6, y: 1.5, w: 5.8, h: 0.4, fontSize: 16, bold: true, fontFace: THEME.headFontFace });
  text(s, "Old prompt 10 of 14. New prompt 14 of 14, and 11 of 11 new Hindi, Hinglish, English, Marathi and Gujarati sentences. About 0.3 s each.",
    { x: 0.6, y: 6.0, w: 5.8, h: 0.6, fontSize: 12, color: C.text2 });
  const found = [
    ["Listening failed every time", "Two customers named शर्मा जी made Sarvam refuse the names list (HTTP 400). Now each name goes once; if refused, it listens without them."],
    ["\"I gave\" became \"they paid\"", "The model answered payment for \"maine Verma ji ko 1000 diye\". Now the side said in the words wins, and the app asks."],
    ["Two voices at once", "A reply still downloading could not be stopped. Now only the newest sentence plays."],
  ];
  found.forEach(([h, b], i) => {
    const y = 1.5 + i * 1.7;
    stamp(s, 6.8, y, 5.9, 1.45, C.background1, "found " + h);
    text(s, h, { x: 7.05, y: y + 0.12, w: 5.4, h: 0.4, fontSize: 16, bold: true });
    text(s, b, { x: 7.05, y: y + 0.55, w: 5.4, h: 0.85, fontSize: 13, fontFace: "Nirmala UI" });
  });
}

// ---- 10. Users & market --------------------------------------------------------------------------
sec("Market");
{
  const s = content("Who it is for, and how many");
  const people = [
    ["Shopkeeper", "Runs the counter alone or with one helper; speaks Hindi, Marathi, Gujarati, Bengali, Kannada or Hinglish; one Android phone; hands busy."],
    ["His customers", "Daily-wage and salaried families who buy on credit and settle weekly or monthly; want to know what was written."],
    ["Helper / family", "Takes over the counter; can't read the owner's handwriting but can say the same sentence."],
  ];
  people.forEach(([h, b], i) => {
    const y = 1.5 + i * 1.7;
    stamp(s, 0.6, y, 6.0, 1.45, C.background1, "user " + h);
    text(s, h, { x: 0.9, y: y + 0.15, w: 5.4, h: 0.4, fontSize: 18, bold: true, fontFace: THEME.headFontFace });
    text(s, b, { x: 0.9, y: y + 0.58, w: 5.5, h: 0.8, fontSize: 13 });
  });
  const tiers = [["50 shops", "Pilot, Indore, 8 weeks", C.accent1], ["5 language states", "Next: Hindi belt, Maharashtra, Gujarat, Bengal, Karnataka, after native-speaker review", C.background2], ["1.3–1.4 crore", "All kirana stores in India (DPIIT / ONDC)", C.background1]];
  tiers.forEach(([n, l, fill], i) => {
    const y = 1.5 + i * 1.7;
    stamp(s, 7.1, y, 5.6, 1.45, fill, "tier " + n);
    text(s, n, { x: 7.4, y: y + 0.12, w: 5.0, h: 0.6, fontSize: 26, bold: true, fontFace: THEME.headFontFace });
    text(s, l, { x: 7.4, y: y + 0.75, w: 5.0, h: 0.55, fontSize: 14 });
  });
}

// ---- 11. Dependencies ------------------------------------------------------------------------------
{
  const s = content("What it depends on, and what if it fails");
  const head = { bold: true, color: C.background1, fill: { color: C.text1 }, fontSize: 13 };
  const rows = [
    [{ text: "Dependency", options: head }, { text: "Used for", options: head }, { text: "Cost", options: head }, { text: "Risk and fallback", options: head }],
    ["Phone's own speech (Chrome, Edge)", "Listening and speaking by default", "Free", "Quality varies by phone and noise → read-back, tap and type always available"],
    ["Wispr Flow API", "Better listening; names as dictionary", "Per use; access needs approval", "Not yet approved → falls back to Sarvam, then the phone"],
    ["Sarvam (saaras, bulbul, 105b LLM)", "Hinglish listening; voice; messy sentences", "Per use (see Sarvam pricing)", "Outage → phone's own voice; keys stay on the server"],
    ["WhatsApp / SMS links", "Receipts and reminders", "Free; from his own phone", "No DLT needed; a gateway later needs DLT templates"],
    ["UPI deep link + QR (NPCI format)", "Customer pays from own UPI app", "Free; we never hold money", "Apps handle links unevenly → QR and UPI ID also shown"],
    ["Hosting (one Docker service, SQLite)", "Server, logins, backups", "One small VM", "One file per shop to back up; on-phone encrypted ledger planned"],
  ];
  s.addTable(rows, { x: 0.6, y: 1.5, w: 12.1, colW: [2.9, 2.9, 2.5, 3.8], fontSize: 13, color: C.text1, fontFace: THEME.bodyFontFace,
    border: { type: "solid", pt: 1, color: "D9D2BF" }, rowH: 0.66, valign: "middle", margin: 0.08 });
  text(s, "No lock-in: each voice provider is one optional key. With none set, the whole product still works.", { x: 0.6, y: 6.35, w: 12.1, h: 0.4, fontSize: 14, bold: true });
}

// ---- 12. Rules ---------------------------------------------------------------------------------------
{
  const s = content("Trust, privacy and money rules");
  const rules = [
    ["His data is his", "Behind his phone + PIN (hashed, locks after 5 tries); no other shop can open it. Export or delete any time; voice deleted after 180 days."],
    ["Customers say yes first", "Receipts and reminders only for customers whose consent is recorded with a date (DPDP Act 2023)."],
    ["Never automatic", "A reminder goes only after he says \"yaad dilao\" and then \"haan\". Udhaar runs on relationships."],
    ["Never deleted", "Undo adds a reversing entry; the original stays, struck through, with the reason."],
    ["We never hold money", "UPI link and QR open the customer's own UPI app."],
    ["Not lending", "No interest, loans or credit scores: it records his own trade credit, outside RBI's digital lending rules."],
  ];
  rules.forEach(([h, b], i) => {
    const col = i % 2, row = Math.floor(i / 2);
    const x = 0.6 + col * 6.15, y = 1.5 + row * 1.7;
    stamp(s, x, y, 5.95, 1.45, C.background1, "rule " + h);
    badge(s, "✓", x + 0.25, y + 0.25, C.accent3, C.background1, 0.5);
    text(s, h, { x: x + 0.95, y: y + 0.22, w: 4.8, h: 0.45, fontSize: 17, bold: true });
    text(s, b, { x: x + 0.95, y: y + 0.68, w: 4.8, h: 0.75, fontSize: 13 });
  });
}

// ---- 13. Launch plan ------------------------------------------------------------------------------------
sec("Launch");
{
  const s = content("Launch plan: one city, measured, then out");
  const phases = [
    ["Weeks 1–2", "Set up", "Sign 50 shops in Indore through two wholesalers they already buy from; move each shop's top 20 customers from the paper register by voice (\"purana baaki\")."],
    ["Weeks 3–8", "Pilot", "Weekly visit and one-question voice check-in. Fix the words shopkeepers actually use; add Malwi accent phrases."],
    ["Months 3–6", "More states", "Pune, Ahmedabad, Kolkata, Bengaluru: native speakers tune each language's words; wholesaler referrals; receipts spread the name."],
    ["After", "Sustain", "Free core khata. Paid later: backup, statements, a helper login; never interest or lending."],
  ];
  phases.forEach(([when, h, b], i) => {
    const x = 0.6 + i * 3.1;
    stamp(s, x, 1.55, 2.85, 3.5, i === 1 ? C.background2 : C.background1, "phase " + h);
    text(s, when, { x: x + 0.25, y: 1.75, w: 2.4, h: 0.35, fontSize: 13, bold: true, color: C.accent4 });
    text(s, h, { x: x + 0.25, y: 2.1, w: 2.4, h: 0.5, fontSize: 20, bold: true, fontFace: THEME.headFontFace });
    text(s, b, { x: x + 0.25, y: 2.7, w: 2.4, h: 2.25, fontSize: 13 });
  });
  text(s, "Pilot targets (from the plan)", { x: 0.6, y: 5.3, w: 12, h: 0.4, fontSize: 16, bold: true });
  text(s, "≥70% of shops use it weekly after 8 weeks · ≥80% of credit entries by voice · median entry under 10 s · ≥98% of amounts correct · disputes down 50% · udhaar unpaid 30+ days down 25%",
    { x: 0.6, y: 5.75, w: 12.1, h: 0.75, fontSize: 14 });
}

// ---- 14. Testing ----------------------------------------------------------------------------------------
{
  const s = content("Testing so far, and what comes next");
  stamp(s, 0.6, 1.55, 5.9, 4.9, C.background1, "tested");
  text(s, "Tested now", { x: 0.9, y: 1.75, w: 5.3, h: 0.5, fontSize: 20, bold: true, fontFace: THEME.headFontFace, color: C.accent3 });
  text(s, [
    { text: "292 automated tests, offline, no keys; Sarvam tested live with a real key.", options: { bullet: true, breakLine: true } },
    { text: "Every language: spoken numbers, every sentence, a whole entry by voice. Two shops can't see each other's data.", options: { bullet: true, breakLine: true } },
    { text: "Every mistake found in other voice-khata builds is a test: \"ne diya\" is a payment; \"2 kilo atta, 340\" is ₹340; unclear means ask.", options: { bullet: true, breakLine: true } },
    { text: "Full flows: which Sharma ji, sounds-alikes, corrections, large amounts, new customer with consent, several entries, undo.", options: { bullet: true, breakLine: true } },
    { text: "docker compose up from a clean build, with no .env.", options: { bullet: true } },
  ], { x: 0.9, y: 2.3, w: 5.3, h: 4.0, fontSize: 13, paraSpaceAfter: 6 });
  stamp(s, 6.8, 1.55, 5.9, 4.9, C.background2, "next");
  text(s, "Next", { x: 7.1, y: 1.75, w: 5.3, h: 0.5, fontSize: 20, bold: true, fontFace: THEME.headFontFace, color: C.accent4 });
  text(s, [
    { text: "Real shopkeepers in Indore finishing entries unaided, on video.", options: { bullet: true, breakLine: true } },
    { text: "Native speakers review the Marathi, Gujarati, Bengali and Kannada words; then more of the 22 languages.", options: { bullet: true, breakLine: true } },
    { text: "OTP and \"forgot PIN\"; ledger encrypted on the phone.", options: { bullet: true, breakLine: true } },
    { text: "Wispr Flow with a real key; compare accuracy against the phone's recogniser on shop noise.", options: { bullet: true, breakLine: true } },
    { text: "WhatsApp voice notes as a second way in.", options: { bullet: true } },
  ], { x: 7.1, y: 2.3, w: 5.3, h: 4.0, fontSize: 13, paraSpaceAfter: 6 });
}

// ---- 14b. Honest limits -------------------------------------------------------------------------------
{
  const s = content("Honest limits, and what each one needs");
  const items = [
    ["Ledger on the server", "One SQLite file per shop. The encrypted ledger on the phone is planned, not built."],
    ["PIN, not OTP", "OTP needs an SMS gateway and keys. Five wrong PINs lock for 10 minutes; \"forgot PIN\" comes next."],
    ["Offline keeps drafts", "It opens offline and keeps what was said as a draft; understanding waits for the network."],
    ["Voice depends on the engine", "The phone's recogniser varies with phone and noise. Wispr Flow is untested with a real key."],
    ["Four languages unreviewed", "Marathi, Gujarati, Bengali and Kannada are tested by rule, not yet by native-speaking shopkeepers."],
    ["Free hosting resets", "The Render demo has no disk, so entries vanish on restart. A disk at /app/runtime keeps them."],
  ];
  items.forEach(([h, b], i) => {
    const col = i % 3, row = Math.floor(i / 3);
    const x = 0.6 + col * 4.1, y = 1.55 + row * 2.55;
    stamp(s, x, y, 3.8, 2.25, C.background1, "limit " + h);
    badge(s, "!", x + 0.25, y + 0.25, C.accent4, C.background1, 0.5);
    text(s, h, { x: x + 0.9, y: y + 0.25, w: 2.75, h: 0.5, fontSize: 16, bold: true, valign: "middle" });
    text(s, b, { x: x + 0.25, y: y + 0.95, w: 3.35, h: 1.2, fontSize: 13 });
  });
}

// ---- 14c. Try it ----------------------------------------------------------------------------------------
{
  const s = content("Try it now: one tap, no keys");
  const ways = [
    ["Live", "bolo-khata-5a2k.onrender.com", "Tap the demo shop. Free hosting: the first open can take about 50 s.", C.accent1],
    ["On your machine", "docker compose up", "Then localhost:8000. No .env and no keys: rules, the phone's voice and the demo shop work.", C.background1],
    ["Code", "github.com/jpcodemarket/bolo-khata", "Python (FastAPI) and plain JS. 292 tests: pytest -q.", C.background1],
  ];
  ways.forEach(([h, big, b, fill], i) => {
    const x = 0.6 + i * 4.1;
    stamp(s, x, 1.55, 3.8, 2.75, fill, "try " + h);
    text(s, h, { x: x + 0.25, y: 1.75, w: 3.3, h: 0.45, fontSize: 18, bold: true, fontFace: THEME.headFontFace });
    text(s, big, { x: x + 0.25, y: 2.25, w: 3.3, h: 0.6, fontSize: 14, bold: true, fontFace: "Courier New", valign: "middle" });
    text(s, b, { x: x + 0.25, y: 2.95, w: 3.3, h: 1.25, fontSize: 13 });
  });
  text(s, "Six sentences to try", { x: 0.6, y: 4.6, w: 12.1, h: 0.4, fontSize: 17, bold: true, fontFace: THEME.headFontFace });
  ["Sharma ji ko 340 udhaar", "Verma ji ne 500 diye UPI se", "Maine Arnold ko 1000 diye", "Patel uncle ko sattar udhaar", "Fatima didi ko yaad dilao", "Aaj ka hisaab"].forEach((t, i) => {
    const col = i % 3, row = Math.floor(i / 3);
    const x = 0.6 + col * 4.1, y = 5.1 + row * 0.75;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: 3.8, h: 0.6, rectRadius: 0.08, fill: { color: row ? C.background1 : C.background2 },
      line: { color: "D9D2BF", width: 1 }, objectName: "try sentence " + i });
    text(s, "\"" + t + "\"", { x: x + 0.2, y, w: 3.5, h: 0.6, fontSize: 14, italic: true, valign: "middle" });
  });
}

// ---- 15. Close ----------------------------------------------------------------------------------------------
sec("Close");
{
  const s = pres.addSlide({ masterName: "DARK", sectionTitle: section });
  text(s, "बोलो, खाता लिख जाएगा", { x: 0.8, y: 1.6, w: 11.5, h: 1.0, fontSize: 40, bold: true, color: C.accent1, fontFace: "Arial" });
  text(s, "Speak, and the khata writes itself", { x: 0.8, y: 2.7, w: 11.5, h: 0.8, fontSize: 30, bold: true, color: C.background1, fontFace: THEME.headFontFace });
  text(s, "A ledger the shopkeeper trusts because he hears every entry back, and his customers trust because they get a receipt the same day.",
    { x: 0.8, y: 3.8, w: 10.5, h: 1.0, fontSize: 18, color: C.background1 });
  text(s, "Try it: docker compose up → http://localhost:8000 · demo shop in one tap · 6 languages · no keys needed", { x: 0.8, y: 5.6, w: 11.5, h: 0.5, fontSize: 16, color: C.accent6 });
}

(async () => {
  const out = __dirname + "/Bolo_Khata_Deck.pptx";
  await pres.writeFile({ fileName: out });
  await applyTheme(out, THEME);
  console.log("wrote", out);
})();
