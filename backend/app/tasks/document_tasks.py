"""Celery tasks for document processing and embedding."""

from __future__ import annotations

import uuid
import logging

from app.core.config import settings
from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, name="process_document")
def process_document_task(self, document_id: str):
    """Parse a document into text chunks and store in DB.

    Steps:
    1. Read file from disk
    2. Extract text content based on file type
    3. Split into overlapping chunks
    4. Save chunks to document_chunks table
    5. Trigger embedding task
    """
    from app.services.document_service import process_document_sync

    doc_uuid = uuid.UUID(document_id)
    result = process_document_sync(doc_uuid)

    logger.info(f"Document {document_id} processing result: {result}")

    # If parsing succeeded, trigger embedding task
    if result.get("status") == "completed" and result.get("chunk_count", 0) > 0:
        embed_document_task.delay(document_id)

    return result


@celery_app.task(bind=True, name="embed_document")
def embed_document_task(self, document_id: str):
    """Generate embeddings for all chunks of a document.

    Uses OpenAI text-embedding-3-small model.
    This is a sync task because the OpenAI client is sync-compatible,
    but the actual API call is async internally.
    """
    import asyncio
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession

    from app.db.models.document import DocumentChunk

    logger.info(f"Starting embedding for document {document_id}")

    try:
        async def _embed():
            from app.services.rag_service import embed_chunks_for_document
            from app.db.session import async_session_factory

            async with async_session_factory() as db:
                doc_uuid = uuid.UUID(document_id)
                count = await embed_chunks_for_document(db, doc_uuid)
                return count

        count = asyncio.run(_embed())
        logger.info(f"Embedded {count} chunks for document {document_id}")
        return {"status": "completed", "embedded_count": count}

    except Exception as e:
        logger.error(f"Embedding failed for document {document_id}: {e}")
        return {"status": "failed", "error": str(e)}
