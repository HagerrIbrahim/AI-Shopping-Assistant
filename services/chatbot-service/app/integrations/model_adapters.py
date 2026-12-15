import asyncio
import json
import re
import time
from abc import ABC, abstractmethod
from typing import Any

import httpx

from app.core.config import Settings


class LLMConnectionError(RuntimeError):
    """Raised when the configured LLM backend cannot be reached."""


class LLMTimeoutError(LLMConnectionError):
    """Raised when an LLM request exceeds its timeout."""


class LLMResponseError(RuntimeError):
    """Raised when the LLM backend returns an unexpected response format."""


class ModelJSONError(LLMResponseError):
    """Raised when the model output cannot be parsed as valid JSON."""


class BaseModelAdapter(ABC):
    """Abstract base class for async model inference adapters."""

    def __init__(self, provider: str, model_name: str):
        self.provider = provider
        self.model_name = model_name
        self.name = f"{provider}/{model_name}"

    @abstractmethod
    async def generate(
        self,
        user_message: str,
        system_prompt: str,
        json_schema: dict[str, Any] | None = None,
    ) -> str:
        """Given user message and system prompt, return a raw JSON string."""

    async def run_query(
        self,
        user_message: str,
        system_prompt: str,
        json_schema: dict[str, Any] | None = None,
    ) -> tuple[str, float]:
        """Run the query and return (raw_output, latency_in_seconds)."""
        start = time.perf_counter()
        output = await self.generate(
            user_message=user_message,
            system_prompt=system_prompt,
            json_schema=json_schema,
        )
        latency = time.perf_counter() - start
        return output, latency


class OllamaAdapter(BaseModelAdapter):
    """Async adapter for local Ollama models (e.g., qwen2.5, qwen3, qwen3:8b)."""

    def __init__(
        self,
        model_name: str = "qwen3",
        base_url: str = "http://localhost:11434",
        temperature: float = 0.0,
        timeout: float = 120.0,
        enable_thinking: bool = False,
        use_structured_schema: bool = True,
    ):
        super().__init__(provider="ollama", model_name=model_name)
        cleaned = base_url.rstrip("/")
        self.chat_url = (
            cleaned if cleaned.endswith("/api/chat") else f"{cleaned}/api/chat"
        )
        self.temperature = temperature
        self.timeout = timeout
        self.enable_thinking = enable_thinking
        self.use_structured_schema = use_structured_schema

    async def generate(
        self,
        user_message: str,
        system_prompt: str,
        json_schema: dict[str, Any] | None = None,
    ) -> str:
        format_value: Any = (
            json_schema
            if (self.use_structured_schema and json_schema is not None)
            else "json"
        )
        payload: dict[str, Any] = {
            "model": self.model_name,
            "stream": False,
            "format": format_value,
            "think": self.enable_thinking,
            "options": {"temperature": self.temperature},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
        }

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(self.chat_url, json=payload)

                # Fallback for older Ollama versions that do not support `think` or JSON schema dicts
                if response.status_code == 400:
                    fallback_payload = {
                        "model": self.model_name,
                        "stream": False,
                        "format": "json",
                        "options": {"temperature": self.temperature},
                        "messages": payload["messages"],
                    }
                    response = await client.post(self.chat_url, json=fallback_payload)

                response.raise_for_status()
        except httpx.TimeoutException as exc:
            raise LLMTimeoutError(
                f"Ollama request timed out after {self.timeout} seconds."
            ) from exc
        except httpx.HTTPError as exc:
            raise LLMConnectionError(
                f"Could not connect to Ollama at {self.chat_url}. "
                f"Check that Ollama is running and model '{self.model_name}' is downloaded."
            ) from exc

        try:
            data = response.json()
            content = data["message"]["content"]
        except (ValueError, KeyError, TypeError) as exc:
            raise LLMResponseError(
                "Ollama returned an unexpected response format."
            ) from exc

        if not isinstance(content, str):
            raise LLMResponseError("Ollama response content must be a string.")

        return content


