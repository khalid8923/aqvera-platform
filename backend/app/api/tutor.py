"""AI tutor endpoints: source-grounded Q&A via the ai/ orchestration layer.

Builds the provider registry from credentials discovered by CredentialManager.
When at least one live provider (OpenAI-compatible, Anthropic, etc.) is
configured, it is used for generation. Otherwise MockProvider is used for
offline/contract testing only, and the ai-status endpoint reports
``configured: false`` so the frontend never presents mock responses as real AI.
"""

from __future__ import annotations

from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Optional

from pydantic import BaseModel

from app.core.deps import get_db_session, get_current_user
from app.models.course import User
from app.models.chat import Conversation
from app.models.message import Message as DBMessage
from app.schemas.chat import MessageRead
from app.services import chat as chat_service
from ai import Message as AIMessage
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


class TutorAsk(BaseModel):
    conversation_id: int
    question: str = ""
    course_id: int | None = None
    lesson_id: int | None = None
    mode: str = "explain"
    material_ids: list[int] = []


class TutorRegenerate(BaseModel):
    conversation_id: int
    message_id: int
    course_id: int | None = None
    lesson_id: int | None = None
    mode: str = "explain"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _get_conversation(db: Session, conversation_id: int, user_id: int) -> Conversation:
    conversation = (
        db.query(Conversation)
        .filter(
            Conversation.id == conversation_id,
            Conversation.owner_id == user_id,
        )
        .first()
    )
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation


def _history_before(
    db: Session,
    conversation_id: int,
    *,
    before_id: Optional[int] = None,
    drop_trailing_question: Optional[str] = None,
) -> list[DBMessage]:
    query = db.query(DBMessage).filter(DBMessage.conversation_id == conversation_id)
    if before_id is not None:
        query = query.filter(DBMessage.id < before_id)
    messages = query.order_by(DBMessage.id.asc()).all()
    if (
        drop_trailing_question is not None
        and messages
        and messages[-1].role == "user"
        and messages[-1].content.strip() == drop_trailing_question.strip()
    ):
        messages = messages[:-1]
    return messages


def _to_ai_history(messages: list[DBMessage]) -> list[AIMessage]:
    return [AIMessage(role=m.role, content=m.content) for m in messages]


async def _retrieve_tutor_sources(
    db: Session,
    *,
    user_id: int,
    course_id: Optional[int],
    question: str,
    material_ids: Optional[list[int]] = None,
) -> list[TutorSourceReference]:
    if course_id is None and not material_ids:
        return []
    from app.services import retrieval

    result = await retrieval.retrieve_chunks(
        db=db,
        user_id=user_id,
        course_id=course_id,
        query=question,
        top_k=5,
        material_ids=material_ids,
    )
    sources: list[TutorSourceReference] = []
    for rc in result.chunks:
        chunk = rc.chunk
        sources.append(
            TutorSourceReference(
                document_id=str(chunk.material_id),
                document_title=chunk.material.original_filename,
                section=chunk.section,
                page=chunk.page,
                excerpt=(chunk.text or "")[:1200],
            )
        )
    return sources


def _student_context(db: Session, user: User, course_id: Optional[int]) -> str:
    from app.services.student_context import build_student_context

    context = build_student_context(db=db, user=user, course_id=course_id)
    return context.prompt_block() if context else ""


async def _generate_answer(
    db: Session,
    *,
    user: User,
    question: str,
    course_id: Optional[int],
    lesson_id: Optional[int],
    mode: str,
    history: list[DBMessage],
    material_ids: Optional[list[int]] = None,
) -> tuple[str, list[TutorSourceReference], str, object]:
    sources = await _retrieve_tutor_sources(
        db,
        user_id=user.id,
        course_id=course_id,
        question=question,
        material_ids=material_ids,
    )
    tutor = Tutor(_runtime().orchestrator)
    try:
        answer, used_sources, evidence_type = await tutor.answer(
            question=question,
            course_id=str(course_id) if course_id else None,
            lesson_id=str(lesson_id) if lesson_id else None,
            sources=sources,
            user_id=str(user.id),
            conversation_history=_to_ai_history(history),
            student_context=_student_context(db, user, course_id),
            mode=mode,
        )
    except TutorUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc

    if used_sources and evidence_type == "external":
        evidence_type = "source"
    return answer, used_sources, evidence_type, tutor.last_response


