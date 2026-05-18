"""Embedding and RAG service — vectorization, similarity search, and Q&A.

Uses OpenAI embeddings (text-embedding-3-small, 1536 dims) and LangChain
for retrieval-augmented generation with citations.
"""

from __future__ import annotations

import json
import uuid
from typing import Optional

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.models.document import Document, DocumentChunk


# ── Embedding ──

EMBEDDING_MODEL = "text-embedding-3-small"
EMBEDDING_DIMS = 1536


async def get_embeddings(texts: list[str]) -> list[list[float]]:
    """Get embeddings for a list of texts using OpenAI API.

    Returns list of embedding vectors (each is a list of floats).
    """
    if not texts:
        return []

    try:
        from openai import AsyncOpenAI
        client = AsyncOpenAI(
            api_key=settings.OPENAI_API_KEY,
            base_url=settings.OPENAI_API_BASE,
        )
        response = await client.embeddings.create(
            input=texts,
            model=EMBEDDING_MODEL,
        )
        return [item.embedding for item in response.data]
    except Exception as e:
        # Log error but don't crash — RAG degrades gracefully
        import logging
        logging.getLogger(__name__).error(f"Embedding API error: {e}")
        return []


async def embed_chunks_for_document(db: AsyncSession, document_id: uuid.UUID) -> int:
    """Generate embeddings for all chunks of a document that don't have one yet.

    Processes in batches of 100 to stay within API limits.
    Returns count of chunks embedded.
    """
    stmt = (
        select(DocumentChunk)
        .where(DocumentChunk.document_id == document_id)
        .order_by(DocumentChunk.chunk_index)
    )
    result = await db.execute(stmt)
    chunks = result.scalars().all()

    if not chunks:
        return 0

    batch_size = 100
    embedded_count = 0

    for i in range(0, len(chunks), batch_size):
        batch = chunks[i:i + batch_size]
        texts = [c.content for c in batch]

        embeddings = await get_embeddings(texts)

        if len(embeddings) == len(batch):
            for chunk, emb in zip(batch, embeddings):
                # Set embedding via raw SQL since pgvector column needs special handling
                await db.execute(
                    text(
                        "UPDATE document_chunks SET embedding = :emb, embedding_model = :model "
                        "WHERE id = :chunk_id"
                    ),
                    {"emb": str(emb), "model": EMBEDDING_MODEL, "chunk_id": chunk.id},
                )
                embedded_count += 1

    await db.commit()
    return embedded_count


# ── Similarity Search ──

async def search_similar_chunks(
    db: AsyncSession,
    query: str,
    *,
    top_k: int = 5,
    document_ids: list[uuid.UUID] | None = None,
    min_similarity: float = 0.5,
) -> list[dict]:
    """Find chunks most similar to the query using cosine distance.

    Returns list of dicts: {chunk_id, document_id, content, page_number,
                            section_title, relevance_score, document_title}
    """
    # Get query embedding
    query_embeddings = await get_embeddings([query])
    if not query_embeddings:
        return []

    query_vec = query_embeddings[0]

    # Build SQL with optional document filter
    doc_filter = ""
    params: dict = {"query_vec": str(query_vec), "limit": top_k, "min_sim": min_similarity}

    if document_ids:
        doc_filter = "AND dc.document_id = ANY(:doc_ids)"
        params["doc_ids"] = [str(did) for did in document_ids]

    # pgvector cosine distance search
    sql = text(f"""
        SELECT
            dc.id AS chunk_id,
            dc.document_id,
            dc.content,
            dc.page_number,
            dc.section_title,
            1 - (dc.embedding <=> :query_vec::vector) AS relevance_score,
            d.title AS document_title
        FROM document_chunks dc
        JOIN documents d ON d.id = dc.document_id
        WHERE dc.embedding IS NOT NULL
        AND d.status = 'completed'
        {doc_filter}
        ORDER BY dc.embedding <=> :query_vec::vector
        LIMIT :limit
    """)

    try:
        result = await db.execute(sql, params)
        rows = result.fetchall()
    except Exception:
        # If pgvector not available, fall back to keyword search
        return await _keyword_search(db, query, top_k=top_k, document_ids=document_ids)

    items = []
    for row in rows:
        score = float(row.relevance_score) if row.relevance_score else 0.0
        if score < min_similarity:
            continue
        items.append({
            "chunk_id": row.chunk_id,
            "document_id": row.document_id,
            "content": row.content,
            "page_number": row.page_number,
            "section_title": row.section_title,
            "relevance_score": score,
            "document_title": row.document_title,
        })

    return items


