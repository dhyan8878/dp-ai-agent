
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)
from sqlalchemy.orm import Session

from dp_ai_agent.auth.dependencies import get_current_user
from dp_ai_agent.database.connection import get_db
from dp_ai_agent.database.models import User
from dp_ai_agent.services.conversation_service import ConversationService
from dp_ai_agent.services.conversation_schemas import (
    ConversationResponse,
    DeleteConversationResponse,
    ConversationHistoryResponse,
)

router = APIRouter(
    prefix="/conversations",
    tags=["Conversations"],
)


@router.get(
    "",
    response_model=list[ConversationResponse],
)
def list_conversations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List conversations belonging to the authenticated user."""

    service = ConversationService(db)

    return service.list_conversations(
        user_id=current_user.id,
    )


@router.get(
    "/{conversation_id}/messages",
    response_model=ConversationHistoryResponse,
)
def get_conversation_messages(
    conversation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve messages belonging to an authenticated user's conversation."""

    service = ConversationService(db)

    try:
        messages = service.get_history(
            conversation_id=conversation_id,
            user_id=current_user.id,
            limit=20,
        )

        return {
            "conversation_id": conversation_id,
            "messages": messages,
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )


@router.delete(
    "/{conversation_id}",
    response_model=DeleteConversationResponse,
)
def delete_conversation(
    conversation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a conversation belonging to the authenticated user."""

    service = ConversationService(db)

    try:
        deleted = service.delete_conversation(
            conversation_id=conversation_id,
            user_id=current_user.id,
        )

        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found.",
            )

        return {
            "message": "Conversation deleted successfully.",
        }

    except HTTPException:
        raise

    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete conversation.",
        )
