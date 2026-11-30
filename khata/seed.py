"""Demo data: Gupta Kirana, Indore, with 12 customers and about six weeks of entries.

Built so every demo moment has something to show: two "Sharma ji" (gali 4 wale
and medical wale), a few accounts unpaid for more than 30 days, an entry whose
amount was corrected during the read-back (Gopal ji, heard ₹100 too much) and one
reversed entry. Phone numbers are fake (90000 000xx).
"""
import random
from datetime import datetime, timedelta

from .ledger import Ledger, now

CUSTOMERS = [
    # name, name_hi, aliases, tag, phone, consent
    ("Sharma ji", "शर्मा जी", ["Sharma uncle"], "gali 4 wale", "9000000001", True),
    ("Sharma ji", "शर्मा जी", ["Sharma medical"], "medical wale", "9000000002", True),
    ("Verma ji", "वर्मा जी", [], None, "9000000003", True),
    ("Fatima didi", "फ़ातिमा दीदी", ["Fatima"], None, "9000000004", True),
    ("Ramu bhaiya", "रामू भैया", ["Ramu"], None, None, False),
    ("Patel uncle", "पटेल अंकल", ["Patel"], None, "9000000006", False),
    ("Gopal ji", "गोपाल जी", ["Gopal"], None, "9000000007", True),
    ("Meena aunty", "मीना आंटी", ["Meena"], None, "9000000008", True),
    ("Iqbal bhai", "इक़बाल भाई", ["Iqbal"], None, None, False),
    ("Sunita ji", "सुनीता जी", ["Sunita"], None, "9000000010", True),
    ("Joshi ji", "जोशी जी", ["Joshi"], None, "9000000011", False),
    ("Kavita didi", "कविता दीदी", ["Kavita"], None, "9000000012", True),
]

TAGS_HI = {"gali 4 wale": "गली 4 वाले", "medical wale": "मेडिकल वाले"}

ITEMS = [("atta", 80, "2 kg"), ("tel", 160, "1 l"), ("doodh", 60, "2"), ("cheeni", 45, "1 kg"),
         ("dal", 140, "1 kg"), ("chawal", 120, "2 kg"), ("sabun", 40, "2"), ("chai", 110, "250 g"),
         ("biscuit", 30, "3"), ("bread", 45, "1"), ("masala", 55, "1"), ("ghee", 290, "500 g")]

# Each customer: (credit entries as days-ago list, payment plan as (days-ago, amount))
PLANS = {
    0: ([34, 27, 20, 12, 6], [(25, 600), (10, 800)]),           # Sharma ji gali 4 -> about 900
    1: ([40, 38, 31, 22, 15, 4], [(26, 600)]),                    # Sharma ji medical: 40 days old
    2: ([33, 21, 14, 8, 2], [(18, 900), (5, 500)]),               # Verma ji
    3: ([19, 11, 3], [(9, 300)]),                                 # Fatima didi
    4: ([36, 29, 17, 9], [(14, 200)]),                            # Ramu bhaiya: 36 days
    5: ([33, 24, 13], [(20, 250)]),                               # Patel uncle: 33 days
    6: ([16, 10, 1], []),                                         # Gopal ji
    7: ([28, 18, 7], [(12, 700)]),                                # Meena aunty
    8: ([9, 5], [(3, 200)]),                                      # Iqbal bhai
    9: ([25, 15, 6], [(8, 500), (2, 300)]),                       # Sunita ji
    10: ([42, 30, 21], [(28, 400), (16, 600), (4, 300)]),         # Joshi ji
    11: ([12, 2], []),                                            # Kavita didi
}


# (minutes ago, customer, type, amount, items, method)
TODAY = [
    (95, 3, "credit", 120, [{"name": "doodh", "qty": "2"}, {"name": "bread", "qty": "1"}], None),
    (70, 2, "payment", 50, [], "upi"),
    (40, 7, "credit", 260, [{"name": "dal", "qty": "1 kg"}, {"name": "chawal", "qty": "1 kg"}], None),
    (22, 9, "payment", 50, [], "cash"),
]


def _basket(rng: random.Random) -> tuple[list[dict], int]:
    picks = rng.sample(ITEMS, rng.randint(1, 3))
    items = [{"name": n, "qty": q, "price": p} for n, p, q in picks]
    return items, sum(p for _, p, _ in picks)


