
from sqlalchemy import text
from dp_ai_agent.database.connection import engine


def check_database():

    try:
        with engine.connect() as connection:

            result = connection.execute(
                text("""
                    SELECT
                        current_database(),
                        current_user,
                        version()
                """)
            )

            database, user, version = result.fetchone()

            print("PostgreSQL connection successful!")
            print(f"Database: {database}")
            print(f"User: {user}")
            print(f"Version: {version}")

    except Exception:
        print("PostgreSQL connection failed.")
        raise

    finally:
        engine.dispose()


if __name__ == "__main__":
    check_database()
