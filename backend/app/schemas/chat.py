from pydantic import BaseModel
from typing import Any, Optional, List
from datetime import datetime


class ConversationBase(BaseModel):
    title: str
    course_id: Optional[int] = None


class ConversationCreate(ConversationBase):
    pass


class ConversationUpdate(BaseModel):
    title: str


class ConversationRead(ConversationBase):
    id: int
    owner_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class MessageBase(BaseModel):
    role: str
    content: str


class MessageRead(MessageBase):
    id: int
    conversation_id: int
    sources: Optional[List[SourceReference]] = None
    attachments: Optional[List[dict[str, Any]]] = None
    evidence_type: Optional[str] = None
    provider: Optional[str] = None
    model: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class MessageCreate(BaseModel):
    role: str = "user"
    content: str
    attachments: Optional[List[dict[str, Any]]] = None


class MessageUpdate(BaseModel):
    content: str


class SourceReference(BaseModel):
    document_id: str
    document_title: str
    section: Optional[str] = None
    page: Optional[int] = None
    slide: Optional[int] = None


class ConversationWithMessages(ConversationRead):
    messages: List[MessageRead] = []

    class Config:
        from_attributes = True


class AIStatus(BaseModel):
    configured: bool
    provider: Optional[str] = None
    message: Optional[str] = None
