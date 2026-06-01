"""Embedding generation with a deterministic local fallback.

If an embedding provider/key is configured we use it; otherwise we fall back to
a lightweight hashing embedding so RAG remains functional offline and in tests.
"""
from __future__ import annotations

import hashlib
import math

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_LOCAL_DIM = 256


def _local_embed(text: str) -> list[float]:
    """Deterministic bag-of-hashed-tokens embedding (no network needed)."""
    vec = [0.0] * _LOCAL_DIM
    for token in text.lower().split():
        h = int(hashlib.md5(token.encode()).hexdigest(), 16)
        vec[h % _LOCAL_DIM] += 1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


async def embed_texts(texts: list[str]) -> list[list[float]]:
    provider = settings.embedding_provider.lower()
    if provider == "openai" and settings.openai_api_key:
        try:
            from openai import AsyncOpenAI

            client = AsyncOpenAI(api_key=settings.openai_api_key)
            resp = await client.embeddings.create(
                model=settings.embedding_model, input=texts
            )
            return [d.embedding for d in resp.data]
        except Exception as exc:  # pragma: no cover - network/SDK issues
            logger.warning("Embedding provider failed (%s); using local fallback.", exc)
    return [_local_embed(t) for t in texts]


async def embed_text(text: str) -> list[float]:
    return (await embed_texts([text]))[0]
