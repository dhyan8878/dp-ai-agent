
import uuid

from dp_ai_agent.database.connection import SessionLocal
from dp_ai_agent.database.repositories.user_repository import create_user
from dp_ai_agent.database.repositories.conversation_repository import (
    create_conversation,
    get_conversation,
    get_user_conversations,
    delete_conversation,
)


def main():
    db = SessionLocal()

    try:
        # Create a temporary user
        user = create_user(
            db=db,
            email=f"conversation_{uuid.uuid4().hex[:8]}@example.com",
            hashed_password="demo_hash",
            display_name="Conversation Test User",
        )

        # Create two conversations
        conversation1 = create_conversation(
            db,
            user.id,
            "DGFT Export Procedures",
        )

        conversation2 = create_conversation(
            db,
            user.id,
            "IEC Registration",
        )

        print("Created conversation:", conversation1.id)
        print("Created conversation:", conversation2.id)

        # Retrieve one conversation with ownership check
        result = get_conversation(
            db,
            conversation1.id,
            user.id,
        )

        print("Retrieved conversation:", result.title)

        # Verify ownership protection
        wrong_user_id = uuid.uuid4()

        unauthorized = get_conversation(
            db,
            conversation1.id,
            wrong_user_id,
        )

        print("Wrong user access:", unauthorized)

        # List user's conversations
        conversations = get_user_conversations(
            db,
            user.id,
        )

        print("Total conversations:", len(conversations))

        # Delete one conversation
        deleted = delete_conversation(
            db,
            conversation1.id,
            user.id,
        )

        print("Conversation deleted:", deleted)

        # Roll back all test changes
        db.rollback()
        print("Test completed. Changes rolled back.")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    main()
