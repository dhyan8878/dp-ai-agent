
import importlib
from unittest.mock import MagicMock

import pytest
from dp_ai_agent.agents.nodes import contextualize_question


app_module = importlib.import_module("dp_ai_agent.app")


# --------------------------------------------------
# Mock RAG components
# --------------------------------------------------

class FakeRAGSearch:

    def search_only(self, question):
        return {
            "question": question,
            "sources": [
                {
                    "page_content": "IEC is issued by DGFT.",
                    "page": 10,
                    "source": "HOW-TO-EXPORT.pdf",
                }
            ],
        }

    def format_sources(self, documents):
        return [
            {
                "page_content": "IEC is issued by DGFT.",
                "page": 10,
                "source": "HOW-TO-EXPORT.pdf",
            }
        ]


class FakeRAGGraph:

    def __init__(self):
        self.invocations = []

    def invoke(self, state):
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
                    "source": "HOW-TO-EXPORT.pdf",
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
                    "evidence_verified": True,
                }
            ],
        }


# --------------------------------------------------
# Fixtures
# --------------------------------------------------

@pytest.fixture
def fake_rag(monkeypatch):

    rag = FakeRAGSearch()
    graph = FakeRAGGraph()

    monkeypatch.setattr(app_module, "rag_search", rag)
    monkeypatch.setattr(app_module, "rag_graph", graph)

    return rag, graph


# --------------------------------------------------
# Health endpoint
# --------------------------------------------------

def test_health(client, fake_rag):

    response = client.get("/health")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "healthy"
    assert data["rag_initialized"] is True
    assert data["agent_initialized"] is True
    assert data["conversation_storage"] == "postgresql"


# --------------------------------------------------
# Authentication
# --------------------------------------------------

