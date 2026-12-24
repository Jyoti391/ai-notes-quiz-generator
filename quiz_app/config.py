"""Application settings, read from environment variables (or a local .env file)."""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

DEFAULT_MODEL = "gemini-3-flash-preview"


class ConfigError(RuntimeError):
    """Raised when a required setting is missing."""


@dataclass(frozen=True)
class Settings:
    api_key: str
    model: str = DEFAULT_MODEL


def server_api_key() -> str:
    """The key configured by whoever hosts the app (environment or .env), or ''."""
    load_dotenv()
    return os.getenv("GEMINI_API_KEY", "").strip()


def load_settings(api_key: str | None = None) -> Settings:
    """Build settings. `api_key` (e.g. typed by the user) wins over the configured key."""
    key = (api_key or "").strip() or server_api_key()
    if not key:
        raise ConfigError(
            "No Gemini API key found. Add your key in the sidebar, or set GEMINI_API_KEY in .env. "
            "Get a free key at https://aistudio.google.com/apikey"
        )
    model = os.getenv("GEMINI_MODEL", "").strip() or DEFAULT_MODEL
    return Settings(api_key=key, model=model)
