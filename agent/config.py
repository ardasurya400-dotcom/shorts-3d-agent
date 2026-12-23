import os
from pathlib import Path
from typing import Optional
from google import genai

BASE_DIR = Path(__file__).resolve().parent.parent
AGENT_DIR = BASE_DIR / "agent"
DATA_DIR = AGENT_DIR / "data"
VIDEO_STUDIO_DIR = BASE_DIR / "video-studio"
VIDEO_DATA_PATH = VIDEO_STUDIO_DIR / "src" / "data" / "video_plan.json"
VOICEOVER_OUT = VIDEO_STUDIO_DIR / "public" / "voiceover.mp3"
ASSETS_DIR = VIDEO_STUDIO_DIR / "public" / "assets"
MODELS_DIR = VIDEO_STUDIO_DIR / "public" / "models"
TEMP_DIR = AGENT_DIR / "temp"


def load_keys():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    env_file = AGENT_DIR / "keys.env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k, v = k.strip(), v.strip().strip('"').strip("'")
            if v:
                os.environ[k] = v


def get_gemini_client(key_env_name: str, api_version: Optional[str] = None) -> genai.Client:
    load_keys()
    api_key = os.environ.get(key_env_name) or os.environ.get("GEMINI_API_KEY")
    if not api_key or "TEMPEL_" in api_key:
        raise SystemExit(f"ERROR: Isi dulu {key_env_name} atau GEMINI_API_KEY di agent/keys.env!")
    if api_version:
        return genai.Client(api_key=api_key, http_options={"api_version": api_version})
    return genai.Client(api_key=api_key)