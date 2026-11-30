"""Settings from the environment. Every one is optional: the app starts with none."""
import os
from dataclasses import dataclass
from pathlib import Path


def _load_dotenv(path: Path = Path(".env")) -> None:
    """Read a local .env when run without Docker (Docker Compose passes the same variables)."""
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, val = line.partition("=")
            os.environ.setdefault(key.strip(), val.strip().strip('"').strip("'"))


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    sarvam_key: str
    sarvam_speaker: str
    wispr_key: str
    demo_data: bool
    audio_days: int

    @property
    def engines(self) -> dict:
        """Which voice engines are live, for the settings screen ("key not set")."""
        return {
            "browser": {"listen": True, "speak": True},
            "wispr": {"listen": bool(self.wispr_key)},
            "sarvam": {"listen": bool(self.sarvam_key), "speak": bool(self.sarvam_key), "understand": bool(self.sarvam_key)},
        }


def load() -> Settings:
    _load_dotenv()
    data = Path(os.environ.get("DATA_DIR", "./runtime"))
    data.mkdir(parents=True, exist_ok=True)
    (data / "audio").mkdir(exist_ok=True)
    return Settings(
        data_dir=data,
        sarvam_key=os.environ.get("SARVAM_API_KEY", "").strip(),
        sarvam_speaker=os.environ.get("SARVAM_SPEAKER", "").strip(),
        wispr_key=os.environ.get("WISPR_API_KEY", "").strip(),
        demo_data=os.environ.get("DEMO_DATA", "on").lower() != "off",
        audio_days=int(os.environ.get("AUDIO_KEEP_DAYS", "180") or 180),
    )
