"""The four money kinds beyond udhaar/jama, both sides of the khata, and dates."""
from datetime import datetime, timedelta

import pytest

from khata import nlu
from khata.dialog import Session
from khata.ledger import Ledger, now
from khata.seed import seed


@pytest.fixture
def ledger():
    led = Ledger(":memory:")
    seed(led)
    return led


@pytest.mark.parametrize("text,kind", [
    ("Sharma ji ko 340 udhaar", "credit"),
    ("Verma ji ne 500 diye", "payment"),
    ("Verma ji ko 2000 nakad udhaar diye", "lent"),
    ("Verma ji ne udhaar lautaya 2000", "repaid_to_me"),
    ("Gupta wholesale se 5000 udhaar liya", "borrowed"),
    ("maine Gupta wholesale ko 3000 diye", None),              # udhaar, loan or payment? the app asks
    ("maine Gupta wholesale ko 3000 payment kiya", "paid"),
    ("maine Gupta wholesale ka loan lautaya 3000", "repaid_by_me"),
    ("I paid Gupta 3000", "paid"),
    ("Verma ji returned the loan 2000", "repaid_to_me"),
    ("Sharma ji 3 din pehle 500 diye", None),                 # no to/by word: the app asks
])
def test_kind_of_entry(text, kind):
    assert nlu.parse(text).direction == kind


def test_borrowing_makes_the_shop_owe(ledger):
    s = Session(ledger, "hi")
    r = s.handle("Ramesh wholesale se 5000 udhaar liya")
    assert r["screen"] == "newcustomer"
    s.handle("skip")                                   # no phone number
    assert s.stage == "ask_due"                         # a loan: when will it be returned?
    s.handle("1 mahine mein")
    r = s.handle("haan")
    if r["stage"] == "confirm_large":
        r = s.handle("haan")
    assert r["screen"] == "saved" and "आपको ₹5,000 देना है" in r["say"]
    assert ledger.total_payable() == 5000
    s2 = Session(ledger, "hi")
    r = s2.handle("maine Ramesh wholesale ka udhaar lautaya 2000")
    assert r["data"]["direction"] == "repaid_by_me" and "आपको ₹3,000 देना है" in r["say"]


def test_cash_loan_and_its_return(ledger):
    s = Session(ledger, "en")
    r = s.handle("Joshi ji ko 1000 nakad udhaar diye")
    assert r["screen"] == "due" and r["data"]["kind"] == "lent"
    r = s.handle("skip")
    assert r["data"]["direction"] == "lent" and "You lent" in r["say"] and "in cash" in r["say"] and "returned by" not in r["say"]
    s.handle("yes")
    r = Session(ledger, "en").handle("Joshi ji ne udhaar lautaya 1000")
    assert r["data"]["direction"] == "repaid_to_me"


def test_unclear_kind_offers_every_kind(ledger):
    s = Session(ledger, "hi")
    r = s.handle("Verma ji 500")
    assert r["screen"] == "direction"
    r = s.handle("", choice="borrowed")
    assert r["screen"] == "due"                          # a loan taken: when will it go back?
    r = s.handle("", choice="skip")
    assert r["screen"] == "readback" and r["data"]["direction"] == "borrowed"


def test_a_said_day_is_kept_and_read_back(ledger):
    s = Session(ledger, "hi")
    r = s.handle("कल का गोपाल जी को 200 उधार")
    assert r["screen"] == "readback" and r["data"]["date"] and r["say"].startswith(r["data"]["date"] + ", आपने गोपाल जी को")
    saved = s.handle("हाँ")
    when = saved["data"]["entry"]["created_at"][:10]
    assert when == (now() - timedelta(days=1)).date().isoformat()
    assert r["data"]["date"] in saved["data"]["receipt"]["text"] and "आज" not in saved["data"]["receipt"]["text"]


@pytest.mark.parametrize("text,days", [("kal 200 udhaar", 1), ("parson 200 udhaar", 2), ("3 din pehle 200 udhaar", 3),
                                       ("aaj 200 udhaar", 0)])
def test_relative_days(text, days):
    p = nlu.parse("Sharma ji " + text)
    assert p.amount == 200 and (now() - p.at.at).days == days


def test_day_of_month_is_not_the_amount():
    p = nlu.parse("Sharma ji ko 15 tarikh ko 340 udhaar")
    assert p.amount == 340 and p.at.at.day == 15 and p.at.at.date() <= now().date()


