"""Sarvam: the LLM helps only where the rules are unsure and never adds money; speech requests
match Sarvam's current API. No network: the LLM and Sarvam's server are faked."""
import asyncio
import base64
import json

import pytest

from khata import llm, speech
from khata.config import Settings
from khata.dialog import Session
from khata.ledger import Ledger
from khata.seed import seed


@pytest.fixture
def ledger():
    led = Ledger(":memory:")
    seed(led)
    return led


def fake(answer):
    calls = []

    def call(text, names, lang):
        calls.append(text)
        return answer
    call.calls = calls
    return call


def test_no_key_no_llm_rules_unchanged(ledger):
    r = Session(ledger, "hi").handle("वर्मा जी ने 500 दिए")
    assert r["data"]["direction"] == "payment" and not r["data"].get("ai")


def test_llm_not_asked_when_the_rules_are_sure(ledger):
    ai = fake({"kind": "lent"})
    Session(ledger, "hi", llm=ai).handle("वर्मा जी ने 500 दिए")
    assert ai.calls == []


def test_llm_fills_the_kind_the_rules_could_not_tell(ledger):
    ai = fake({"kind": "payment", "customer": "Verma ji", "amount": 500, "date": None, "due_date": None, "note": None})
    r = Session(ledger, "hi", llm=ai).handle("Verma ji 500")          # rules alone would ask "which kind?"
    assert r["screen"] == "readback" and r["data"]["direction"] == "payment" and r["data"]["ai"]


def test_llm_can_never_add_money_that_was_not_said(ledger):
    ai = fake({"kind": "credit", "customer": "Verma ji", "amount": 999, "date": None, "due_date": None, "note": None})
    r = Session(ledger, "hi", llm=ai).handle("Verma ji ko kuch saman udhaar diya")
    assert r["data"]["amount"] is None                                 # 999 was never said: the app asks "how much?"


def test_llm_finds_the_customer_and_the_note_in_a_messy_sentence(ledger):
    ai = fake({"kind": "credit", "customer": "Fatima didi", "amount": 250, "date": None, "due_date": None,
               "note": "bachche ki fees ke liye"})
    r = Session(ledger, "hi", llm=ai).handle("arre wo jo fatima didi hain na unko 250 de diye udhaar mein bachche ki fees ke liye")
    assert r["data"]["customer"]["name"] and r["data"]["amount"] == 250 and r["data"]["note"]


def test_llm_down_the_rules_stand(ledger):
    r = Session(ledger, "hi", llm=fake(None)).handle("Verma ji 500")
    assert r["screen"] == "direction"


def test_understand_reads_sarvams_answer(monkeypatch):
    seen = {}

    class Res:
        def raise_for_status(self):
            pass

        def json(self):
            return {"choices": [{"message": {"content": '{"kind": "credit", "customer": "Sharma ji", "amount": 340,'
                                                        ' "date": null, "due_date": null, "note": null}'}}]}

    def post(url, json, timeout, headers):
        seen.update(url=url, body=json, headers=headers)
        return Res()
    monkeypatch.setattr(llm.httpx, "post", post)
    out = llm.understand("k", "Sharma ji ko 340 udhaar", ["Sharma ji"], "hi")
    assert out["amount"] == 340 and seen["url"].endswith("/v1/chat/completions")
    assert seen["body"]["model"] == "sarvam-105b-conversations" and seen["body"]["temperature"] == 0
    assert seen["body"]["response_format"]["type"] == "json_schema" and seen["headers"]["Authorization"] == "Bearer k"


def test_understand_gives_up_quietly(monkeypatch):
    def boom(*a, **k):
        raise llm.httpx.ConnectError("no network")
    monkeypatch.setattr(llm.httpx, "post", boom)
    assert llm.understand("k", "x", [], "hi") is None


class FakeClient:
    sent = []

    def __init__(self, *a, **k):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def post(self, url, **kw):
        FakeClient.sent.append((url, kw))

        class Res:
            status_code = 200

            def json(self):
                return {"transcript": "शर्मा जी को 340 उधार", "audios": [base64.b64encode(b"RIFFwav").decode()]}
        return Res()


