from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from app.core.deps import get_db_session, get_current_user
from app.models.chat import Conversation
from app.models.message import Message
from app.models.course import User
from app.schemas.chat import (
    ConversationCreate,
    ConversationUpdate,
    ConversationRead,
    ConversationWithMessages,
    MessageRead,
    MessageCreate,
    MessageUpdate,
    AIStatus,
)
from app.services import chat as chat_service
from app.services import course as course_service
from app.core.config import settings
from app.api.tutor import ai_configured, primary_provider

router = APIRouter(prefix="/conversations", tags=["conversations"])


@router.get("/ai-status", response_model=AIStatus)
def ai_status():
    """Return whether a real AI provider is configured.

    AQVERA does not depend on a single commercial AI API. When no provider key
    is configured, assistant generation is unavailable and the frontend must
    not present MockProvider responses as real AI. This endpoint never
    fabricates AI responses.
    """
    configured = ai_configured()
    return AIStatus(
        configured=configured,
        provider=primary_provider() if configured else None,
        message=(
            "AI provider is configured. Assistant responses are available."
            if configured
            else (
                "No AI provider is configured. Select and configure a provider "
                "(OpenAI-compatible, Anthropic, etc.) before assistant "
                "responses can be generated."
            )
        ),
    )


@router.post("", response_model=ConversationRead, status_code=status.HTTP_201_CREATED)
def create_conversation(
    conv_in: ConversationCreate,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    # Validate optional course context. A student may discuss a course they
    # own or a published course they can legitimately view; private courses of
    # other users remain inaccessible.
    if conv_in.course_id is not None:
        course = course_service.get_course_for_student(
            db, conv_in.course_id, current_user.id
        )
        if not course:
            raise HTTPException(status_code=404, detail="Course not found")
    return chat_service.create_conversation(db, conv_in, current_user.id)


@router.get("", response_model=List[ConversationRead])
def list_conversations(
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
    course_id: Optional[int] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
):
    return chat_service.get_conversations(
        db, current_user.id, course_id=course_id, skip=skip, limit=limit
    )


@router.get("/{conversation_id}", response_model=ConversationWithMessages)
def get_conversation(
    conversation_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    conversation = chat_service.get_conversation(db, conversation_id, current_user.id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation


@router.post(
    "/{conversation_id}/messages",
    response_model=MessageRead,
    status_code=status.HTTP_201_CREATED,
)
def send_message(
    conversation_id: int,
    message_in: MessageCreate,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    conversation = chat_service.get_conversation(db, conversation_id, current_user.id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")

    if message_in.role != "user":
        raise HTTPException(status_code=422, detail="Only user messages can be created here")
    if not message_in.content.strip() and not message_in.attachments:
        raise HTTPException(status_code=422, detail="Message content or an attachment is required")

    user_message = chat_service.create_message(
        db,
        conversation_id,
        "user",
        message_in.content,
        attachments=message_in.attachments,
    )
    return user_message


@router.get("/{conversation_id}/messages", response_model=List[MessageRead])
def list_messages(
    conversation_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
    skip: int = Query(0, ge=0),
    limit: int = Query(200, ge=1, le=1000),
):
    conversation = chat_service.get_conversation(db, conversation_id, current_user.id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return chat_service.get_messages(db, conversation_id, skip=skip, limit=limit)


@router.patch("/{conversation_id}/messages/{message_id}", response_model=MessageRead)
def edit_message(
    conversation_id: int,
    message_id: int,
    message_in: MessageUpdate,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    updated = chat_service.update_message(
        db, conversation_id, message_id, current_user.id, message_in.content
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Message not found")
    return updated


@router.delete(
    "/{conversation_id}/messages/{message_id}/following",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_following_messages(
    conversation_id: int,
    message_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    success = chat_service.delete_messages_after(
        db, conversation_id, message_id, current_user.id
    )
    if not success:
        raise HTTPException(status_code=404, detail="Message not found")
    return None


@router.patch("/{conversation_id}", response_model=ConversationRead)
def update_conversation(
    conversation_id: int,
    conv_in: Optional[ConversationUpdate] = None,
    title: Optional[str] = Query(None),
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    conversation = chat_service.get_conversation(db, conversation_id, current_user.id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    new_title = (conv_in.title if conv_in else title) or ""
    new_title = new_title.strip()
    if not new_title:
        raise HTTPException(status_code=422, detail="Conversation title is required")
    return chat_service.update_conversation_title(db, conversation, new_title)


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(
    conversation_id: int,
    db: Session = Depends(get_db_session),
    current_user: User = Depends(get_current_user),
):
    success = chat_service.delete_conversation(db, conversation_id, current_user.id)
    if not success:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return None
