"""Logging in: phone + PIN, one khata per shop, and shops never see each other."""
import pytest
from fastapi.testclient import TestClient

from khata import config
from khata.accounts import clean_phone
from khata.main import create_app


@pytest.fixture
def app(tmp_path, monkeypatch):
    for key in ("SARVAM_API_KEY", "WISPR_API_KEY"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.chdir(tmp_path)
    return create_app(config.load())


def test_khata_needs_a_login(app):
    c = TestClient(app)
    for path in ("/api/config", "/api/today", "/api/customers", "/api/auth/me"):
        assert c.get(path).status_code == 401, path
    assert c.post("/api/session", json={"lang": "hi"}).status_code == 401
    assert c.get("/").status_code == 200 and c.get("/app").status_code == 200   # the pages themselves are public


def test_demo_shop_is_one_tap(app):
    c = TestClient(app)
    me = c.post("/api/auth/demo").json()
    assert me["demo"] and me["shop"] == "Gupta Kirana" and me["phone"] is None
    assert c.get("/api/customers").json()["count"] == 12


def test_sign_up_gives_an_empty_khata_of_your_own(app):
    c = TestClient(app)
    me = c.post("/api/auth/signup", json={"phone": "+91 98260 12345", "pin": "4321", "lang": "gu"}).json()
    assert not me["demo"] and me["phone"] == "98••••2345" and not me["setup_done"]
    assert c.get("/api/customers").json()["count"] == 0
    assert c.get("/api/config").json()["shop"]["language"] == "gu"
    c.post("/api/shop", json={"name": "Patel Stores", "setup_done": 1})
    sid = c.post("/api/session", json={"lang": "hi"}).json()["id"]
    turn = lambda t: c.post(f"/api/session/{sid}/turn", json={"text": t}).json()
    assert turn("रमेश जी को 200 उधार")["screen"] == "newcustomer"
    turn("स्किप")
    assert turn("हाँ")["screen"] == "saved"
    assert c.get("/api/customers").json()["count"] == 1
    assert c.post("/api/demo/reset").status_code == 403          # a real shop can't be overwritten with demo data


def test_shops_never_see_each_other(app):
    a, b = TestClient(app), TestClient(app)
    a.post("/api/auth/signup", json={"phone": "9826011111", "pin": "1111"})
    b.post("/api/auth/demo")
    a_sid = a.post("/api/session", json={"lang": "hi"}).json()["id"]
    assert b.post(f"/api/session/{a_sid}/turn", json={"text": "haan"}).status_code == 404   # not b's conversation
    aid = b.post("/api/audio", files={"file": ("x.webm", b"demo-voice")}).json()["id"]
    assert b.get(f"/api/audio/{aid}").status_code == 200
    assert a.get(f"/api/audio/{aid}").status_code == 404            # not a's recording
    assert a.get("/api/customers").json()["count"] == 0 and b.get("/api/customers").json()["count"] == 12
    assert a.get("/api/customers/1").status_code == 404


def test_log_in_and_out(app):
    c = TestClient(app)
    c.post("/api/auth/signup", json={"phone": "9826022222", "pin": "2468"})
    c.post("/api/auth/logout")
    assert c.get("/api/today").status_code == 401
    assert c.post("/api/auth/login", json={"phone": "98260 22222", "pin": "1357"}).status_code == 401
    assert c.post("/api/auth/login", json={"phone": "98260 22222", "pin": "2468"}).status_code == 200
    assert c.get("/api/today").status_code == 200


def test_wrong_pin_five_times_locks(app):
    c = TestClient(app)
    c.post("/api/auth/signup", json={"phone": "9826033333", "pin": "1234"})
    codes = [c.post("/api/auth/login", json={"phone": "9826033333", "pin": "0000"}).status_code for _ in range(5)]
    assert codes == [401, 401, 401, 401, 429]
    r = c.post("/api/auth/login", json={"phone": "9826033333", "pin": "1234"})
    assert r.status_code == 429 and r.json()["detail"]["code"] == "locked"     # even the right PIN waits


def test_sign_up_rules(app):
    c = TestClient(app)
    assert c.post("/api/auth/signup", json={"phone": "12345", "pin": "1234"}).json()["detail"]["code"] == "bad_phone"
    assert c.post("/api/auth/signup", json={"phone": "9826044444", "pin": "12a4"}).json()["detail"]["code"] == "bad_pin"
    c.post("/api/auth/signup", json={"phone": "9826044444", "pin": "1234"})
    assert c.post("/api/auth/signup", json={"phone": "09826044444", "pin": "9999"}).status_code == 409


def test_pins_are_never_stored_as_digits(app):
    TestClient(app).post("/api/auth/signup", json={"phone": "9826055555", "pin": "8642"})
    row = app.state.accounts.db.execute("SELECT pin_hash FROM accounts WHERE phone = '9826055555'").fetchone()
    assert "8642" not in row["pin_hash"] and len(row["pin_hash"]) == 128


@pytest.mark.parametrize("raw,phone", [("9826012345", "9826012345"), ("+91 98260-12345", "9826012345"),
                                       ("09826012345", "9826012345"), ("5826012345", None), ("98260", None)])
def test_phone_numbers(raw, phone):
    assert clean_phone(raw) == phone


def test_get_started_checks_the_number_first(app):
    c = TestClient(app)
    assert c.post("/api/auth/check", json={"phone": "98260 66666"}).json() == {"exists": False}
    c.post("/api/auth/signup", json={"phone": "9826066666", "pin": "1357"})
    assert TestClient(app).post("/api/auth/check", json={"phone": "+91 98260 66666"}).json() == {"exists": True}
    assert c.post("/api/auth/check", json={"phone": "123"}).status_code == 400


def test_login_cookie_ends_with_the_browser(tmp_path, monkeypatch):
    """Opened again, the app is never still logged in: the cookie has no lifetime of its own."""
    from fastapi.testclient import TestClient
    from khata.main import create_app
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    res = TestClient(create_app()).post("/api/auth/demo")
    cookie = res.headers["set-cookie"].lower()
    assert "max-age" not in cookie and "expires" not in cookie and "httponly" in cookie
