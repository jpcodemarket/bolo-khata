"""Every language: its numbers, its sentences, its scripts and a whole entry by voice."""
import re

import pytest

from khata import langs
from khata.dialog import Session
from khata.ledger import Ledger
from khata.numbers import expand, find_numbers
from khata.say import T, words
from khata.seed import seed
from khata.text import tokens

LANGS = list(langs.LANGS)


def amount(text, lang):
    token = langs.use(lang)
    try:
        nums = find_numbers(expand(tokens(text)))
        return [n.value for n in nums]
    finally:
        langs.reset(token)


@pytest.mark.parametrize("lang,text,value", [
    ("hi", "तीन सौ चालीस", 340), ("hi", "ढाई हज़ार", 2500),
    ("mr", "तीनशे चाळीस", 340), ("mr", "दोनशे पन्नास", 250), ("mr", "शंभर", 100), ("mr", "दीड हजार", 1500),
    ("mr", "पंच्याहत्तर", 75), ("mr", "हजार", 1000),
    ("gu", "ત્રણસો ચાલીસ", 340), ("gu", "બસો પચાસ", 250), ("gu", "અઢી હજાર", 2500), ("gu", "સિત્તેર", 70),
    ("gu", "સત્તર", 17), ("gu", "૩૪૦", 340),
    ("bn", "তিনশো চল্লিশ", 340), ("bn", "দুশো পঞ্চাশ", 250), ("bn", "আড়াই হাজার", 2500), ("bn", "সত্তর", 70),
    ("bn", "৩৪০ টাকা", 340),
    ("kn", "ಮುನ್ನೂರ ನಲವತ್ತು", 340), ("kn", "ಇನ್ನೂರ ಐವತ್ತು", 250), ("kn", "ಇಪ್ಪತ್ತೊಂದು", 21),
    ("kn", "ಇಪ್ಪತ್ಮೂರು", 23), ("kn", "ಎರಡು ಸಾವಿರ", 2000), ("kn", "ಐನೂರು", 500), ("kn", "೩೪೦", 340),
])
def test_spoken_numbers_in_each_language(lang, text, value):
    assert amount(text, lang) == [value]


def test_gujarati_sattar_is_seventeen_and_is_double_checked():
    token = langs.use("gu")
    try:
        n = find_numbers(expand(tokens("સત્તર")))[0]
        assert n.value == 17 and n.confusable == [(17, 70)]
    finally:
        langs.reset(token)


@pytest.mark.parametrize("lang,expected", [
    ("hi", "तीन सौ चालीस"), ("en", "three hundred and forty"), ("mr", "तीनशे चाळीस"),
    ("gu", "ત્રણસો ચાલીસ"), ("bn", "তিনশো চল্লিশ"), ("kn", "ಮುನ್ನೂರ ನಲವತ್ತು"),
])
def test_amount_in_words(lang, expected):
    assert words(340, lang) == expected


@pytest.mark.parametrize("lang", LANGS)
def test_amount_words_read_back_as_the_same_number(lang):
    for n in (7, 21, 99, 150, 340, 1275, 2500, 45000):
        assert amount(words(n, lang), lang) == [n], (lang, n, words(n, lang))


@pytest.mark.parametrize("lang", LANGS)
def test_every_sentence_in_every_language(lang):
    for key, hi in T["hi"].items():
        assert key in T[lang], (lang, key)
        assert sorted(re.findall(r"{\w+}", T[lang][key])) == sorted(re.findall(r"{\w+}", hi)), (lang, key)


def test_names_in_each_script():
    assert [langs.in_script("शर्मा जी", lang) for lang in ("mr", "gu", "bn", "kn", "en")] == \
        ["शर्मा जी", "શર્મા જી", "শর্মা জী", "ಶರ್ಮಾ ಜೀ", "शर्मा जी"]
    assert langs.in_script("पटेल अंकल", "kn") == "ಪಟೇಲ್ ಅಂಕಲ್"        # closing consonant gets ್
    assert langs.in_script("શર્મા જી", "hi") == "शर्मा जी"


