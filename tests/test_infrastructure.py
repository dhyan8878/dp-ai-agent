from sqlalchemy import inspect, text


def test_test_database_connection(test_engine):

    inspector = inspect(test_engine)

    tables = inspector.get_table_names()

    assert "users" in tables
    assert "conversations" in tables
    assert "messages" in tables

    print("Test database tables verified:", tables)


def test_database_session(db_session):

    result = db_session.execute(
        text("SELECT current_database()")
    ).scalar_one()

    assert result == "dp_ai_agent_test"

    print("Connected to:", result)


def test_test_user_creation(test_user):

    assert test_user.email == "testuser@example.com"
    assert test_user.is_active is True

    print("Test user created:", test_user.id)