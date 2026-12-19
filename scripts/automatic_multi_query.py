import json
import re

from dp_ai_agent.search import RAGSearch


def generate_query_variations(rag, original_query: str):
    """Ask Gemini to generate alternative search queries."""

    prompt = f"""
You are a search query generation assistant for a RAG system.

The source document is a practical guide about export procedures
and DGFT regulations in India.

Generate exactly 4 alternative search queries for the user's question.

Rules:
1. Preserve the original meaning and intent.
2. Use different wording and relevant terminology.
3. Do not answer the question.
4. Do not introduce unrelated topics.
5. Return only a valid JSON array of 4 strings.

Original question:
{original_query}

Example output:
[
  "alternative query 1",
  "alternative query 2",
  "alternative query 3",
  "alternative query 4"
]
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

    content = response.choices[0].message.content or ""

    # Remove Markdown code fences if Gemini returns them.
    content = re.sub(
        r"^```(?:json)?\s*|\s*```$",
        "",
        content.strip(),
        flags=re.IGNORECASE
    )

    try:
        queries = json.loads(content)
    except json.JSONDecodeError:
        raise ValueError(
            f"Gemini returned invalid JSON:\n{content}"
        )

    if not isinstance(queries, list) or not all(
        isinstance(q, str) and q.strip() for q in queries
    ):
        raise ValueError(
            f"Expected a JSON array of non-empty strings:\n{content}"
        )

    # Include the original query and remove duplicate variations.
    final_queries = [original_query]

    for query in queries:
        query = query.strip()

        if query.lower() not in {
            existing.lower() for existing in final_queries
        }:
            final_queries.append(query)

    return final_queries


def multi_query_retrieval(rag, queries, top_k=10):
    """Retrieve chunks for all queries and merge using RRF."""

    merged_results = {}

    for query in queries:

        print(f"\nSearching: {query}")

        results = rag.vector_store.similarity_search_with_score(
            query,
            k=top_k
        )

        for rank, (doc, score) in enumerate(results, start=1):

            page = doc.metadata.get("page_number")

            if page is None:
                page = doc.metadata.get("page_label")

            if page is None:
                page = doc.metadata.get("page")

                if isinstance(page, int):
                    page += 1

            source = doc.metadata.get(
                "document_name",
                doc.metadata.get("source", "Unknown")
            )

            key = (
                source,
                page,
                " ".join(doc.page_content.split())
            )

            if key not in merged_results:
                merged_results[key] = {
                    "source": source,
                    "page": page,
                    "content": doc.page_content,
                    "matches": []
                }

            merged_results[key]["matches"].append({
                "query": query,
                "rank": rank,
                "score": score
            })

    # Reciprocal Rank Fusion
    rrf_k = 60

    ranked_results = []

    for item in merged_results.values():

        rrf_score = sum(
            1 / (rrf_k + match["rank"])
            for match in item["matches"]
        )

        item["rrf_score"] = rrf_score
        ranked_results.append(item)

    ranked_results.sort(
        key=lambda x: x["rrf_score"],
        reverse=True
    )

    return ranked_results


def main():

    rag = RAGSearch(top_k=10)

    original_query = (
        "What documents are required for IEC registration?"
    )

    print("=" * 70)
    print("AUTOMATIC MULTI-QUERY RETRIEVAL")
    print("=" * 70)

    # Step 1: Generate alternative queries using Gemini.
    queries = generate_query_variations(
        rag,
        original_query
    )

    print("\nGenerated search queries:")

    for index, query in enumerate(queries, start=1):
        print(f"{index}. {query}")

    # Step 2: Retrieve and merge results using RRF.
    ranked_results = multi_query_retrieval(
        rag,
        queries,
        top_k=10
    )

    # Step 3: Display final ranked results.
    print("\n" + "=" * 70)
    print("FINAL RRF RANKING")
    print("=" * 70)

    print(f"\nTotal unique chunks: {len(ranked_results)}")

    for index, item in enumerate(ranked_results, start=1):

        print(f"\n{'-' * 70}")
        print(f"Rank: {index}")
        print(f"RRF Score: {item['rrf_score']:.6f}")
        print(f"Source: {item['source']}")
        print(f"Page: {item['page']}")

        print("\nMatched queries:")

        for match in item["matches"]:
            print(
                f"  Rank: {match['rank']} | "
                f"Similarity: {match['score']:.4f}"
            )
            print(f"  Query: {match['query']}")

        print("\nContent:")
        print(item["content"][:300].replace("\n", " "))


if __name__ == "__main__":
    main()
