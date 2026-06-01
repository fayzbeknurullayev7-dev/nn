"""A simple, dependency-light persistent vector store.

Stores vectors + metadata as JSON on disk and does brute-force cosine search.
This is intentionally swappable: implement the same `add` / `search` interface
with Chroma/Qdrant/pgvector for production scale.
"""
from __future__ import annotations

import json
import math
import os
import uuid
from dataclasses import dataclass, field
from threading import RLock
from typing import Any

from app.core.config import settings


@dataclass
class VectorRecord:
    id: str
    vector: list[float]
    text: str
    metadata: dict[str, Any] = field(default_factory=dict)


def _cosine(a: list[float], b: list[float]) -> float:
    if len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


class NumpyVectorStore:
    """Per-namespace JSON-backed store (namespace = user id or 'global')."""

    def __init__(self, path: str | None = None) -> None:
        self.path = path or settings.vector_store_path
        os.makedirs(self.path, exist_ok=True)
        self._lock = RLock()

    def _file(self, namespace: str) -> str:
        safe = namespace.replace("/", "_")
        return os.path.join(self.path, f"{safe}.json")

    def _load(self, namespace: str) -> list[VectorRecord]:
        fp = self._file(namespace)
        if not os.path.exists(fp):
            return []
        with open(fp, encoding="utf-8") as f:
            raw = json.load(f)
        return [VectorRecord(**r) for r in raw]

    def _save(self, namespace: str, records: list[VectorRecord]) -> None:
        with open(self._file(namespace), "w", encoding="utf-8") as f:
            json.dump([r.__dict__ for r in records], f)

    def add(
        self,
        namespace: str,
        vectors: list[list[float]],
        texts: list[str],
        metadatas: list[dict[str, Any]] | None = None,
    ) -> list[str]:
        metadatas = metadatas or [{} for _ in texts]
        with self._lock:
            records = self._load(namespace)
            ids: list[str] = []
            for vec, text, meta in zip(vectors, texts, metadatas):
                rid = str(uuid.uuid4())
                records.append(VectorRecord(id=rid, vector=vec, text=text, metadata=meta))
                ids.append(rid)
            self._save(namespace, records)
        return ids

    def search(
        self, namespace: str, query_vector: list[float], top_k: int = 5
    ) -> list[tuple[VectorRecord, float]]:
        with self._lock:
            records = self._load(namespace)
        scored = [(r, _cosine(query_vector, r.vector)) for r in records]
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:top_k]

    def delete_namespace(self, namespace: str) -> None:
        fp = self._file(namespace)
        if os.path.exists(fp):
            os.remove(fp)


vector_store = NumpyVectorStore()
