
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from dp_ai_agent.database.models import Conversation


def create_conversation(
    db: Session,
    user_id: UUID,
    title: str = "New conversation",
) -> Conversation:
    """Create a conversation for a user."""

    conversation = Conversation(
        user_id=user_id,
        title=title,
    )

    db.add(conversation)
    db.flush()

    return conversation


def get_conversation(
    db: Session,
    conversation_id: UUID,
    user_id: UUID,
) -> Conversation | None:
    """Retrieve a conversation owned by a specific user."""

    statement = select(Conversation).where(
        Conversation.id == conversation_id,
        Conversation.user_id == user_id,
    )

    return db.scalar(statement)


def get_user_conversations(
    db: Session,
    user_id: UUID,
) -> list[Conversation]:
    """Retrieve all conversations belonging to a user."""

    statement = (
        select(Conversation)
        .where(Conversation.user_id == user_id)
        .order_by(Conversation.last_activity_at.desc())
    )

    return list(db.scalars(statement).all())


def delete_conversation(
    db: Session,
    conversation_id: UUID,
    user_id: UUID,
) -> bool:
    """Delete a conversation owned by a specific user."""

    conversation = get_conversation(
        db,
        conversation_id,
        user_id,
    )

    if conversation is None:
        return False

    db.delete(conversation)
    db.flush()

    return True
