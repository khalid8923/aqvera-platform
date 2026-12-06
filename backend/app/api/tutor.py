"""AI tutor endpoints: source-grounded Q&A via the ai/ orchestration layer.

Builds the provider registry from credentials discovered by CredentialManager.
When at least one live provider (OpenAI-compatible, Anthropic, etc.) is
configured, it is used for generation. Otherwise MockProvider is used for
offline/contract testing only, and the ai-status endpoint reports
``configured: false`` so the frontend never presents mock responses as real AI.
"""

from __future__ import annotations

import os
from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import Optional, List

from app.core.deps import get_db_session, get_current_user
from app.models.course import User
from app.models.chat import Conversation
from app.models.message import Message as DBMessage
from app.models.material import MaterialChunk, UploadedMaterial
from ai import Message as AIMessage, TaskType
from ai.orchestration import Orchestrator
from ai.providers.base import ProviderRegistry, ProviderConfig, ProviderType
from ai.providers.mock import MockProvider
from ai.routing import Router
from ai.cost_control import CostTracker
from ai.tutoring import Tutor, SourceReference as TutorSourceReference
from ai.credentials.manager import CredentialManager

# Load .env so os.getenv sees values defined there (local development).
load_dotenv()

router = APIRouter(prefix="/ai", tags=["ai"])

# ---------------------------------------------------------------------------
# Provider registry: built once from configured credentials.
# ---------------------------------------------------------------------------

_ai_configured = False
_orchestrator: Optional[Orchestrator] = None


def _build_orchestrator() -> tuple[Orchestrator, bool]:
    """Build an orchestrator backed by configured providers.

    Returns (orchestrator, ai_configured). When no live provider key is
    present, MockProvider is registered so the architecture still works
    offline, but ``ai_configured`` is False.
    """
    registry = ProviderRegistry()
    credentials = CredentialManager()
    configured_any = False

    # OpenAI-compatible (OpenAI, OpenRouter, Groq, NVIDIA, etc.)
    if credentials.is_configured("openai_compatible"):
        from ai.providers.openai_compatible import OpenAICompatibleProvider

        config = ProviderConfig(
            id="openai_compatible",
            name="OpenAI Compatible",
            type=ProviderType.OPENAI_COMPATIBLE,
            api_key=credentials.get_credential("openai_compatible"),
            endpoint=os.getenv("AQVERA_OPENAI_COMPATIBLE_ENDPOINT", "https://api.openai.com/v1"),
            is_active=True,
            priority=100,
        )
        registry.register(OpenAICompatibleProvider(config))
        configured_any = True

    # Anthropic (Claude)
    if credentials.is_configured("anthropic"):
        from ai.providers.anthropic import AnthropicProvider

        config = ProviderConfig(
            id="anthropic",
            name="Anthropic",
            type=ProviderType.ANTHROPIC,
            api_key=credentials.get_credential("anthropic"),
            endpoint=os.getenv("AQVERA_ANTHROPIC_ENDPOINT", "https://api.anthropic.com"),
            is_active=True,
            priority=90,
        )
        registry.register(AnthropicProvider(config))
        configured_any = True

    if not configured_any:
        registry.register(MockProvider())

    router = Router(registry, CostTracker())
    orchestrator = Orchestrator(router)
    return orchestrator, configured_any


_orchestrator, _ai_configured = _build_orchestrator()


def ai_configured() -> bool:
    """Return True when at least one live AI provider is configured."""
    return _ai_configured


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------


class SourceReference(BaseModel):
    document_id: str
    document_title: str
    section: Optional[str] = None
    page: Optional[int] = None
    slide: Optional[int] = None


class TutorAsk(BaseModel):
    conversation_id: int
    question: str
    course_id: int | None = None
    lesson_id: int | None = None


class TutorAnswer(BaseModel):
    answer: str
    sources: List[SourceReference] = Field(default_factory=list)
    evidence_type: str  # source | external | inference | uncertain


# ---------------------------------------------------------------------------
# Endpoint
# ---------------------------------------------------------------------------


@router.post("/tutor/ask", response_model=TutorAnswer)
async def tutor_ask(
    ask: TutorAsk,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    """Answer a student question via the AI tutor.

    Uses a live provider when one is configured; otherwise degrades to
    MockProvider (offline only). The frontend must check
    ``GET /conversations/ai-status`` before presenting AI responses as real.

    When a course is specified, searches the user's uploaded materials for
    relevant chunks and grounds the answer in those sources (RAG).
    """
    # Load conversation history so the tutor remembers previous turns.
    # Verify the conversation exists and belongs to the current user.
    conversation = (
        db.query(Conversation)
        .filter(
            Conversation.id == ask.conversation_id,
            Conversation.owner_id == current_user.id,
        )
        .first()
    )
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    course_id = ask.course_id or conversation.course_id

    previous_messages = (
        db.query(DBMessage)
        .filter(DBMessage.conversation_id == ask.conversation_id)
        .order_by(DBMessage.id.asc())
        .all()
    )
    conversation_history: list[AIMessage] = []
    for m in previous_messages:
        conversation_history.append(
            AIMessage(role=m.role, content=m.content)
        )

    # Gather source-grounded chunks via keyword search (RAG).
    sources: list[TutorSourceReference] = []
    source_texts: list[str] = []

    if course_id is not None:
        chunks = (
            db.query(MaterialChunk)
            .join(UploadedMaterial, MaterialChunk.material_id == UploadedMaterial.id)
            .filter(
                MaterialChunk.user_id == current_user.id,
                UploadedMaterial.status == "completed",
            )
            .all()
        )
        if chunks:
            from app.services import material_processing

            matched = material_processing.keyword_search_chunks(
                ask.question, chunks, top_k=5
            )
            for chunk in matched:
                sources.append(
                    TutorSourceReference(
                        document_id=str(chunk.material_id),
                        document_title=chunk.material.original_filename,
                        section=chunk.section,
                        page=chunk.page,
                    )
                )
                loc = []
                if chunk.section:
                    loc.append(f"section {chunk.section}")
                if chunk.page is not None:
                    loc.append(f"page {chunk.page}")
                loc_str = ", ".join(loc) if loc else "source"
                source_texts.append(
                    f"[{chunk.material.original_filename} ({loc_str})]: {chunk.text}"
                )

    tutor = Tutor(_orchestrator)
    answer, _, evidence_type = await tutor.answer(
        question=ask.question,
        course_id=str(course_id) if course_id else None,
        lesson_id=str(ask.lesson_id) if ask.lesson_id else None,
        sources=sources,
        user_id=str(current_user.id),
        conversation_history=conversation_history,
    )

    # If we found source chunks but evidence type isn't "source", upgrade it.
    if sources and evidence_type == "external":
        evidence_type = "source"

    return TutorAnswer(
        answer=answer,
        sources=[
            SourceReference(
                document_id=s.document_id,
                document_title=s.document_title,
                section=s.section,
                page=s.page,
                slide=s.slide,
            )
            for s in sources
        ],
        evidence_type=evidence_type,
    )
