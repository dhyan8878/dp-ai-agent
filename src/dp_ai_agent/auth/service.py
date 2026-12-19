
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from dp_ai_agent.database.models import User
from dp_ai_agent.database.repositories.user_repository import (
    create_user,
    get_user_by_email,
)
from dp_ai_agent.auth.security import (
    hash_password,
    verify_password,
)


def register_user(
    db: Session,
    email: str,
    password: str,
    display_name: str | None = None,
) -> User:
    """Register a new user."""

    email = email.strip().lower()

    if len(password) < 8:
        raise ValueError("Password must contain at least 8 characters.")

    if len(password.encode("utf-8")) > 1024:
        raise ValueError("Password is too long.")

    try:
        existing_user = get_user_by_email(db, email)

        if existing_user:
            raise ValueError("Email is already registered.")

        user = create_user(
            db=db,
            email=email,
            hashed_password=hash_password(password),
            display_name=display_name,
        )

        db.commit()
        db.refresh(user)

        return user

    except IntegrityError as exc:
        db.rollback()
        raise ValueError("Email is already registered.") from exc

    except Exception:
        db.rollback()
        raise


def authenticate_user(
    db: Session,
    email: str,
    password: str,
) -> User | None:
    """Authenticate a user using email and password."""

    email = email.strip().lower()

    user = get_user_by_email(db, email)

    if user is None:
        return None

    if not user.is_active:
        return None

    if not verify_password(password, user.hashed_password):
        return None

    return user
