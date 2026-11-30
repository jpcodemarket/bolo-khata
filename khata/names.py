"""Which customer the shopkeeper means.

"Sharma ji", "Sharmaa", "शर्मा जी" and "Sharma uncle" all reach the same
customer: honorifics are ignored, spellings are folded, and one letter of
difference is allowed in longer names. When two customers fit ("gali 4 wale"
or "medical wale" Sharma ji), we return both and the dialog asks.
"""
import re
from dataclasses import dataclass

from .langs import is_indic
from .text import HONORIFICS, edit_distance, fold, tokens

_HON = {fold(h) for h in HONORIFICS}
# Words that are never part of a name.
_STOP = {fold(w) for w in (
    "ko ne ka ki ke se ka aur and ji the tha thi hai he ho ek do teen rs udhar udhaar jama "
    "diye diya die liya liye de le likh likho baki kitna kitana yad dilao dila wala vala wale "
    "vale aj kal the of to from for upi cash please bhai sahab total kul atta tel "
    "paid gave took on by credit received balance remind how much owe owes is was la ni e "
    "i maine main mai mene we humne hamne yesterday today kal aj parson have has had given give got rupees rupee "
    "rupaye rupay rs money paise cash loan udhar "
    "said told me us mujhe mujhko humko hume hame mereko gev givan rupis").split()}


@dataclass
class Match:
    customer: dict
    start: int
    end: int
    score: float


def _name_tokens(customer: dict) -> list[list[str]]:
    """Every way to say this customer's name, as folded token lists without honorifics."""
    forms = [customer["name"], *customer.get("aliases", [])]
    if customer.get("name_hi"):
        forms.append(customer["name_hi"])
    out = []
    for form in forms:
        toks = [t for t in tokens(form) if t.isalpha() and t not in _HON]
        if toks and toks not in out:
            out.append(toks)
    return out


def _word_match(heard: str, known: str) -> bool:
    if heard == known:
        return True
    if len(known) >= 7 and len(heard) >= 6:          # long words survive two slips: "medikel" ~ "medical"
        return edit_distance(heard, known, 2) <= 2
    return len(known) >= 4 and len(heard) >= 3 and edit_distance(heard, known, 1) <= 1


def find(toks: list[str], customers: list[dict]) -> list[Match]:
    """All customers named in the tokens, best first. Ties are kept for the dialog to ask."""
    hits: list[Match] = []
    for cust in customers:
        best = None
        for form in _name_tokens(cust):
            n = len(form)
            for i in range(len(toks) - n + 1):
                if all(_word_match(toks[i + k], form[k]) for k in range(n)):
                    exact = sum(toks[i + k] == form[k] for k in range(n)) / n
                    score = n + exact
                    if best is None or score > best.score:
                        best = Match(cust, i, i + n, score)
        if best:
            hits.append(best)
    if not hits:
        return []
    top = max(h.score for h in hits)
    # Keep everyone whose name fits as well as the best (e.g. two "Sharma ji").
    hits = [h for h in hits if h.score >= top - 0.51]
    return narrow_by_tag(toks, hits)


def narrow_by_tag(toks: list[str], hits: list[Match]) -> list[Match]:
    """"gali 4 wale" or "medical wale" picks one of several same-named customers."""
    if len(hits) < 2:
        return hits
    tagged = [h for h in hits if tag_matches(toks, h.customer)]
    return tagged or hits


def tag_matches(toks: list[str], customer: dict) -> bool:
    tag = [t for t in tokens(customer.get("tag") or "") if t not in {"vale", "vali", "vala"}]
    return bool(tag) and all(any(_word_match(t, w) for t in toks) for w in tag if w.isalpha() or w.isdigit())


# A new customer's name as said, before the language's "to/by/of" word:
# Hindi को/ने/का, Marathi ला/नी/चा, Gujarati ને/એ/નું, Bengali কে/এর.
_MARKERS = "को|ने|का|की|के|ला|नी|चा|ची|चे|ને|એ|નું|ના|ની|কে|এর|র"
_NATIVE_NAME = re.compile(r"^\s*([\u0900-\u0CFF]+(?:\s+[\u0900-\u0CFF]+){0,2}?)\s+(?:" + _MARKERS + r")\s")


