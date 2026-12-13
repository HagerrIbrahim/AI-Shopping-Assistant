import hashlib
import math
import re
import time
from abc import ABC, abstractmethod
from typing import Any

import httpx

from app.core.config import Settings


class EmbeddingAPIError(RuntimeError):
    """Raised when a remote embedding API call fails."""


class BaseEmbedder(ABC):
    """Abstract base class for reusable dense text embedders."""

    def __init__(self, provider: str, model_name: str, dimension: int = 1024):
        self.provider = provider
        self.model_name = model_name
        self.dimension = dimension

    @abstractmethod
    def embed_texts(
        self,
        texts: list[str],
        batch_size: int = 16,
        max_length: int = 512,
    ) -> list[list[float]]:
        """Embed a batch of texts into dense float vectors."""

    def embed_query(self, query: str) -> list[float]:
        """Embed a single user search query (BGE-M3 requires no special prefix)."""
        return self.embed_texts([query], batch_size=1)[0]


def _l2_normalize(vec: list[float]) -> list[float]:
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


class HuggingFaceAPIEmbedder(BaseEmbedder):
    """
    Lightweight HTTP embedder using the Hugging Face Inference Router API for BAAI/bge-m3.
    Uses ~0 MB of local PyTorch RAM — ideal for runtime query embedding on low-RAM laptops.
    """

    def __init__(
        self,
        model_name: str = "BAAI/bge-m3",
        api_key: str = "",
        api_url: str = "",
        dimension: int = 1024,
        timeout: float = 60.0,
    ):
        super().__init__(provider="hf_api", model_name=model_name, dimension=dimension)
        self.api_key = api_key
        self.api_url = (
            api_url.strip()
            or f"https://router.huggingface.co/hf-inference/models/{model_name}/pipeline/feature-extraction"
        )
        self.timeout = timeout

    def _parse_vectors(self, data: Any, expected_count: int) -> list[list[float]]:
        # Single input sometimes returns [float, ...]
        if isinstance(data, list) and data and isinstance(data[0], (int, float)):
            return [_l2_normalize([float(x) for x in data])]

        # Batch of 1D vectors: [[float, ...], ...]
        if (
            isinstance(data, list)
            and data
            and isinstance(data[0], list)
            and data[0]
            and isinstance(data[0][0], (int, float))
        ):
            # If expected_count == 1 and shape is [tokens, dim], mean-pool tokens
            if expected_count == 1 and len(data) > 1 and len(data[0]) == self.dimension:
                pooled = [
                    sum(token[i] for token in data) / len(data)
                    for i in range(len(data[0]))
                ]
                return [_l2_normalize([float(x) for x in pooled])]
            return [_l2_normalize([float(x) for x in row]) for row in data]

        # Batch of token matrices: [[[float, ...], ...], ...] -> mean-pool each item
        if (
            isinstance(data, list)
            and data
            and isinstance(data[0], list)
            and data[0]
            and isinstance(data[0][0], list)
        ):
            vectors: list[list[float]] = []
            for token_matrix in data:
                dim = len(token_matrix[0])
                pooled = [
                    sum(token[i] for token in token_matrix) / len(token_matrix)
                    for i in range(dim)
                ]
                vectors.append(_l2_normalize([float(x) for x in pooled]))
            return vectors

        raise EmbeddingAPIError(
            f"Unexpected Hugging Face embedding response shape: {type(data)}"
        )

    def embed_texts(
        self,
        texts: list[str],
        batch_size: int = 16,
        max_length: int = 512,
    ) -> list[list[float]]:
        if not texts:
            return []
        if not self.api_key:
            raise EmbeddingAPIError(
                "HF_TOKEN (or EMBEDDING_API_KEY) is required when EMBEDDING_PROVIDER=hf_api."
            )

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        all_vectors: list[list[float]] = []
        with httpx.Client(timeout=self.timeout) as client:
            for start in range(0, len(texts), max(1, batch_size)):
                chunk = texts[start : start + max(1, batch_size)]
                payload = {
                    "inputs": chunk if len(chunk) > 1 else chunk[0],
                    "options": {"wait_for_model": True},
                }

                for attempt in range(3):
                    response = client.post(self.api_url, headers=headers, json=payload)
                    if response.status_code in (429, 503) and attempt < 2:
                        time.sleep(2 * (attempt + 1))
                        continue
                    if not response.is_success:
                        raise EmbeddingAPIError(
                            f"Hugging Face API error ({response.status_code}): {response.text}"
                        )
                    vectors = self._parse_vectors(response.json(), expected_count=len(chunk))
                    all_vectors.extend(vectors)
                    break

        return all_vectors