async def _keyword_search(
    db: AsyncSession,
    query: str,
    *,
    top_k: int = 5,
    document_ids: list[uuid.UUID] | None = None,
) -> list[dict]:
    """Fallback keyword search when pgvector is unavailable."""
    conditions = [DocumentChunk.content.ilike(f"%{query}%")]
    if document_ids:
        conditions.append(DocumentChunk.document_id.in_(document_ids))

    stmt = (
        select(DocumentChunk, Document.title.label("document_title"))
        .join(Document, Document.id == DocumentChunk.document_id)
        .where(*conditions)
        .limit(top_k)
    )
    result = await db.execute(stmt)
    rows = result.fetchall()

    items = []
    for row in rows:
        chunk = row[0]
        doc_title = row[1]
        items.append({
            "chunk_id": chunk.id,
            "document_id": chunk.document_id,
            "content": chunk.content,
            "page_number": chunk.page_number,
            "section_title": chunk.section_title,
            "relevance_score": 0.5,  # Low confidence for keyword match
            "document_title": doc_title,
        })
    return items


# ── RAG Q&A ──

DISCLAIMER = "本内容仅供内部研究和风险管理参考，不构成交易指令。"


async def answer_question(
    db: AsyncSession,
    *,
    question: str,
    document_ids: list[uuid.UUID] | None = None,
    top_k: int = 5,
    require_citations: bool = True,
) -> dict:
    """Answer a question using RAG: retrieve relevant chunks, then generate answer.

    Returns dict with: answer, citations, confidence, disclaimer, model_used
    """
    # 1. Retrieve relevant chunks
    relevant_chunks = await search_similar_chunks(
        db, question, top_k=top_k, document_ids=document_ids,
    )

    if not relevant_chunks:
        return {
            "answer": "未找到足够依据，无法回答该问题。请尝试上传相关文档或调整查询。",
            "citations": [],
            "confidence": 0.0,
            "disclaimer": DISCLAIMER,
            "model_used": None,
        }

    # 2. Build context from retrieved chunks
    context_parts = []
    for i, chunk in enumerate(relevant_chunks, 1):
        source = f"[来源{i}]"
        if chunk.get("document_title"):
            source += f" 《{chunk['document_title']}》"
        if chunk.get("page_number"):
            source += f" 第{chunk['page_number']}页"
        if chunk.get("section_title"):
            source += f" {chunk['section_title']}"
        context_parts.append(f"{source}\n{chunk['content']}")

    context_text = "\n\n".join(context_parts)

    # 3. Generate answer using LLM
    system_prompt = (
        "你是一个专业的金融研究助手。根据提供的文档内容回答用户问题。\n"
        "规则：\n"
        "1. 只根据提供的文档内容回答，不要编造信息\n"
        "2. 引用来源时使用[来源N]格式\n"
        "3. 如果文档中没有足够信息，明确说明\n"
        "4. 所有结论必须基于文档内容\n"
        "5. 回答要简洁专业"
    )

    user_prompt = f"参考文档：\n{context_text}\n\n问题：{question}"

    answer_text = ""
    model_used = None

    try:
        from app.services.ai_service import ai_service
        response = await ai_service.generate(
            prompt=user_prompt,
            system_prompt=system_prompt,
        )
        # ai_service.generate returns a dict; extract the content
        if isinstance(response, dict):
            answer_text = response.get("summary", response.get("content", str(response)))
        else:
            answer_text = str(response)
        model_used = settings.OPENAI_MODEL
    except Exception as e:
        answer_text = f"AI 服务暂时不可用，请稍后重试。错误：{str(e)[:100]}"
        model_used = "unavailable"

    # 4. Build citations
    citations = []
    if require_citations:
        for chunk in relevant_chunks:
            citations.append({
                "document_id": chunk["document_id"],
                "document_title": chunk.get("document_title", ""),
                "chunk_id": chunk["chunk_id"],
                "content": chunk["content"][:300],  # Truncate for display
                "page_number": chunk.get("page_number"),
                "section_title": chunk.get("section_title"),
                "relevance_score": chunk.get("relevance_score"),
            })

    # 5. Confidence based on best relevance score
    best_score = max((c.get("relevance_score", 0) for c in relevant_chunks), default=0)
    confidence = round(min(best_score, 1.0), 2)

    return {
        "answer": answer_text,
        "citations": citations,
        "confidence": confidence,
        "disclaimer": DISCLAIMER,
        "model_used": model_used,
    }
