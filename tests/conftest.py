
import os
from pathlib import Path

import pytest
from dotenv import load_dotenv
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from dp_ai_agent.app import app
from dp_ai_agent.database.base import Base
from dp_ai_agent.database.connection import get_db
from dp_ai_agent.database import models  # Ensure models are registered
from dp_ai_agent.auth.security import hash_password, create_access_token
from dp_ai_agent.database.repositories.user_repository import create_user


# Load project environment variables
PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")

if not TEST_DATABASE_URL:
    raise RuntimeError("TEST_DATABASE_URL is missing from .env")

# Safety check: never allow tests to connect to the development database.
from sqlalchemy.engine import make_url

test_url = make_url(TEST_DATABASE_URL)

if test_url.database != "dp_ai_agent_test":
    raise RuntimeError(
        "Tests must use the dp_ai_agent_test database."
    )


@pytest.fixture(scope="session")
def test_engine():

    engine = create_engine(
        TEST_DATABASE_URL,
        pool_pre_ping=True,
    )

    # Create test tables using existing SQLAlchemy models.
    Base.metadata.create_all(bind=engine)

    yield engine

    # Remove test tables after the test session.
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture
def db_session(test_engine):

    connection = test_engine.connect()
    transaction = connection.begin()

    session = Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
    )

    try:
        yield session
    finally:
        session.close()

        # Roll back everything performed by this test,
        # including commits made by application services.
        transaction.rollback()
        connection.close()


@pytest.fixture
def client(db_session):

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    # Avoid starting the application lifespan during API tests.
    test_client = TestClient(app)

    try:
        yield test_client
    finally:
        test_client.close()
        app.dependency_overrides.pop(get_db, None)

@pytest.fixture
def test_user(db_session):

    user = create_user(
        db=db_session,
        email="testuser@example.com",
        hashed_password=hash_password("TestUser@123"),
        display_name="Test User",
    )

    db_session.flush()

    return user


@pytest.fixture
def auth_headers(test_user):

    token = create_access_token(test_user.id)

    return {
        "Authorization": f"Bearer {token}"
    }


@pytest.fixture
def second_user(db_session):

    user = create_user(
        db=db_session,
        email="testuser2@example.com",
        hashed_password=hash_password("TestUser2@123"),
        display_name="Test User 2",
    )

    db_session.flush()

    return user


@pytest.fixture
def second_auth_headers(second_user):

    token = create_access_token(second_user.id)

    return {
        "Authorization": f"Bearer {token}"
    }
