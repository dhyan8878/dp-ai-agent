
import pytest

from dp_ai_agent.auth.service import (
    register_user,
    authenticate_user,
)


def test_register_user_success(db_session):
    user = register_user(
        db=db_session,
        email="  NEWUSER@EXAMPLE.COM  ",
        password="SecurePass@123",
        display_name="New User",
    )

    assert user.email == "newuser@example.com"
    assert user.display_name == "New User"
    assert user.is_active is True
    assert user.hashed_password != "SecurePass@123"


def test_register_user_duplicate_email(db_session, test_user):
    with pytest.raises(ValueError, match="Email is already registered"):
        register_user(
            db=db_session,
            email=test_user.email,
            password="AnotherPass@123",
        )


def test_register_user_short_password(db_session):
    with pytest.raises(
        ValueError,
        match="Password must contain at least 8 characters",
    ):
        register_user(
            db=db_session,
            email="short@example.com",
            password="1234567",
        )


def test_register_user_long_password(db_session):
    # 1025 ASCII bytes
    password = "A" * 1025

    with pytest.raises(ValueError, match="Password is too long"):
        register_user(
            db=db_session,
            email="long@example.com",
            password=password,
        )


def test_authenticate_user_success(db_session, test_user):
    user = authenticate_user(
        db=db_session,
        email="  TESTUSER@EXAMPLE.COM ",
        password="TestUser@123",
    )

    assert user is not None
    assert user.id == test_user.id


def test_authenticate_user_wrong_password(db_session, test_user):
    user = authenticate_user(
        db=db_session,
        email=test_user.email,
        password="WrongPassword@123",
    )

    assert user is None


def test_authenticate_user_unknown_email(db_session):
    user = authenticate_user(
        db=db_session,
        email="unknown@example.com",
        password="SecurePass@123",
    )

    assert user is None


def test_authenticate_inactive_user(db_session, test_user):
    test_user.is_active = False
    db_session.flush()

    user = authenticate_user(
        db=db_session,
        email=test_user.email,
        password="TestUser@123",
    )

    assert user is None
