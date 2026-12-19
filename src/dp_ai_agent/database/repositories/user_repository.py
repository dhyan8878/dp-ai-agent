
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from dp_ai_agent.database.models import User


def create_user(
    db: Session,
    email: str,
    hashed_password: str,
    display_name: str | None = None,
) -> User:
    """Create a new user."""

    user = User(
        email=email,
        hashed_password=hashed_password,
        display_name=display_name,
    )

    db.add(user)
    db.flush()

    return user


def get_user_by_id(
    db: Session,
    user_id: UUID,
) -> User | None:
    """Retrieve a user by their UUID."""

    return db.get(User, user_id)


def get_user_by_email(
    db: Session,
    email: str,
) -> User | None:
    """Retrieve a user by email."""

    statement = select(User).where(User.email == email)

    return db.scalar(statement)
