
from dp_ai_agent.search import RAGSearch


def main():
    rag = RAGSearch(top_k=10)

    queries = [
        "What documents are required for IEC registration?",
        "Which documents must an exporter submit when applying for an Importer Exporter Code?",
        "List the proofs and details needed to obtain an IEC.",
        "What is the procedure for IEC registration?"
    ]

    merged_results = {}

    for query in queries:
        print(f"\nSearching: {query}")

        results = rag.vector_store.similarity_search_with_score(
            query,
            k=10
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

            # Identify a chunk using its source, page and content.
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

    # Highest RRF score first
    ranked_results.sort(
        key=lambda x: x["rrf_score"],
        reverse=True
    )
    print("\n" + "=" * 70)
    print("MULTI-QUERY RETRIEVAL RESULTS")
    print("=" * 70)

    print(f"\nTotal unique chunks retrieved: {len(merged_results)}")
    for index, item in enumerate(ranked_results, start=1):
        print(f"\n{'-' * 70}")
        print(f"Result: {index}")
        print(f"Source: {item['source']}")
        print(f"Page: {item['page']}")

        print("\nMatched queries:")
        print(f"RRF Score: {item['rrf_score']:.6f}")

        for match in item["matches"]:
            print(
                f"  Rank: {match['rank']} | "
                f"Score: {match['score']:.4f}"
            )
            print(f"  Query: {match['query']}")

        print("\nContent:")
        print(item["content"][:300].replace("\n", " "))


if __name__ == "__main__":
    main()
