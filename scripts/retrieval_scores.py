
from dp_ai_agent.search import RAGSearch

rag = RAGSearch(top_k=10)

questions = [
    "What documents are required for IEC registration?",

    "Which documents must an exporter submit "
    "when applying for an Importer Exporter Code?",

    "List the proofs and details needed to obtain an IEC.",

    "What is the procedure for IEC registration?"
]
for question in questions:
    print("\n" + "=" * 90)
    print("QUESTION:", question)
    print("=" * 90)

    results = rag.vector_store.similarity_search_with_score(
        question,
        k=10,
    )

    for rank, (doc, score) in enumerate(results, start=1):
        print(f"\nRank: {rank}")
        print(f"Similarity score: {score:.4f}")
        print(f"Page: {doc.metadata.get('page_number')}")
        print(f"Source: {doc.metadata.get('document_name')}")
        print(f"Content: {doc.page_content}")
