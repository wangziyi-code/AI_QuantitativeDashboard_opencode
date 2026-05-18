"""Knowledge base Pydantic schemas."""

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


# ── Document ──

class DocumentUploadResponse(BaseModel):
    document_id: uuid.UUID
    title: str
    file_name: str
    file_type: str
    status: str
    created_at: str

    model_config = {"from_attributes": True}


class DocumentItem(BaseModel):
    document_id: uuid.UUID
    title: str
    file_name: str
    file_type: str
    file_size: int
    status: str
    chunk_count: int
    tags: str | None = None
    access_level: str
    uploaded_by: uuid.UUID | None = None
    created_at: str
    updated_at: str | None = None

    model_config = {"from_attributes": True}


class DocumentDetail(DocumentItem):
    error_message: str | None = None
    metadata_json: dict | None = None


class DocumentListResponse(BaseModel):
    documents: list[DocumentItem]
    total: int


class DocumentUpdateRequest(BaseModel):
    title: str | None = None
    tags: str | None = None
    access_level: str | None = None


# ── Chunk ──

class ChunkItem(BaseModel):
    chunk_id: uuid.UUID
    document_id: uuid.UUID
    chunk_index: int
    content: str
    page_number: int | None = None
    section_title: str | None = None

    model_config = {"from_attributes": True}


class ChunkListResponse(BaseModel):
    chunks: list[ChunkItem]
    total: int


# ── RAG Q&A ──

class KnowledgeQuestionRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=5000)
    document_ids: list[uuid.UUID] | None = None  # Optional: restrict search scope
    top_k: int = Field(default=5, ge=1, le=20)
    require_citations: bool = True


class CitationItem(BaseModel):
    document_id: uuid.UUID
    document_title: str
    chunk_id: uuid.UUID
    content: str
    page_number: int | None = None
    section_title: str | None = None
    relevance_score: float | None = None


class KnowledgeAnswerResponse(BaseModel):
    answer: str
    citations: list[CitationItem]
    confidence: float
    disclaimer: str
    model_used: str | None = None
