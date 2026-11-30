"""Spoken numbers to rupees, in Hindi, Marathi, Gujarati, Bengali, Kannada, Hinglish and English.

Handles "teen sau chaalis", "तीन सौ चालीस", "340", "₹1,240", "three forty",
"dhai hazaar", "saade teen sau", "paune do sau", "sawa sau", "dedh sau" and
glued words from speech engines ("दोसो पचास" -> 250).

Two rules from the research (docs/TECH_NOTES.md §10):
- never add up neighbours: "do teen din" is "2 3 din", not 5;
- remember which words were confusable (sattar/saath...), so the dialog can
  ask "70 ya 60?" instead of guessing.
"""
from dataclasses import dataclass, field

from . import langs
from .langs import LANGS
from .text import fold, transliterate

# Hindi 1-99 in Devanagari, in order. Each is transliterated and folded at import.
_HI_DEV = ("एक दो तीन चार पांच छह सात आठ नौ दस ग्यारह बारह तेरह चौदह पंद्रह सोलह सत्रह "
           "अठारह उन्नीस बीस इक्कीस बाईस तेईस चौबीस पच्चीस छब्बीस सत्ताईस अट्ठाईस उनतीस "
           "तीस इकतीस बत्तीस तैंतीस चौंतीस पैंतीस छत्तीस सैंतीस अड़तीस उनतालीस चालीस "
           "इकतालीस बयालीस तैंतालीस चवालीस पैंतालीस छियालीस सैंतालीस अड़तालीस उनचास पचास "
           "इक्यावन बावन तिरपन चौवन पचपन छप्पन सत्तावन अट्ठावन उनसठ साठ इकसठ बासठ "
           "तिरसठ चौंसठ पैंसठ छियासठ सड़सठ अड़सठ उनहत्तर सत्तर इकहत्तर बहत्तर तिहत्तर "
           "चौहत्तर पचहत्तर छिहत्तर सतहत्तर अठहत्तर उन्यासी अस्सी इक्यासी बयासी तिरासी "
           "चौरासी पचासी छियासी सत्तासी अट्ठासी नवासी नब्बे इक्यानवे बानवे तिरानवे "
           "चौरानवे पचानवे छियानवे सत्तानवे अट्ठानवे निन्यानवे").split()

# Hinglish spellings as speech engines and people write them.
_HI_LATIN = {
    1: "ek ik", 2: "do doh", 3: "teen tin", 4: "chaar char", 5: "paanch panch paach",
    6: "chhe chhah che chah chheh", 7: "saat sat", 8: "aath ath", 9: "nau no now",
    10: "das dus", 11: "gyarah gyara igyara", 12: "barah bara baarah", 13: "terah tera",
    14: "chaudah chauda chaudha", 15: "pandrah pandra", 16: "solah sola", 17: "satrah satra",
    18: "atharah athara attharah", 19: "unnis unees", 20: "bees bis", 21: "ikkis", 22: "bais baais",
    23: "teis", 24: "chaubis chobis", 25: "pachchis pachis", 26: "chhabbis", 27: "sattais",
    28: "atthais athais", 29: "untis", 30: "tees tis", 31: "iktis ikatis", 32: "battis",
    33: "taintis tetis", 34: "chautis chontis", 35: "paintis pentis", 36: "chhattis chattis",
    37: "saintis", 38: "adtis artis", 39: "untalis", 40: "chaalis chalis", 41: "iktalis",
    42: "bayalis", 43: "taintalis", 44: "chauvalis chavalis", 45: "paintalis", 46: "chhiyalis",
    47: "saintalis", 48: "adtalis artalis", 49: "unchas", 50: "pachaas pachas pachchas",
    51: "ikyavan", 52: "bavan", 53: "tirpan", 54: "chauvan", 55: "pachpan", 56: "chhappan",
    57: "sattavan", 58: "atthavan", 59: "unsath", 60: "saath sath", 61: "iksath",
    62: "basath", 63: "tirsath", 64: "chausath chonsath", 65: "painsath", 66: "chhiyasath",
    67: "sadsath", 68: "adsath", 69: "unhattar", 70: "sattar satar", 71: "ikhattar",
    72: "bahattar", 73: "tihattar", 74: "chauhattar", 75: "pachhattar pachattar",
    76: "chhihattar", 77: "satattar sathattar", 78: "athhattar", 79: "unaasi", 80: "assi asi",
    81: "ikyasi", 82: "bayasi", 83: "tirasi", 84: "chaurasi", 85: "pachasi", 86: "chhiyasi",
    87: "sattasi", 88: "athasi atthasi", 89: "navasi nawasi", 90: "nabbe nabe", 91: "ikyanve",
    92: "banve", 93: "tiranve", 94: "chauranve", 95: "pachanve", 96: "chhiyanve",
    97: "sattanve", 98: "athanve", 99: "ninyanve ninyanbe",
}
_EN = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight",
       9: "nine", 10: "ten", 11: "eleven", 12: "twelve", 13: "thirteen", 14: "fourteen",
       15: "fifteen", 16: "sixteen", 17: "seventeen", 18: "eighteen", 19: "nineteen",
       20: "twenty", 30: "thirty", 40: "forty fourty", 50: "fifty", 60: "sixty", 70: "seventy",
       80: "eighty", 90: "ninety"}

