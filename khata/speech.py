"""Cloud speech, used only when a key is set. Keys stay on the server.

Listening order: Wispr Flow -> Sarvam saaras:v4 (code-mix for Hinglish, the
customer names as key terms) -> the browser's own recogniser (which needs no
server at all). Speaking: Sarvam bulbul:v3, else the phone's own voice. Audio is
passed through and never logged. Understanding with Sarvam's LLM is in llm.py.

Wispr Flow gets the customer names as dictionary context, so it spells
"Sharma ji" and "Fatima didi" the way the ledger does.
"""
import base64
import json
import logging

import httpx

from .config import Settings
from .langs import LANGS

log = logging.getLogger("khata.speech")
SARVAM = "https://api.sarvam.ai"
WISPR = "https://platform-api.wisprflow.ai/api/v1/dash/api"
LANG_CODE = {code: v["speech"] for code, v in LANGS.items()}


class SpeechError(Exception):
    pass


async def transcribe(cfg: Settings, wav: bytes, lang: str, names: list[str]) -> dict:
    """WAV (16 kHz mono) in -> {"text", "engine"}; tries each engine that has a key."""
    errors = []
    if cfg.wispr_key:
        try:
            return {"text": await _wispr(cfg, wav, lang, names), "engine": "wispr"}
        except Exception as err:  # fall through to the next engine
            errors.append(f"wispr: {err}")
            log.warning("wispr listening failed: %s", err)
    if cfg.sarvam_key:
        try:
            return {"text": await _sarvam_stt(cfg, wav, lang, list(names)), "engine": "sarvam"}
        except Exception as err:
            errors.append(f"sarvam: {err}")
            log.warning("sarvam listening failed: %s", err)
    raise SpeechError("; ".join(errors) or "no speech key set")


async def _wispr(cfg: Settings, wav: bytes, lang: str, names: list[str]) -> str:
    async with httpx.AsyncClient(timeout=15) as http:
        res = await http.post(WISPR, headers={"Authorization": f"Bearer {cfg.wispr_key}"}, json={
            "audio": base64.b64encode(wav).decode(),
            "language": [lang],
            "context": {"dictionary_context": names[:100]},
        })
    if res.status_code != 200:
        raise SpeechError(f"HTTP {res.status_code}")
    data = res.json()
    return (data.get("text") or data.get("transcript") or "").strip()


async def _sarvam_stt(cfg: Settings, wav: bytes, lang: str, names: list[str] = ()) -> str:
    async with httpx.AsyncClient(timeout=20) as http:
        res = await http.post(
            f"{SARVAM}/speech-to-text",
            headers={"api-subscription-key": cfg.sarvam_key},
            files={"file": ("speech.wav", wav, "audio/wav")},
            data={"model": "saaras:v4",
                  # Hinglish/English speakers mix scripts: codemix; the other languages: their own script
                  "mode": "codemix" if lang in ("hi", "en") else "transcribe",
                  "language_code": LANG_CODE.get(lang, "unknown"),
                  "keyterms": json.dumps(names[:50], ensure_ascii=False)},       # customer names, spelled right
        )
    if res.status_code != 200:
        raise SpeechError(f"HTTP {res.status_code}")
    return (res.json().get("transcript") or "").strip()


async def speak(cfg: Settings, text: str, lang: str) -> bytes:
    """Text -> WAV with Sarvam bulbul:v3 (voice from SARVAM_SPEAKER, default "shubh")."""
    if not cfg.sarvam_key:
        raise SpeechError("SARVAM_API_KEY not set")
    body = {"text": text[:2500], "language_code": LANG_CODE.get(lang, "hi-IN"), "model": "bulbul:v3",
            "speaker": cfg.sarvam_speaker or "shubh", "pace": 1.1, "speech_sample_rate": 22050,
            "output_audio_codec": "wav"}
    async with httpx.AsyncClient(timeout=20) as http:
        res = await http.post(f"{SARVAM}/text-to-speech", json=body,
                              headers={"api-subscription-key": cfg.sarvam_key})
    if res.status_code != 200:
        raise SpeechError(f"HTTP {res.status_code}")
    audios = res.json().get("audios") or []
    if not audios:
        raise SpeechError("empty audio")
    return base64.b64decode("".join(audios))
