
import uuid

from sqlalchemy import select, func

from dp_ai_agent.database.connection import SessionLocal
from dp_ai_agent.database.models import Message
from dp_ai_agent.database.repositories.user_repository import create_user
from dp_ai_agent.services.conversation_service import ConversationService


def main():
    db = SessionLocal()
    service = ConversationService(db)

    try:
        # 1. Create a test user
        user = create_user(
            db=db,
            email=f"service_{uuid.uuid4().hex[:8]}@example.com",
            hashed_password="demo_hash",
            display_name="Service Test User",
        )

        db.flush()

        print("User created:", user.id)

        # 2. Create a conversation
        conversation = service.create_conversation(
            user_id=user.id,
            title="DGFT Export Guide",
        )

        print("Conversation created:", conversation.id)

        # 3. Save a question-answer exchange
        service.save_exchange(
            conversation_id=conversation.id,
            user_id=user.id,
            question="What is an Importer Exporter Code (IEC)?",
            answer="IEC is a key identification number required for import and export.",
            assistant_metadata={
                "source": "HOW-TO-EXPORT.pdf",
                "page": 12,
            },
        )

        print("Question and answer saved.")

        # 4. Retrieve conversation history
        history = service.get_history(
            conversation_id=conversation.id,
            user_id=user.id,
        )

        print("Conversation history:")

        for message in history:
            print(f"{message['role']}: {message['content']}")

        # 5. Verify ownership protection
        unauthorized_history = None

        try:
            unauthorized_history = service.get_history(
                conversation_id=conversation.id,
                user_id=uuid.uuid4(),
            )
        except ValueError:
            print("Unauthorized access: blocked")

        assert unauthorized_history is None

        # 6. List user's conversations
        conversations = service.list_conversations(user.id)

        print("User conversation count:", len(conversations))

        # 7. Delete conversation
        deleted = service.delete_conversation(
            conversation_id=conversation.id,
            user_id=user.id,
        )

        print("Conversation deleted:", deleted)

        # 8. Verify cascading message deletion
        remaining_messages = db.scalar(
            select(func.count())
            .select_from(Message)
            .where(Message.conversation_id == conversation.id)
        )

        print("Remaining messages:", remaining_messages)

        assert remaining_messages == 0

        print("All service tests passed.")

    except Exception:
        db.rollback()
        raise

    finally:
        db.rollback()
        db.close()


if __name__ == "__main__":
    main()
