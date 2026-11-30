"""When it happened: "aaj", "kal", "parson", "3 din pehle", "15 tarikh", "15 November".

Shopkeepers often write yesterday's udhaar today ("kal ka 200 udhaar"), so an
entry carries the day it happened. No date said means today. A date that would
be in the future ("28 tarikh" on the 5th) means the last one that has passed.
The words are in all six languages; the tokens are folded like everything else.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta

from . import langs, say_langs
from .ledger import now
from .text import fold, tokens

_EN_MONTHS = ("january february march april may june july august september october november december").split()
_MONTHS: dict[str, int] = {}
for _i, _m in enumerate(_EN_MONTHS, 1):
    _MONTHS[fold(_m)] = _MONTHS[fold(_m[:3])] = _i
for _names in [*say_langs.MONTHS.values(), "जनवरी फ़रवरी मार्च अप्रैल मई जून जुलाई अगस्त सितंबर अक्टूबर नवंबर दिसंबर".split()]:
    for _i, _m in enumerate(_names, 1):
        _MONTHS.setdefault(" ".join(tokens(_m)), _i)
_MONTHS.pop("ma", None)                      # "मे/मई" folded is too short to be safe in a sentence
_MONTHS.pop("may", None)

_DAYS_AGO = {
    0: ["aj", "today", "aje", "indu", "ivatu", "ivattu"],
    1: ["kal", "yesterday", "kale", "gaikale", "gatakal", "nine"],
    2: ["parson", "parso", "parsu", "parva", "day before yesterday", "parshu", "monne"],
}
_AGO = ["pehle", "pahle", "pahile", "ago", "agau", "pela", "pehla", "age", "agre", "hinde"]
_DAY = ["din", "dino", "days", "day", "divas", "divasa", "dibas", "dina"]
_DATE_WORDS = ["tarikh", "tarik", "tarikhko", "tarikhla", "tarikhe", "tarikhko", "tarikhe", "date", "tariq", "randu", "taariku"]


@dataclass
class Said:
    at: datetime
    start: int                  # token span of the date words, kept out of the amount
    end: int


def _past(day: int, month: int | None, today: datetime) -> datetime | None:
    year, m = today.year, month or today.month
    for _ in range(2):
        try:
            d = today.replace(year=year, month=m, day=day)
        except ValueError:
            return None
        if d.date() <= today.date():
            return d
        if month:
            year -= 1                         # "15 December" said in November: last December
        else:
            m, year = (12, year - 1) if m == 1 else (m - 1, year)   # "28 tarikh" on the 5th: last month
    return None


def date_of(toks: list[str], today: datetime | None = None) -> Said | None:
    today = today or now()
    for i, t in enumerate(toks):
        nxt = toks[i + 1] if i + 1 < len(toks) else ""
        nxt2 = toks[i + 2] if i + 2 < len(toks) else ""
        if t.isdigit() and 1 <= int(t) <= 31:
            if nxt in _DATE_WORDS or (nxt in ("ko", "ki") and nxt2 in _DATE_WORDS):
                d = _past(int(t), None, today)
                if d:
                    return Said(d, i, i + (3 if nxt in ("ko", "ki") else 2))
            if nxt in _MONTHS:
                d = _past(int(t), _MONTHS[nxt], today)
                if d:
                    return Said(d, i, i + 2)
            if nxt in _DAY and nxt2 in _AGO:
                return Said(today - timedelta(days=int(t)), i, i + 3)
        if t in _MONTHS and nxt.isdigit() and 1 <= int(nxt) <= 31:       # "November 15"
            d = _past(int(nxt), _MONTHS[t], today)
            if d:
                return Said(d, i, i + 2)
    for days, phrases in _DAYS_AGO.items():
        for phrase in phrases:
            if phrase in ("nine", "indu", "monne") and langs.current() != "kn":
                continue                      # Kannada words that are English/other words elsewhere
            p = phrase.split()
            for i in range(len(toks) - len(p) + 1):
                if toks[i:i + len(p)] == p:
                    return Said(today - timedelta(days=days), i, i + len(p))
    return None


# ---- when a loan will be returned ("1 mahine mein", "15 din", "15 tarikh tak") -------------
_UNIT_DAYS = (("mahin", 30), ("mahino", 30), ("month", 30), ("mas", 30), ("tingal", 30), ("mahe", 30),
              ("haft", 7), ("week", 7), ("athavad", 7), ("saptah", 7), ("var", 7),
              ("din", 1), ("day", 1), ("divas", 1), ("dibas", 1), ("dina", 1), ("sal", 365), ("year", 365), ("vars", 365))
_EXACT = {"var", "sal", "mas", "din", "day", "mahe"}    # short stems: whole word only ("salary" is not "sal")


def _future(day: int, month: int | None, today: datetime) -> datetime | None:
    year, m = today.year, month or today.month
    for _ in range(2):
        try:
            d = today.replace(year=year, month=m, day=day)
        except ValueError:
            return None
        if d.date() > today.date():
            return d
        if month:
            year += 1
        else:
            m, year = (1, year + 1) if m == 12 else (m + 1, year)
    return None


def due_of(toks: list[str], today: datetime | None = None) -> datetime | None:
    """The day a loan should be back. None if no time was said."""
    from .numbers import find_numbers           # here: numbers imports langs only, but keep dates light
    today = today or now()
    for i, t in enumerate(toks):                 # "15 tarikh (tak)", "15 December"
        nxt = toks[i + 1] if i + 1 < len(toks) else ""
        if t.isdigit() and 1 <= int(t) <= 31 and (nxt in _DATE_WORDS or nxt in _MONTHS):
            return _future(int(t), _MONTHS.get(nxt), today)
    nums = find_numbers(toks)
    for i, t in enumerate(toks):                 # "1 mahine", "do hafte", "15 din", "agle mahine"
        for stem, days in _UNIT_DAYS:
            if t.startswith(stem) and (stem not in _EXACT or t in (stem, stem + "s", stem + "a", stem + "e", stem + "o",
                                                                     "varadalli", "masat", "mase", "dino", "days")):
                n = next((x.value for x in nums if x.end == i), 1)
                return today + timedelta(days=int(n * days))
    if any(t in ("kal", "tomorrow", "nale", "kale", "agamikal") for t in toks):
        return today + timedelta(days=1)
    return None


def remind_from(created: datetime, due: datetime) -> datetime:
    """Start reminding two-thirds of the way: a 1-month loan is reminded from day 20."""
    return created + (due - created) * 2 / 3
