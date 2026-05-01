"""Configuration helpers for the summary API."""

from dataclasses import dataclass
import os

DEFAULT_MODEL_NAME = "gemini-2.5-flash"


@dataclass(frozen=True)
class Settings:
    """Application settings loaded from environment variables."""

    gemini_api_key: str | None = None
    model_name: str = DEFAULT_MODEL_NAME


def get_settings() -> Settings:
    """Load settings without requiring secrets at import time."""
    return Settings(
        gemini_api_key=os.getenv("GEMINI_API_KEY") or None,
        model_name=os.getenv("SUMMARY_API_MODEL", DEFAULT_MODEL_NAME),
    )
