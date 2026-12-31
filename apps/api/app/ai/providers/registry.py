from __future__ import annotations

import os
from typing import Any

from .gemini import GeminiProvider
from .openai_compatible import OpenAICompatibleProvider


class ProviderRegistry:
    """Creates only providers backed by explicit environment configuration."""

    def __init__(self, providers: dict[str, Any] | None = None):
        self._providers = providers or {}

    @classmethod
    def from_environment(cls) -> "ProviderRegistry":
        providers: dict[str, Any] = {}
        if os.getenv("GEMINI_API_KEY"):
            providers["gemini"] = GeminiProvider(os.environ["GEMINI_API_KEY"], os.getenv("GEMINI_MODEL", "gemini-2.5-flash"))
        if os.getenv("GROQ_API_KEY"):
            providers["groq"] = OpenAICompatibleProvider("groq", "https://api.groq.com/openai/v1", os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"), os.environ["GROQ_API_KEY"])
        if os.getenv("OPENAI_API_KEY") or os.getenv("OPENAI_BASE_URL"):
            base = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
            providers["openai_compatible"] = OpenAICompatibleProvider("openai_compatible", base, os.getenv("OPENAI_MODEL", "gpt-4.1-mini"), os.getenv("OPENAI_API_KEY"))
        if os.getenv("OLLAMA_BASE_URL"):
            providers["ollama"] = OpenAICompatibleProvider("ollama", os.environ["OLLAMA_BASE_URL"], os.getenv("OLLAMA_MODEL", "llama3.2"))
        return cls(providers)

    def names(self) -> list[str]:
        return sorted(self._providers)

    def get(self, name: str) -> Any:
        try:
            return self._providers[name]
        except KeyError as exc:
            raise ValueError(f"Provider '{name}' is not configured") from exc