class OpenAICompatibleEmbedder(BaseEmbedder):
    """
    Lightweight HTTP embedder for any OpenAI-compatible /v1/embeddings endpoint:
    - DeepInfra (https://api.deepinfra.com/v1/openai, model="BAAI/bge-m3")
    - SiliconFlow / Together / OpenRouter
    - Local Ollama (http://localhost:11434/v1, model="bge-m3")
    """

    def __init__(
        self,
        model_name: str = "BAAI/bge-m3",
        api_url: str = "http://localhost:11434/v1",
        api_key: str = "",
        dimension: int = 1024,
        timeout: float = 60.0,
    ):
        super().__init__(
            provider="openai_compatible",
            model_name=model_name,
            dimension=dimension,
        )
        cleaned = (api_url or "http://localhost:11434/v1").rstrip("/")
        self.embeddings_url = (
            cleaned if cleaned.endswith("/embeddings") else f"{cleaned}/embeddings"
        )
        self.api_key = api_key
        self.timeout = timeout

    def embed_texts(
        self,
        texts: list[str],
        batch_size: int = 16,
        max_length: int = 512,
    ) -> list[list[float]]:
        if not texts:
            return []

        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        all_vectors: list[list[float]] = []
        with httpx.Client(timeout=self.timeout) as client:
            for start in range(0, len(texts), max(1, batch_size)):
                chunk = texts[start : start + max(1, batch_size)]
                payload = {"model": self.model_name, "input": chunk}

                response = client.post(
                    self.embeddings_url, headers=headers, json=payload
                )
                if not response.is_success:
                    raise EmbeddingAPIError(
                        f"Embedding API error ({response.status_code}): {response.text}"
                    )

                body = response.json()
                items = sorted(body["data"], key=lambda item: item.get("index", 0))
                all_vectors.extend(
                    _l2_normalize([float(x) for x in item["embedding"]])
                    for item in items
                )

        return all_vectors


class BGEM3Embedder(BaseEmbedder):
    """Reusable local PyTorch wrapper around BAAI/bge-m3 via FlagEmbedding (best on GPU)."""

    def __init__(
        self,
        model_name: str = "BAAI/bge-m3",
        use_fp16: bool = False,
        dimension: int = 1024,
        default_batch_size: int = 16,
        default_max_length: int = 512,
    ):
        super().__init__(provider="bge_m3", model_name=model_name, dimension=dimension)
        self.use_fp16 = use_fp16
        self.default_batch_size = default_batch_size
        self.default_max_length = default_max_length
        self._model: Any = None

    def _get_model(self) -> Any:
        if self._model is None:
            from FlagEmbedding import BGEM3FlagModel

            self._model = BGEM3FlagModel(
                self.model_name,
                use_fp16=self.use_fp16,
            )
        return self._model

    def preload(self) -> None:
        """Eagerly load model weights into memory."""
        self._get_model()

    def embed_texts(
        self,
        texts: list[str],
        batch_size: int | None = None,
        max_length: int | None = None,
    ) -> list[list[float]]:
        if not texts:
            return []

        model = self._get_model()
        encoded = model.encode(
            texts,
            batch_size=batch_size or self.default_batch_size,
            max_length=max_length or self.default_max_length,
        )
        dense_vecs = encoded["dense_vecs"]
        return [vec.tolist() for vec in dense_vecs]


class MockEmbedder(BaseEmbedder):
    """
    Deterministic lightweight 1024-dim embedder for fast unit tests without downloading BGE-M3.
    """

    def __init__(self, model_name: str = "mock-bge-m3", dimension: int = 1024):
        super().__init__(provider="mock", model_name=model_name, dimension=dimension)

    def _encode_one(self, text: str) -> list[float]:
        vec = [0.0] * self.dimension
        tokens = re.findall(r"[\w\u0600-\u06FF]+", text.lower())
        if not tokens:
            vec[0] = 1.0
            return vec

        for token in tokens:
            digest = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
            idx = int.from_bytes(digest[:4], "little") % self.dimension
            sign = 1.0 if (digest[4] & 1) == 0 else -1.0
            vec[idx] += sign

        return _l2_normalize(vec)

    def embed_texts(
        self,
        texts: list[str],
        batch_size: int = 16,
        max_length: int = 512,
    ) -> list[list[float]]:
        return [self._encode_one(t) for t in texts]


def create_embedder(settings: Settings) -> BaseEmbedder:
    """Factory that instantiates the configured embedder from Settings."""
    provider = settings.embedding_provider

    if provider == "mock":
        return MockEmbedder(
            model_name=settings.embedding_model,
            dimension=settings.embedding_dim,
        )

    if provider == "hf_api":
        return HuggingFaceAPIEmbedder(
            model_name=settings.embedding_model,
            api_key=settings.embedding_api_key or settings.hf_token,
            api_url=settings.embedding_api_url,
            dimension=settings.embedding_dim,
            timeout=settings.embedding_timeout,
        )

    if provider == "openai_compatible":
        return OpenAICompatibleEmbedder(
            model_name=settings.embedding_model,
            api_url=settings.embedding_api_url or "http://localhost:11434/v1",
            api_key=settings.embedding_api_key,
            dimension=settings.embedding_dim,
            timeout=settings.embedding_timeout,
        )

    if provider == "bge_m3":
        return BGEM3Embedder(
            model_name=settings.embedding_model,
            use_fp16=settings.embedding_use_fp16,
            dimension=settings.embedding_dim,
            default_batch_size=settings.embedding_batch_size,
            default_max_length=settings.embedding_max_length,
        )

    raise ValueError(f"Unsupported embedding provider: {provider}")
