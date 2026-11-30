"""Shop setup and settings: name, UPI ID, language, large-amount limit, engines."""
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from ..accounts import DEMO
from ..seed import seed
from .auth import current_shop

router = APIRouter()


class ShopEdit(BaseModel):
    name: str | None = Field(None, max_length=60)
    owner: str | None = Field(None, max_length=60)
    city: str | None = Field(None, max_length=40)
    upi: str | None = Field(None, max_length=60, pattern=r"^$|^[\w.\-]{2,}@[\w.\-]{2,}$")
    language: str | None = Field(None, pattern="^(hi|en|mr|gu|bn|kn)$")
    large_limit: int | None = Field(None, ge=100, le=1_000_000)
    setup_done: int | None = Field(None, ge=0, le=1)


@router.get("/config")
def config(request: Request):
    cfg, ledger = request.app.state.cfg, current_shop(request).ledger
    return {"shop": ledger.shop(), "engines": cfg.engines, "audio_days": cfg.audio_days,
            "names": [c["name"] for c in ledger.customers()]}


@router.post("/shop")
def update(body: ShopEdit, request: Request):
    return current_shop(request).ledger.update_shop(**body.model_dump(exclude_none=True))


@router.post("/demo/reset")
def reset_demo(request: Request):
    """Put the demo shop back (for judges and repeat demos). Only the demo shop."""
    shop = current_shop(request)
    if shop.id != DEMO:
        raise HTTPException(403, "only the demo shop can be reset")
    _drop_sessions(request, shop.id)
    seed(shop.ledger, force=True)
    return {"ok": True}


@router.post("/data/wipe")
def wipe(request: Request):
    """Delete every customer and entry: the shopkeeper's right to erase their data."""
    shop = current_shop(request)
    _drop_sessions(request, shop.id)
    shop.ledger.wipe()
    for f in shop.audio.glob("*"):
        f.unlink(missing_ok=True)
    shop.ledger.update_shop(setup_done=0)
    return {"ok": True}


def _drop_sessions(request: Request, shop_id: str):
    sessions = request.app.state.sessions
    for sid in [k for k, s in sessions.items() if getattr(s, "shop_id", None) == shop_id]:
        sessions.pop(sid, None)
