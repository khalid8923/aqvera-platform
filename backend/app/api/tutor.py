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
from typing import Optional

from pydantic import BaseModel

from app.core.deps import get_db_session, get_current_user
from app.models.course import User
from app.models.chat import Conversation
from app.models.message import Message as DBMessage
from app.schemas.chat import MessageRead, SourceReference as SchemaSourceReference
from app.services import chat as chat_service
from ai import Message as AIMessage, TaskType
from ai.tutoring import Tutor, SourceReference as TutorSourceReference, TutorUnavailableError
from app.services.ai_runtime import get_runtime

# Load .env so os.getenv sees values defined there (local development).
load_dotenv()

router = APIRouter(prefix="/ai", tags=["ai"])


def _runtime():
    """Return the centralized, provider-aware AI runtime.

    The runtime builds the provider registry from the credentials present in
    ``backend/.env`` (Gemini, Groq, OpenRouter free models, Cloudflare when
    credentials are present). It enforces the zero-cost policy and returns
    ``configured: false`` when no live chat provider is available, so the
    frontend never presents a mock response as real AI.
    """
    return get_runtime()


def ai_configured() -> bool:
    """Return True when at least one live AI provider is configured for chat."""
    return _runtime().configured


def primary_provider() -> Optional[str]:
    """Return the id of the primary chat provider, or None."""
    return _runtime().primary_provider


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
    mode: str = "explain"


# ---------------------------------------------------------------------------
# Endpoint
# ---------------------------------------------------------------------------


@router.post("/tutor/ask", response_model=MessageRead)
async def tutor_ask(
    ask: TutorAsk,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    """Answer a student question via the AI tutor.

    Uses a live provider when one is configured; otherwise returns an honest
    unavailable response so the frontend never presents mock output as real AI.

    The assistant message is persisted exactly once by this endpoint. The
    client must not save a second copy.

    When a course is specified, searches the user's uploaded materials for
    relevant chunks and grounds the answer in those sources (RAG).
    """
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

    # Reject generation when no live provider is configured.
    if not _runtime().configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No live AI provider is configured. Messages are saved but answers cannot be generated yet.",
        )

    # Load conversation history so the tutor remembers previous turns.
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

    # Gather source-grounded chunks via authorized hybrid retrieval (RAG).
    sources: list[TutorSourceReference] = []
    if course_id is not None:
        from app.services import retrieval

        result = await retrieval.retrieve_chunks(
            db=db,
            user_id=current_user.id,
            course_id=course_id,
            query=ask.question,
            top_k=5,
        )
        for rc in result.chunks:
            chunk = rc.chunk
            sources.append(
                TutorSourceReference(
                    document_id=str(chunk.material_id),
                    document_title=chunk.material.original_filename,
                    section=chunk.section,
                    page=chunk.page,
                )
            )

    # Build authorized student context for the tutor.
    from app.services.student_context import build_student_context

    course_id_for_context = ask.course_id or conversation.course_id
    student_context_obj = build_student_context(
        db=db,
        user=current_user,
        course_id=course_id_for_context,
    )

    # Convert StudentContext to prompt block.
    student_context_block = student_context_obj.prompt_block() if student_context_obj else ""

    tutor = Tutor(_runtime().orchestrator)
    answer, used_sources, evidence_type = await tutor.answer(
        question=ask.question,
        course_id=str(course_id) if course_id else None,
        lesson_id=str(ask.lesson_id) if ask.lesson_id else None,
        sources=sources,
        user_id=str(current_user.id),
        conversation_history=conversation_history,
        student_context=student_context_block,
        mode=ask.mode,
    )

    # If we found source chunks but evidence type isn't "source", upgrade it.
    if used_sources and evidence_type == "external":
        evidence_type = "source"

    # Persist the assistant message exactly once, with provider/model metadata.
    last = tutor.last_response
    assistant_message = chat_service.create_message(
        db,
        ask.conversation_id,
        "assistant",
        answer,
        sources=[
            {
                "document_id": s.document_id,
                "document_title": s.document_title,
                "section": s.section,
                "page": s.page,
                "slide": s.slide,
            }
            for s in used_sources
        ],
        evidence_type=evidence_type,
        provider=last.provider if last else None,
        model=last.model if last else None,
    )

    return assistant_message