def test_loan_return_date_and_reminders(ledger):
    s = Session(ledger, "hi")
    s.handle("वर्मा जी को 1500 नकद उधार दिए")
    r = s.handle("1 महीने में")
    assert r["screen"] == "readback" and r["data"]["due"] and "तक लौटाना है" in r["say"]
    while s.handle("हाँ")["stage"] == "confirm_large":       # a big amount asks twice
        pass
    entry = ledger.entries_for(3)[0]
    due = datetime.fromisoformat(entry["due_at"])
    assert 29 <= (due - now()).days <= 30
    assert ledger.due_reminders() == []                                  # too early to remind
    later = ledger.due_reminders(now() + timedelta(days=21))             # past two-thirds: remind
    assert [e["id"] for e in later] == [entry["id"]] and later[0]["days_left"] == 9
    s2 = Session(ledger, "hi")                                           # paid back: nothing to remind
    s2.handle("वर्मा जी ने उधार लौटाया 1500")
    while s2.handle("हाँ")["stage"] == "confirm_large":
        pass
    assert ledger.due_reminders(now() + timedelta(days=21)) == []


@pytest.mark.parametrize("text,days", [("1 mahine mein", 30), ("do hafte", 14), ("15 din", 15), ("3 months", 90)])
def test_return_time_said(text, days):
    from khata.dates import due_of
    from khata.numbers import expand
    from khata.text import tokens
    assert (due_of(expand(tokens(text))) - now()).days in (days - 1, days)


def test_due_buttons(ledger):
    s = Session(ledger, "en")
    s.handle("Ramesh Traders se 5000 udhaar liya")
    s.handle("skip")
    r = s.handle("", choice="d15")
    assert r["screen"] == "readback" and "to be returned by" in r["say"]


def test_several_kinds_and_days_in_one_breath(ledger):
    s = Session(ledger, "hi")
    r = s.handle("गोपाल जी 340 उधार, कल वर्मा जी ने 500 दिए, जोशी जी को 1000 नकद उधार दिए")
    assert r["batch"]["total"] == 3 and r["data"]["direction"] == "credit"
    r = s.handle("हाँ")
    assert r["data"]["direction"] == "payment" and r["data"]["date"]          # yesterday, read back with its date
    r = s.handle("हाँ")
    assert r["screen"] == "due"                                               # the cash loan asks when it comes back
    r = s.handle("15 दिन")
    while r["screen"] != "saved":
        r = s.handle("हाँ")
    kinds = [e["type"] for e in ledger.recent(3)]
    assert sorted(kinds) == ["credit", "lent", "payment"]


def test_description_is_kept_and_read_back(ledger):
    s = Session(ledger, "hi")
    s.handle("गोपाल जी को 500 उधार, शादी के लिए")
    r = s._readback() if s.stage == "confirm" else None
    assert r and "(शादी के लिए)" in r["say"]
    s.handle("हाँ")
    assert ledger.recent(1)[0]["note"] == "शादी के लिए"


def test_promise_with_a_time_sets_a_reminder(ledger):
    s = Session(ledger, "hi")
    r = s.handle("Verma ji ne 50 diye, baaki agle hafte denge")
    assert r["screen"] == "readback" and "याद दिलाऊँगा" in r["say"]           # "agle hafte": no need to ask
    s.handle("haan")
    rem = ledger.due_reminders(now() + timedelta(days=8))
    assert any(e["note"] == "baaki agle hafte denge" for e in rem)


def test_promise_without_a_time_asks_when(ledger):
    s = Session(ledger, "en")
    r = s.handle("Ramu bhaiya ko 300 udhaar, salary aane pe dega")         # "salary" is not "saal" (a year)
    assert r["screen"] == "due"
    r = s.handle("15 tarikh tak")
    assert r["screen"] == "readback" and r["data"]["amount"] == 300 and "to be returned by" in r["say"]


def test_saying_another_day_corrects_the_day_not_the_amount(ledger):
    s = Session(ledger, "hi")
    s.handle("Gopal ji ko 200 udhaar")
    r = s.handle("nahi, kal ka tha")
    assert r["data"]["amount"] == 200 and r["data"]["date"]