# ---- other languages: 1-99 in their own script, read through the same transliterator
_MR = ("एक दोन तीन चार पाच सहा सात आठ नऊ दहा अकरा बारा तेरा चौदा पंधरा सोळा सतरा अठरा "
       "एकोणीस वीस एकवीस बावीस तेवीस चोवीस पंचवीस सव्वीस सत्तावीस अठ्ठावीस एकोणतीस तीस "
       "एकतीस बत्तीस तेहतीस चौतीस पस्तीस छत्तीस सदतीस अडतीस एकोणचाळीस चाळीस एक्केचाळीस "
       "बेचाळीस त्रेचाळीस चव्वेचाळीस पंचेचाळीस सेहेचाळीस सत्तेचाळीस अठ्ठेचाळीस एकोणपन्नास "
       "पन्नास एक्कावन्न बावन्न त्रेपन्न चोपन्न पंचावन्न छप्पन्न सत्तावन्न अठ्ठावन्न एकोणसाठ "
       "साठ एकसष्ट बासष्ट त्रेसष्ट चौसष्ट पासष्ट सहासष्ट सदुसष्ट अडुसष्ट एकोणसत्तर सत्तर "
       "एक्काहत्तर बाहत्तर त्र्याहत्तर चौऱ्याहत्तर पंच्याहत्तर शहात्तर सत्त्याहत्तर अठ्ठ्याहत्तर "
       "एकोणऐंशी ऐंशी एक्याऐंशी ब्याऐंशी त्र्याऐंशी चौऱ्याऐंशी पंच्याऐंशी शहाऐंशी सत्त्याऐंशी "
       "अठ्ठ्याऐंशी एकोणनव्वद नव्वद एक्याण्णव ब्याण्णव त्र्याण्णव चौऱ्याण्णव पंच्याण्णव "
       "शहाण्णव सत्त्याण्णव अठ्ठ्याण्णव नव्व्याण्णव").split()
_GU = ("એક બે ત્રણ ચાર પાંચ છ સાત આઠ નવ દસ અગિયાર બાર તેર ચૌદ પંદર સોળ સત્તર અઢાર ઓગણીસ "
       "વીસ એકવીસ બાવીસ ત્રેવીસ ચોવીસ પચ્ચીસ છવ્વીસ સત્તાવીસ અઠ્ઠાવીસ ઓગણત્રીસ ત્રીસ એકત્રીસ "
       "બત્રીસ તેત્રીસ ચોત્રીસ પાંત્રીસ છત્રીસ સાડત્રીસ આડત્રીસ ઓગણચાલીસ ચાલીસ એકતાલીસ બેતાલીસ "
       "તેતાલીસ ચુંમાલીસ પિસ્તાલીસ છેતાલીસ સુડતાલીસ અડતાલીસ ઓગણપચાસ પચાસ એકાવન બાવન ત્રેપન "
       "ચોપન પંચાવન છપ્પન સત્તાવન અઠ્ઠાવન ઓગણસાઠ સાઠ એકસઠ બાસઠ ત્રેસઠ ચોસઠ પાંસઠ છાસઠ "
       "સડસઠ અડસઠ અગણોસિત્તેર સિત્તેર એકોતેર બોતેર તોતેર ચુંમોતેર પંચોતેર છોતેર સિત્યોતેર "
       "ઇઠ્યોતેર ઓગણાએંસી એંસી એક્યાસી બ્યાસી ત્યાસી ચોર્યાસી પંચાસી છ્યાસી સિત્યાસી ઇઠ્યાસી "
       "નેવ્યાસી નેવું એકાણું બાણું ત્રાણું ચોરાણું પંચાણું છન્નું સત્તાણું અઠ્ઠાણું નવ્વાણું").split()
