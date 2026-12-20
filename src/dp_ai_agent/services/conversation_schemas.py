
from uuid import UUID
from datetime import datetime

from pydantic import BaseModel, ConfigDict,  Field
from typing import Any

class ConversationResponse(BaseModel):
    id: UUID
    title: str
    created_at: datetime
    updated_at: datetime
    last_activity_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DeleteConversationResponse(BaseModel):
    message: str


class ConversationMessage(BaseModel):
    role: str
    content: str
    sources: list[dict[str, Any]] = Field(default_factory=list)
    is_relevant: bool | None = None
    retry_count: int | None = None

class ConversationHistoryResponse(BaseModel):
    conversation_id: UUID
    messages: list[ConversationMessage]