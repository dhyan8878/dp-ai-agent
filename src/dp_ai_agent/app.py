
from contextlib import asynccontextmanager
from uuid import UUID

from fastapi import (
    FastAPI,
    HTTPException,
    Depends,
)
from fastapi.middleware.cors import CORSMiddleware

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from dp_ai_agent.search import RAGSearch
from dp_ai_agent.agents.graph import build_rag_graph
from dp_ai_agent.logger import setup_logging, get_logger

from dp_ai_agent.auth.router import router as auth_router
from dp_ai_agent.auth.dependencies import get_current_user
from dp_ai_agent.auth.schemas import UserResponse

from dp_ai_agent.database.connection import get_db
from dp_ai_agent.database.models import User
from dp_ai_agent.services.conversation_service import ConversationService
from dp_ai_agent.services.conversation_router import router as conversation_router

import os
from dotenv import load_dotenv

load_dotenv()

setup_logging()
logger = get_logger(__name__)


# Global RAG instances
rag_search = None
rag_graph = None

# Maximum conversation history sent to LangGraph
MAX_HISTORY_MESSAGES = 20


@asynccontextmanager
async def lifespan(app: FastAPI):

    global rag_search, rag_graph

    logger.info("Starting DP AI Agent")

    try:
        rag_search = RAGSearch(
            model="gemini-3.5-flash-lite",
            model_name="sentence-transformers/all-MiniLM-L6-v2",
            qdrant_url="http://localhost:6333",
            collection_name="dp-ai-vector-docs",
            top_k=3,
        )

        logger.info("RAG initialized successfully")

        rag_graph = build_rag_graph(rag_search)

        logger.info("Agentic RAG graph initialized successfully")

        yield

    except Exception:
        logger.exception("Application startup failed")
        raise

    finally:
        rag_search = None
        rag_graph = None

        logger.info("Shutting down DP AI Agent")



app = FastAPI(
    title="DP AI Agent",
    description="Agentic RAG API using Gemini, Qdrant and LangGraph",
    version="1.0.0",
    lifespan=lifespan,
)
frontend_urls = [
    url.strip()
    for url in os.getenv("FRONTEND_URLS", "").split(",")
    if url.strip()
]

if not frontend_urls:
    raise ValueError("FRONTEND_URLS is not configured")

