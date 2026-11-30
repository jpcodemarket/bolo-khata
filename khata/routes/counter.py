"""The Counter: conversation turns and today's numbers."""
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from .. import langs
from ..dialog import Session
from ..llm import understand
from ..views import date_label, entry_view
from .auth import current_shop

router = APIRouter()
MAX_SESSIONS = 200


class Start(BaseModel):
    lang: str = "hi"


class Turn(BaseModel):
    text: str = Field("", max_length=500)
    alternatives: list[str] = Field(default_factory=list, max_length=5)
    audio_id: str | None = Field(None, max_length=64)
    choice: str | int | float | None = None
    passive: bool = False           # heard hands-free: say nothing unless it is a khata command


def _session(request: Request, sid: str):
    """A conversation, only for the shop that started it."""
    s = request.app.state.sessions.get(sid)
    return s if s and getattr(s, "shop_id", None) == current_shop(request).id else None


@router.post("/session")
def start(body: Start, request: Request):
    sessions = request.app.state.sessions
    if len(sessions) >= MAX_SESSIONS:
        sessions.pop(next(iter(sessions)))
    shop = current_shop(request)
    cfg = request.app.state.cfg
    llm = (lambda text, names, lang: understand(cfg.sarvam_key, text, names, lang)) if cfg.sarvam_key else None
    s = Session(shop.ledger, langs.norm(body.lang), llm=llm)
    s.shop_id = shop.id
    sessions[s.id] = s
    return {"id": s.id, "lang": s.lang}


@router.post("/session/{sid}/turn")
def turn(sid: str, body: Turn, request: Request):
    s = _session(request, sid)
    if not s:
        raise HTTPException(404, "session expired")
    choice = body.choice
    if isinstance(choice, float) and choice.is_integer():
        choice = int(choice)
    choice = None if choice is None else str(choice)
    idle, misses = s.stage == "idle", s.misses
    s.passive = body.passive
    out = s.handle(body.text, body.alternatives[:2], body.audio_id, choice)
    if body.passive and idle and out["stage"] == "idle" and out["screen"] == "error":
        s.misses = misses                          # shop chatter is not a "didn't understand"
        return {**out, "ignored": True}
    return out


class Proof(BaseModel):
    audio_id: str = Field(..., pattern=r"^[a-f0-9]{32}$")


@router.post("/session/{sid}/proof")
def proof(sid: str, body: Proof, request: Request):
    """The voice recording of a turn, attached once its upload finishes (the words went first)."""
    s = _session(request, sid)
    if not s:
        raise HTTPException(404, "session expired")
    return {"attached": s.attach_audio(body.audio_id)}


@router.post("/session/{sid}/lang")
def set_lang(sid: str, body: Start, request: Request):
    s = _session(request, sid)
    if not s:
        raise HTTPException(404, "session expired")
    s.lang = langs.norm(body.lang)
    return {"lang": s.lang}


@router.get("/today")
def today(request: Request, lang: str = "hi"):
    ledger = current_shop(request).ledger
    lang = langs.norm(lang)
    reminders = [{**entry_view(e, lang), "days_left": e["days_left"], "left": e["left"], "due_label": date_label(e["due_at"], lang),
                  "balance": e["balance"]} for e in ledger.due_reminders()]
    return {"stats": ledger.day_stats(), "recent": [entry_view(e, lang) for e in ledger.recent(5)],
            "shop": ledger.shop(), "reminders": reminders}
