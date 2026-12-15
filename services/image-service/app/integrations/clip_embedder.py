from __future__ import annotations

import hashlib
import math
from abc import ABC, abstractmethod
from typing import Any

import numpy as np
from PIL import Image

from app.core.config import Settings


class BaseImageEmbedder(ABC):
    """Abstract base class for reusable dense image embedders."""

    def __init__(self, provider: str, model_name: str, dimension: int = 512):
        self.provider = provider
        self.model_name = model_name
        self.dimension = dimension

    @abstractmethod
    def embed_images(
        self,
        images: list[Image.Image],
        batch_size: int = 32,
    ) -> list[list[float]]:
        """Generate L2-normalized dense embeddings for a list of RGB PIL images."""

    def embed_image(self, image: Image.Image) -> list[float]:
        """Generate a single L2-normalized dense embedding for an RGB PIL image."""
        return self.embed_images([image], batch_size=1)[0]


class CLIPImageEmbedder(BaseImageEmbedder):
    """
    Reusable singleton wrapper around Hugging Face CLIP (`openai/clip-vit-base-patch32`).
    Generates L2-normalized 512-dimensional image embeddings using CLIPProcessor + CLIPModel.
    """

    def __init__(
        self,
        model_name: str = "openai/clip-vit-base-patch32",
        dimension: int = 512,
        device: str = "auto",
        default_batch_size: int = 32,
    ):
        super().__init__(provider="clip", model_name=model_name, dimension=dimension)
        self.requested_device = device
        self.default_batch_size = default_batch_size
        self._model: Any = None
        self._processor: Any = None
        self._device: str | None = None

    def _load(self) -> tuple[Any, Any, str]:
        if self._model is None or self._processor is None:
            import torch
            from transformers import CLIPModel, CLIPProcessor

            if self.requested_device == "auto":
                resolved = "cuda" if torch.cuda.is_available() else "cpu"
            else:
                resolved = self.requested_device

            self._device = resolved
            self._processor = CLIPProcessor.from_pretrained(self.model_name)
            self._model = CLIPModel.from_pretrained(self.model_name)
            self._model.to(resolved)
            self._model.eval()

        return self._model, self._processor, self._device or "cpu"

    def embed_images(
        self,
        images: list[Image.Image],
        batch_size: int | None = None,
    ) -> list[list[float]]:
        if not images:
            return []

        import torch

        model, processor, device = self._load()
        bs = max(1, batch_size or self.default_batch_size)
        all_vectors: list[list[float]] = []

        with torch.no_grad():
            for start in range(0, len(images), bs):
                batch_imgs = [img.convert("RGB") for img in images[start : start + bs]]
                inputs = processor(images=batch_imgs, return_tensors="pt")
                inputs = {k: v.to(device) for k, v in inputs.items()}

                features = model.get_image_features(**inputs)
                # transformers v5 returns BaseModelOutputWithPooling; v4 returns Tensor directly
                if not isinstance(features, torch.Tensor):
                    features = features.pooler_output
                # Normalize to unit length (L2 norm = 1.0) for Cosine similarity
                features = features / features.norm(p=2, dim=-1, keepdim=True).clamp(min=1e-12)
                vecs = features.detach().cpu().numpy().astype(np.float32)
                all_vectors.extend(vecs.tolist())

        return all_vectors


class MockCLIPImageEmbedder(BaseImageEmbedder):
    """
    Deterministic lightweight 512-dim normalized image embedder for fast unit tests.
    Extracts color histogram + resized pixel signature so visually similar images score higher.
    """

    def __init__(self, model_name: str = "mock-clip-vit-base-patch32", dimension: int = 512):
        super().__init__(provider="mock", model_name=model_name, dimension=dimension)

    def _encode_one(self, image: Image.Image) -> list[float]:
        rgb = image.convert("RGB").resize((16, 16))
        arr = np.asarray(rgb, dtype=np.float32).reshape(-1) / 255.0  # 768 values
        vec = np.zeros(self.dimension, dtype=np.float32)
        for idx, val in enumerate(arr):
            vec[idx % self.dimension] += val
        # Add subtle deterministic hash salt if flat zero image
        norm = float(np.linalg.norm(vec))
        if norm < 1e-8:
            digest = hashlib.blake2b(arr.tobytes(), digest_size=16).digest()
            vec[digest[0] % self.dimension] = 1.0
            norm = 1.0
        vec = vec / norm
        return vec.tolist()

    def embed_images(
        self,
        images: list[Image.Image],
        batch_size: int = 32,
    ) -> list[list[float]]:
        return [self._encode_one(img) for img in images]


def create_image_embedder(settings: Settings) -> BaseImageEmbedder:
    """Factory creating the configured CLIP image embedder from Settings."""
    if settings.clip_provider == "mock":
        return MockCLIPImageEmbedder(
            model_name=settings.clip_model_name,
            dimension=settings.clip_dim,
        )

    if settings.clip_provider == "clip":
        return CLIPImageEmbedder(
            model_name=settings.clip_model_name,
            dimension=settings.clip_dim,
            device=settings.clip_device,
            default_batch_size=settings.clip_batch_size,
        )

    raise ValueError(f"Unsupported CLIP provider: {settings.clip_provider}")
