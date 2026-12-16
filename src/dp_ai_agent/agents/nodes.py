
import json
import re

from dp_ai_agent.search import RAGSearch
from dp_ai_agent.agents.state import AgentState


MAX_RETRIES = 1

def normalize_text_for_match(text: str) -> str:
    """Normalize whitespace and case for evidence matching."""
    return re.sub(r"\s+", " ", text).casefold().strip()


def parse_json_response(response_text: str) -> dict:
    """Parse JSON returned by Gemini, including fenced JSON responses."""
    cleaned = response_text.strip()

    # Remove optional Markdown code fences.
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)

    return json.loads(cleaned)


def retrieve_documents(state: AgentState, rag: RAGSearch):
    """Retrieve relevant documents from the existing Qdrant collection."""

    query = state.get("search_query") or state["question"]

    print(f"\n[AGENT] Retrieving documents for: {query}")

    documents = rag.retrieve(query)

    print(f"[AGENT] Retrieved {len(documents)} documents")

    return {
        "documents": documents
    }




def evaluate_retrieval(state: AgentState, rag: RAGSearch):
    """
    Evaluate each retrieved passage separately.

    A passage is accepted only when:
    1. Gemini marks it relevant.
    2. Gemini provides at least one evidence quotation.
    3. At least one quotation can be found in the original passage.
    """

    documents = state.get("documents", [])

    if not documents:
        print("[AGENT] No documents to evaluate")
        return {
            "documents": [],
            "is_relevant": False,
            "evaluation_results": []
        }

    relevant_documents = []
    evaluation_results = []

    question = state["question"]

    for index, doc in enumerate(documents, start=1):

        page_content = doc.page_content

        prompt = f"""
You are evaluating a passage retrieved from a document
for a document-based question-answering system.

USER QUESTION:
{question}

DOCUMENT PASSAGE:
{page_content}

Your task:
Determine whether this passage contains information that
directly helps answer the user's question.

Mark relevant only when:
- The passage contains useful factual information that answers
  the question or supports an important part of the answer.
- The information is actually present in this passage.

Mark NOT relevant when:
- The passage only mentions the topic incidentally.
- It is a table of contents, heading, index, or list of topics.
- It discusses a related topic but does not help answer the question.
- It contains no useful answer-bearing information.
- You are uncertain.

For a relevant passage, provide one or more short, exact quotations
copied from the passage as evidence.

Do not invent or paraphrase evidence quotations.

Return ONLY valid JSON in this exact structure:

{{
  "relevant": true,
  "reason": "Short explanation",
  "confidence": 0.95,
  "evidence": [
    "Exact quotation copied from the passage"
  ]
}}

For an irrelevant passage, return:

{{
  "relevant": false,
  "reason": "Short explanation",
  "confidence": 0.95,
  "evidence": []
}}
"""

        print(f"\n[AGENT] Evaluating document {index}")

        try:
            response = rag.client.chat.completions.create(
                model=rag.model,
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0
            )

            response_text = (
                response.choices[0].message.content or ""
            )

            evaluation = parse_json_response(response_text)

            # Validate the response structure.
            relevant = evaluation.get("relevant")
            reason = evaluation.get("reason", "")
            confidence = evaluation.get("confidence", 0)
            evidence = evaluation.get("evidence", [])

            if not isinstance(relevant, bool):
                raise ValueError("'relevant' must be a boolean")

            if not isinstance(confidence, (int, float)):
                raise ValueError("'confidence' must be numeric")

            if not 0 <= confidence <= 1:
                raise ValueError("'confidence' must be between 0 and 1")

            if not isinstance(evidence, list):
                raise ValueError("'evidence' must be a list")

            # Verify evidence against the original passage.
            normalized_passage = normalize_text_for_match(page_content)

            verified_evidence = [
                quote for quote in evidence
                if isinstance(quote, str)
                and quote.strip()
                and normalize_text_for_match(quote)
                in normalized_passage
            ]

            # A relevant decision without verifiable evidence is rejected.
            accepted = relevant and len(verified_evidence) > 0

            result = {
                "document_index": index,
                "page": doc.metadata.get(
                    "page_number",
                    doc.metadata.get(
                        "page_label",
                        doc.metadata.get("page", "Unknown")
                    )
                ),
                "source": doc.metadata.get(
                    "document_name",
                    doc.metadata.get("source", "Unknown")
                ),
                "relevant": accepted,
                "reason": reason,
                "confidence": confidence,
                "evidence": verified_evidence,
                "evidence_verified": len(verified_evidence) > 0
            }

            evaluation_results.append(result)

            if accepted:
                relevant_documents.append(doc)
                print(
                    f"[AGENT] Document {index}: RELEVANT "
                    f"(confidence={confidence:.2f})"
                )
            else:
                print(
                    f"[AGENT] Document {index}: NOT RELEVANT "
                    f"(evidence not verified or relevance rejected)"
                )

            print(f"[AGENT] Reason: {reason}")

        except (json.JSONDecodeError, ValueError, TypeError) as exc:
            print(
                f"[AGENT] Document {index}: Evaluation response "
                f"invalid: {exc}"
            )

            evaluation_results.append({
                "document_index": index,
                "page": doc.metadata.get("page_number", "Unknown"),
                "source": doc.metadata.get("source", "Unknown"),
                "relevant": False,
                "reason": f"Invalid evaluation response: {exc}",
                "confidence": 0,
                "evidence": [],
                "evidence_verified": False
            })

        except Exception as exc:
            print(
                f"[AGENT] Document {index}: Evaluation failed: {exc}"
            )

            evaluation_results.append({
                "document_index": index,
                "page": doc.metadata.get("page_number", "Unknown"),
                "source": doc.metadata.get("source", "Unknown"),
                "relevant": False,
                "reason": f"Evaluation failed: {exc}",
                "confidence": 0,
                "evidence": [],
                "evidence_verified": False
            })

    is_relevant = len(relevant_documents) > 0

    print(
        f"\n[AGENT] Relevant documents: "
        f"{len(relevant_documents)}/{len(documents)}"
    )

    return {
        "documents": relevant_documents,
        "is_relevant": is_relevant,
        "evaluation_results": evaluation_results
    }


def rewrite_query(state: AgentState, rag: RAGSearch):
    """Rewrite the original question for another retrieval attempt."""

    print("[AGENT] Rewriting search query")

    prompt = f"""
You are a search query optimization assistant.

Rewrite the user's question into a better semantic search query
for retrieving relevant passages from documents.

Original question:
{state["question"]}

Previous search query:
{state.get("search_query", state["question"])}

Return only the rewritten search query.
Do not answer the question.
"""

    response = rag.client.chat.completions.create(
        model=rag.model,
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.2
    )

    rewritten_query = (
        response.choices[0].message.content or ""
    ).strip()

    if not rewritten_query:
        rewritten_query = state["question"]

    print(f"[AGENT] Rewritten query: {rewritten_query}")

    return {
        "search_query": rewritten_query,
        "retry_count": state.get("retry_count", 0) + 1
    }


def generate_answer(state: AgentState, rag: RAGSearch):
    """Generate the final answer using retrieved document context."""

    documents = state.get("documents", [])

    if not documents or not state.get("is_relevant", False):
        answer = "I don't know based on the provided document."
        sources = []

    else:
        context = rag.build_context(documents)

        answer = rag.generate_answer(
            user_query=state["question"],
            context=context
        )

        sources = rag.format_sources(documents)

    print("[AGENT] Final answer generated")

    return {
        "answer": answer,
        "sources": sources
    }
