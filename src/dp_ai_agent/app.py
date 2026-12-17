
from contextlib import asynccontextmanager
from threading import Lock
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from dp_ai_agent.search import RAGSearch
from dp_ai_agent.agents.graph import build_rag_graph
from dp_ai_agent.logger import setup_logging, get_logger


setup_logging()
logger = get_logger(__name__)

# Global RAG instances
rag_search = None
rag_graph = None

# In-memory conversation storage
conversation_store: dict[str, list[dict[str, str]]] = {}

# Protect conversation storage operations
conversation_lock = Lock()

# Maximum conversation history: 20 messages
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
            top_k=3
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
    lifespan=lifespan
)


# Request models

class ChatRequest(BaseModel):

    question: str = Field(
        ...,
        min_length=1,
        description="User question"
    )

    session_id: str | None = Field(
        default=None,
        min_length=1,
        description="Conversation session ID. Omit for a new session."
    )


# Response models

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
    session_id: str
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


# Health endpoint

@app.get("/health")
def health():

    return {
        "status": "healthy",
        "application": "DP AI Agent",
        "rag_initialized": rag_search is not None,
        "agent_initialized": rag_graph is not None,
        "active_sessions": len(conversation_store)
    }


# Agentic Chat endpoint

@app.post(
    "/chat",
    response_model=ChatResponse,
    responses={
        500: {"model": ErrorResponse},
        503: {"model": ErrorResponse}
    }
)
def chat(request: ChatRequest):

    if rag_search is None or rag_graph is None:
        raise HTTPException(
            status_code=503,
            detail="Agentic RAG service is not initialized"
        )

    try:

        # Generate a new session ID if one was not supplied
        session_id = request.session_id or str(uuid4())

        # Retrieve previous conversation history
        with conversation_lock:
            chat_history = list(
                conversation_store.get(session_id, [])
            )

        logger.info(
            "Processing chat request | Session: %s | History messages: %d",
            session_id,
            len(chat_history)
        )

        # Initial LangGraph state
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
            "evaluation_results": []
        }
        
        # Execute Agentic RAG workflow
        result = rag_graph.invoke(initial_state)

        # Convert documents to JSON-friendly dictionaries
        sources = rag_search.format_sources(
            result.get("documents", [])
        )

        answer = result.get("answer", "")

        # Store the current user question and agent answer
        with conversation_lock:

            history = conversation_store.setdefault(
                session_id,
                []
            )

            history.extend([
                {
                    "role": "user",
                    "content": request.question
                },
                {
                    "role": "assistant",
                    "content": answer
                }
            ])

            # Retain only the most recent 20 messages
            conversation_store[session_id] = history[
                -MAX_HISTORY_MESSAGES:
            ]

        logger.info(
            "Chat request completed | Session: %s",
            session_id
        )

        return {
            "question": request.question,
            "session_id": session_id,
            "answer": answer,
            "sources": sources,
            "is_relevant": result.get("is_relevant", False),
            "retry_count": result.get("retry_count", 0),
            "evaluation_results": result.get(
                "evaluation_results", []
            )
        }

    except HTTPException:
        raise

    except Exception:

        logger.exception("Agentic chat request failed")

        raise HTTPException(
            status_code=500,
            detail="Failed to process question"
        )


# Search endpoint - Qdrant only

@app.post(
    "/search",
    response_model=SearchResponse,
    responses={
        500: {"model": ErrorResponse},
        503: {"model": ErrorResponse}
    }
)
def search(request: ChatRequest):

    if rag_search is None:
        raise HTTPException(
            status_code=503,
            detail="RAG service is not initialized"
        )

    try:

        result = rag_search.search_only(request.question)

        return result

    except HTTPException:
        raise

    except Exception:

        logger.exception("Document search request failed")

        raise HTTPException(
            status_code=500,
            detail="Document search failed"
        )
