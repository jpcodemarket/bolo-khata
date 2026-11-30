"""The conversation: asks only what's missing, and nothing is saved without "haan"."""
import pytest

from khata.commands import phone_from
from khata.dialog import Session
from khata.ledger import Ledger
from khata.seed import seed
from khata.text import tokens


@pytest.fixture
def ledger():
    led = Ledger(":memory:")
    seed(led)
    return led


def count(ledger):
    return ledger.db.execute("SELECT COUNT(*) FROM entries").fetchone()[0]


def talk(ledger, *lines, lang="hi"):
    s = Session(ledger, lang)
    return s, [s.handle(x) for x in lines]


def test_full_credit_flow_with_which_sharma(ledger):
    before = count(ledger)
    s, r = talk(ledger, "Sharma ji ko do kilo atta aur ek tel, 340 udhaar", "gali 4 wale")
    assert r[0]["screen"] == "which" and len(r[0]["data"]["candidates"]) == 2
    assert r[1]["screen"] == "readback" and r[1]["data"]["amount"] == 340
    assert count(ledger) == before                        # read back, not saved yet
    done = s.handle("haan")
    assert done["screen"] == "saved"
    assert count(ledger) == before + 1
    e = done["data"]["entry"]
    assert e["type"] == "credit" and e["amount"] == 340 and e["customer_tag"] == "गली 4 वाले"


def test_read_back_says_direction_and_new_total(ledger):
    _, r = talk(ledger, "Patel uncle ko 100 udhaar")
    bal = ledger.balance(6)
    assert "उधार" in r[0]["say"] and f"{bal + 100:,.0f}" in r[0]["say"]


def test_nothing_saves_without_haan(ledger):
    before = count(ledger)
    s, r = talk(ledger, "Verma ji ne 500 diye", "hmm", "", "kya?")
    assert count(ledger) == before
    assert s.stage == "confirm"


def test_payment_not_credit(ledger):
    s, r = talk(ledger, "Verma ji ne 500 diye UPI se", "haan")
    assert r[1]["data"]["entry"]["type"] == "payment"
    assert r[1]["data"]["entry"]["method"] == "upi"


def test_sattar_always_asks(ledger):
    s, r = talk(ledger, "Patel uncle ko sattar udhaar", "saath", "haan")
    assert r[0]["screen"] == "choice" and [o["value"] for o in r[0]["data"]["options"]] == [70, 60]
    assert r[2]["data"]["entry"]["amount"] == 60


def test_two_readings_disagree(ledger):
    s = Session(ledger)
    r = s.handle("Patel uncle ko 340 udhaar", alternatives=["Patel uncle ko 430 udhaar"])
    assert r["screen"] == "choice" and [o["value"] for o in r["data"]["options"]] == [340, 430]


def test_correction_changes_one_field_and_is_logged(ledger):
    s, r = talk(ledger, "Gopal ji ko 430 udhaar", "nahi, 340", "haan")
    assert r[1]["data"]["amount"] == 340 and r[1]["data"]["direction"] == "credit"
    entry = r[2]["data"]["entry"]
    log = [e for e in ledger.entries_for(entry["customer_id"]) if e["id"] == entry["id"]][0]["edits"]
    assert log[0]["action"] == "amount_corrected" and log[0]["from_val"] == "430.0"


def test_direction_correction(ledger):
    s, r = talk(ledger, "Iqbal bhai ko 200 udhaar", "nahi jama tha", "haan")
    assert r[2]["data"]["entry"]["type"] == "payment"


def test_customer_correction(ledger):
    s, r = talk(ledger, "Iqbal bhai ko 200 udhaar", "nahi, Verma ji")
    assert r[1]["data"]["customer"]["name"] == "वर्मा जी"


def test_unclear_direction_is_asked(ledger):
    s, r = talk(ledger, "Patel uncle 500", "udhaar", "haan")
    assert r[0]["screen"] == "direction"
    assert r[2]["data"]["entry"]["type"] == "credit"