def cfg():
    return Settings(data_dir=None, sarvam_key="k", sarvam_speaker="", wispr_key="", demo_data=False, audio_days=180)


def test_sarvam_listening_request(monkeypatch):
    FakeClient.sent = []
    monkeypatch.setattr(speech.httpx, "AsyncClient", FakeClient)
    out = asyncio.run(speech.transcribe(cfg(), b"wav", "hi", ["Sharma ji", "Verma ji"]))
    url, kw = FakeClient.sent[0]
    assert out == {"text": "शर्मा जी को 340 उधार", "engine": "sarvam"} and url.endswith("/speech-to-text")
    assert kw["data"]["model"] == "saaras:v4" and kw["data"]["mode"] == "codemix" and "Sharma ji" in kw["data"]["keyterms"]
    assert kw["headers"] == {"api-subscription-key": "k"}


def test_sarvam_speaking_request(monkeypatch):
    FakeClient.sent = []
    monkeypatch.setattr(speech.httpx, "AsyncClient", FakeClient)
    audio = asyncio.run(speech.speak(cfg(), "लिख दिया", "kn"))
    url, kw = FakeClient.sent[0]
    assert audio == b"RIFFwav" and url.endswith("/text-to-speech")
    assert kw["json"]["language_code"] == "kn-IN" and kw["json"]["model"] == "bulbul:v3" and kw["json"]["speaker"] == "shubh"


def test_sarvam_key_terms_never_repeat(monkeypatch):
    """Two customers both called "शर्मा जी" are normal; Sarvam refuses repeated key terms (HTTP 400)."""
    FakeClient.sent = []
    monkeypatch.setattr(speech.httpx, "AsyncClient", FakeClient)
    asyncio.run(speech.transcribe(cfg(), b"wav", "hi", ["शर्मा जी", "वर्मा जी", "शर्मा जी", " "]))
    terms = json.loads(FakeClient.sent[0][1]["data"]["keyterms"])
    assert terms == ["शर्मा जी", "वर्मा जी"]


def test_sarvam_refusing_key_terms_still_listens(monkeypatch):
    sent = []

    class Refuses(FakeClient):
        async def post(self, url, **kw):
            sent.append(kw["data"])

            class Res:
                status_code = 400 if "keyterms" in kw["data"] else 200
                text = "Keyterms must not contain duplicates."

                def json(self):
                    return {"transcript": "रमेश को 1000 दिए"}
            return Res()
    monkeypatch.setattr(speech.httpx, "AsyncClient", Refuses)
    out = asyncio.run(speech.transcribe(cfg(), b"wav", "hi", ["Ramu bhaiya"]))
    assert out["text"] == "रमेश को 1000 दिए" and len(sent) == 2 and "keyterms" not in sent[1]


def test_llm_never_flips_i_gave_into_they_paid(ledger):
    """"maine Verma ji ko 1000 diye": money went to them. The model says "payment"; the app
    still asks which kind, offering only the "you gave" side."""
    ai = fake({"kind": "payment", "customer": "वर्मा जी", "amount": 1000, "date": None, "due_date": None, "note": None})
    r = Session(ledger, "hi", llm=ai).handle("मैंने वर्मा जी को 1000 दिए।")
    assert ai.calls and r["screen"] == "direction" and r["data"]["side"] == "to"


def test_llm_never_swaps_a_new_name_for_a_known_one(ledger):
    """"Ramesh" is new; the model may pick the known "Ramu bhaiya" who sounds alike."""
    ai = fake({"kind": "unknown", "customer": "रामू भैया", "amount": 1000, "date": None, "due_date": None, "note": None})
    s = Session(ledger, "hi", llm=ai)
    r = s.handle("मैंने रमेश को 1000 दिए।")
    assert s.draft.customer is None and s.draft.new_name == "Ramesh" and "रामू" not in r["say"]
