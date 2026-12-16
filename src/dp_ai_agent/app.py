
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from dp_ai_agent.search import RAGSearch
from dp_ai_agent.agents.graph import build_rag_graph


# Global RAG instance
rag_search = None
rag_graph = None


# Initialize RAG and LangGraph when application starts
@asynccontextmanager
async def lifespan(app: FastAPI):

    global rag_search, rag_graph

    print("[INFO] Starting DP AI Agent...")

    try:
        # Initialize existing RAG components
        rag_search = RAGSearch(
            model="gemini-3.5-flash-lite",
            model_name="sentence-transformers/all-MiniLM-L6-v2",
            qdrant_url="http://localhost:6333",
            collection_name="dp-ai-vector-docs",
            top_k=3
        )

        print("[SUCCESS] RAG initialized")
 
        # Build Agentic RAG workflow once
        rag_graph = build_rag_graph(rag_search)

        print("[SUCCESS] Agentic RAG graph initialized")

        yield

    finally:
        rag_search = None
        rag_graph = None
        print("[INFO] Shutting down DP AI Agent")


app = FastAPI(
    title="DP AI Agent",
    description="Agentic RAG API using Gemini, Qdrant and LangGraph",
    version="1.0.0",
    lifespan=lifespan
)


# Request model
class ChatRequest(BaseModel):

    question: str = Field(
        ...,
        min_length=1,
        description="User question"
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
    answer: str
    sources: list[SourceResponse]
    is_relevant: bool
    retry_count: int
    evaluation_results: list[EvaluationResponse]


class SearchResponse(BaseModel):
    question: str
    sources: list[SourceResponse]

# Health endpoint
@app.get("/health")
def health():

    return {
        "status": "healthy",
        "application": "DP AI Agent",
        "rag_initialized": rag_search is not None,
        "agent_initialized": rag_graph is not None
    }


# Agentic Chat endpoint - LangGraph
@app.post("/chat",response_model=ChatResponse)
def chat(request: ChatRequest):

    if rag_search is None or rag_graph is None:
        raise HTTPException(
            status_code=503,
            detail="Agentic RAG service is not initialized"
        )

    try:
        # Initial LangGraph state
        initial_state = {
            "question": request.question,
            "search_query": "",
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

        # Convert LangChain Documents to JSON-friendly dictionaries
        sources = rag_search.format_sources(
            result.get("documents", [])
        )

        return {
            "question": request.question,
            "answer": result.get("answer", ""),
            "sources": sources,
            "is_relevant": result.get("is_relevant", False),
            "retry_count": result.get("retry_count", 0),
            "evaluation_results": result.get(
                "evaluation_results", []
            )
        }

    except Exception as e:

        print(f"[ERROR] Agentic chat failed: {e}")

        raise HTTPException(
            status_code=500,
            detail="Failed to process question"
        )


# Search endpoint - Qdrant only
@app.post("/search",response_model=SearchResponse)
def search(request: ChatRequest):

    if rag_search is None:
        raise HTTPException(
            status_code=503,
            detail="RAG service is not initialized"
        )

    try:

        result = rag_search.search_only(request.question)

        return result

    except Exception as e:

        print(f"[ERROR] Search failed: {e}")

        raise HTTPException(
            status_code=500,
            detail="Document search failed"
        )