def test_missing_amount_is_asked(ledger):
    s, r = talk(ledger, "Verma ji 3 packet biscuit", "90", "udhaar")
    assert r[0]["say"] == "कितने रुपये?"
    assert r[2]["data"]["amount"] == 90


def test_large_amount_needs_second_yes(ledger):
    before = count(ledger)
    s, r = talk(ledger, "Meena aunty ko 4500 udhaar", "haan")
    assert r[1]["data"].get("large") and count(ledger) == before
    s.handle("haan")
    assert count(ledger) == before + 1


def test_new_customer(ledger):
    s, r = talk(ledger, "Suresh ne 1000 diya", "98260 12345", "haan", "haan")
    assert r[0]["screen"] == "newcustomer"
    assert r[1]["expect"] == "yes_no"                     # consent for receipts
    assert r[3]["screen"] == "saved"
    c = ledger.customer(r[3]["data"]["customer"]["id"])
    assert c["name"] == "Suresh" and c["phone"] == "9826012345" and c["sms_consent_at"]


def test_several_entries_in_one_breath(ledger):
    s, r = talk(ledger, "Patel uncle ko 340 udhaar, Verma ji ne 200 diye", "haan")
    assert r[0]["batch"]["total"] == 2
    assert r[1]["data"]["customer"]["name"] == "वर्मा जी"   # moves straight to the second
    final = s.handle("haan")
    assert final["data"]["entry"]["type"] == "payment"


def test_undo_is_a_reversal_not_a_delete(ledger):
    s, r = talk(ledger, "Patel uncle ko 60 udhaar", "haan")
    eid = r[1]["data"]["entry"]["id"]
    bal = ledger.balance(6)
    s2, r2 = talk(ledger, "last wala galat tha", "haan")
    assert ledger.balance(6) == bal - 60
    assert ledger.entry(eid)["reversed_by"]                 # the original stays, marked


def test_balance_and_reminder(ledger):
    _, r = talk(ledger, "medical wale Sharma ji ka kitna baaki hai")
    assert r[0]["screen"] == "balance" and r[0]["data"]["oldest_label"]
    s, r = talk(ledger, "Fatima didi ko yaad dilao", "haan")
    msg = r[0]["data"]["message"]
    assert msg["upi"].startswith("upi://pay?pa=guptakirana%40upi") and "<svg" in msg["qr"]
    assert r[1]["action"]["open"].startswith("https://wa.me/919000000004")


def test_summary(ledger):
    _, r = talk(ledger, "aaj ka hisaab")
    assert r[0]["screen"] == "summary" and len(r[0]["data"]["overdue"]) >= 1


def test_three_misses_offer_typing(ledger):
    _, r = talk(ledger, "kya haal hai bhai", "aaj garmi bahut hai", "chalo theek hai phir")   # chatter, not names
    assert r[2]["data"]["fallback"] is True


def test_english_replies(ledger):
    _, r = talk(ledger, "Patel uncle ko 100 udhaar", lang="en")
    assert "on udhaar" in r[0]["say"] and "Is this right?" in r[0]["say"]


def test_phone_from_spoken_digits():
    assert phone_from(tokens("nau aath do chhe zero ek do teen chaar paanch")) == "9826012345"
    assert phone_from(tokens("skip")) is None


def test_english_session_speaks_english_and_hindi_session_hindi(ledger):
    _, en = talk(ledger, "Sharma ji, 2 kg flour and oil, 340 on credit", "gali 4", lang="en")
    assert en[0]["say"].startswith("Which Sharma ji?") and en[1]["data"]["amount"] == 340
    assert en[1]["data"]["customer"]["name"] == "Sharma ji" and "Is this right?" in en[1]["say"]
    _, hi = talk(ledger, "शर्मा जी को 340 उधार", "गली 4 वाले")
    assert hi[0]["say"].startswith("कौनसे शर्मा जी?")
    assert hi[1]["data"]["customer"] == {"id": en[1]["data"]["customer"]["id"], "name": "शर्मा जी", "tag": "गली 4 वाले"}


