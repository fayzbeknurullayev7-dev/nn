"""Text extraction and chunking for documents (PDF / DOCX / TXT)."""
from __future__ import annotations

import io

from app.core.logging import get_logger

logger = get_logger(__name__)


def extract_text(filename: str, data: bytes) -> str:
    """Extract plain text from supported document types."""
    name = filename.lower()
    if name.endswith(".pdf"):
        return _extract_pdf(data)
    if name.endswith(".docx"):
        return _extract_docx(data)
    if name.endswith((".txt", ".md", ".markdown")):
        return data.decode("utf-8", errors="ignore")
    # Best-effort decode for unknown text types
    return data.decode("utf-8", errors="ignore")


def _extract_pdf(data: bytes) -> str:
    try:
        from pypdf import PdfReader
    except ImportError:  # pragma: no cover
        logger.warning("pypdf not installed; cannot read PDF.")
        return ""
    reader = PdfReader(io.BytesIO(data))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def _extract_docx(data: bytes) -> str:
    try:
        import docx
    except ImportError:  # pragma: no cover
        logger.warning("python-docx not installed; cannot read DOCX.")
        return ""
    document = docx.Document(io.BytesIO(data))
    return "\n".join(p.text for p in document.paragraphs)


def chunk_text(text: str, chunk_size: int = 800, overlap: int = 120) -> list[str]:
    """Split text into overlapping word-based chunks."""
    words = text.split()
    if not words:
        return []
    chunks: list[str] = []
    step = max(1, chunk_size - overlap)
    for start in range(0, len(words), step):
        chunk = " ".join(words[start : start + chunk_size])
        if chunk.strip():
            chunks.append(chunk)
        if start + chunk_size >= len(words):
            break
    return chunks
