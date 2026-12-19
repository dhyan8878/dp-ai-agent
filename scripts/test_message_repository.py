
import uuid

from dp_ai_agent.database.connection import SessionLocal
from dp_ai_agent.database.repositories.user_repository import create_user
from dp_ai_agent.database.repositories.conversation_repository import (
    create_conversation,
)
from dp_ai_agent.database.repositories.message_repository import (
    create_message,
    get_message,
    get_conversation_messages,
    get_latest_messages,
    delete_message,
)


def main():
    db = SessionLocal()

    try:
        # Create test user
        user = create_user(
            db,
            email=f"message_{uuid.uuid4().hex[:8]}@example.com",
            hashed_password="demo_hash",
            display_name="Message Test User",
        )

        # Create conversation
        conversation = create_conversation(
            db,
            user.id,
            "DGFT Export Guide",
        )

        # Create messages
        message1 = create_message(
            db,
            conversation.id,
            "user",
            "What is an Importer Exporter Code (IEC)?",
        )

        message2 = create_message(
            db,
            conversation.id,
            "assistant",
            "IEC is a key identification number required for export and import.",
            metadata={"source": "HOW-TO-EXPORT.pdf", "page": 12},
        )

        message3 = create_message(
            db,
            conversation.id,
            "user",
            "How can I obtain IEC?",
        )

        print("Messages created:", 3)

        # Retrieve one message
        result = get_message(
            db,
            message2.id,
            conversation.id,
        )

        print("Retrieved message:", result.role)
        print("Message metadata:", result.message_metadata)

        # Retrieve all messages
        messages = get_conversation_messages(
            db,
            conversation.id,
        )

        print("Total messages:", len(messages))

        for message in messages:
            print(f"{message.role}: {message.content}")

        # Retrieve latest two messages
        latest = get_latest_messages(
            db,
            conversation.id,
            limit=2,
        )

        print("Latest messages:", len(latest))

        for message in latest:
            print(f"{message.role}: {message.content}")

        # Delete one message
        deleted = delete_message(
            db,
            message3.id,
            conversation.id,
        )

        print("Message deleted:", deleted)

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