app.add_middleware(
    CORSMiddleware,
    allow_origins=frontend_urls,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Authentication routes
app.include_router(auth_router)

app.include_router(conversation_router)

# --------------------------------------------------
# Request models
# --------------------------------------------------

class ChatRequest(BaseModel):

    question: str = Field(
        ...,
        min_length=1,
        description="User question",
    )

    conversation_id: UUID | None = Field(
        default=None,
        description="Existing conversation ID. Omit to start a new conversation.",
    )


class SearchRequest(BaseModel):

    question: str = Field(
        ...,
        min_length=1,
        description="Search question",
    )


# --------------------------------------------------
# Response models
# --------------------------------------------------

class SourceResponse(BaseModel):
    page_content: str
    page: int | str
    source: str


class EvaluationResponse(BaseModel):
    document_index: int
    page: int | str
    source: str
    relevant: bool
    reason: str
    confidence: float
    evidence: list[str]
    evidence_verified: bool


class ChatResponse(BaseModel):
    question: str
    conversation_id: UUID
    answer: str
    sources: list[SourceResponse]
    is_relevant: bool
    retry_count: int
    evaluation_results: list[EvaluationResponse]


class SearchResponse(BaseModel):
    question: str
    sources: list[SourceResponse]


class ErrorResponse(BaseModel):
    detail: str


# --------------------------------------------------
# Health endpoint
# --------------------------------------------------

@app.get("/health")
def health():

    return {
        "status": "healthy",
        "application": "DP AI Agent",
        "rag_initialized": rag_search is not None,
        "agent_initialized": rag_graph is not None,
        "conversation_storage": "postgresql",
    }


# --------------------------------------------------
# Agentic Chat endpoint
# JWT authentication required
# --------------------------------------------------

@app.post(
    "/chat",
    response_model=ChatResponse,
    responses={
        401: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
)
def chat(
    request: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):

    if rag_search is None or rag_graph is None:
        raise HTTPException(
            status_code=503,
            detail="Agentic RAG service is not initialized",
        )

    conversation_service = ConversationService(db)

    try:

        # ------------------------------------------
        # 1. Load existing conversation history
        # ------------------------------------------

        if request.conversation_id is not None:

            conversation = conversation_service.get_conversation(
                conversation_id=request.conversation_id,
                user_id=current_user.id,
            )

            if conversation is None:
                raise HTTPException(
                    status_code=404,
                    detail="Conversation not found.",
                )

            conversation_id = request.conversation_id

            chat_history = conversation_service.get_history(
                conversation_id=conversation_id,
                user_id=current_user.id,
                limit=MAX_HISTORY_MESSAGES,
            )

        else:

            # New conversation: no previous history
            conversation_id = None
            chat_history = []

        logger.info(
            "Processing chat request | User: %s | Conversation: %s | History messages: %d",
            current_user.id,
            conversation_id,
            len(chat_history),
        )

        # ------------------------------------------
        # 2. Prepare LangGraph state
        # ------------------------------------------

        initial_state = {
            "question": request.question,
            "contextual_question": "",
            "search_query": "",
            "chat_history": chat_history,
            "documents": [],
            "is_relevant": False,
            "retry_count": 0,
            "max_retries": 1,
            "answer": "",
            "sources": [],
            "evaluation_results": [],
        }

        # ------------------------------------------
        # 3. Execute existing Agentic RAG workflow
        # ------------------------------------------

        result = rag_graph.invoke(initial_state)

        # # Convert retrieved documents to dictionaries
        # sources = rag_search.format_sources(
        #     result.get("documents", [])
        # )

        # answer = result.get("answer", "")
        # Use sources already prepared by generate_answer()
        sources = result.get("sources", [])

        answer = result.get("answer", "")
        # ------------------------------------------
        # 4. Create conversation if this is new
        # ------------------------------------------

        if conversation_id is None:

            conversation = conversation_service.create_conversation(
                user_id=current_user.id,
                title=request.question[:100],
            )

            conversation_id = conversation.id

        # ------------------------------------------
        # 5. Save question and answer in PostgreSQL
        # ------------------------------------------

        assistant_metadata = {
            "sources": sources,
            "is_relevant": result.get("is_relevant", False),
            "retry_count": result.get("retry_count", 0),
        }

        conversation_service.save_exchange(
            conversation_id=conversation_id,
            user_id=current_user.id,
            question=request.question,
            answer=answer,
            assistant_metadata=assistant_metadata,
        )

        logger.info(
            "Chat request completed | User: %s | Conversation: %s",
            current_user.id,
            conversation_id,
        )

        # ------------------------------------------
        # 6. Return response
        # ------------------------------------------

        return {
            "question": request.question,
            "conversation_id": conversation_id,
            "answer": answer,
            "sources": sources,
            "is_relevant": result.get("is_relevant", False),
            "retry_count": result.get("retry_count", 0),
            "evaluation_results": result.get(
                "evaluation_results", []
            ),
        }

    except HTTPException:
        raise

    except ValueError as exc:

        logger.warning("Conversation operation failed: %s", exc)

        raise HTTPException(
            status_code=404,
            detail=str(exc),
        )

    except Exception:

        logger.exception("Agentic chat request failed")

        raise HTTPException(
            status_code=500,
            detail="Failed to process question",
        )


# --------------------------------------------------
# Document Search endpoint
# JWT authentication required
# --------------------------------------------------

@app.post(
    "/search",
    response_model=SearchResponse,
    responses={
        401: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
        503: {"model": ErrorResponse},
    },
)
def search(
    request: SearchRequest,
    current_user: User = Depends(get_current_user),
):

    if rag_search is None:
        raise HTTPException(
            status_code=503,
            detail="RAG service is not initialized",
        )

    try:

        logger.info(
            "Document search request | User: %s",
            current_user.id,
        )

        result = rag_search.search_only(request.question)

        return result

    except HTTPException:
        raise

    except Exception:

        logger.exception("Document search request failed")

        raise HTTPException(
            status_code=500,
            detail="Document search failed",
        )


# --------------------------------------------------
# Authenticated user profile
# --------------------------------------------------

@app.get(
    "/auth/me",
    response_model=UserResponse,
    tags=["Authentication"],
)
def get_my_profile(
    current_user: User = Depends(get_current_user),
):

    return current_user
