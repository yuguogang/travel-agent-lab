"""Central configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


def _get(*keys: str, default: str = "") -> str:
    for key in keys:
        value = os.getenv(key)
        if value:
            return value
    return default


@dataclass
class Settings:
    api_key: str = _get("DEEPSEEK_API_KEY", "OPENAI_API_KEY")
    base_url: str = _get(
        "LLM_BASE_URL", "OPENAI_BASE_URL", default="https://api.deepseek.com"
    )
    model: str = _get("LLM_MODEL", default="deepseek-chat")
    temperature: float = float(_get("LLM_TEMPERATURE", default="0.3"))
    max_tokens: int = int(_get("LLM_MAX_TOKENS", default="2048"))
    max_turns: int = int(_get("AGENT_MAX_TURNS", default="6"))


settings = Settings()
