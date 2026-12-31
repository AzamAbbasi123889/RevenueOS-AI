from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any

import httpx


@dataclass(frozen=True)
class ChatResult:
    text: str
    provider: str
    model: str
    latency_ms: int
    input_tokens: int | None = None
    output_tokens: int | None = None
    cost_usd: float | None = None


class OpenAICompatibleProvider:
    """Small adapter for OpenAI-compatible endpoints (including Groq and Ollama)."""

    def __init__(self, name: str, base_url: str, model: str, api_key: str | None = None, timeout: float = 45):
        if not base_url.startswith(("https://", "http://")):
            raise ValueError("base_url must be an HTTP(S) URL")
        self.name, self.base_url, self.model, self.api_key, self.timeout = name, base_url.rstrip("/"), model, api_key, timeout

    async def complete(self, messages: list[dict[str, str]], *, json_mode: bool = False, max_tokens: int = 1200) -> ChatResult:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        payload: dict[str, Any] = {"model": self.model, "messages": messages, "max_tokens": max_tokens, "temperature": 0.2}
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        start = time.perf_counter()
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(f"{self.base_url}/chat/completions", headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()
        latency = int((time.perf_counter() - start) * 1000)
        choice = (data.get("choices") or [{}])[0]
        usage = data.get("usage") or {}
        return ChatResult(
            text=choice.get("message", {}).get("content", ""), provider=self.name,
            model=data.get("model", self.model), latency_ms=latency,
            input_tokens=usage.get("prompt_tokens"), output_tokens=usage.get("completion_tokens"),
        )