def _sources_payload(sources: list[TutorSourceReference]) -> list[dict]:
    return [
        {
            "document_id": s.document_id,
            "document_title": s.document_title,
            "section": s.section,
            "page": s.page,
            "slide": s.slide,
        }
        for s in sources
    ]


# ---------------------------------------------------------------------------
# Endpoints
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

    The assistant message is persisted exactly once by this endpoint. The user
    message is persisted by the conversations endpoint, never here.
    """
    conversation = _get_conversation(db, ask.conversation_id, current_user.id)
    question = ask.question.strip()
    if not question and not ask.material_ids:
        raise HTTPException(
            status_code=422, detail="A question or an attached material is required"
        )
    if not question:
        question = "Please explain the key points of the attached material."

    course_id = ask.course_id or conversation.course_id

    if not _runtime().configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No live AI provider is configured. Messages are saved but answers cannot be generated yet.",
        )

    history = _history_before(
        db,
        ask.conversation_id,
        drop_trailing_question=ask.question,
    )

    answer, used_sources, evidence_type, last = await _generate_answer(
        db,
        user=current_user,
        question=question,
        course_id=course_id,
        lesson_id=ask.lesson_id,
        mode=ask.mode,
        history=history,
        material_ids=ask.material_ids,
    )

    return chat_service.create_message(
        db,
        ask.conversation_id,
        "assistant",
        answer,
        sources=_sources_payload(used_sources),
        evidence_type=evidence_type,
        provider=last.provider if last else None,
        model=last.model if last else None,
    )


@router.post("/tutor/regenerate", response_model=MessageRead)
async def tutor_regenerate(
    ask: TutorRegenerate,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    """Regenerate an existing assistant message in place.

    The original assistant answer is replaced (not duplicated), and any later
    turns are removed so the conversation cannot contain a stale branch.
    """
    conversation = _get_conversation(db, ask.conversation_id, current_user.id)
    message = chat_service.get_message(
        db, ask.conversation_id, ask.message_id, current_user.id
    )
    if not message or message.role != "assistant":
        raise HTTPException(status_code=404, detail="Assistant message not found")

    previous_user = (
        db.query(DBMessage)
        .filter(
            DBMessage.conversation_id == ask.conversation_id,
            DBMessage.role == "user",
            DBMessage.id < message.id,
        )
        .order_by(DBMessage.id.desc())
        .first()
    )
    if not previous_user:
        raise HTTPException(
            status_code=422, detail="No preceding user message to regenerate from"
        )

    if not _runtime().configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No live AI provider is configured. Answers cannot be regenerated yet.",
        )

    history = _history_before(
        db, ask.conversation_id, before_id=previous_user.id
    )
    material_ids = [
        int(att["material_id"])
        for att in (previous_user.attachments or [])
        if isinstance(att, dict) and att.get("material_id") is not None
    ]
    course_id = ask.course_id or conversation.course_id

    answer, used_sources, evidence_type, last = await _generate_answer(
        db,
        user=current_user,
        question=previous_user.content,
        course_id=course_id,
        lesson_id=ask.lesson_id,
        mode=ask.mode,
        history=history,
        material_ids=material_ids or None,
    )

    # Only truncate after generation succeeds, so a provider failure leaves the
    # existing conversation intact.
    chat_service.delete_messages_after(
        db, ask.conversation_id, message.id, current_user.id
    )
    updated = chat_service.update_assistant_message(
        db,
        ask.conversation_id,
        message.id,
        current_user.id,
        content=answer,
        sources=_sources_payload(used_sources),
        evidence_type=evidence_type,
        provider=last.provider if last else None,
        model=last.model if last else None,
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Assistant message not found")
    return updated