def test_profile_authenticated(client, auth_headers, test_user):

    response = client.get(
        "/auth/me",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json()["email"] == test_user.email


def test_chat_requires_authentication(client, fake_rag):

    response = client.post(
        "/chat",
        json={"question": "What is IEC?"},
    )

    assert response.status_code == 401


def test_search_requires_authentication(client, fake_rag):

    response = client.post(
        "/search",
        json={"question": "What is IEC?"},
    )

    assert response.status_code == 401


def test_invalid_token_rejected(client, fake_rag):

    response = client.post(
        "/chat",
        json={"question": "What is IEC?"},
        headers={"Authorization": "Bearer invalid-token"},
    )

    assert response.status_code == 401


# --------------------------------------------------
# Chat endpoint
# --------------------------------------------------

def test_chat_success(client, auth_headers, fake_rag):

    response = client.post(
        "/chat",
        json={"question": "What is an IEC?"},
        headers=auth_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["question"] == "What is an IEC?"
    assert data["answer"] == "IEC is issued by DGFT."
    assert data["conversation_id"]
    assert data["is_relevant"] is True
    assert data["retry_count"] == 0

    assert len(data["sources"]) == 1
    assert len(data["evaluation_results"]) == 1


def test_chat_empty_question(client, auth_headers):

    response = client.post(
        "/chat",
        json={"question": ""},
        headers=auth_headers,
    )

    assert response.status_code == 422


def test_chat_missing_question(client, auth_headers):

    response = client.post(
        "/chat",
        json={},
        headers=auth_headers,
    )

    assert response.status_code == 422


def test_followup_question_context(
    client,
    auth_headers,
    fake_rag,
):

    _, graph = fake_rag

    first_response = client.post(
        "/chat",
        json={"question": "What is IEC?"},
        headers=auth_headers,
    )

    assert first_response.status_code == 200

    conversation_id = first_response.json()["conversation_id"]

    second_response = client.post(
        "/chat",
        json={
            "question": "How long is it valid?",
            "conversation_id": conversation_id,
        },
        headers=auth_headers,
    )

    assert second_response.status_code == 200

    assert (
        second_response.json()["conversation_id"]
        == conversation_id
    )

    assert len(graph.invocations) == 2

    history = graph.invocations[1]["chat_history"]

    assert len(history) == 2

    assert history[0] == {
        "role": "user",
        "content": "What is IEC?",
    }

    assert history[1] == {
        "role": "assistant",
        "content": "IEC is issued by DGFT.",
    }


def test_conversation_isolation(
    client,
    auth_headers,
    second_auth_headers,
    fake_rag,
):

    first_response = client.post(
        "/chat",
        json={"question": "What is IEC?"},
        headers=auth_headers,
    )

    assert first_response.status_code == 200

    conversation_id = first_response.json()["conversation_id"]

    # Second user tries to access first user's conversation.
    response = client.post(
        "/chat",
        json={
            "question": "Show previous conversation.",
            "conversation_id": conversation_id,
        },
        headers=second_auth_headers,
    )

    assert response.status_code == 404


def test_new_conversations_are_independent(
    client,
    auth_headers,
    fake_rag,
):

    _, graph = fake_rag

    first_response = client.post(
        "/chat",
        json={"question": "What is IEC?"},
        headers=auth_headers,
    )

    second_response = client.post(
        "/chat",
        json={"question": "What is Certificate of Origin?"},
        headers=auth_headers,
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 200

    first_id = first_response.json()["conversation_id"]
    second_id = second_response.json()["conversation_id"]

    assert first_id != second_id

    assert graph.invocations[0]["chat_history"] == []
    assert graph.invocations[1]["chat_history"] == []


def test_failed_generation_does_not_create_conversation(
    client,
    auth_headers,
    monkeypatch,
):

    monkeypatch.setattr(
        app_module,
        "rag_search",
        FakeRAGSearch(),
    )

    class FailedGraph:
        def invoke(self, state):
            raise RuntimeError("Simulated generation failure")

    monkeypatch.setattr(
        app_module,
        "rag_graph",
        FailedGraph(),
    )

    response = client.post(
        "/chat",
        json={"question": "What is IEC?"},
        headers=auth_headers,
    )

    assert response.status_code == 500

    conversations = client.get(
        "/conversations",
        headers=auth_headers,
    )

    assert conversations.status_code == 200
    assert conversations.json() == []


# --------------------------------------------------
# Search endpoint
# --------------------------------------------------

def test_search_success(client, auth_headers, fake_rag):

    response = client.post(
        "/search",
        json={"question": "What is an IEC?"},
        headers=auth_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["question"] == "What is an IEC?"
    assert len(data["sources"]) == 1


# --------------------------------------------------
# Conversation management
# --------------------------------------------------

def test_list_conversations(
    client,
    auth_headers,
    fake_rag,
):

    chat_response = client.post(
        "/chat",
        json={"question": "What is IEC?"},
        headers=auth_headers,
    )

    assert chat_response.status_code == 200

    conversation_id = chat_response.json()["conversation_id"]

    response = client.get(
        "/conversations",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id"] == conversation_id


def test_list_conversations_user_isolation(
    client,
    auth_headers,
    second_auth_headers,
    fake_rag,
):

    chat_response = client.post(
        "/chat",
        json={"question": "What is IEC?"},
        headers=auth_headers,
    )

    assert chat_response.status_code == 200

    response = client.get(
        "/conversations",
        headers=second_auth_headers,
    )

    assert response.status_code == 200
    assert response.json() == []


def test_delete_conversation(
    client,
    auth_headers,
    db_session,
    fake_rag,
):

    chat_response = client.post(
        "/chat",
        json={"question": "What is IEC?"},
        headers=auth_headers,
    )

    assert chat_response.status_code == 200

    conversation_id = chat_response.json()["conversation_id"]

    response = client.delete(
        f"/conversations/{conversation_id}",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Conversation deleted successfully."

    from dp_ai_agent.database.repositories.message_repository import (
        get_conversation_messages,
    )

    from uuid import UUID

    messages = get_conversation_messages(
        db_session,
        UUID(conversation_id),
    )

    assert messages == []


def test_delete_other_users_conversation(
    client,
    auth_headers,
    second_auth_headers,
    fake_rag,
):

    chat_response = client.post(
        "/chat",
        json={"question": "What is IEC?"},
        headers=auth_headers,
    )

    conversation_id = chat_response.json()["conversation_id"]

    response = client.delete(
        f"/conversations/{conversation_id}",
        headers=second_auth_headers,
    )

    assert response.status_code == 404


# --------------------------------------------------
# LangGraph contextualization tests
# Original tests preserved
# --------------------------------------------------

def test_ambiguous_followup_context():

    fake_rag = MagicMock()

    fake_rag.client.chat.completions.create.return_value.choices[
        0
    ].message.content = (
        "What are the benefits of the Importer Exporter Code (IEC)?"
    )

    state = {
        "question": "What about its benefits?",
        "contextual_question": "",
        "search_query": "",
        "chat_history": [
            {"role": "user", "content": "What is IEC?"},
            {
                "role": "assistant",
                "content": "IEC is issued by DGFT.",
            },
        ],
    }

    result = contextualize_question(state, fake_rag)

    expected = (
        "What are the benefits of the Importer Exporter Code (IEC)?"
    )

    assert result["contextual_question"] == expected
    assert result["search_query"] == expected


def test_reference_after_topic_switch():

    fake_rag = MagicMock()

    fake_rag.client.chat.completions.create.return_value.choices[
        0
    ].message.content = "Who issues the Certificate of Origin?"

    state = {
        "question": "Who issues it?",
        "contextual_question": "",
        "search_query": "",
        "chat_history": [
            {"role": "user", "content": "What is IEC?"},
            {
                "role": "assistant",
                "content": "IEC is issued by DGFT.",
            },
            {
                "role": "user",
                "content": "Explain Certificate of Origin.",
            },
            {
                "role": "assistant",
                "content": (
                    "A Certificate of Origin certifies "
                    "the country where goods originate."
                ),
            },
        ],
    }

    result = contextualize_question(state, fake_rag)

    expected = "Who issues the Certificate of Origin?"

    assert result["contextual_question"] == expected
    assert result["search_query"] == expected


def test_original_question_preserved():

    fake_rag = MagicMock()

    fake_rag.client.chat.completions.create.return_value.choices[
        0
    ].message.content = (
        "How long is the Importer Exporter Code (IEC) valid?"
    )

    original_question = "How long is it valid?"

    state = {
        "question": original_question,
        "contextual_question": "",
        "search_query": "",
        "chat_history": [
            {"role": "user", "content": "What is IEC?"},
            {
                "role": "assistant",
                "content": "IEC is issued by DGFT.",
            },
        ],
    }

    result = contextualize_question(state, fake_rag)

    assert state["question"] == original_question

    assert (
        result["contextual_question"]
        == "How long is the Importer Exporter Code (IEC) valid?"
    )

    assert result["search_query"] == result["contextual_question"]
