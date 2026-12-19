
import json
import re

from dp_ai_agent.search import RAGSearch
from dp_ai_agent.agents.state import AgentState
from dp_ai_agent.logger import get_logger

logger = get_logger(__name__)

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


def contextualize_question(state: AgentState, rag: RAGSearch):
    """
    Convert a follow-up question into a standalone question
    using previous conversation messages.
    """

    question = state["question"]
    chat_history = state.get("chat_history", [])

    # No previous conversation: use the original question.
    if not chat_history:
        logger.info("No conversation history. Using original question.")

        return {
            "contextual_question": question,
            "search_query": question
        }

    # Format conversation history for Gemini.
    history_text = "\n".join(
        f'{message["role"]}: {message["content"]}'
        for message in chat_history
    )

    prompt = f"""
You are a question contextualization assistant for a
document-based RAG system.

Your task is to convert the latest user question into a
standalone question using the conversation history.

CONVERSATION HISTORY:
{history_text}

LATEST USER QUESTION:
{question}

INSTRUCTIONS:

1. Resolve references such as "it", "they", "this", and "that"
   using the conversation history.
2. Preserve the original meaning and intent.
3. Do not answer the question.
4. Do not add information that is not supported by the conversation.
5. If the latest question is already standalone, keep it unchanged.
6. Return only the contextualized question.
"""

    logger.info("Contextualizing follow-up question")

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

    contextual_question = (
        response.choices[0].message.content or ""
    ).strip()

    if not contextual_question:
        contextual_question = question

    logger.info(
        "Contextualized question: %s",
        contextual_question
    )

    return {
        "contextual_question": contextual_question,
        "search_query": contextual_question
    }

def retrieve_documents(state: AgentState, rag: RAGSearch):
    """Retrieve relevant documents from the existing Qdrant collection."""

    # query = state.get("search_query") or state["question"]
    query = (
        state.get("search_query")
        or state.get("contextual_question")
        or state["question"]
    )
    logger.info("Retrieving documents for: %s",query)
    documents = rag.retrieve(query)

    logger.info("Retrieved documents: %d",len(documents))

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
        logger.info("No documents to evaluate")
        return {
            "documents": [],
            "is_relevant": False,
            "evaluation_results": []
        }

    relevant_documents = []
    evaluation_results = []

    # question = state["question"]
    question = (
        state.get("contextual_question")
        or state["question"]
    )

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

        logger.info("Evaluating document %d",index)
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
            logger.info(
                "RETRIEVAL EVALUATION | document=%d | page=%s | "
                "model_relevant=%s | accepted=%s | evidence_verified=%s | "
                "confidence=%.2f | reason=%s",
                index,
                doc.metadata.get("page_number", "Unknown"),
                relevant,
                accepted,
                len(verified_evidence) > 0,
                confidence,
                reason
            )

            if accepted:
                relevant_documents.append(doc)
                logger.info("[AGENT] Document %d: RELEVANT (confidence=%f)",index,confidence)
            else:
                logger.info("[AGENT] Document %d: NOT RELEVANT evidence not verified or relevance rejected",index)

            logger.info("[AGENT] Reason:%s",reason)
        except (json.JSONDecodeError, ValueError, TypeError) as exc:
            logger.exception("[AGENT] Document %d: Evaluation response invalid %s",index,exc )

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
            logger.exception("[AGENT] Document %d: Evaluation failes %s",index,exc )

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

    logger.info(
        "RETRIEVAL SUMMARY | total_docs=%s | relevant_docs=%s",
        len(documents),
        len(relevant_documents)
    )
    is_relevant = len(relevant_documents) > 0
    
    logger.info("[AGENT]Relevant documents %d/%d",len(relevant_documents),len(documents) )

    return {
        "documents": relevant_documents,
        "is_relevant": is_relevant,
        "evaluation_results": evaluation_results
    }


def rewrite_query(state: AgentState, rag: RAGSearch):
    """Rewrite the original question for another retrieval attempt."""

    logger.info("[AGENT] Rewriting search query")

    prompt = f"""
You are a search query optimization assistant.

Rewrite the user's question into a better semantic search query
for retrieving relevant passages from documents.

Original question:
{state.get("contextual_question") or state["question"]}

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
        rewritten_query = (
            state.get("contextual_question")
            or state["question"]
        )

    logger.info("[AGENT] Rewritten query:%s", rewritten_query)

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
        # Sort documents by source and page number.
        def document_sort_key(doc):
            source = doc.metadata.get(
                "document_name",
                doc.metadata.get("source", "Unknown")
            )

            page = doc.metadata.get(
                "page_number",
                doc.metadata.get("page_label",
                                 doc.metadata.get("page", 0))
            )

            try:
                page = int(page)
            except (ValueError, TypeError):
                page = 0

            return source, page

        ordered_documents = sorted(
            documents,
            key=document_sort_key
        )
        logger.info(
            "DOCUMENT ORDER BEFORE SORT: %s",
            [
                doc.metadata.get("page_number")
                for doc in documents
            ]
        )

        logger.info(
            "DOCUMENT ORDER AFTER SORT: %s",
            [
                doc.metadata.get("page_number")
                for doc in ordered_documents
            ]
        )
        # Build context using document/page order.
        context = rag.build_context(ordered_documents)

        answer = rag.generate_answer(
            user_query=(
                state.get("contextual_question")
                or state["question"]
            ),
            context=context
        )

        sources = rag.format_sources(ordered_documents)
    logger.info(
        "FINAL SOURCE ORDER: %s",
        [source.get("page") for source in sources]
    )

    logger.info("[AGENT] Final answer generated")

    return {
        "answer": answer,
        "sources": sources
    }
