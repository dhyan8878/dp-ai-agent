
import uuid

from dp_ai_agent.database.connection import SessionLocal
from dp_ai_agent.database.repositories.user_repository import (
    create_user,
    get_user_by_email,
    get_user_by_id,
)


def main():
    db = SessionLocal()

    try:
        email = f"test_{uuid.uuid4().hex[:8]}@example.com"

        # Create user
        user = create_user(
            db=db,
            email=email,
            hashed_password="demo_hash",
            display_name="Test User",
        )

        print("Created user:", user.id)

        # Retrieve by ID
        user_by_id = get_user_by_id(db, user.id)
        print("Retrieved by ID:", user_by_id.email)

        # Retrieve by email
        user_by_email = get_user_by_email(db, email)
        print("Retrieved by email:", user_by_email.display_name)

        # Roll back so this test does not leave a database record
        db.rollback()
        print("Test completed. Changes rolled back.")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    main()