_BN = ("এক দুই তিন চার পাঁচ ছয় সাত আট নয় দশ এগারো বারো তেরো চোদ্দ পনেরো ষোলো সতেরো আঠারো "
       "উনিশ কুড়ি একুশ বাইশ তেইশ চব্বিশ পঁচিশ ছাব্বিশ সাতাশ আঠাশ ঊনত্রিশ তিরিশ একত্রিশ বত্রিশ "
       "তেত্রিশ চৌত্রিশ পঁয়ত্রিশ ছত্রিশ সাঁইত্রিশ আটত্রিশ ঊনচল্লিশ চল্লিশ একচল্লিশ বিয়াল্লিশ "
       "তেতাল্লিশ চুয়াল্লিশ পঁয়তাল্লিশ ছেচল্লিশ সাতচল্লিশ আটচল্লিশ ঊনপঞ্চাশ পঞ্চাশ একান্ন বাহান্ন "
       "তিপ্পান্ন চুয়ান্ন পঞ্চান্ন ছাপ্পান্ন সাতান্ন আটান্ন ঊনষাট ষাট একষট্টি বাষট্টি তেষট্টি চৌষট্টি "
       "পঁয়ষট্টি ছেষট্টি সাতষট্টি আটষট্টি ঊনসত্তর সত্তর একাত্তর বাহাত্তর তিয়াত্তর চুয়াত্তর পঁচাত্তর "
       "ছিয়াত্তর সাতাত্তর আটাত্তর ঊনআশি আশি একাশি বিরাশি তিরাশি চুরাশি পঁচাশি ছিয়াশি সাতাশি "
       "অষ্টআশি ঊননব্বই নব্বই একানব্বই বিরানব্বই তিরানব্বই চুরানব্বই পঁচানব্বই ছিয়ানব্বই "
       "সাতানব্বই আটানব্বই নিরানব্বই").split()
# Kannada: 1-19 and the tens; 21-99 are built the way they are said ("ಇಪ್ಪತ್ತೊಂದು" = 20 + 1).
_KN_ONES = "ಒಂದು ಎರಡು ಮೂರು ನಾಲ್ಕು ಐದು ಆರು ಏಳು ಎಂಟು ಒಂಬತ್ತು".split()
_KN_TEENS = "ಹತ್ತು ಹನ್ನೊಂದು ಹನ್ನೆರಡು ಹದಿಮೂರು ಹದಿನಾಲ್ಕು ಹದಿನೈದು ಹದಿನಾರು ಹದಿನೇಳು ಹದಿನೆಂಟು ಹತ್ತೊಂಬತ್ತು".split()
_KN_TENS = "ಇಪ್ಪತ್ತು ಮೂವತ್ತು ನಲವತ್ತು ಐವತ್ತು ಅರವತ್ತು ಎಪ್ಪತ್ತು ಎಂಬತ್ತು ತೊಂಬತ್ತು".split()
_KN_VOWEL_SIGN = {"ಒ": "ೊ", "ಎ": "ೆ", "ಐ": "ೈ", "ಆ": "ಾ", "ಏ": "ೇ"}


def _kn_join(tens: str, unit: str) -> str:
    """"ಇಪ್ಪತ್ತು" + "ಒಂದು" -> "ಇಪ್ಪತ್ತೊಂದು"; + "ಮೂರು" -> "ಇಪ್ಪತ್ಮೂರು"."""
    stem = tens[:-1]                                   # drop the final "ು": "ಇಪ್ಪತ್ತ"
    if unit[0] in _KN_VOWEL_SIGN:
        return stem + _KN_VOWEL_SIGN[unit[0]] + unit[1:]
    return stem[:-1] + unit                            # "ಇಪ್ಪತ್" + "ಮೂರು"


_KN = _KN_ONES + _KN_TEENS
for _tens in _KN_TENS:
    _KN += [_tens] + [_kn_join(_tens, _u) for _u in _KN_ONES]
_KN = _KN[:99]
_KN_HUNDREDS = "ನೂರು ಇನ್ನೂರು ಮುನ್ನೂರು ನಾನ್ನೂರು ಐನೂರು ಆರುನೂರು ಏಳುನೂರು ಎಂಟುನೂರು ಒಂಬೈನೂರು".split()
_WHOLE = {"mr": {"शंभर": 100}, "gu": {"બસો": 200}, "bn": {"দুশো": 200, "দুশ": 200}}
NATIVE = {"hi": _HI_DEV, "mr": _MR, "gu": _GU, "bn": _BN, "kn": _KN}
assert all(len(v) == 99 for v in NATIVE.values()), {k: len(v) for k, v in NATIVE.items()}

_ENG_MULT = {"hundred": 100, "thousand": 1000, "lakh": 100000, "lac": 100000, "lak": 100000,
             "crore": 10**7, "karor": 10**7, "karod": 10**7}
