from fastapi.testclient import TestClient
import importlib
import pytest
from unittest.mock import MagicMock
from dp_ai_agent.agents.nodes import contextualize_question

app_module = importlib.import_module("dp_ai_agent.app")

client = TestClient(app_module.app)


# Clear conversation history before and after every test.
@pytest.fixture(autouse=True)
def clear_conversation_store():

    with app_module.conversation_lock:
        app_module.conversation_store.clear()

    yield

    with app_module.conversation_lock:
        app_module.conversation_store.clear()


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

    def __init__(self):
        self.invocations = []

    def invoke(self, state):

        # Capture the state passed by FastAPI.
        self.invocations.append(dict(state))

        return {
            "question": state["question"],
            "answer": "IEC is issued by DGFT.",
            "documents": [object()],
            "is_relevant": True,
            "retry_count": 0,
            "sources": [
                {
                    "page_content": "IEC is issued by DGFT.",
                    "page": 10,
                    "source": "HOW-TO-EXPORT.pdf"
                }
            ],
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
    assert data["session_id"]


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


# Test 6: Follow-up question uses previous conversation history
def test_followup_question_context(monkeypatch):

    fake_graph = FakeRAGGraph()

    monkeypatch.setattr(
        app_module, "rag_search", FakeRAGSearch()
    )

    monkeypatch.setattr(
        app_module, "rag_graph", fake_graph
    )

    # First question
    first_response = client.post(
        "/chat",
        json={
            "question": "What is IEC?"
        }
    )

    assert first_response.status_code == 200

    session_id = first_response.json()["session_id"]

    # Follow-up question
    second_response = client.post(
        "/chat",
        json={
            "question": "How long is it valid?",
            "session_id": session_id
        }
    )

    assert second_response.status_code == 200

    # Check the same session was used.
    assert second_response.json()["session_id"] == session_id

    # Two requests should have reached LangGraph.
    assert len(fake_graph.invocations) == 2

    second_state = fake_graph.invocations[1]

    # Previous conversation should be available.
    history = second_state["chat_history"]

    assert len(history) == 2
    assert history[0]["role"] == "user"
    assert history[0]["content"] == "What is IEC?"

    assert history[1]["role"] == "assistant"
    assert history[1]["content"] == "IEC is issued by DGFT."


# Test 7: Topic switching within the same session
def test_topic_switching_same_session(monkeypatch):

    fake_graph = FakeRAGGraph()

    monkeypatch.setattr(
        app_module, "rag_search", FakeRAGSearch()
    )

    monkeypatch.setattr(
        app_module, "rag_graph", fake_graph
    )

    # First topic
    first_response = client.post(
        "/chat",
        json={
            "question": "What is IEC?"
        }
    )

    session_id = first_response.json()["session_id"]

    # Switch to another topic
    second_response = client.post(
        "/chat",
        json={
            "question": "Explain Certificate of Origin.",
            "session_id": session_id
        }
    )

    assert second_response.status_code == 200

    second_state = fake_graph.invocations[1]

    history = second_state["chat_history"]

    # Previous topic should remain in history.
    assert any(
        message["content"] == "What is IEC?"
        for message in history
    )

    # Previous answer should also remain in history.
    assert any(
        message["content"] == "IEC is issued by DGFT."
        for message in history
    )

    # New question should be passed separately.
    assert second_state["question"] == "Explain Certificate of Origin."


# Test 8: New session must not inherit another session's history
def test_session_isolation(monkeypatch):

    fake_graph = FakeRAGGraph()

    monkeypatch.setattr(
        app_module, "rag_search", FakeRAGSearch()
    )

    monkeypatch.setattr(
        app_module, "rag_graph", fake_graph
    )

    # First session
    first_response = client.post(
        "/chat",
        json={
            "question": "What is IEC?"
        }
    )

    session_one = first_response.json()["session_id"]

    # Create another independent session
    second_response = client.post(
        "/chat",
        json={
            "question": "What is Certificate of Origin?"
        }
    )

    session_two = second_response.json()["session_id"]

    assert session_one != session_two

    assert len(fake_graph.invocations) == 2

    first_state = fake_graph.invocations[0]
    second_state = fake_graph.invocations[1]

    # First request in each session must have empty history.
    assert first_state["chat_history"] == []
    assert second_state["chat_history"] == []

    # Verify session IDs are independent.
    assert first_response.json()["session_id"] == session_one
    assert second_response.json()["session_id"] == session_two


# Test 9: Resolve ambiguous follow-up using conversation history
def test_ambiguous_followup_context():

    fake_rag = MagicMock()

    fake_rag.client.chat.completions.create.return_value.choices[0].message.content = (
        "What are the benefits of the Importer Exporter Code (IEC)?"
    )

    state = {
        "question": "What about its benefits?",
        "contextual_question": "",
        "search_query": "",
        "chat_history": [
            {
                "role": "user",
                "content": "What is IEC?"
            },
            {
                "role": "assistant",
                "content": "IEC is issued by DGFT."
            }
        ]
    }

    result = contextualize_question(state, fake_rag)

    assert (
        result["contextual_question"]
        == "What are the benefits of the Importer Exporter Code (IEC)?"
    )

    assert (
        result["search_query"]
        == "What are the benefits of the Importer Exporter Code (IEC)?"
    )


# Test 10: Resolve reference after switching topics
def test_reference_after_topic_switch():

    fake_rag = MagicMock()

    fake_rag.client.chat.completions.create.return_value.choices[0].message.content = (
        "Who issues the Certificate of Origin?"
    )

    state = {
        "question": "Who issues it?",
        "contextual_question": "",
        "search_query": "",
        "chat_history": [
            {
                "role": "user",
                "content": "What is IEC?"
            },
            {
                "role": "assistant",
                "content": "IEC is issued by DGFT."
            },
            {
                "role": "user",
                "content": "Explain Certificate of Origin."
            },
            {
                "role": "assistant",
                "content": "A Certificate of Origin certifies the country where goods originate."
            }
        ]
    }

    result = contextualize_question(state, fake_rag)

    assert (
        result["contextual_question"]
        == "Who issues the Certificate of Origin?"
    )

    assert (
        result["search_query"]
        == "Who issues the Certificate of Origin?"
    )

# Test 11: Original question must remain unchanged after contextualization
def test_original_question_preserved():

    fake_rag = MagicMock()

    fake_rag.client.chat.completions.create.return_value.choices[0].message.content = (
        "How long is the Importer Exporter Code (IEC) valid?"
    )

    original_question = "How long is it valid?"

    state = {
        "question": original_question,
        "contextual_question": "",
        "search_query": "",
        "chat_history": [
            {
                "role": "user",
                "content": "What is IEC?"
            },
            {
                "role": "assistant",
                "content": "IEC is issued by DGFT."
            }
        ]
    }

    result = contextualize_question(state, fake_rag)

    # Original question must not change.
    assert state["question"] == original_question

    # Contextualized question should be expanded.
    assert (
        result["contextual_question"]
        == "How long is the Importer Exporter Code (IEC) valid?"
    )

    # Search query should use contextualized question.
    assert result["search_query"] == result["contextual_question"]