def native_name(text: str | None, count: int = 0) -> str | None:
    """"सुरेश ने 1000 दिया" -> "सुरेश": a new customer's name as it was said, in its own script.
    Without a marker word (Kannada, Bengali), the first `count` words, when they are Indic."""
    text = re.sub(r"^\s*(?:मैंने|मैने|मैं|हमने|मी|आम्ही|મેં|હું|আমি|ನಾನು)\s+", "", text or "")   # "I" is not the name
    text = re.sub(r"^\s*(?:(?:उसका|उनका|इसका|इनका|मेरा)\s+)?(?:नाम\s+(?:है\s+)?)?(?:(?:यह|ये|वो|वह)\s+(?:है\s+|हैं\s+)?)?",
                  "", text)                                                                  # "उसका नाम", "ये"
    text = re.sub(r"^(\S+(?:\s+\S+)?)\s+(?:है|हैं)(?=\s*(?:[,।]|$))", r"\1", text.strip())  # "अर्नोल्ड है"
    m = _NATIVE_NAME.match(text + " ")
    if m:
        return m.group(1)
    head = (text or "").split()[:count]
    return " ".join(head) if count and all(is_indic(w) for w in head) else None


devanagari_name = native_name     # older name


def as_said(name: str | None, text: str | None) -> str | None:
    """The guessed name with the spelling it was typed or heard in: "Gupta Wholesale", not "Gupta Vholesale"."""
    if not name or not text:
        return name
    want = [fold(w) for w in name.split()]
    said = text.replace(",", " ").split()
    for i in range(len(said) - len(want) + 1):
        if [fold(w) for w in said[i:i + len(want)]] == want and all(w.isascii() for w in said[i:i + len(want)]):
            return " ".join(w[:1].upper() + w[1:] for w in said[i:i + len(want)])
    return name


# Words said before a name that are not part of it: "It's Arnold", "this is Arnold",
# "naam Arnold hai", "uska naam Arnold". Folded token lists, longest first.
_LEAD_INS = sorted(([fold(w) for w in p.split()] for p in (
    "it s", "its", "it is", "this is", "that is", "he is", "she is", "they are", "name is", "the name is",
    "his name is", "her name is", "their name is", "customer is", "the customer is", "it s for", "for",
    "naam", "nam", "mera naam", "uska naam", "uske naam", "usaka naam", "unka naam", "unaka naam",
    "iska naam", "isaka naam", "inka naam", "naam hai", "ye", "yeh", "yah", "ye hai", "yeh hai", "vo", "voh", "wo")),
    key=len, reverse=True)
_TAIL = {fold(w) for w in ("hai", "he", "hain", "is", "please")}


def strip_lead_in(toks: list[str]) -> list[str]:
    """"it s arnold" -> "arnold"; "uska nam arnold hai" -> "arnold". Never empties the list."""
    out, changed = list(toks), True
    while changed:
        changed = False
        for lead in _LEAD_INS:
            if len(out) > len(lead) and out[:len(lead)] == lead and out[len(lead)].isalpha():
                out, changed = out[len(lead):], True
                break
    cut = next((i for i, t in enumerate(out) if not t.isalpha()), len(out))
    while 1 < cut and out[cut - 1] in _TAIL:          # "Arnold hai", "Arnold hai, 500"
        out, cut = out[:cut - 1] + out[cut:], cut - 1
    return out


def guess_new_name(toks: list[str]) -> str | None:
    """No known customer: the words before "ne/ko/ka" are a new name ("Ramesh ji ko ...")."""
    from .numbers import find_numbers          # here to avoid an import loop
    from .words import words as vocab
    toks = strip_lead_in(toks)
    words = []
    markers = ["ko", "ne", "ka", "ki", "ke"] + [m for c in ("to", "from") for m in vocab(c)] + ["chi", "cha", "nu"]
    for marker in markers:
        if marker in toks:
            words = toks[:toks.index(marker)]
            cut = next((i for i, w in enumerate(words) if not w.isalpha()), len(words))
            words = words[:cut]                  # only the name's own clause: "Ramesh Traders, 500, shaadi ke" -> Ramesh Traders
            break
    else:
        stop_at = min([n.start for n in find_numbers(toks)] or [len(toks)])
        for t in toks[:stop_at]:                 # "ಸುರೇಶ್ ಸಾವಿರ ಜಮಾ": the words before the amount
            if not t.isalpha() or (t in _STOP and t not in _HON):
                if words:
                    break
                continue                          # "I paid Ramesh Traders": skip the words before the name
            words.append(t)
    own = {w for c in ("me", "side_me") for w in vocab(c)}       # "I" in any language is never the customer
    if {"gev", "giv"} & set(toks):
        own.add("ai")                                            # English "I gave" heard on the Hindi page
    words = [w for w in words if w not in own]
    if not words and "to" in toks and {"gave", "given", "give", "paid", "lent"} & set(toks):
        for t in toks[toks.index("to") + 1:]:                    # "I gave 1000 rupees to Arnold"
            if not t.isalpha() or t in _STOP and t not in _HON:
                break
            words.append(t)
    words = [w for w in words if w.isalpha() and (w not in _STOP or w in _HON)]
    if not words or all(w in _HON for w in words) or len(words) > 3:
        return None
    return " ".join(w.capitalize() if w not in _HON else w for w in words)