_HI_MULT = {"sau": 100, "so": 100, "sao": 100, "hajar": 1000, "hajaar": 1000}
_EXTRA = {   # per language: more multipliers, fractions, modifiers and whole hundreds
    "mr": {"mult": {"she": 100}, "frac": {"did": 1.5, "adich": 2.5},
           "mod": {"pavne": -0.25, "savva": 0.25}},
    "gu": {"mult": {"so": 100}, "frac": {"dodh": 1.5, "adhi": 2.5}, "mod": {"sada": 0.5, "pona": -0.25}},
    "bn": {"mult": {"sho": 100, "sha": 100, "shata": 100}, "frac": {"der": 1.5, "arai": 2.5},
           "mod": {"sare": 0.5, "soya": 0.25}},
    "kn": {"mult": {"savir": 1000, "savirad": 1000, "laksh": 100000}, "frac": {}, "mod": {}},
}


@dataclass
class Table:
    words: dict[str, int]
    mult: dict[str, int]
    frac: dict[str, float]
    mod: dict[str, float]
    confusable: dict[str, int]


def _key(native: str) -> str:
    return fold(transliterate(native))


def _build(lang: str) -> Table:
    """Each language hears its own words first, then Hinglish and English (people mix)."""
    words: dict[str, int] = {}
    for n, spellings in _EN.items():
        for s in spellings.split():
            words[fold(s)] = n
    for n, spellings in _HI_LATIN.items():
        for s in spellings.split():
            words.setdefault(fold(s), n)
    for n, native in enumerate(_HI_DEV, 1):
        words[_key(native)] = n
    if lang in NATIVE and lang != "hi":
        for n, native in enumerate(NATIVE[lang], 1):
            words[_key(native)] = n                 # a language's own word wins (gu "sattar" is 17)
    for native, value in _WHOLE.get(lang, {}).items():
        words[_key(native)] = value                 # irregular whole words: "शंभर" 100, "બસો" 200
    if lang == "kn":
        for n, native in enumerate(_KN_HUNDREDS, 1):
            words[_key(native)] = n * 100           # "ಮುನ್ನೂರು" = 300
            words[_key(native)[:-1]] = n * 100      # "ಮುನ್ನೂರ ನಲವತ್ತು": the joining form
    words.pop("so", None)                           # "so" is the multiplier सो (100), never a number word
    extra = _EXTRA.get(lang, {})
    mult = {fold(k): v for k, v in {**_HI_MULT, **_ENG_MULT, **extra.get("mult", {})}.items()}
    frac = {fold(k): v for k, v in {**FRACTION_WORDS, **extra.get("frac", {})}.items()}
    mod = {fold(k): v for k, v in {**MODIFIERS, **extra.get("mod", {})}.items()}
    confusable: dict[str, int] = {}
    if lang in ("hi", "en", "mr"):
        confusable.update({"satar": 60, "sath": 70, "satrah": 70})
    if lang == "gu":
        confusable.update({_key("સત્તર"): 70, _key("સિત્તેર"): 17})   # 17 / 70 in Gujarati
    if lang == "bn":
        confusable.update({_key("সতেরো"): 70, _key("সত্তর"): 17})
    for teen, ty in ((13, 30), (14, 40), (15, 50), (16, 60), (17, 70), (18, 80), (19, 90)):
        confusable[fold(_EN[teen])] = ty
        for w in _EN[ty].split():
            confusable[fold(w)] = teen
    for w in list(confusable):
        if w not in words:
            confusable.pop(w)
    return Table(words, mult, frac, mod, confusable)


# Whole-number words that carry a fraction: dedh = 1.5, dhai = 2.5.
FRACTION_WORDS = {"dedh": 1.5, "derh": 1.5, "der": 1.5, "ded": 1.5, "dhai": 2.5, "dhaai": 2.5, "dai": 2.5}
# Words that change the next number: saade teen = 3.5, paune do = 1.75, sawa do = 2.25.
MODIFIERS = {"sade": 0.5, "sadhe": 0.5, "sarhe": 0.5, "saade": 0.5, "paune": -0.25,
             "pone": -0.25, "sava": 0.25, "sawa": 0.25}
TABLES = {lang: _build(lang) for lang in LANGS}


def _t() -> Table:
    return TABLES[langs.current()]


# The Hindi table under its old names (used by tests and say.py).
WORD_VALUE = TABLES["hi"].words
MULTIPLIERS = TABLES["hi"].mult
CONFUSABLE = TABLES["hi"].confusable