@pytest.mark.asks_due
def test_udhaar_given_asks_when_it_comes_back_and_reminds(ledger):
    s = Session(ledger, "en")
    r = s.handle("Gave Patel uncle 200 udhaar")
    assert r["screen"] == "due" and r["data"]["kind"] == "credit"
    r = s.handle("15 days")
    assert r["screen"] == "readback" and "on udhaar" in r["say"] and "to be returned by" in r["say"]
    s.handle("yes")
    entry = ledger.recent(1)[0]
    assert entry["due_at"] and ledger.due_reminders() == []
    later = ledger.due_reminders(now() + timedelta(days=11))           # two-thirds of 15 days: remind
    assert [e["id"] for e in later] == [entry["id"]]
    s2 = Session(ledger, "en")                                          # Patel uncle pays: the reminder ends
    s2.handle("Patel uncle ne 200 diye")
    s2.handle("yes")
    assert ledger.due_reminders(now() + timedelta(days=11)) == []


@pytest.mark.asks_due
def test_udhaar_return_date_can_be_skipped(ledger):
    s = Session(ledger, "hi")
    s.handle("गोपाल जी को 200 उधार")
    r = s.handle("", choice="skip")
    assert r["screen"] == "readback" and "लौटाना" not in r["say"]


def test_english_says_given_and_to_collect(ledger):
    r = Session(ledger, "en").handle("Gave Patel uncle 200 udhaar")
    assert "You gave Patel uncle ₹200 on udhaar" in r["say"] and "now owes you" in r["say"] and "credit" not in r["say"]


def test_i_gave_asks_only_the_gave_side(ledger):
    s = Session(ledger, "en")
    r = s.handle("I have given 1000 rupees")
    assert r["say"].startswith("For whom")                       # "have given" is not a name
    r = s.handle("Verma ji")
    assert r["screen"] == "direction" and r["data"]["side"] == "to"


def test_i_got_asks_only_the_got_side(ledger):
    r = Session(ledger, "en").handle("I got 500 from Verma ji")
    assert r["screen"] == "direction" and r["data"]["side"] == "from"


def test_i_is_not_part_of_a_new_name(ledger):
    r = Session(ledger, "hi").handle("मैंने गुप्ता होलसेल को 3000 दिए")
    assert "नया ग्राहक: गुप्ता होलसेल?" in r["say"]


# ---- days left, and the Overdue tab -------------------------------------------------
def _status(ledger, cid, days):
    return next(c for c in ledger.rows(today=now() + timedelta(days=days)) if c["id"] == cid)


def test_days_left_go_down_every_day_then_the_customer_is_late():
    led = Ledger(":memory:")
    arnold = led.add_customer("Arnold")["id"]
    led.add_entry(arnold, "credit", 1000, due_at=now() + timedelta(days=30))
    assert [_status(led, arnold, d)["days_left"] for d in (0, 1, 29, 30, 31)] == [30, 29, 1, 0, -1]
    assert [_status(led, arnold, d)["status"] for d in (0, 30, 31)] == ["open", "open", "late"]   # due today is still on time
    led.add_entry(arnold, "payment", 1000)
    assert _status(led, arnold, 31)["status"] == "settled"


def test_one_payment_does_not_close_two_dates():
    led = Ledger(":memory:")
    a = led.add_customer("Arnold")["id"]
    led.add_entry(a, "credit", 1000, due_at=now() + timedelta(days=10))
    led.add_entry(a, "credit", 500, due_at=now() + timedelta(days=20))
    led.add_entry(a, "payment", 1200)
    assert [(e["left"], e["days_left"]) for e in led.open_dues()] == [(300, 20)]


def test_without_a_date_late_after_30_days():
    led = Ledger(":memory:")
    a = led.add_customer("Arnold")["id"]
    led.add_entry(a, "credit", 100, at=now() - timedelta(days=31))
    c = led.rows()[0]
    assert c["status"] == "late" and c["days_left"] is None


def test_a_loan_the_shop_took_is_late_too():
    led = Ledger(":memory:")
    a = led.add_customer("Gupta")["id"]
    led.add_entry(a, "borrowed", 5000, due_at=now() + timedelta(days=5))
    assert _status(led, a, 0)["status"] == "open" and _status(led, a, 6)["status"] == "late"


@pytest.mark.parametrize("lang, side", [(x, s) for x in ("en", "hi", "mr", "gu", "bn", "kn") for s in ("to", "from", None)])
def test_which_kind_is_asked_in_a_whole_sentence(ledger, lang, side):
    from khata.say import T
    key = "direction" + (f"_{side}" if side else "")
    assert "{who}" in T[lang][key] and "{amt}" in T[lang][key] and T[lang][key].endswith("?")
