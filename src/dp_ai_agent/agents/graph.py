
from functools import partial

from langgraph.graph import StateGraph, START, END

from dp_ai_agent.agents.state import AgentState
from dp_ai_agent.agents.nodes import (
    contextualize_question,
    retrieve_documents,
    evaluate_retrieval,
    rewrite_query,
    generate_answer,
)


def route_after_evaluation(state: AgentState) -> str:
    """Route based on retrieval relevance and retry count."""

    if state.get("is_relevant", False):
        return "generate_answer"

    if state.get("retry_count", 0) < state.get("max_retries", 1):
        return "rewrite_query"

    return "generate_answer"


def build_rag_graph(rag):

    workflow = StateGraph(AgentState)

    # Contextualize the question using conversation history
    workflow.add_node(
        "contextualize_question",
        partial(contextualize_question, rag=rag)
    )

    workflow.add_node(
        "retrieve_documents",
        partial(retrieve_documents, rag=rag)
    )

    workflow.add_node(
        "evaluate_retrieval",
        partial(evaluate_retrieval, rag=rag)
    )

    workflow.add_node(
        "rewrite_query",
        partial(rewrite_query, rag=rag)
    )

    workflow.add_node(
        "generate_answer",
        partial(generate_answer, rag=rag)
    )

    # Workflow entry
    workflow.add_edge(
        START,
        "contextualize_question"
    )

    # Contextualization -> Retrieval
    workflow.add_edge(
        "contextualize_question",
        "retrieve_documents"
    )

    # Retrieval -> Evaluation
    workflow.add_edge(
        "retrieve_documents",
        "evaluate_retrieval"
    )

    # Conditional routing
    workflow.add_conditional_edges(
        "evaluate_retrieval",
        route_after_evaluation,
        {
            "generate_answer": "generate_answer",
            "rewrite_query": "rewrite_query"
        }
    )

    # Retry retrieval after rewriting
    workflow.add_edge(
        "rewrite_query",
        "retrieve_documents"
    )

    # Workflow exit
    workflow.add_edge(
        "generate_answer",
        END
    )

    return workflow.compile()