@dataclass
class Number:
    value: float
    start: int                      # token index of the first word
    end: int                        # token index after the last word
    words: list[str] = field(default_factory=list)
    confusable: list[tuple[int, int]] = field(default_factory=list)  # (heard, maybe meant)
    compound: bool = False          # "three forty" style: read back digit by digit
    spoken: bool = False            # came from words, not digits


def _split_glued(tok: str) -> list[str]:
    """"doso" -> ["do", "so"]; "tinsau" -> ["tin", "sau"]; "tinashe" (तीनशे) -> ["tin", "she"]."""
    t = _t()
    if tok in t.words or tok in t.mult:
        return [tok]
    for mult in sorted(t.mult, key=len, reverse=True):
        if tok.endswith(mult) and tok != mult:
            head = tok[: -len(mult)]
            for h in (head, head[:-1] if head.endswith("a") else None):   # "tranaso" -> "tran" + "so"
                if h and (h in t.words or h in t.frac):
                    return [h, mult]
    return [tok]


def _kind(tok: str) -> str:
    t = _t()
    if tok.replace(".", "", 1).isdigit():
        return "digit"
    if tok in t.words:
        return "word"
    if tok in t.mult:
        return "mult"
    if tok in t.frac:
        return "frac"
    if tok in t.mod:
        return "mod"
    return ""


def expand(toks: list[str]) -> list[str]:
    out = []
    for t in toks:
        out.extend(_split_glued(t))
    return out


def find_numbers(toks: list[str]) -> list[Number]:
    """Every number in a folded token list (call expand() first)."""
    found: list[Number] = []
    i = 0
    while i < len(toks):
        if not _kind(toks[i]) or (_kind(toks[i]) == "mult" and toks[i] in ("so", "she", "sho", "sha")):
            i += 1
            continue
        num = _read_span(toks, i)
        if num is None:
            i += 1
            continue
        found.append(num)
        i = num.end
    return found


def _read_span(toks: list[str], start: int) -> Number | None:
    """Read one number starting at toks[start]; stop at the first word that can't continue it."""
    t = _t()
    total, current, modifier = 0.0, None, 0.0
    last = ""                       # kind of the previous token in this number
    num = Number(0, start, start)
    i = start
    while i < len(toks):
        tok, kind = toks[i], _kind(toks[i])
        if kind in ("word", "digit", "frac"):
            val = float(tok) if kind == "digit" else float(t.words.get(tok) or t.frac[tok])
            if kind != "digit":
                num.spoken = True
            if kind == "word" and tok in t.confusable:
                num.confusable.append((int(val), t.confusable[tok]))
            if modifier:
                val, modifier = val + modifier, 0.0
            if current is None:
                current = val
            elif last == "mult" or (last == "word" and current >= 100 and current % 100 == 0 and val < 100):
                current += val                       # "teen sau chaalis", "ಮುನ್ನೂರ ನಲವತ್ತು": 300 + 40
            elif last == "word" and kind == "word" and current % 100 in range(20, 100, 10) and 1 <= val <= 9:
                current += val                       # "twenty five", "three hundred forty five"
            elif last == "word" and kind == "word" and current < 100 and 10 <= val < 100:
                current = current * 100 + val        # "three forty", "teen chaalis" = 340
                num.compound = True
            else:
                break                                # "do teen din": neighbours are never added up
        elif kind == "mult":
            mult = t.mult[tok]
            if current is None and not modifier and mult < 1000:
                break                                # a lone "sau" is not a number; a lone "hajar" is 1000
            base = current if current is not None else 1 + modifier
            modifier = 0.0
            if mult == 100:
                whole = base % 1000
                current = (base - whole) + whole * 100
            else:
                total += base * mult
                current = None
            num.spoken = True
        elif kind == "mod":
            if current is not None or modifier:
                break
            modifier = t.mod[tok]
        elif tok in ("and", "aur") and last == "mult" and i + 1 < len(toks) and _kind(toks[i + 1]) in ("word", "digit"):
            i += 1                                   # "do sau aur pachaas"
            continue
        else:
            break
        num.words.append(tok)
        last = "word" if kind == "frac" else kind
        i += 1
    value = total + (current or 0)
    if not num.words or value <= 0:
        return None
    num.value = round(value, 2)
    num.end = i
    return num


def parse_amount(text_tokens: list[str]) -> float | None:
    """The single number in a short answer ("430", "sattar", "nahi, saade teen sau")."""
    nums = find_numbers(expand(text_tokens))
    return nums[-1].value if nums else None


def digits_of(value: float) -> list[str]:
    return list(f"{int(value)}" if value == int(value) else f"{value:.2f}")
