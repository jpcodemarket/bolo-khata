"""The HTTP API, as the web app uses it. Starts with no keys, like `docker compose up`."""
import pytest
from fastapi.testclient import TestClient

from khata import config
from khata.main import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    for key in ("SARVAM_API_KEY", "WISPR_API_KEY"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.chdir(tmp_path)                     # no .env here
    c = TestClient(create_app(config.load()))
    assert c.post("/api/auth/demo").status_code == 200   # the one-tap demo shop
    return c


def test_starts_without_keys_and_serves_the_app(client):
    landing = client.get("/")
    assert landing.status_code == 200 and 'href="/app"' in landing.text
    page = client.get("/app")
    assert page.status_code == 200 and 'id="counter-form"' in page.text and 'id="type-box"' in page.text and 'btn-speak' not in page.text
    cfg = client.get("/api/config").json()
    assert cfg["engines"]["wispr"]["listen"] is False and cfg["engines"]["sarvam"]["speak"] is False
    assert cfg["shop"]["name"] == "Gupta Kirana"


def test_conversation_over_http(client):
    sid = client.post("/api/session", json={"lang": "hi"}).json()["id"]
    turn = lambda **b: client.post(f"/api/session/{sid}/turn", json=b).json()
    r = turn(text="Sharma ji ko 340 udhaar")
    cand = r["data"]["candidates"][0]["id"]
    r = turn(choice=cand)
    assert r["screen"] == "readback"
    r = turn(choice="yes")
    assert r["screen"] == "saved"
    eid = r["data"]["entry"]["id"]
    rev = client.post(f"/api/entries/{eid}/reverse", json={"reason": "test"})
    assert rev.status_code == 200 and rev.json()["reverses"] == eid
    assert client.post(f"/api/entries/{eid}/reverse", json={}).status_code == 409


def test_ledger_and_customer_pages(client):
    data = client.get("/api/customers?sort=oldest").json()
    assert data["count"] == 12 and data["customers"][0]["days"] > 30
    cid = data["customers"][0]["id"]
    page = client.get(f"/api/customers/{cid}").json()
    assert page["entries"] and "•" in page["customer"]["phone_masked"]
    assert "कुल बाकी" in client.get(f"/api/customers/{cid}/statement").text
    assert "To collect" in client.get(f"/api/customers/{cid}/statement?lang=en").text


def test_audio_proof_round_trip(client):
    aid = client.post("/api/audio", files={"file": ("a.webm", b"fake-audio", "audio/webm")}).json()["id"]
    assert client.get(f"/api/audio/{aid}").content == b"fake-audio"
    assert client.get("/api/audio/../../etc").status_code == 404


def test_cloud_speech_says_key_not_set(client):
    assert client.post("/api/stt", files={"file": ("a.wav", b"x", "audio/wav")}).status_code == 503
    assert client.post("/api/tts", json={"text": "namaste"}).status_code == 503


def test_shop_settings_validation(client):
    assert client.post("/api/shop", json={"upi": "not a upi"}).status_code == 422
    assert client.post("/api/shop", json={"upi": "meri.dukan@okaxis", "large_limit": 5000}).json()["large_limit"] == 5000


def test_export_and_wipe(client):
    csv = client.get("/api/export.csv")
    assert csv.headers["content-type"].startswith("text/csv") and "Sharma ji" in csv.text
    client.post("/api/data/wipe")
    assert client.get("/api/customers").json()["count"] == 0
    client.post("/api/demo/reset")
    assert client.get("/api/customers").json()["count"] == 12


def test_names_follow_the_page_language(client):
    hi = client.get("/api/customers?sort=az").json()["customers"]
    en = client.get("/api/customers?sort=az&lang=en").json()["customers"]
    assert "शर्मा जी" in {c["name"] for c in hi} and "Sharma ji" in {c["name"] for c in en}
    assert "गली 4 वाले" in {c["tag"] for c in hi} and "gali 4 wale" in {c["tag"] for c in en}
    recent = client.get("/api/today?lang=en").json()["recent"]
    assert all(not any("ऀ" <= ch <= "ॿ" for ch in e["customer_name"]) for e in recent)


def test_hands_free_ignores_chatter_quietly(client):
    sid = client.post("/api/session", json={"lang": "hi"}).json()["id"]
    turn = lambda t: client.post(f"/api/session/{sid}/turn", json={"text": t, "passive": True}).json()
    for chatter in ("bhaiya aaj garmi bahut hai", "haan haan theek", "kal milte hain"):
        assert turn(chatter).get("ignored")
    r = turn("Verma ji ne 500 diye UPI se")          # a real command still works, misses were not counted
    assert not r.get("ignored") and r["screen"] == "readback" and r["data"]["amount"] == 500


def test_voice_proof_can_arrive_after_the_words(client):
    sid = client.post("/api/session", json={"lang": "hi"}).json()["id"]
    turn = lambda **b: client.post(f"/api/session/{sid}/turn", json=b).json()
    proof = lambda aid: client.post(f"/api/session/{sid}/proof", json={"audio_id": aid}).json()["attached"]
    aid = client.post("/api/audio", files={"file": ("x.webm", b"voice")}).json()["id"]
    turn(text="Verma ji ne 500 diye UPI se")
    late = client.post("/api/audio", files={"file": ("y.webm", b"voice2")}).json()["id"]
    saved = turn(text="haan")
    assert saved["screen"] == "saved" and saved["data"]["entry"]["audio_id"] is None
    assert proof(aid) in ("entry", "draft")              # uploaded after "haan": still lands on the entry
    entries = client.get(f"/api/customers/{saved['data']['entry']['customer_id']}").json()["entries"]
    assert entries[0]["audio_id"] == aid
    assert proof(late) in ("none", "draft")              # a second one never overwrites it


def test_all_transactions_page_by_page(client):
    first = client.get("/api/entries?limit=10").json()
    assert len(first["entries"]) == 10 and first["more"]
    times = [e["created_at"] for e in first["entries"]]
    assert times == sorted(times, reverse=True)                      # newest first, with full dates
    nxt = client.get(f"/api/entries?limit=10&before={first['entries'][-1]['id']}").json()
    assert not {e["id"] for e in nxt["entries"]} & {e["id"] for e in first["entries"]}
    assert all(e["type"] == "payment" for e in client.get("/api/entries?kind=payment").json()["entries"])
