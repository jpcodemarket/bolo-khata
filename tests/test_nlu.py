"""Understanding: intent, direction, the amount (not a quantity), items, names.

Each case here is a mistake found in other voice-khata builds (docs/TECH_NOTES.md §10.4).
"""
import pytest

from khata import names, nlu
from khata.text import tokens


@pytest.mark.parametrize("said, direction", [
    ("Suresh ne 1000 diya", "payment"),          # a look-alike saves this as credit
    ("Suresh ko 1000 diya", "credit"),
    ("Sharma ji ko 340 udhaar", "credit"),
    ("Verma ji ne 500 diye UPI se", "payment"),
    ("Fatima didi ka 200 jama karo", "payment"),
    ("Sharma ji ne saaman liya 300", "credit"),
    ("वर्मा जी ने 500 दिए", "payment"),
    ("शर्मा जी को 340 उधार", "credit"),
    ("Ramesh 500", None),                         # never guessed: the dialog asks
])
def test_direction(said, direction):
    assert nlu.parse(said).direction == direction


def test_quantity_is_not_the_amount():
    p = nlu.parse("Sharma ji ko 2 kilo atta, 340 udhaar")
    assert p.amount == 340
    assert p.items == [{"name": "atta", "qty": "2 kg"}]


def test_item_quantities_with_words():
    p = nlu.parse("Sharma ji ko do kilo atta aur ek tel, 340 udhaar")
    assert p.amount == 340
    assert [i.get("qty") for i in p.items] == ["2 kg", "1"]


def test_no_amount_means_ask():
    p = nlu.parse("Verma ji 3 packet biscuit")
    assert p.amount is None and p.items[0]["qty"] == "3 pkt"


def test_item_prices_add_up():
    p = nlu.parse("Kavita didi ko atta 80, tel 260, 340 udhaar")
    assert p.amount == 340 and p.item_total == 340


def test_item_prices_without_total():
    p = nlu.parse("atta 80 tel 260")
    assert p.amount is None and p.item_total == 340


@pytest.mark.parametrize("said, intent", [
    ("Sharma ji ka kitna baaki hai", "balance"), ("Fatima didi ko yaad dilao", "reminder"),
    ("last wala galat tha", "undo"), ("aaj ka hisaab", "summary"), ("आज का हिसाब", "summary"),
    ("Sharma ji ka purana 2000 baaki hai", "opening"), ("Sharma ji ko 340 udhaar", "entry"),
])
def test_intent(said, intent):
    assert nlu.parse(said).intent == intent


def test_method():
    assert nlu.parse("Verma ji ne 500 diye UPI se").method == "upi"
    assert nlu.parse("Verma ji ne 500 nakad diye").method == "cash"


@pytest.mark.parametrize("said, yes", [("haan", True), ("हाँ", True), ("haan ji likho", True), ("theek hai", True),
                                       ("nahi", False), ("nahi, 430", False)])
def test_yes(said, yes):
    assert nlu.is_yes(tokens(said)) is yes


CUSTOMERS = [
    {"id": 1, "name": "Sharma ji", "tag": "gali 4 wale", "aliases": []},
    {"id": 2, "name": "Sharma ji", "tag": "medical wale", "aliases": []},
    {"id": 3, "name": "Fatima didi", "name_hi": "फ़ातिमा दीदी", "aliases": ["Fatima"]},
    {"id": 4, "name": "Verma ji", "aliases": []},
]


def test_two_sharma_ji_are_both_returned():
    assert {m.customer["id"] for m in names.find(tokens("Sharma ji ko 340"), CUSTOMERS)} == {1, 2}


def test_tag_picks_one():
    assert [m.customer["id"] for m in names.find(tokens("medical wale Sharma ji ka kitna"), CUSTOMERS)] == [2]


def test_spelling_and_script_variants():
    assert names.find(tokens("Sharmaa ji"), CUSTOMERS)[0].customer["name"] == "Sharma ji"
    assert names.find(tokens("फ़ातिमा दीदी को 120"), CUSTOMERS)[0].customer["id"] == 3
    assert names.find(tokens("varma ji ne 500"), CUSTOMERS)[0].customer["id"] == 4


def test_new_name_guess():
    assert names.guess_new_name(tokens("Ramesh ji ko 500 udhaar")) == "Ramesh ji"
    assert names.guess_new_name(tokens("Suresh ne 1000 diya")) == "Suresh"


@pytest.mark.parametrize("said", ["It's Arnold", "Its Arnold", "It is Arnold", "This is Arnold", "Arnold hai",
                                  "uska naam Arnold hai", "naam Arnold", "For Arnold", "It's Arnold, 500 udhaar",
                                  "Its Arnold ko 500 udhaar", "यह अर्नोल्ड है", "उसका नाम अर्नोल्ड है"])
def test_lead_in_words_are_not_the_name(said):
    """"It's Arnold" is Arnold, not "It S Arnold"."""
    assert names.guess_new_name(nlu.parse(said).toks) == "Arnold"


def test_answering_who_with_its_arnold():
    from khata.dialog import Session
    from khata.ledger import Ledger
    from khata.seed import seed
    led = Ledger(":memory:")
    seed(led)
    s = Session(led, "en")
    s.handle("I gave 1000")
    assert "Arnold?" in s.handle("It's Arnold")["say"] and s.draft.new_name == "Arnold"
