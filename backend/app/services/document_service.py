"""Document service — upload, parse, chunk, and manage documents.

Orchestration layer: calls file I/O for parsing, embedding service for vectorization,
db for persistence, audit for logging. No business formulas here.
"""

from __future__ import annotations

import hashlib
import os
import uuid
from datetime import datetime
from typing import BinaryIO

from sqlalchemy import select, desc, and_, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.models.document import Document, DocumentChunk
from app.services.audit_service import log_audit


# ── Chunking constants ──
CHUNK_SIZE_CHARS = 800
CHUNK_OVERLAP_CHARS = 200


def _compute_file_hash(file_content: bytes) -> str:
    """Compute SHA-256 hash of file content for dedup."""
    return hashlib.sha256(file_content).hexdigest()


def _split_text_to_chunks(
    text: str,
    chunk_size: int = CHUNK_SIZE_CHARS,
    chunk_overlap: int = CHUNK_OVERLAP_CHARS,
) -> list[dict]:
    """Split text into overlapping chunks with metadata.

    Returns list of dicts: {content, char_count, chunk_index, page_number, section_title}
    """
    if not text or not text.strip():
        return []

    chunks = []
    start = 0
    index = 0

    while start < len(text):
        end = start + chunk_size
        chunk_text = text[start:end].strip()

        if chunk_text:
            chunks.append({
                "content": chunk_text,
                "char_count": len(chunk_text),
                "chunk_index": index,
                "page_number": None,
                "section_title": None,
            })
            index += 1

        start += chunk_size - chunk_overlap
        if start >= len(text):
            break

    return chunks


def _parse_file_content(file_path: str, file_type: str) -> str:
    """Extract text content from a file based on its type.

    This is a synchronous function — called from Celery task.
    Returns extracted plain text.
    """
    text = ""

    if file_type == "pdf":
        try:
            import fitz  # PyMuPDF
            doc = fitz.open(file_path)
            for page in doc:
                text += page.get_text() + "\n"
            doc.close()
        except ImportError:
            # Fallback: try pdfplumber
            try:
                import pdfplumber
                with pdfplumber.open(file_path) as pdf:
                    for page in pdf.pages:
                        page_text = page.extract_text()
                        if page_text:
                            text += page_text + "\n"
            except ImportError:
                text = "[PDF parsing unavailable — install PyMuPDF or pdfplumber]"

    elif file_type in ("docx", "doc"):
        try:
            from docx import Document as DocxDocument
            doc = DocxDocument(file_path)
            text = "\n".join(para.text for para in doc.paragraphs if para.text.strip())
        except Exception:
            text = "[DOCX parsing failed]"

    elif file_type in ("xlsx", "xls"):
        try:
            from openpyxl import load_workbook
            wb = load_workbook(file_path, read_only=True)
            for sheet in wb.worksheets:
                for row in sheet.iter_rows(values_only=True):
                    row_text = " | ".join(str(cell) for cell in row if cell is not None)
                    if row_text.strip():
                        text += row_text + "\n"
            wb.close()
        except Exception:
            text = "[XLSX parsing failed]"

    elif file_type == "csv":
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                text = f.read()
        except Exception:
            text = "[CSV parsing failed]"

    elif file_type in ("html", "htm"):
        try:
            from bs4 import BeautifulSoup
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                soup = BeautifulSoup(f.read(), "html.parser")
                text = soup.get_text(separator="\n", strip=True)
        except ImportError:
            # Simple fallback: strip tags with regex
            import re
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                text = re.sub(r"<[^>]+>", " ", f.read())

    elif file_type == "txt":
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                text = f.read()
        except Exception:
            text = "[TXT parsing failed]"

    else:
        text = f"[Unsupported file type: {file_type}]"

    return text


# ── Document CRUD ──

async def upload_document(
    db: AsyncSession,
    *,
    file_name: str,
    file_content: bytes,
    title: str | None = None,
    tags: str | None = None,
    access_level: str = "internal",
    uploaded_by: uuid.UUID | None = None,
) -> Document:
    """Save file to disk and create Document record with pending status."""
    # Determine file type from extension
    ext = os.path.splitext(file_name)[1].lower().lstrip(".")
    file_type = ext if ext else "unknown"

    # Save file
    os.makedirs(settings.FILE_STORAGE_PATH, exist_ok=True)
    file_id = uuid.uuid4().hex[:12]
    stored_name = f"{file_id}_{file_name}"
    file_path = os.path.join(settings.FILE_STORAGE_PATH, stored_name)

    with open(file_path, "wb") as f:
        f.write(file_content)

    content_hash = _compute_file_hash(file_content)

    doc = Document(
        title=title or os.path.splitext(file_name)[0],
        file_name=file_name,
        file_path=file_path,
        file_type=file_type,
        file_size=len(file_content),
        content_hash=content_hash,
        status="pending",
        tags=tags,
        access_level=access_level,
        uploaded_by=uploaded_by,
    )
    db.add(doc)
    await db.commit()
    await db.refresh(doc)

    return doc


async def list_documents(
    db: AsyncSession,
    *,
    status: str | None = None,
    file_type: str | None = None,
    search: str | None = None,
    offset: int = 0,
    limit: int = 20,
) -> tuple[list[dict], int]:
    """List documents with optional filters. Returns (items, total)."""
    conditions = []
    if status:
        conditions.append(Document.status == status)
    if file_type:
        conditions.append(Document.file_type == file_type)
    if search:
        conditions.append(Document.title.ilike(f"%{search}%"))

    where = and_(*conditions) if conditions else True

    # Count
    count_stmt = select(func.count()).select_from(Document).where(where)
    total = (await db.execute(count_stmt)).scalar() or 0

    # Query
    stmt = (
        select(Document)
        .where(where)
        .order_by(desc(Document.created_at))
        .offset(offset)
        .limit(limit)
    )
    result = await db.execute(stmt)
    documents = result.scalars().all()

    items = [_document_to_dict(d) for d in documents]
    return items, total


