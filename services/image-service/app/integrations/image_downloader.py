from __future__ import annotations

import io
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any

import httpx
from PIL import Image, UnidentifiedImageError


class ImageDownloadError(RuntimeError):
    """Raised when an image cannot be downloaded or decoded into a valid RGB image."""


class ImageDownloader:
    """Resilient image downloader with retries, HTTP/HTTPS fallback, and RGB PIL conversion."""

    def __init__(
        self,
        timeout: float = 12.0,
        max_retries: int = 3,
        max_workers: int = 12,
    ):
        self.timeout = timeout
        self.max_retries = max(1, max_retries)
        self.max_workers = max(1, max_workers)

    def _candidate_urls(self, url: str) -> list[str]:
        cleaned = url.strip()
        urls = [cleaned]
        if cleaned.startswith("http://"):
            urls.append("https://" + cleaned[len("http://") :])
        return urls

    def decode_bytes(self, raw_bytes: bytes) -> Image.Image:
        """Decode image bytes into an RGB PIL Image."""
        try:
            with Image.open(io.BytesIO(raw_bytes)) as img:
                return img.convert("RGB")
        except (UnidentifiedImageError, OSError, ValueError) as exc:
            raise ImageDownloadError(f"Corrupt or unreadable image data: {exc}") from exc

    def download_one(
        self,
        url: str,
        client: httpx.Client | None = None,
    ) -> Image.Image:
        """Download and decode a single product image with retries."""
        if not url or not isinstance(url, str) or not url.strip():
            raise ImageDownloadError("Image URL is missing.")

        own_client = client is None
        active_client = client or httpx.Client(
            timeout=self.timeout,
            follow_redirects=True,
            headers={"User-Agent": "Mozilla/5.0 (SaviImageIndexer/1.0)"},
        )
        last_error: Exception | None = None

        try:
            for candidate in self._candidate_urls(url):
                for attempt in range(self.max_retries):
                    try:
                        resp = active_client.get(candidate)
                        if resp.status_code in (429, 500, 502, 503, 504) and attempt + 1 < self.max_retries:
                            time.sleep(0.5 * (2**attempt))
                            continue
                        resp.raise_for_status()
                        return self.decode_bytes(resp.content)
                    except (httpx.HTTPError, ImageDownloadError) as exc:
                        last_error = exc
                        if attempt + 1 < self.max_retries:
                            time.sleep(0.4 * (attempt + 1))
                        continue
        finally:
            if own_client:
                active_client.close()

        raise ImageDownloadError(f"Failed to download image '{url}': {last_error}")

    def download_batch(
        self,
        products: list[dict[str, Any]],
    ) -> tuple[list[tuple[dict[str, Any], Image.Image]], list[dict[str, str | int]]]:
        """
        Download a batch of product images concurrently.

        Returns:
            (succeeded_pairs, failed_records) where broken images are captured cleanly
            without interrupting the rest of the batch.
        """
        succeeded: list[tuple[dict[str, Any], Image.Image]] = []
        failed: list[dict[str, str | int]] = []

        with httpx.Client(
            timeout=self.timeout,
            follow_redirects=True,
            headers={"User-Agent": "Mozilla/5.0 (SaviImageIndexer/1.0)"},
            limits=httpx.Limits(max_connections=self.max_workers * 2),
        ) as client:

            def _fetch(product: dict[str, Any]) -> tuple[dict[str, Any], Image.Image | None, str | None]:
                url = product.get("image_url")
                try:
                    img = self.download_one(url, client=client)
                    return product, img, None
                except Exception as exc:
                    return product, None, str(exc)

            with ThreadPoolExecutor(max_workers=self.max_workers) as pool:
                for product, img, err in pool.map(_fetch, products):
                    if img is not None:
                        succeeded.append((product, img))
                    else:
                        failed.append(
                            {
                                "product_id": int(product["product_id"]),
                                "image_url": str(product.get("image_url") or ""),
                                "error": err or "Unknown download error",
                            }
                        )

        return succeeded, failed
