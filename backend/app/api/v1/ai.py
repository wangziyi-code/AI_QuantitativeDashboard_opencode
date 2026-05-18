"""AI Agent API endpoints."""

import json
import uuid

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.core.deps import CurrentUser, DbSession
from app.core.permissions import require_permission
from app.db.models.ai_conversation import AIConversation
from app.services.agents import get_agent, list_agents, DISCLAIMER
from app.services.audit_service import log_audit

router = APIRouter(prefix="/ai", tags=["ai"])


# ── Schemas ──

class AgentRunRequest(BaseModel):
    input: str
    context: dict | None = None
    require_citations: bool = True


class AgentRunResponse(BaseModel):
    agent_type: str
    answer: dict  # Full structured output from the agent
    conversation_id: uuid.UUID


class AgentInfo(BaseModel):
    agent_type: str
    display_name: str
    description: str


class ConversationItem(BaseModel):
    conversation_id: uuid.UUID
    agent_type: str
    prompt: str | None = None
    response_summary: str | None = None
    confidence: float | None = None
    created_at: str

    model_config = {"from_attributes": True}


# ── Endpoints ──

@router.get("/agents", response_model=list[AgentInfo])
async def get_available_agents(
    current_user: CurrentUser,
):
    """List all available AI agents."""
    return list_agents()


@router.post("/agents/{agent_type}/run", response_model=AgentRunResponse)
@require_permission("ai:run_agent")
async def run_agent(
    agent_type: str,
    data: AgentRunRequest,
    db: DbSession,
    current_user: CurrentUser,
):
    """Run an AI agent and return structured results."""
    agent = get_agent(agent_type)
    if not agent:
        raise HTTPException(status_code=404, detail=f"Agent not found: {agent_type}")

    # Run the agent
    result = await agent.run(
        user_input=data.input,
        context=data.context,
    )

    # Log to ai_conversations
    conversation = AIConversation(
        user_id=current_user.id,
        agent_type=agent_type,
        prompt=data.input,
        response=json.dumps(result, ensure_ascii=False, default=str),
        citations_json=result.get("citations"),
        confidence=result.get("confidence"),
    )
    db.add(conversation)

    # Audit log
    await log_audit(
        db, user_id=current_user.id, action="run_ai_agent",
        resource_type="ai_agent", resource_id=agent_type,
        details=f"input_length={len(data.input)}",
    )
    await db.commit()

    return AgentRunResponse(
        agent_type=agent_type,
        answer=result,
        conversation_id=conversation.id,
    )


@router.get("/conversations", response_model=list[ConversationItem])
async def list_conversations(
    db: DbSession,
    current_user: CurrentUser,
    agent_type: str | None = None,
    limit: int = 50,
):
    """List recent AI conversations for the current user."""
    from sqlalchemy import select, desc
    stmt = select(AIConversation).where(AIConversation.user_id == current_user.id)
    if agent_type:
        stmt = stmt.where(AIConversation.agent_type == agent_type)
    stmt = stmt.order_by(desc(AIConversation.created_at)).limit(limit)

    result = await db.execute(stmt)
    conversations = result.scalars().all()

    items = []
    for conv in conversations:
        # Extract summary from response JSON
        summary = None
        if conv.response:
            try:
                parsed = json.loads(conv.response)
                summary = parsed.get("summary", "")[:200]
            except (json.JSONDecodeError, TypeError):
                summary = (conv.response or "")[:200]

        items.append(ConversationItem(
            conversation_id=conv.id,
            agent_type=conv.agent_type,
            prompt=(conv.prompt or "")[:200],
            response_summary=summary,
            confidence=float(conv.confidence) if conv.confidence is not None else None,
            created_at=conv.created_at.isoformat() if conv.created_at else "",
        ))

    return items


@router.get("/conversations/{conversation_id}")
async def get_conversation(
    conversation_id: uuid.UUID,
    db: DbSession,
    current_user: CurrentUser,
):
    """Get full conversation details."""
    from sqlalchemy import select
    stmt = select(AIConversation).where(AIConversation.id == conversation_id)
    result = await db.execute(stmt)
    conv = result.scalar_one_or_none()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    if conv.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")

    response_data = None
    if conv.response:
        try:
            response_data = json.loads(conv.response)
        except (json.JSONDecodeError, TypeError):
            response_data = conv.response

    return {
        "conversation_id": conv.id,
        "agent_type": conv.agent_type,
        "prompt": conv.prompt,
        "response": response_data,
        "citations": conv.citations_json,
        "confidence": float(conv.confidence) if conv.confidence is not None else None,
        "created_at": conv.created_at.isoformat() if conv.created_at else "",
    }
