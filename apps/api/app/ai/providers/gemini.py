from __future__ import annotations

import time

import httpx

from .openai_compatible import ChatResult


class GeminiProvider:
    def __init__(self, api_key: str, model: str = "gemini-2.5-flash", timeout: float = 45):
        if not api_key:
            raise ValueError("Gemini API key is required")
        self.api_key, self.model, self.timeout = api_key, model, timeout

    async def complete(self, messages: list[dict[str, str]], *, json_mode: bool = False, max_tokens: int = 1200) -> ChatResult:
        system = "\n".join(m["content"] for m in messages if m["role"] == "system")
        contents = [{"role": "user" if m["role"] != "assistant" else "model", "parts": [{"text": m["content"]}]} for m in messages if m["role"] != "system"]
        generation: dict = {"maxOutputTokens": max_tokens, "temperature": 0.2}
        if json_mode:
            generation["responseMimeType"] = "application/json"
        payload = {"systemInstruction": {"parts": [{"text": system}]}, "contents": contents, "generationConfig": generation}
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        start = time.perf_counter()
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(url, headers={"x-goog-api-key": self.api_key}, json=payload)
            response.raise_for_status()
            data = response.json()
        latency = int((time.perf_counter() - start) * 1000)
        text = "".join(part.get("text", "") for part in data.get("candidates", [{}])[0].get("content", {}).get("parts", []))
        usage = data.get("usageMetadata", {})
        return ChatResult(text=text, provider="gemini", model=self.model, latency_ms=latency,
                          input_tokens=usage.get("promptTokenCount"), output_tokens=usage.get("candidatesTokenCount"))
