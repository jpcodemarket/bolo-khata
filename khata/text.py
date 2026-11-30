"""Text normalisation shared by every parser.

Speech engines return Devanagari ("शर्मा जी को 340 उधार"), Gujarati, Bengali,
Kannada, Latin Hinglish ("Sharma ji ko teen sau chaalis udhaar") or a mix. We
bring everything to one form: other Indic scripts are first moved to Devanagari
(langs.to_devanagari), Devanagari is transliterated to Latin, then each word is
"folded" so that spelling variants meet (chaalis = chalis, hazaar = hajar).
Every other module compares folded tokens only.
"""
import re
import unicodedata

from .langs import to_devanagari

_VOWELS = {"अ": "a", "आ": "aa", "इ": "i", "ई": "ii", "उ": "u", "ऊ": "uu", "ए": "e",
           "ऐ": "ai", "ओ": "o", "औ": "au", "ऋ": "ri", "ऑ": "o", "ॲ": "e",
           "ऎ": "e", "ऒ": "o"}
_MATRAS = {"ा": "aa", "ि": "i", "ी": "ii", "ु": "u", "ू": "uu", "े": "e", "ै": "ai",
           "ो": "o", "ौ": "au", "ृ": "ri", "ॅ": "e", "ॉ": "o", "ॆ": "e", "ॊ": "o"}
_CONSONANTS = {"क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "n", "च": "ch", "छ": "chh",
               "ज": "j", "झ": "jh", "ञ": "n", "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh",
               "ण": "n", "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n", "प": "p",
               "फ": "ph", "ब": "b", "भ": "bh", "म": "m", "य": "y", "र": "r", "ल": "l",
               "व": "v", "श": "sh", "ष": "sh", "स": "s", "ह": "h", "ळ": "l",
               "ऴ": "l", "ऱ": "r", "ऩ": "n"}
_NUKTA = {"क": "q", "ख": "kh", "ग": "g", "ज": "z", "ड": "r", "ढ": "rh", "फ": "f"}
_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
_VIRAMA, _NUKTA_SIGN = "्", "़"
_NASAL = {"ं", "ँ"}

HONORIFICS = {"ji", "jee", "bhai", "bhaiya", "bhaia", "bhaiyya", "didi", "di", "aunty",
              "anti", "uncle", "ankal", "sahab", "sab", "saab", "madam", "behen", "bhabhi",
              "chacha", "mausi", "seth", "babu", "mr", "mrs", "shri", "shrimati"}


def transliterate(text: str) -> str:
    """Indic script to plain Latin, word-final schwa dropped ("शर्मा" -> "sharmaa")."""
    text = to_devanagari(unicodedata.normalize("NFC", text)).translate(_DIGITS)
    out, i, chars = [], 0, list(unicodedata.normalize("NFD", text))
    # Recompose nukta letters by hand: NFD splits "ज़" into "ज" + nukta.
    while i < len(chars):
        ch = chars[i]
        nxt = chars[i + 1] if i + 1 < len(chars) else ""
        if ch in _CONSONANTS:
            base = _NUKTA.get(ch, _CONSONANTS[ch]) if nxt == _NUKTA_SIGN else _CONSONANTS[ch]
            if nxt == _NUKTA_SIGN:
                i += 1
                nxt = chars[i + 1] if i + 1 < len(chars) else ""
            out.append(base)
            if nxt == _VIRAMA:
                i += 1
            elif nxt in _MATRAS:
                out.append(_MATRAS[nxt])
                i += 1
            else:
                out.append("a\u0000")  # inherent vowel, marked so a word-final one can drop
        elif ch in _VOWELS:
            out.append(_VOWELS[ch])
        elif ch in _MATRAS:
            out.append(_MATRAS[ch])
        elif ch in _NASAL:
            out.append("n")
        elif ch in ("।", "॥"):
            out.append(".")
        else:
            out.append(ch)
        i += 1
    joined = "".join(out)
    joined = re.sub(r"a\u0000(?=[^a-z]|$)", "", joined)  # schwa deletion at word end
    return joined.replace("\u0000", "")


def fold(word: str) -> str:
    """Phonetic key for one Latin word: chaalis/chalis/chaaliss -> chalis."""
    w = word.lower()
    w = w.replace("ph", "f").replace("z", "j").replace("w", "v").replace("q", "k")
    w = w.replace("ee", "i").replace("oo", "u")
    w = re.sub(r"^oy(?=a)", "v", w)            # Bengali ওয়ালে (oyale) = vale
    w = re.sub(r"(.)\1+", r"\1", w)
    return w


def tokens(text: str) -> list[str]:
    """Folded tokens. Digits stay whole ("1,240" -> "1240"); "₹340" -> "rs", "340"."""
    t = transliterate(text).lower()
    t = t.replace("₹", " rs ")
    t = re.sub(r"(?<=\d),(?=\d)", "", t)          # 1,240 -> 1240
    t = re.sub(r"(\d)([a-z])", r"\1 \2", t)        # 340rs -> 340 rs
    t = re.sub(r"([a-z])(\d)", r"\1 \2", t)        # rs340 -> rs 340
    words = re.findall(r"\d+(?:\.\d+)?|[a-z]+|[,;.!?]", t)
    return [w if not w.isalpha() else fold(w) for w in words]


def clean_name(words: list[str]) -> list[str]:
    """Drop honorifics: "Sharma ji" -> ["sharma"]."""
    return [w for w in words if fold(w) not in {fold(h) for h in HONORIFICS}]


def edit_distance(a: str, b: str, limit: int = 2) -> int:
    """Levenshtein distance, stopping early once it passes `limit`."""
    if abs(len(a) - len(b)) > limit:
        return limit + 1
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        if min(cur) > limit:
            return limit + 1
        prev = cur
    return prev[-1]


def has_any(toks: list[str], phrases: list[str]) -> bool:
    """True if any phrase (one or more words, folded on the fly) appears in order."""
    for phrase in phrases:
        p = [fold(x) for x in phrase.split()]
        for i in range(len(toks) - len(p) + 1):
            if toks[i:i + len(p)] == p:
                return True
    return False
