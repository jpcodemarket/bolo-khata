"""Bolo Khata server: serves the landing page (/), the web app (/app) and the API on port 8000.

Run with: uvicorn khata.main:create_app --factory --port 8000
Starts with no .env and no keys. On first start it fills the demo shop
(Gupta Kirana, Indore) unless DEMO_DATA=off. Shopkeepers log in with phone + PIN
(accounts.py); each shop's khata is its own SQLite file.
"""
import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import config
from .accounts import Accounts
from .routes import auth, counter, khata_book, shop, voice

WEB = Path(__file__).resolve().parent.parent / "web"


def create_app(cfg: config.Settings | None = None, db_path: str | None = None) -> FastAPI:
    cfg = cfg or config.load()
    accounts = Accounts(cfg.data_dir, db_path or str(cfg.data_dir / "khata.db"), demo_data=cfg.demo_data)
    app = FastAPI(title="Bolo Khata", docs_url="/api/docs", redoc_url=None)
    app.state.cfg, app.state.accounts, app.state.sessions = cfg, accounts, {}
    for module in (auth, counter, khata_book, shop, voice):
        app.include_router(module.router, prefix="/api")

    @app.get("/healthz")
    def health():
        return {"ok": True}

    @app.middleware("http")
    async def headers(request, call_next):
        res = await call_next(request)
        res.headers.setdefault("X-Content-Type-Options", "nosniff")
        res.headers.setdefault("Referrer-Policy", "same-origin")
        res.headers.setdefault("Permissions-Policy", "microphone=(self)")
        if request.url.path in ("/", "/app", "/sw.js") or request.url.path.endswith((".js", ".css", ".webmanifest")):
            res.headers["Cache-Control"] = "no-cache"
        return res

    @app.get("/", include_in_schema=False)
    def landing():
        return FileResponse(WEB / "landing.html")

    @app.get("/app", include_in_schema=False)
    def index():
        return FileResponse(WEB / "index.html")

    @app.get("/sw.js", include_in_schema=False)
    def service_worker():
        return FileResponse(WEB / "sw.js", media_type="text/javascript")

    app.mount("/", StaticFiles(directory=WEB), name="web")
    logging.getLogger("khata").info("Bolo Khata ready; engines: %s", cfg.engines)
    return app

