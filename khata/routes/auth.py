"""Log in, sign up, the demo shop, log out, and "whose khata is this request for"."""
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from .. import langs
from ..accounts import COOKIE, DEMO, LOGIN_DAYS, AuthError, Shop

router = APIRouter()


class Credentials(BaseModel):
    phone: str = Field(..., max_length=20)
    pin: str = Field(..., max_length=4)
    lang: str = "hi"


def current_shop(request: Request) -> Shop:
    """The logged-in shop for this request; 401 when nobody is logged in."""
    accounts = request.app.state.accounts
    acc = accounts.account(request.cookies.get(COOKIE))
    if not acc:
        raise HTTPException(401, "login")
    return accounts.shop(acc["shop"])


def _logged_in(request: Request, token: str, account: dict | None = None) -> JSONResponse:
    acc = account or request.app.state.accounts.account(token)
    res = JSONResponse(_me(request, acc))
    res.set_cookie(COOKIE, token, max_age=LOGIN_DAYS * 86400, httponly=True, samesite="lax",
                   secure=request.url.scheme == "https", path="/")
    return res


def _me(request: Request, acc: dict) -> dict:
    shop = request.app.state.accounts.shop(acc["shop"]).ledger.shop()
    phone = acc["phone"]
    return {"demo": acc["shop"] == DEMO, "phone": None if phone == DEMO else phone[:2] + "••••" + phone[-4:],
            "shop": shop["name"], "setup_done": bool(shop["setup_done"])}


def _fail(err: AuthError):
    raise HTTPException(err.status, {"code": err.code, "wait": err.wait})


class Phone(BaseModel):
    phone: str = Field(..., max_length=20)


@router.post("/auth/check")
def check(body: Phone, request: Request):
    """Get started, step 1: the number decides the next screen (enter PIN, or create one)."""
    try:
        return {"exists": request.app.state.accounts.exists(body.phone)}
    except AuthError as err:
        _fail(err)


@router.post("/auth/signup")
def signup(body: Credentials, request: Request):
    try:
        token = request.app.state.accounts.signup(body.phone, body.pin, langs.norm(body.lang))
    except AuthError as err:
        _fail(err)
    return _logged_in(request, token)


@router.post("/auth/login")
def login(body: Credentials, request: Request):
    try:
        token = request.app.state.accounts.login(body.phone, body.pin)
    except AuthError as err:
        _fail(err)
    return _logged_in(request, token)


@router.post("/auth/demo")
def demo(request: Request):
    """One tap into the Gupta Kirana demo shop: no number, no PIN."""
    return _logged_in(request, request.app.state.accounts.demo())


@router.get("/auth/me")
def me(request: Request):
    acc = request.app.state.accounts.account(request.cookies.get(COOKIE))
    if not acc:
        raise HTTPException(401, "login")
    return _me(request, acc)


@router.post("/auth/logout")
def logout(request: Request):
    request.app.state.accounts.logout(request.cookies.get(COOKIE))
    res = JSONResponse({"ok": True})
    res.delete_cookie(COOKIE, path="/")
    return res
