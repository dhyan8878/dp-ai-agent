
from typing import TypedDict, Any


class AgentState(TypedDict):

    question: str
    search_query: str

    documents: list[Any]

    is_relevant: bool

    retry_count: int
    max_retries: int

    answer: str
    sources: list[dict]
    evaluation_results: list[dict]