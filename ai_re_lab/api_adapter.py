"""Reserved OpenAI-compatible adapter. The default CLI never imports or calls it."""
from __future__ import annotations
from dataclasses import dataclass
import json
import os
from typing import Any
from urllib.request import Request, urlopen


@dataclass(frozen=True)
class OpenAICompatibleAdapter:
    base_url: str
    model: str
    api_key_environment: str = "AI_RE_API_KEY"
    timeout_seconds: int = 120

    def build_request(self, prompt: str, *, temperature: float | None = None) -> dict[str, Any]:
        if not prompt:
            raise ValueError("prompt must not be empty")
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "response_format": {"type": "json_object"},
        }
        if temperature is not None:
            payload["temperature"] = temperature
        return payload

    def send(self, prompt: str, *, temperature: float | None = None) -> dict[str, Any]:
        """Explicit opt-in network call; credentials are never logged or persisted here."""
        key = os.environ.get(self.api_key_environment)
        if not key:
            raise RuntimeError(f"environment variable {self.api_key_environment} is required for an explicit API call")
        body = json.dumps(self.build_request(prompt, temperature=temperature)).encode("utf-8")
        request = Request(
            self.base_url.rstrip("/") + "/chat/completions",
            data=body,
            method="POST",
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
        )
        with urlopen(request, timeout=self.timeout_seconds) as response:  # noqa: S310 - explicit user-configured endpoint
            return json.loads(response.read().decode("utf-8"))