ENTRY = {   # (first sentence, which Sharma, yes) said in each language
    "hi": ("शर्मा जी को दो किलो आटा और एक तेल, 340 उधार", "गली 4 वाले", "हाँ"),
    "en": ("Sharma ji, 2 kg flour and oil, 340 on credit", "gali 4", "yes"),
    "mr": ("शर्मा जी ला दोन किलो पीठ आणि एक तेल, तीनशे चाळीस उधार", "गली 4 वाले", "हो"),
    "gu": ("શર્મા જી ને બે કિલો લોટ અને એક તેલ, ત્રણસો ચાલીસ ઉધાર", "ગલી 4 વાલે", "હા"),
    "bn": ("শর্মা জি কে দুই কেজি আটা আর এক তেল, তিনশো চল্লিশ টাকা ধার", "গলি 4 ওয়ালে", "হ্যাঁ"),
    "kn": ("ಶರ್ಮಾ ಜೀ ಎರಡು ಕೆಜಿ ಹಿಟ್ಟು ಮತ್ತು ಒಂದು ಎಣ್ಣೆ, ಮುನ್ನೂರ ನಲವತ್ತು ಸಾಲ", "ಗಲಿ 4 ವಾಲೆ", "ಹೌದು"),
}


@pytest.mark.parametrize("lang", LANGS)
def test_a_whole_entry_by_voice(lang):
    led = Ledger(":memory:")
    seed(led)
    before = led.db.execute("SELECT COUNT(*) FROM entries").fetchone()[0]
    s = Session(led, lang)
    first, which, yes = ENTRY[lang]
    r1, r2 = s.handle(first), s.handle(which)
    assert r1["screen"] == "which" and len(r1["data"]["candidates"]) == 2
    assert r2["screen"] == "readback" and r2["data"]["amount"] == 340 and r2["data"]["direction"] == "credit"
    assert [i["name"] for i in r2["data"]["items"]] == ["atta", "tel"]
    assert T[lang]["readback"].split("{")[0] in r2["say"] or "₹340" in r2["say"]
    assert s.handle(yes)["screen"] == "saved"
    assert led.db.execute("SELECT COUNT(*) FROM entries").fetchone()[0] == before + 1


@pytest.mark.parametrize("lang,text", [
    ("mr", "वर्मा जी नी पाचशे जमा केले"), ("gu", "વર્મા જી એ પાંચસો જમા કર્યા"),
    ("bn", "বর্মা জি পাঁচশো টাকা জমা দিলেন"), ("kn", "ವರ್ಮಾ ಜೀ ಐನೂರು ಜಮಾ ಮಾಡಿದರು"),
])
def test_payments_in_each_language(lang, text):
    led = Ledger(":memory:")
    seed(led)
    r = Session(led, lang).handle(text)
    assert r["data"]["amount"] == 500 and r["data"]["direction"] == "payment"


def test_gujarati_ne_means_to():
    """Gujarati "ને" marks who receives (Hindi को), unlike Hindi "ने"."""
    led = Ledger(":memory:")
    seed(led)
    r = Session(led, "gu").handle("પટેલ અંકલ ને 70 આપ્યા")
    assert r["data"]["direction"] == "credit"


@pytest.mark.parametrize("lang,text,screen", [
    ("mr", "आजचा हिशोब", "summary"), ("gu", "આજનો હિસાબ", "summary"), ("bn", "আজকের হিসাব", "summary"),
    ("kn", "ಇವತ್ತಿನ ಲೆಕ್ಕ", "summary"), ("mr", "फ़ातिमा दीदी ला आठवण करून द्या", "reminder"),
    ("gu", "ફાતિમા દીદી ને યાદ અપાવો", "reminder"), ("bn", "শেষেরটা ভুল ছিল", "undo"), ("kn", "ಕೊನೆಯದು ತಪ್ಪು", "undo"),
])
def test_commands_in_each_language(lang, text, screen):
    led = Ledger(":memory:")
    seed(led)
    assert Session(led, lang).handle(text)["screen"] == screen
