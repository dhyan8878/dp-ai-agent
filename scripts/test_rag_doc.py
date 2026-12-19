
from dp_ai_agent.search import RAGSearch

rag = RAGSearch(
    model="gemini-3.5-flash-lite",
    model_name="sentence-transformers/all-MiniLM-L6-v2",
    qdrant_url="http://localhost:6333",
    collection_name="dp-ai-vector-docs",
    top_k=10,
)

questions = [
    "What is the Niryat Bandhu Scheme?",
    "What is the procedure for obtaining an Importer Exporter Code (IEC)?",
    "What documents are required for IEC registration?",
    "What are the responsibilities of an exporter?",
    "What benefits does the Niryat Bandhu Scheme provide?",
]

for question in questions:
    print("\n" + "=" * 90)
    print("QUESTION:", question)
    print("=" * 90)

    documents = rag.retrieve(question)

    for index, doc in enumerate(documents, start=1):
        print(f"\n--- RESULT {index} ---")
        print("Source:", doc.metadata.get("document_name"))
        print("Page:", doc.metadata.get("page_number"))
        print("Content:", doc.page_content[:700])

