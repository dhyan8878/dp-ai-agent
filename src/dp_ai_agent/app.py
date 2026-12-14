
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from dp_ai_agent.search import RAGSearch


# Global RAG instance
rag_search = None


# Initialize RAG when application starts
@asynccontextmanager
async def lifespan(app: FastAPI):

    global rag_search

    print("[INFO] Starting DP AI Agent...")

    try:
        rag_search = RAGSearch(
            model="gemini-3.5-flash-lite",
            model_name="sentence-transformers/all-MiniLM-L6-v2",
            qdrant_url="http://localhost:6333",
            collection_name="dp-ai-vector-docs",
            top_k=3
        )

        print("[SUCCESS] RAG initialized")

        yield

    finally:
        rag_search = None
        print("[INFO] Shutting down DP AI Agent")


app = FastAPI(
    title="DP AI Agent",
    description="Agentic RAG API using Gemini and Qdrant",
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


# Health endpoint
@app.get("/health")
def health():

    return {
        "status": "healthy",
        "application": "DP AI Agent",
        "rag_initialized": rag_search is not None
    }


# Chat endpoint
@app.post("/chat")
def chat(request: ChatRequest):

    if rag_search is None:
        raise HTTPException(
            status_code=503,
            detail="RAG service is not initialized"
        )

    try:

        result = rag_search.ask(request.question)

        return result

    except Exception as e:

        print(f"[ERROR] Chat failed: {e}")

        raise HTTPException(
            status_code=500,
            detail="Failed to process question"
        )


# Search endpoint - Qdrant only
@app.post("/search")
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
