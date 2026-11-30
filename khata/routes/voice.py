"""Voice: cloud listening and speaking (when keys exist) and the audio kept as proof.

Audio proof is stored on this server's disk only, in the shop's own folder, linked to the
entry it confirmed, and deleted after AUDIO_KEEP_DAYS (default 180).
"""
import re
import time
import uuid

from fastapi import APIRouter, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, Response

from .. import speech
from .auth import current_shop

router = APIRouter()
MAX_AUDIO = 2_000_000           # ~1 minute of compressed speech is far less
_ID = re.compile(r"^[a-f0-9]{32}$")


@router.post("/audio")
async def save_audio(file: UploadFile, request: Request):
    data = await file.read(MAX_AUDIO + 1)
    if len(data) > MAX_AUDIO:
        raise HTTPException(413, "audio too long")
    if not data:
        raise HTTPException(400, "empty audio")
    folder = current_shop(request).audio
    _expire(folder, request.app.state.cfg.audio_days)
    aid = uuid.uuid4().hex
    (folder / f"{aid}.webm").write_bytes(data)
    return {"id": aid}


@router.get("/audio/{aid}")
def get_audio(aid: str, request: Request):
    if not _ID.match(aid):
        raise HTTPException(404, "no audio")
    path = current_shop(request).audio / f"{aid}.webm"      # only this shop's recordings
    if not path.exists():
        raise HTTPException(404, "no audio")
    return FileResponse(path, media_type="audio/webm")


@router.post("/stt")
async def stt(file: UploadFile, request: Request, lang: str = "hi"):
    cfg = request.app.state.cfg
    if not (cfg.wispr_key or cfg.sarvam_key):
        raise HTTPException(503, "key not set")
    wav = await file.read(MAX_AUDIO + 1)
    if len(wav) > MAX_AUDIO:
        raise HTTPException(413, "audio too long")
    names = [c["name"] for c in current_shop(request).ledger.customers()]
    try:
        return await speech.transcribe(cfg, wav, lang, names)
    except speech.SpeechError as err:
        raise HTTPException(502, f"speech failed: {err}") from err


@router.post("/tts")
async def tts(request: Request, lang: str = "hi"):
    current_shop(request)
    body = await request.json()
    text = str(body.get("text", ""))[:1500]
    try:
        wav = await speech.speak(request.app.state.cfg, text, lang)
    except speech.SpeechError as err:
        raise HTTPException(503, str(err)) from err
    return Response(wav, media_type="audio/wav")


def _expire(folder, days: int):
    cutoff = time.time() - days * 86400
    for f in folder.glob("*.webm"):
        if f.stat().st_mtime < cutoff:
            f.unlink(missing_ok=True)
