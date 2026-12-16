from fastapi.testclient import TestClient
import importlib

app_module = importlib.import_module("dp_ai_agent.app")

client = TestClient(app_module.app)


# Mock RAG service
class FakeRAGSearch:

    def search_only(self, question):

        return {
            "question": question,
            "sources": [
                {
                    "page_content": "IEC is issued by DGFT.",
                    "page": 10,
                    "source": "HOW-TO-EXPORT.pdf"
                }
            ]
        }

    def format_sources(self, documents):

        return [
            {
                "page_content": "IEC is issued by DGFT.",
                "page": 10,
                "source": "HOW-TO-EXPORT.pdf"
            }
        ]


# Mock LangGraph workflow
class FakeRAGGraph:

    def invoke(self, state):

        return {
            "question": state["question"],
            "answer": "IEC is issued by DGFT.",
            "documents": [object()],
            "is_relevant": True,
            "retry_count": 0,
            "evaluation_results": [
                {
                    "document_index": 1,
                    "page": 10,
                    "source": "HOW-TO-EXPORT.pdf",
                    "relevant": True,
                    "reason": "The passage directly explains IEC.",
                    "confidence": 0.99,
                    "evidence": ["IEC is issued by DGFT."],
                    "evidence_verified": True
                }
            ]
        }


# Test health endpoint
def test_health(monkeypatch):

    monkeypatch.setattr(
        app_module, "rag_search", FakeRAGSearch()
    )

    monkeypatch.setattr(
        app_module, "rag_graph", FakeRAGGraph()
    )

    response = client.get("/health")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "healthy"
    assert data["rag_initialized"] is True
    assert data["agent_initialized"] is True


# Test Agentic RAG chat endpoint
def test_chat_success(monkeypatch):

    monkeypatch.setattr(
        app_module, "rag_search", FakeRAGSearch()
    )

    monkeypatch.setattr(
        app_module, "rag_graph", FakeRAGGraph()
    )

    response = client.post(
        "/chat",
        json={
            "question": "What is an IEC?"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["question"] == "What is an IEC?"
    assert data["answer"] == "IEC is issued by DGFT."
    assert data["is_relevant"] is True
    assert data["retry_count"] == 0

    assert len(data["sources"]) == 1
    assert len(data["evaluation_results"]) == 1


# Test Qdrant search endpoint
def test_search_success(monkeypatch):

    monkeypatch.setattr(
        app_module, "rag_search", FakeRAGSearch()
    )

    response = client.post(
        "/search",
        json={
            "question": "What is an IEC?"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["question"] == "What is an IEC?"
    assert len(data["sources"]) == 1


# Test empty question validation
def test_empty_question():

    response = client.post(
        "/chat",
        json={
            "question": ""
        }
    )

    assert response.status_code == 422


# Test missing question validation
def test_missing_question():

    response = client.post(
        "/chat",
        json={}
    )

    assert response.status_code == 422