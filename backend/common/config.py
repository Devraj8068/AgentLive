"""Centralized runtime configuration for the AI Agent Browser backend."""

from dataclasses import dataclass
from functools import lru_cache
import os
from pathlib import Path

from dotenv import load_dotenv

from backend.common.paths import BACKEND_DIR


@dataclass(frozen=True)
class Settings:
    """Application settings loaded from environment variables."""

    openai_api_key: str | None
    backend_host: str
    backend_port: int
    frontend_origin: str
    browser_headless: bool
    browser_slow_mo_ms: int
    live_frame_interval_ms: int
    live_frame_quality: int


def _get_bool_env(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@lru_cache(maxsize=1)
def load_environment() -> None:
    """Load variables from `backend/.env` once per process."""
    env_path = Path(BACKEND_DIR) / ".env"
    load_dotenv(dotenv_path=env_path)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings."""
    load_environment()
    return Settings(
        openai_api_key=os.getenv("OPENAI_API_KEY"),
        backend_host=os.getenv("BACKEND_HOST", "0.0.0.0"),
        backend_port=int(os.getenv("BACKEND_PORT", "8000")),
        frontend_origin=os.getenv("FRONTEND_ORIGIN", "http://localhost:3000"),
        browser_headless=_get_bool_env("BROWSER_HEADLESS", True),
        browser_slow_mo_ms=int(os.getenv("BROWSER_SLOW_MO_MS", "0")),
        live_frame_interval_ms=int(os.getenv("LIVE_FRAME_INTERVAL_MS", "350")),
        live_frame_quality=int(os.getenv("LIVE_FRAME_QUALITY", "70")),
    )


def require_openai_api_key() -> str:
    """Return the OpenAI key or raise a clear configuration error."""
    api_key = get_settings().openai_api_key
    if not api_key:
        raise RuntimeError(
            "OPENAI_API_KEY is missing. Copy backend/.env.example to backend/.env and set the key."
        )
    return api_key
