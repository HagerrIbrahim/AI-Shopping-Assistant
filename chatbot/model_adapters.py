import json
import os
import time
from abc import ABC, abstractmethod
from typing import Any, Dict

import requests


class BaseModelAdapter(ABC):
    """Abstract base class for model inference adapters."""

    def __init__(self, name: str):
        self.name = name

    @abstractmethod
    def generate(self, user_message: str, system_prompt: str) -> str:
        """Given user message and system prompt, return raw JSON string."""
        pass

    def run_query(self, user_message: str, system_prompt: str) -> tuple[str, float]:
        """Runs the query and returns (raw_output, latency_in_seconds)."""
        start = time.perf_counter()
        output = self.generate(user_message, system_prompt)
        latency = time.perf_counter() - start
        return output, latency


class OllamaAdapter(BaseModelAdapter):
    """Adapter for local Ollama models (e.g. qwen3, qwen3:72b, etc.)."""

    def __init__(
        self,
        model_name: str = "qwen3",
        base_url: str = "http://localhost:11434/api/chat",
        timeout: int = 120,
    ):
        super().__init__(name=f"ollama/{model_name}")
        self.model_name = model_name
        self.base_url = base_url
        self.timeout = timeout

    def generate(self, user_message: str, system_prompt: str) -> str:
        payload = {
            "model": self.model_name,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
        }
        response = requests.post(self.base_url, json=payload, timeout=self.timeout)
        response.raise_for_status()
        data = response.json()
        return data["message"]["content"]


class OpenAICompatibleAdapter(BaseModelAdapter):
    """Adapter for OpenAI-compatible APIs (Groq, OpenRouter, OpenAI, vLLM)."""

    def __init__(
        self,
        name: str,
        model_name: str,
        base_url: str,
        api_key: str,
        timeout: int = 60,
    ):
        super().__init__(name=name)
        self.model_name = model_name
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout

    def generate(self, user_message: str, system_prompt: str) -> str:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model_name,
            "temperature": 0,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
        }
        url = f"{self.base_url}/chat/completions"
        for attempt in range(5):
            response = requests.post(url, headers=headers, json=payload, timeout=self.timeout)
            if response.status_code == 429:
                retry_after = int(response.headers.get("retry-after", "2"))
                time.sleep(retry_after + 1)
                continue
            if response.status_code == 400 and ("response_format" in response.text or "json_object" in response.text):
                # Fallback: model doesn't support response_format="json_object" on this provider
                payload_no_rf = dict(payload)
                payload_no_rf.pop("response_format", None)
                response = requests.post(url, headers=headers, json=payload_no_rf, timeout=self.timeout)
            if not response.ok:
                try:
                    err_json = response.json()
                    err_msg = err_json.get("error", {}).get("message", response.text)
                except Exception:
                    err_msg = response.text
                raise RuntimeError(f"API Error ({response.status_code}): {err_msg}")
            data = response.json()
            return data["choices"][0]["message"]["content"]
        raise RuntimeError("Exceeded maximum retries for API rate limit (429).")


class GroqAdapter(OpenAICompatibleAdapter):
    """Convenience adapter for Groq (supports qwen-2.5-32b, llama-3.3-70b-versatile)."""

    def __init__(
        self,
        model_name: str = "qwen/qwen3.8-27b",
        api_key: str | None = None,
    ):
        key = api_key or os.getenv("GROQ_API_KEY", "")
        super().__init__(
            name=f"groq/{model_name}",
            model_name=model_name,
            base_url="https://api.groq.com/openai/v1",
            api_key=key,
        )


class MockAdapter(BaseModelAdapter):
    """Mock adapter for deterministic testing and dry-run evaluation."""

    def __init__(self, name: str = "mock-baseline"):
        super().__init__(name=name)

    def generate(self, user_message: str, system_prompt: str) -> str:
        # A simple deterministic rule-based mock for sanity check
        is_ar = any("\u0600" <= c <= "\u06FF" for c in user_message)
        lang = "ar" if is_ar else "en"
        return json.dumps(
            {
                "category": None,
                "search_query": user_message[:30],
                "filters": {
                    "color": None,
                    "brand": None,
                    "size": None,
                    "gender": None,
                    "occasion": None,
                },
                "budget": {"min": None, "max": None, "currency": "EGP"},
                "language": lang,
            }
        )
