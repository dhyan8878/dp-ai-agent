
from uuid import UUID

from sqlalchemy.orm import Session
from sqlalchemy import func

from dp_ai_agent.database.models import Conversation
from dp_ai_agent.database.repositories.user_repository import (
    get_user_by_id,
)
from dp_ai_agent.database.repositories.conversation_repository import (
    create_conversation,
    get_conversation,
    get_user_conversations,
    delete_conversation,
)
from dp_ai_agent.database.repositories.message_repository import (
    create_message,
    get_latest_messages,
)
from typing import Any


class ConversationService:
    """Coordinates conversation and message database operations."""

    def __init__(self, db: Session):
        self.db = db

    def create_conversation(
        self,
        user_id: UUID,
        title: str = "New conversation",
    ) -> Conversation:
        """Create a conversation for an existing user."""

        try:
            user = get_user_by_id(self.db, user_id)

            if user is None:
                raise ValueError("User does not exist.")

            conversation = create_conversation(
                db=self.db,
                user_id=user_id,
                title=title,
            )

            self.db.commit()
            self.db.refresh(conversation)

            return conversation

        except Exception:
            self.db.rollback()
            raise

    def get_conversation(
        self,
        conversation_id: UUID,
        user_id: UUID,
    ) -> Conversation | None:
        """Retrieve a conversation after checking ownership."""

        return get_conversation(
            db=self.db,
            conversation_id=conversation_id,
            user_id=user_id,
        )

    def get_history(
        self,
        conversation_id: UUID,
        user_id: UUID,
        limit: int = 20,
    ) -> list[dict[str, Any]]:
        """Retrieve the latest conversation messages with saved metadata."""

        conversation = self.get_conversation(
            conversation_id,
            user_id,
        )

        if conversation is None:
            raise ValueError("Conversation not found.")

        messages = get_latest_messages(
            db=self.db,
            conversation_id=conversation_id,
            limit=limit,
        )

        history = []

        for message in messages:
            metadata = message.message_metadata or {}

            history.append({
                "role": message.role,
                "content": message.content,
                "sources": metadata.get("sources", []),
                "is_relevant": metadata.get("is_relevant"),
                "retry_count": metadata.get("retry_count"),
            })

        return history
    def save_exchange(
        self,
        conversation_id: UUID,
        user_id: UUID,
        question: str,
        answer: str,
        assistant_metadata: dict | None = None,
    ) -> None:
        """Save a user question and assistant answer atomically."""

        try:
            conversation = self.get_conversation(
                conversation_id,
                user_id,
            )

            if conversation is None:
                raise ValueError("Conversation not found.")

            create_message(
                db=self.db,
                conversation_id=conversation_id,
                role="user",
                content=question,
            )

            create_message(
                db=self.db,
                conversation_id=conversation_id,
                role="assistant",
                content=answer,
                metadata=assistant_metadata,
            )

            conversation.last_activity_at = func.now()

            self.db.commit()

        except Exception:
            self.db.rollback()
            raise

    def list_conversations(
        self,
        user_id: UUID,
    ) -> list[Conversation]:
        """List conversations belonging to a user."""

        return get_user_conversations(
            db=self.db,
            user_id=user_id,
        )

    def delete_conversation(
        self,
        conversation_id: UUID,
        user_id: UUID,
    ) -> bool:
        """Delete a conversation and its messages."""

        try:
            deleted = delete_conversation(
                db=self.db,
                conversation_id=conversation_id,
                user_id=user_id,
            )

            if deleted:
                self.db.commit()
            else:
                self.db.rollback()

            return deleted

        except Exception:
            self.db.rollback()
            raise
