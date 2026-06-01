"""High-level RAG operations: ingest documents and retrieve context."""
from __future__ import annotations

from dataclasses import dataclass

from app.core.logging import get_logger
from app.llm.embeddings import embed_text, embed_texts
from app.rag.chunking import chunk_text, extract_text
from app.rag.vector_store import vector_store

logger = get_logger(__name__)


@dataclass
class RetrievedChunk:
    text: str
    score: float
    source: str


async def ingest_document(
    user_id: str, document_id: str, filename: str, data: bytes
) -> int:
    """Extract → chunk → embed → store. Returns number of chunks stored."""
    text = extract_text(filename, data)
    chunks = chunk_text(text)
    if not chunks:
        return 0
    vectors = await embed_texts(chunks)
    metadatas = [
        {"document_id": document_id, "filename": filename, "chunk": i}
        for i in range(len(chunks))
    ]
    vector_store.add(user_id, vectors, chunks, metadatas)
    logger.info("Ingested %d chunks from %s", len(chunks), filename)
    return len(chunks)


async def retrieve(user_id: str, query: str, top_k: int = 5) -> list[RetrievedChunk]:
    """Return the most relevant chunks for a query within the user's namespace."""
    query_vec = await embed_text(query)
    results = vector_store.search(user_id, query_vec, top_k=top_k)
    return [
        RetrievedChunk(
            text=rec.text,
            score=score,
            source=rec.metadata.get("filename", "memory"),
        )
        for rec, score in results
        if score > 0.05
    ]


def build_context_block(chunks: list[RetrievedChunk]) -> str:
    if not chunks:
        return ""
    lines = ["<retrieved_context>"]
    for i, c in enumerate(chunks, 1):
        lines.append(f"[{i}] (source: {c.source}, score: {c.score:.2f})\n{c.text}")
    lines.append("</retrieved_context>")
    return "\n".join(lines)
