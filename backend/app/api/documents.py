"""Document upload + RAG ingestion routes."""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.core.config import settings
from app.db.models import Document, User
from app.db.session import get_session
from app.rag.retriever import ingest_document

router = APIRouter(prefix="/documents", tags=["documents"])

_ALLOWED = (".pdf", ".docx", ".txt", ".md", ".markdown")


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    current: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> dict:
    filename = file.filename or "upload"
    if not filename.lower().endswith(_ALLOWED):
        raise HTTPException(415, f"Unsupported file type. Allowed: {_ALLOWED}")

    data = await file.read()
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(413, f"File exceeds {settings.max_upload_mb} MB limit")

    doc = Document(
        user_id=current.id,
        filename=filename,
        mime_type=file.content_type or "",
    )
    session.add(doc)
    await session.flush()

    num_chunks = await ingest_document(current.id, doc.id, filename, data)
    doc.num_chunks = num_chunks
    await session.commit()

    return {"document_id": doc.id, "filename": filename, "chunks": num_chunks}


@router.get("")
async def list_documents(
    current: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> list[dict]:
    rows = (
        await session.execute(select(Document).where(Document.user_id == current.id))
    ).scalars().all()
    return [
        {
            "id": d.id,
            "filename": d.filename,
            "chunks": d.num_chunks,
            "created_at": d.created_at.isoformat(),
        }
        for d in rows
    ]
