
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from dp_ai_agent.database.models import Message


VALID_ROLES = {"user", "assistant", "system"}


def create_message(
    db: Session,
    conversation_id: UUID,
    role: str,
    content: str,
    metadata: dict | None = None,
) -> Message:
    """Create a message in a conversation."""

    if role not in VALID_ROLES:
        raise ValueError(f"Invalid message role: {role}")

    message = Message(
        conversation_id=conversation_id,
        role=role,
        content=content,
        message_metadata=metadata,
    )

    db.add(message)
    db.flush()

    return message


def get_message(
    db: Session,
    message_id: UUID,
    conversation_id: UUID,
) -> Message | None:
    """Retrieve a message within a specific conversation."""

    statement = select(Message).where(
        Message.id == message_id,
        Message.conversation_id == conversation_id,
    )

    return db.scalar(statement)


def get_conversation_messages(
    db: Session,
    conversation_id: UUID,
) -> list[Message]:
    """Retrieve all messages in chronological order."""

    statement = (
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.sequence_number.asc())
    )

    return list(db.scalars(statement).all())


def get_latest_messages(
    db: Session,
    conversation_id: UUID,
    limit: int = 20,
) -> list[Message]:
    """Retrieve the latest N messages in chronological order."""

    if limit <= 0:
        raise ValueError("limit must be greater than zero")

    statement = (
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.sequence_number.desc())
        .limit(limit)
    )

    messages = list(db.scalars(statement).all())

    return list(reversed(messages))


def delete_message(
    db: Session,
    message_id: UUID,
    conversation_id: UUID,
) -> bool:
    """Delete a message belonging to a specific conversation."""

    message = get_message(
        db,
        message_id,
        conversation_id,
    )

    if message is None:
        return False

    db.delete(message)
    db.flush()

    return True