async def get_document(db: AsyncSession, document_id: uuid.UUID) -> dict | None:
    """Get document detail."""
    stmt = select(Document).where(Document.id == document_id)
    result = await db.execute(stmt)
    doc = result.scalar_one_or_none()
    if not doc:
        return None
    return _document_detail_to_dict(doc)


async def update_document(
    db: AsyncSession,
    document_id: uuid.UUID,
    *,
    title: str | None = None,
    tags: str | None = None,
    access_level: str | None = None,
) -> dict | None:
    """Update document metadata."""
    stmt = select(Document).where(Document.id == document_id)
    result = await db.execute(stmt)
    doc = result.scalar_one_or_none()
    if not doc:
        return None

    if title is not None:
        doc.title = title
    if tags is not None:
        doc.tags = tags
    if access_level is not None:
        doc.access_level = access_level
    doc.updated_at = datetime.utcnow()

    await db.commit()
    await db.refresh(doc)
    return _document_detail_to_dict(doc)


async def delete_document(db: AsyncSession, document_id: uuid.UUID) -> bool:
    """Delete document and its chunks. Also removes file from disk."""
    stmt = select(Document).where(Document.id == document_id)
    result = await db.execute(stmt)
    doc = result.scalar_one_or_none()
    if not doc:
        return False

    # Remove file from disk
    try:
        if os.path.exists(doc.file_path):
            os.remove(doc.file_path)
    except OSError:
        pass

    # Chunks cascade delete
    await db.delete(doc)
    await db.commit()
    return True


async def list_chunks(
    db: AsyncSession,
    document_id: uuid.UUID,
    offset: int = 0,
    limit: int = 50,
) -> tuple[list[dict], int]:
    """List chunks for a document."""
    count_stmt = select(func.count()).select_from(DocumentChunk).where(DocumentChunk.document_id == document_id)
    total = (await db.execute(count_stmt)).scalar() or 0

    stmt = (
        select(DocumentChunk)
        .where(DocumentChunk.document_id == document_id)
        .order_by(DocumentChunk.chunk_index)
        .offset(offset)
        .limit(limit)
    )
    result = await db.execute(stmt)
    chunks = result.scalars().all()

    items = [_chunk_to_dict(c) for c in chunks]
    return items, total


# ── Processing (called by Celery task) ──

def process_document_sync(document_id: uuid.UUID) -> dict:
    """Synchronous document processing — parse, chunk, and create records.

    Designed to be called from a Celery task. Uses sync DB session.
    """
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session

    sync_url = settings.DATABASE_URL_SYNC
    engine = create_engine(sync_url)

    with Session(engine) as session:
        stmt = select(Document).where(Document.id == document_id)
        doc = session.execute(stmt).scalar_one_or_none()

        if not doc:
            return {"status": "failed", "error": "Document not found"}

        try:
            doc.status = "processing"
            session.commit()

            # Parse file content
            text = _parse_file_content(doc.file_path, doc.file_type)

            if not text or not text.strip():
                doc.status = "failed"
                doc.error_message = "No text content extracted from file"
                session.commit()
                return {"status": "failed", "error": "Empty content"}

            # Split into chunks
            chunk_dicts = _split_text_to_chunks(text)

            # Delete existing chunks (re-processing)
            session.query(DocumentChunk).filter(DocumentChunk.document_id == document_id).delete()

            # Create chunk records (without embeddings — those are added by embedding task)
            for chunk_data in chunk_dicts:
                chunk = DocumentChunk(
                    document_id=document_id,
                    chunk_index=chunk_data["chunk_index"],
                    content=chunk_data["content"],
                    char_count=chunk_data["char_count"],
                    page_number=chunk_data.get("page_number"),
                    section_title=chunk_data.get("section_title"),
                )
                session.add(chunk)

            doc.chunk_count = len(chunk_dicts)
            doc.status = "completed"
            doc.error_message = None
            session.commit()

            return {"status": "completed", "chunk_count": len(chunk_dicts)}

        except Exception as e:
            doc.status = "failed"
            doc.error_message = str(e)[:1000]
            session.commit()
            return {"status": "failed", "error": str(e)}


# ── Dict converters ──

def _document_to_dict(d: Document) -> dict:
    return {
        "document_id": d.id,
        "title": d.title,
        "file_name": d.file_name,
        "file_type": d.file_type,
        "file_size": d.file_size,
        "status": d.status,
        "chunk_count": d.chunk_count,
        "tags": d.tags,
        "access_level": d.access_level,
        "uploaded_by": d.uploaded_by,
        "created_at": d.created_at.isoformat() if d.created_at else "",
        "updated_at": d.updated_at.isoformat() if d.updated_at else "",
    }


def _document_detail_to_dict(d: Document) -> dict:
    result = _document_to_dict(d)
    result["error_message"] = d.error_message
    result["metadata_json"] = d.metadata_json
    return result


def _chunk_to_dict(c: DocumentChunk) -> dict:
    return {
        "chunk_id": c.id,
        "document_id": c.document_id,
        "chunk_index": c.chunk_index,
        "content": c.content,
        "page_number": c.page_number,
        "section_title": c.section_title,
    }