class OpenAICompatibleAdapter(BaseModelAdapter):
    """Async adapter for OpenAI-compatible APIs (vLLM, SGLang, OpenRouter, DashScope, Groq, OpenAI)."""

    def __init__(
        self,
        model_name: str,
        base_url: str,
        api_key: str = "",
        provider: str = "openai_compatible",
        temperature: float = 0.0,
        timeout: float = 60.0,
        enable_thinking: bool = False,
    ):
        super().__init__(provider=provider, model_name=model_name)
        cleaned = base_url.rstrip("/")
        self.chat_url = (
            cleaned
            if cleaned.endswith("/chat/completions")
            else f"{cleaned}/chat/completions"
        )
        self.api_key = api_key
        self.temperature = temperature
        self.timeout = timeout
        self.enable_thinking = enable_thinking

    async def generate(
        self,
        user_message: str,
        system_prompt: str,
        json_schema: dict[str, Any] | None = None,
    ) -> str:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        payload: dict[str, Any] = {
            "model": self.model_name,
            "temperature": self.temperature,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
        }

        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                for _ in range(5):
                    response = await client.post(
                        self.chat_url, headers=headers, json=payload
                    )

                    if response.status_code == 429:
                        retry_after = int(response.headers.get("retry-after", "2"))
                        await asyncio.sleep(retry_after + 1)
                        continue

                    if response.status_code == 400 and (
                        "response_format" in response.text
                        or "json_object" in response.text
                    ):
                        payload_no_rf = dict(payload)
                        payload_no_rf.pop("response_format", None)
                        response = await client.post(
                            self.chat_url, headers=headers, json=payload_no_rf
                        )

                    if not response.is_success:
                        try:
                            err_json = response.json()
                            err_msg = err_json.get("error", {}).get(
                                "message", response.text
                            )
                        except Exception:
                            err_msg = response.text
                        raise LLMResponseError(
                            f"LLM API Error ({response.status_code}): {err_msg}"
                        )

                    try:
                        data = response.json()
                        content = data["choices"][0]["message"]["content"]
                    except (ValueError, KeyError, IndexError, TypeError) as exc:
                        raise LLMResponseError(
                            "OpenAI-compatible API returned an unexpected response format."
                        ) from exc

                    if not isinstance(content, str):
                        raise LLMResponseError(
                            "OpenAI-compatible API content must be a string."
                        )
                    return content
        except httpx.TimeoutException as exc:
            raise LLMTimeoutError(
                f"LLM API request timed out after {self.timeout} seconds."
            ) from exc
        except httpx.HTTPError as exc:
            raise LLMConnectionError(
                f"Could not connect to LLM API at {self.chat_url}: {exc}"
            ) from exc

        raise LLMResponseError("Exceeded maximum retries for API rate limit (429).")


class GroqAdapter(OpenAICompatibleAdapter):
    """Convenience adapter for Groq (e.g., Qwen / Llama hosted on Groq)."""

    def __init__(
        self,
        model_name: str = "qwen/qwen3-32b",
        api_key: str = "",
        temperature: float = 0.0,
        timeout: float = 60.0,
        enable_thinking: bool = False,
    ):
        super().__init__(
            provider="groq",
            model_name=model_name,
            base_url="https://api.groq.com/openai/v1",
            api_key=api_key,
            temperature=temperature,
            timeout=timeout,
            enable_thinking=enable_thinking,
        )


