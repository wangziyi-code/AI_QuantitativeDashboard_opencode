"""Knowledge base API endpoints — document management and RAG Q&A."""

import uuid

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from pydantic import BaseModel

from app.core.deps import CurrentUser, DbSession
from app.core.permissions import require_permission
from app.schemas.knowledge import (
    DocumentUploadResponse,
    DocumentItem,
    DocumentDetail,
    DocumentListResponse,
    DocumentUpdateRequest,
    ChunkListResponse,
    KnowledgeQuestionRequest,
    KnowledgeAnswerResponse,
    CitationItem,
)
from app.services import document_service, rag_service
from app.services.audit_service import log_audit

router = APIRouter(prefix="/knowledge", tags=["knowledge"])


# ── Document Endpoints ──

@router.get("/documents", response_model=DocumentListResponse)
async def list_documents(
    db: DbSession,
    current_user: CurrentUser,
    status: str | None = None,
    file_type: str | None = None,
    search: str | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
):
    """List documents with optional filters."""
    items, total = await document_service.list_documents(
        db, status=status, file_type=file_type, search=search,
        offset=offset, limit=limit,
    )
    return DocumentListResponse(
        documents=[DocumentItem(**d) for d in items],
        total=total,
    )


@router.post("/documents/upload", response_model=DocumentUploadResponse)
@require_permission("knowledge", "write")
async def upload_document(
    db: DbSession,
    current_user: CurrentUser,
    file: UploadFile = File(...),
    title: str | None = None,
    tags: str | None = None,
    access_level: str = "internal",
):
    """Upload a document file. Triggers async processing."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file name provided")

    content = await file.read()

    # Check file size (max 50MB)
    max_size = 50 * 1024 * 1024
    if len(content) > max_size:
        raise HTTPException(status_code=400, detail="File too large (max 50MB)")

    doc = await document_service.upload_document(
        db,
        file_name=file.filename,
        file_content=content,
        title=title,
        tags=tags,
        access_level=access_level,
        uploaded_by=current_user.id,
    )

    # Audit log
    await log_audit(
        db, user_id=current_user.id, action_type="upload_document",
        object_type="document", object_id=str(doc.id),
        risk_level="medium",
    )

    # Trigger async processing
    from app.tasks.document_tasks import process_document_task
    process_document_task.delay(str(doc.id))

    return DocumentUploadResponse(
        document_id=doc.id,
        title=doc.title,
        file_name=doc.file_name,
        file_type=doc.file_type,
        status=doc.status,
        created_at=doc.created_at.isoformat() if doc.created_at else "",
    )


@router.get("/documents/{document_id}", response_model=DocumentDetail)
async def get_document(
    document_id: uuid.UUID,
    db: DbSession,
    current_user: CurrentUser,
):
    """Get document detail."""
    result = await document_service.get_document(db, document_id)
    if not result:
        raise HTTPException(status_code=404, detail="Document not found")
    return DocumentDetail(**result)


@router.put("/documents/{document_id}", response_model=DocumentDetail)
@require_permission("knowledge", "write")
async def update_document(
    document_id: uuid.UUID,
    data: DocumentUpdateRequest,
    db: DbSession,
    current_user: CurrentUser,
):
    """Update document metadata (title, tags, access level)."""
    result = await document_service.update_document(
        db, document_id,
        title=data.title, tags=data.tags, access_level=data.access_level,
    )
    if not result:
        raise HTTPException(status_code=404, detail="Document not found")

    await log_audit(
        db, user_id=current_user.id, action_type="update_document",
        object_type="document", object_id=str(document_id),
    )

    return DocumentDetail(**result)


@router.delete("/documents/{document_id}")
@require_permission("knowledge", "manage")
async def delete_document(
    document_id: uuid.UUID,
    db: DbSession,
    current_user: CurrentUser,
):
    """Delete a document and its chunks."""
    deleted = await document_service.delete_document(db, document_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Document not found")

    await log_audit(
        db, user_id=current_user.id, action_type="delete_document",
        object_type="document", object_id=str(document_id),
        risk_level="high",
    )

    return {"success": True, "message": "Document deleted"}


# ── Chunk Endpoints ──

@router.get("/documents/{document_id}/chunks", response_model=ChunkListResponse)
async def list_chunks(
    document_id: uuid.UUID,
    db: DbSession,
    current_user: CurrentUser,
    offset: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
):
    """List chunks for a document."""
    items, total = await document_service.list_chunks(db, document_id, offset=offset, limit=limit)
    return ChunkListResponse(
        chunks=items,
        total=total,
    )


# ── RAG Q&A Endpoint ──

@router.post("/ask", response_model=KnowledgeAnswerResponse)
async def ask_question(
    data: KnowledgeQuestionRequest,
    db: DbSession,
    current_user: CurrentUser,
):
    """Ask a question against the knowledge base using RAG.

    Retrieves relevant document chunks and generates an answer with citations.
    """
    result = await rag_service.answer_question(
        db,
        question=data.question,
        document_ids=data.document_ids,
        top_k=data.top_k,
        require_citations=data.require_citations,
    )

    # Audit log
    await log_audit(
        db, user_id=current_user.id, action_type="knowledge_qa",
        object_type="knowledge", risk_level="medium",
        request_payload={"question_length": len(data.question)},
    )

    return KnowledgeAnswerResponse(
        answer=result["answer"],
        citations=[CitationItem(**c) for c in result["citations"]],
        confidence=result["confidence"],
        disclaimer=result["disclaimer"],
        model_used=result.get("model_used"),
    )
