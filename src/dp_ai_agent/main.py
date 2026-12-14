from dp_ai_agent.data_loader import load_all_documents
from dp_ai_agent.embedding import EmbeddingPipeline
from dp_ai_agent.search import RAGSearch 

def main() -> None:
    rag = RAGSearch(
            model="gemini-3.5-flash-lite",
            model_name="sentence-transformers/all-MiniLM-L6-v2",
            qdrant_url="http://localhost:6333",
            collection_name="dp-ai-vector-docs",
            top_k=3
        )

    rag.chat()

    # docs=load_all_documents("data")
    # print(f"\nContent:{docs[1].page_content.strip()}")
    # print(f"\nMetadata:{docs[1].metadata}")
    # chunks = embedding_pipeline().chunk_documents(documents = docs)
    # chunkvectors= embedding_pipeline().embed_chunks(chunks=chunks)
    # print(chunkvectors)

    # Assume documents are already loaded using your PDF loader

    # pipeline = EmbeddingPipeline(
    #     collection_name="dp-ai-vector-docs",
    #     qdrant_url="http://localhost:6333"
    # )

    # chunks = pipeline.chunk_documents(docs)

    # pipeline.store_documents(chunks)

    # # results = pipeline.search(
    # #     "How many Export Promotion Councils are mentioned in the guide?",
    # #     limit=5
    # # )
    
    # # print("\n:======:SEARCH RESULT:======")

    # # for doc, score in results:
    # #     print("\n-----:DOC FOUND:-----")
    # #     print("\nScore:", score)
    # #     print("Page:", doc.metadata.get("page"))
    # #     print("Content:", doc.page_content)

if __name__ == "__main__":
    main()