class MockAdapter(BaseModelAdapter):
    """Deterministic zero-dependency adapter for local development and unit tests."""

    def __init__(self, model_name: str = "mock-baseline"):
        super().__init__(provider="mock", model_name=model_name)

    async def generate(
        self,
        user_message: str,
        system_prompt: str,
        json_schema: dict[str, Any] | None = None,
    ) -> str:
        text = user_message.strip()
        lower = text.lower()
        has_ar = bool(re.search(r"[\u0600-\u06FF]", text))
        has_en = bool(re.search(r"[a-zA-Z]", text))
        lang = "mixed" if (has_ar and has_en) else ("ar" if has_ar else "en")

        # Ambiguous / vague prompt
        if any(
            phrase in lower
            for phrase in ("help me shop", "don't know what", "مش عارف", "ساعدني")
        ):
            question = (
                "أهلاً بك! هل تبحث عن منتج معين أم تجهز لمناسبة خاصة؟"
                if has_ar
                else "I'd love to help! Are you looking for a specific product or preparing for an occasion?"
            )
            return json.dumps(
                {
                    "request_type": "occasion_based",
                    "category": None,
                    "search_query": None,
                    "occasion": None,
                    "categories": [],
                    "already_owned_items": [],
                    "clarifying_question": question,
                    "filters": {
                        "color": None,
                        "brand": None,
                        "size": None,
                        "gender": None,
                        "occasion": None,
                    },
                    "budget": {"min": None, "max": None, "currency": "EGP"},
                    "language": lang,
                },
                ensure_ascii=False,
            )

        # Extract optional max budget number
        budget_max: float | None = None
        budget_match = re.search(
            r"(?:under|max|budget(?:\s+of)?|أقل من|ميزانيت[ي]?)\s*[:=]?\s*(\d+(?:\.\d+)?)",
            text,
            re.IGNORECASE,
        )
        if budget_match:
            budget_max = float(budget_match.group(1))

        # Simple occasion-based mock response
        if any(
            kw in lower
            for kw in ("graduation", "wedding", "vacation", "تخرج", "فرح", "مصيف")
        ):
            return json.dumps(
                {
                    "request_type": "occasion_based",
                    "category": None,
                    "search_query": None,
                    "occasion": "graduation party" if "graduation" in lower else "wedding",
                    "categories": [
                        {
                            "category": "Blazers",
                            "reason": "مناسب للمناسبة الرسمية"
                            if has_ar
                            else "A tailored blazer fits a formal celebration well.",
                            "keywords": ["formal blazer", "slim blazer"],
                        },
                        {
                            "category": "Formal Shoes",
                            "reason": "يكمل الإطلالة الرسمية"
                            if has_ar
                            else "Polished formal shoes complete the outfit.",
                            "keywords": ["formal shoes", "oxford shoes"],
                        },
                    ],
                    "already_owned_items": [],
                    "clarifying_question": None,
                    "filters": {
                        "color": None,
                        "brand": None,
                        "size": None,
                        "gender": None,
                        "occasion": None,
                    },
                    "budget": {"min": None, "max": budget_max, "currency": "EGP"},
                    "language": lang,
                },
                ensure_ascii=False,
            )

        # Default specific product mock response
        category = None
        if "blazer" in lower or "بليزر" in text:
            category = "Blazers"
        elif "t-shirt" in lower or "tshirt" in lower or "تيشيرت" in text:
            category = "Tshirts"
        elif "shirt" in lower or "قميص" in text:
            category = "Shirts"
        elif "dress" in lower or "فستان" in text or "دريس" in text:
            category = "Dresses"
        elif "headphone" in lower or "سماعة" in text:
            category = "Headphones"
        elif "shoe" in lower or "sneaker" in lower or "كوتشي" in text:
            category = "Sports Shoes"
        elif "handbag" in lower or "شنطة" in text:
            category = "Handbags"

        color = None
        if "navy" in lower or "كحلي" in text:
            color = "Navy Blue"
        elif "black" in lower or "أسود" in text or "اسود" in text:
            color = "Black"
        elif "white" in lower or "أبيض" in text or "ابيض" in text:
            color = "White"

        brand = None
        for known_brand in ("Nike", "Puma", "Adidas", "Zara", "Wrangler", "Murcia", "Parfois"):
            if known_brand.lower() in lower:
                brand = known_brand
                break

        gender = None
        if any(w in lower for w in ("women", "woman", "female", "حريمي", "بناتي")):
            gender = "Women"
        elif any(w in lower for w in ("men", "man", "male", "رجالي")):
            gender = "Men"

        return json.dumps(
            {
                "request_type": "specific_product",
                "category": category,
                "search_query": text[:80],
                "occasion": None,
                "categories": [],
                "already_owned_items": [],
                "clarifying_question": None,
                "filters": {
                    "color": color,
                    "brand": brand,
                    "size": None,
                    "gender": gender,
                    "occasion": None,
                },
                "budget": {"min": None, "max": budget_max, "currency": "EGP"},
                "language": lang,
            },
            ensure_ascii=False,
        )


def create_model_adapter(settings: Settings) -> BaseModelAdapter:
    """Factory that instantiates the configured LLM adapter from Settings."""
    provider = settings.llm_provider

    if provider == "mock":
        return MockAdapter(model_name=settings.llm_model)

    if provider == "ollama":
        return OllamaAdapter(
            model_name=settings.llm_model,
            base_url=settings.llm_base_url,
            temperature=settings.llm_temperature,
            timeout=settings.llm_timeout,
            enable_thinking=settings.llm_enable_thinking,
            use_structured_schema=settings.llm_use_structured_schema,
        )

    if provider == "groq":
        return GroqAdapter(
            model_name=settings.llm_model,
            api_key=settings.llm_api_key,
            temperature=settings.llm_temperature,
            timeout=settings.llm_timeout,
            enable_thinking=settings.llm_enable_thinking,
        )

    if provider == "openai_compatible":
        return OpenAICompatibleAdapter(
            model_name=settings.llm_model,
            base_url=settings.llm_base_url,
            api_key=settings.llm_api_key,
            temperature=settings.llm_temperature,
            timeout=settings.llm_timeout,
            enable_thinking=settings.llm_enable_thinking,
        )

    raise ValueError(f"Unsupported LLM provider: {provider}")
