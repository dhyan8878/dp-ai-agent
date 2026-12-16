
from dp_ai_agent.search import RAGSearch
from dp_ai_agent.agents.graph import build_rag_graph


def main():

    rag = RAGSearch(
        model="gemini-3.5-flash-lite",
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        qdrant_url="http://localhost:6333",
        collection_name="dp-ai-vector-docs",
        top_k=3
    )

    rag_graph = build_rag_graph(rag)

    # question = "What is the Importer Exporter Code (IEC)?"
    # question = "How long is the Importer Exporter Code (IEC) valid?" #page 11 should be accepted
    question = "What is the procedure for obtaining a driving licence?" # No relevant document.
    
    initial_state = {
        "question": question,
        "search_query": "",
        "documents": [],
        "is_relevant": False,
        "retry_count": 0,
        "max_retries": 1,
        "answer": "",
        "sources": [],
        "evaluation_results": []
    }

    print("\n========== AGENTIC RAG TEST ==========")
    print("Question:", question)

    result = rag_graph.invoke(initial_state)

    print("\n========== EVALUATION DETAILS ==========")

    for item in result.get("evaluation_results", []):
        print(f"\nPage: {item['page']}")
        print(f"Relevant: {item['relevant']}")
        print(f"Confidence: {item['confidence']}")
        print(f"Reason: {item['reason']}")
        print(f"Evidence verified: {item['evidence_verified']}")

        for quote in item["evidence"]:
            print(f"  Evidence: {quote}")
            
    print("\n========== FINAL ANSWER ==========")
    print(result.get("answer"))

    print("\n========== SOURCES ==========")

    for index, source in enumerate(
        result.get("sources", []), start=1
    ):
        print(f"\nSource {index}")
        print("Document:", source.get("source"))
        print("Page:", source.get("page"))
        print("Content:", source.get("page_content", "")[:300])

    print("\nRetry count:", result.get("retry_count"))

    print("\n========== TEST COMPLETED ==========")


if __name__ == "__main__":
    main()