def seed(ledger: Ledger, *, force: bool = False) -> bool:
    """Fill an empty ledger with the demo shop. Returns True if it seeded."""
    if ledger.customers() and not force:
        for tag, tag_hi in TAGS_HI.items():      # ledgers seeded before tags had a Hindi form
            ledger.db.execute("UPDATE customers SET tag_hi = ? WHERE tag = ? AND tag_hi IS NULL", (tag_hi, tag))
        ledger.db.commit()
        return False
    ledger.wipe()
    ledger.update_shop(name="Gupta Kirana", owner="Ramesh Gupta", city="Indore", upi="guptakirana@upi",
                       language="hi", large_limit=2000)
    rng = random.Random(27)
    today = now().replace(hour=10, minute=0, second=0, microsecond=0)
    start = today - timedelta(days=45)
    ids = []
    for name, name_hi, aliases, tag, phone, consent in CUSTOMERS:
        c = ledger.add_customer(name, name_hi=name_hi, aliases=aliases, tag=tag, tag_hi=TAGS_HI.get(tag), phone=phone,
                                consent=consent, at=start)
        ids.append(c["id"])
    events = []
    for idx, (credits, payments) in PLANS.items():
        for days in credits:
            items, total = _basket(rng)
            events.append((days, rng.randint(8, 20), idx, "credit", total, items, None))
        for days, amount in payments:
            events.append((days, rng.randint(8, 20), idx, "payment", amount, [], rng.choice(["cash", "upi"])))
    # Old balances moved over from the paper register.
    events.append((44, 9, 0, "opening", 1060, [], None))
    events.append((44, 9, 1, "opening", 1300, [], None))
    events.append((44, 9, 6, "opening", 1100, [], None))
    events.sort(key=lambda e: (-e[0], e[1]))
    gopal_last = None
    for days, hour, idx, etype, amount, items, method in events:
        if etype == "payment":   # a payment never exceeds what is owed
            amount = min(amount, int(ledger.balance(ids[idx]) * 0.8) // 50 * 50)
            if amount < 50:
                continue
        at = today - timedelta(days=days) + timedelta(hours=hour - 10, minutes=rng.randint(0, 59))
        spoken = _spoken(CUSTOMERS[idx][0], etype, amount, items, method)
        e = ledger.add_entry(ids[idx], etype, amount, method=method, items=items, spoken=spoken,
                             readings={"heard": amount, "agreed": True},
                             confirmed_by="voice:haan" if etype != "opening" else "voice:haan (kaagaz register)",
                             at=at, note="kaagaz register se" if etype == "opening" else None)
        if idx == 6 and etype == "credit":
            gopal_last = e
    if gopal_last:   # a read-back correction kept in the edit log
        amt = int(gopal_last["amount"])
        ledger.log(gopal_last["id"], "amount_corrected", amt + 100, amt, note=f'"nahi, {amt}"',
                   at=datetime.fromisoformat(gopal_last["created_at"]))
        ledger.db.commit()
    # One reversed entry: a duplicate the shopkeeper took back.
    dup = ledger.add_entry(ids[4], "credit", 220, items=[{"name": "dal", "qty": "1 kg", "price": 220}],
                           spoken="Ramu bhaiya ko 220 udhaar", at=today - timedelta(days=11, hours=-2))
    ledger.reverse(dup["id"], 'voice: "last wala galat tha" (do baar likh gaya tha)',
                   at=today - timedelta(days=11, hours=-2, minutes=-3))
    # This morning's counter, so "today" is not empty: minutes before now.
    clock = now()
    for mins, idx, etype, amount, items, method in TODAY:
        spoken = _spoken(CUSTOMERS[idx][0], etype, amount, items, method)
        ledger.add_entry(ids[idx], etype, amount, method=method, items=items, spoken=spoken,
                         readings={"heard": amount, "agreed": True}, at=clock - timedelta(minutes=mins))
    ledger.update_shop(setup_done=1)
    return True


def _spoken(name: str, etype: str, amount: int, items: list[dict], method: str | None) -> str:
    if etype == "payment":
        return f"{name} ne {amount} diye{' UPI se' if method == 'upi' else ''}"
    if etype == "opening":
        return f"{name} ka purana {amount} baaki hai"
    things = " aur ".join(i["name"] for i in items)
    return f"{name} ko {things}, {amount} udhaar"
