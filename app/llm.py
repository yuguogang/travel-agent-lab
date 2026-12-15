"""Thin wrapper around the OpenAI-compatible chat completions API."""

from __future__ import annotations

from typing import Any, Optional

from openai import OpenAI

from config import settings


class LLMClient:
    """Chat client that works with DeepSeek or any OpenAI-compatible endpoint."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> None:
        self.model = model or settings.model
        self.temperature = settings.temperature if temperature is None else temperature
        self.max_tokens = settings.max_tokens if max_tokens is None else max_tokens
        self.client = OpenAI(
            api_key=api_key or settings.api_key,
            base_url=base_url or settings.base_url,
        )

    def chat(
        self,
        messages: list[dict],
        tools: Optional[list[dict]] = None,
        **kwargs: Any,
    ):
        """Send messages and return the assistant message object."""

        params: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
        }
        if tools:
            params["tools"] = tools
            params["tool_choice"] = "auto"
        params.update(kwargs)

        response = self.client.chat.completions.create(**params)
        return response.choices[0].message
