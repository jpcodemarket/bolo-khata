"""The languages Bolo Khata speaks, and moving text between Indian scripts.

India has 22 scheduled languages; these six are the first. Adding one means:
its row here, its number words in numbers.py, its command words in nlu.py, its
sentences in say.py, and its page labels in web/js/lang/<code>.js.

Devanagari, Gujarati, Bengali and Kannada share one Unicode layout (from
ISCII): the same letter sits at the same offset in each block. So a name stored
as "शर्मा जी" can be shown as "શર્મા જી", "শর্মা জী" or "ಶರ್ಮಾ ಜೀ", and speech
in any of them can be read through the one Devanagari transliterator.
"""
import contextvars
import re
import unicodedata

LANGS = {
    #       name shown in the picker, speech code, script
    "hi": {"name": "हिन्दी", "english": "Hindi", "speech": "hi-IN", "script": "deva"},
    "en": {"name": "English", "english": "English", "speech": "en-IN", "script": "latn"},
    "mr": {"name": "मराठी", "english": "Marathi", "speech": "mr-IN", "script": "deva"},
    "gu": {"name": "ગુજરાતી", "english": "Gujarati", "speech": "gu-IN", "script": "gujr"},
    "bn": {"name": "বাংলা", "english": "Bengali", "speech": "bn-IN", "script": "beng"},
    "kn": {"name": "ಕನ್ನಡ", "english": "Kannada", "speech": "kn-IN", "script": "knda"},
}
DEFAULT = "hi"

# Start of each script's Unicode block; Devanagari is U+0900.
_BLOCK = {"deva": 0x0900, "beng": 0x0980, "gujr": 0x0A80, "knda": 0x0C80}
# Letters a script lacks: what to write instead (in Devanagari, before shifting).
_MISSING = {
    "beng": {"व": "ब", "ऴ": "ल", "ळ": "ल", "ऱ": "र", "ॅ": "े", "ॉ": "ो", "ऑ": "ओ", "ऩ": "न", "़": ""},
    "gujr": {"ऴ": "ल", "ऱ": "र", "ऩ": "न", "ॆ": "े", "ॊ": "ो", "ऎ": "ए", "ऒ": "ओ", "़": ""},
    "knda": {"ॅ": "े", "ॉ": "ो", "ऑ": "ओ", "ऩ": "न", "़": ""},
}
# Letters with no Devanagari twin at the same offset.
_SPECIAL_IN = {"ৎ": "त्", "ৱ": "व", "ৰ": "र"}

_lang = contextvars.ContextVar("khata_lang", default=DEFAULT)


def norm(lang: str | None) -> str:
    return lang if lang in LANGS else DEFAULT


def use(lang: str):
    """Set the language for this request's parsing (numbers.py and nlu.py read it)."""
    return _lang.set(norm(lang))


def reset(token) -> None:
    _lang.reset(token)


def current() -> str:
    return _lang.get()


def script_of(lang: str) -> str:
    return LANGS[norm(lang)]["script"]


def to_devanagari(text: str) -> str:
    """Gujarati, Bengali or Kannada letters -> the Devanagari letter at the same place."""
    out = []
    for ch in unicodedata.normalize("NFC", text):
        if ch in _SPECIAL_IN:
            out.append(_SPECIAL_IN[ch])
            continue
        cp = ord(ch)
        for script, start in _BLOCK.items():
            if script != "deva" and start <= cp < start + 0x80:
                ch = chr(cp - start + 0x0900)
                break
        out.append(ch)
    return unicodedata.normalize("NFC", "".join(out))


def from_devanagari(text: str, script: str) -> str:
    """Devanagari -> the same word in another Indic script ("शर्मा" -> "ಶರ್ಮಾ")."""
    if script not in _BLOCK or script == "deva":
        return text
    start, missing = _BLOCK[script], _MISSING.get(script, {})
    out = []
    for ch in unicodedata.normalize("NFD", text):   # NFD splits nukta letters: "ज़" -> "ज" + "़"
        ch = missing.get(ch, ch)
        for c in ch:
            cp = ord(c)
            if 0x0900 <= cp < 0x0980 and c not in "।॥":
                shifted = chr(cp - 0x0900 + start)
                if unicodedata.name(shifted, ""):
                    out.append(shifted)
                    continue
                if c == "़":                          # no nukta in this script: drop it
                    continue
            out.append(c)
    out = unicodedata.normalize("NFC", "".join(out))
    if script == "knda":    # Kannada writes a closing consonant with ್: "ಪಟೇಲ್", "ಮೆಡಿಕಲ್"
        out = re.sub(r"([\u0C95-\u0CB9])(?![\u0CBC-\u0CD6\u0C95-\u0CB9])", "\\1\u0CCD", out)
    return out


def in_script(text: str | None, lang: str) -> str | None:
    """Any Indic-script text, written in the script of `lang` (Latin languages: unchanged)."""
    if not text:
        return text
    script = script_of(lang)
    if script == "latn":
        return text
    return from_devanagari(to_devanagari(text), script)


def is_indic(text: str | None) -> bool:
    return bool(text) and any(0x0900 <= ord(c) < 0x0D00 for c in text)