def test_new_customer_keeps_the_name_as_said_in_hindi(ledger):
    s, r = talk(ledger, "सुरेश ने 1000 दिया", "स्किप", "हाँ")
    assert r[0]["say"].startswith("नया ग्राहक: सुरेश?")
    c = ledger.customers()[-1]
    assert c["name"] == "Suresh" and c["name_hi"] == "सुरेश"


def test_english_commands(ledger):
    say = lambda x: talk(ledger, x, lang="en")[1][0]
    assert say("Joshi ji old balance 2000")["data"]["direction"] == "opening"
    assert say("How much does medical Sharma ji owe?")["screen"] == "balance"
    assert say("The last one was wrong")["screen"] == "undo"


def test_a_name_alone_starts_that_persons_entry(ledger):
    s, r = talk(ledger, "Arnold", lang="en")
    assert r[0]["screen"] == "newcustomer" and "Arnold" in r[0]["say"]
    s.handle("skip")
    r = s.handle("500")
    assert r["screen"] == "direction"
    r = s.handle("on credit")
    assert r["screen"] == "readback" and "(Arnold)" not in r["say"]       # his name is not a description


def test_whose_question_takes_a_new_name(ledger):
    s, r = talk(ledger, "500 on credit", "Arnold", "skip", lang="en")
    assert r[0]["say"].startswith("For whom") and r[1]["screen"] == "newcustomer" and r[2]["screen"] == "readback"


def test_whose_question_with_two_sharmas_asks_which(ledger):
    s, r = talk(ledger, "500 udhaar", "Sharma ji", "gali 4 wale")
    assert r[1]["screen"] == "which" and len(r[1]["data"]["candidates"]) == 2 and r[2]["screen"] == "readback"


def test_new_name_stays_in_its_own_clause(ledger):
    s, r = talk(ledger, "Ramesh Traders, 500 udhaar, shaadi ke liye")
    assert "Ramesh Traders?" in r[0]["say"]


def test_not_understood_shows_how_to_say_it(ledger):
    s, r = talk(ledger, "क्या हाल है भाई कैसे हो आप")
    assert r[0]["screen"] == "error" and "340" in r[0]["say"]


@pytest.mark.parametrize("lang, lines, side", [
    ("en", ["I gave 1000 rupees", "Verma ji"], "to"),
    ("en", ["Verma ji", "I gave 1000 rupees"], "to"),            # name first
    ("en", ["Verma ji", "1000", "I gave"], "to"),                # said at "which kind?"
    ("en", ["I gave 1000 rupees", "Verma ji", "I got"], "from"), # the latest one counts
    ("en", ["Verma ji gave me 1000"], "from"),
    ("en", ["Verma ji gave 1000"], "from"),
    ("hi", ["वर्मा जी", "1000", "मैंने दिए"], "to"),              # was taken as "payment received"
    ("hi", ["वर्मा जी 1000 दिए"], None),                          # whose giving is not clear: both sides
    ("kn", ["ನಾನು 1000 ರೂಪಾಯಿ ಕೊಟ್ಟೆ", "ವರ್ಮಾ ಜೀ"], "to"),         # "I" is not a new customer
    ("mr", ["मी 1000 रुपये दिले", "वर्मा जी"], "to"),
    ("gu", ["મેં 1000 રૂપિયા આપ્યા", "વર્મા જી"], "to"),
])
def test_only_the_side_that_was_said_is_offered(ledger, lang, lines, side):
    _, r = talk(ledger, *lines, lang=lang)
    assert r[-1]["screen"] == "direction" and r[-1]["data"]["side"] == side


def test_new_name_after_to(ledger):
    _, r = talk(ledger, "I gave 1000 rupees to Arnold", lang="en")
    assert r[0]["screen"] == "newcustomer" and "Arnold" in r[0]["say"]
