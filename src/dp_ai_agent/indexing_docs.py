
from pathlib import Path

from qdrant_client import QdrantClient

from dp_ai_agent.data_loader import load_all_documents
from dp_ai_agent.embedding import EmbeddingPipeline
from dp_ai_agent.logger import get_logger

logger =  get_logger("__name__")


# --------------------------------------------------
# Configuration
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIRECTORY = PROJECT_ROOT / "data"

PDF_DIRECTORY = DATA_DIRECTORY / "pdf"

QDRANT_URL = "http://localhost:6333"

COLLECTION_NAME = "dp-ai-vector-docs"

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200


# --------------------------------------------------
# Main indexing pipeline
# --------------------------------------------------

def index_documents():

    logger.info("========== DOCUMENT INDEXING STARTED ==========")

    # 1. Check PDF directory
    if not PDF_DIRECTORY.exists():
        raise FileNotFoundError(
            f"PDF directory not found: {PDF_DIRECTORY}"
        )

    # 2. Check Qdrant connection
    qdrant = QdrantClient(url=QDRANT_URL)

    try:
        logger.info("Connected to Qdrant")

        # Prevent accidental duplicate indexing
        if qdrant.collection_exists(COLLECTION_NAME):
            raise RuntimeError(
                f"Collection '{COLLECTION_NAME}' already exists. "
                "Indexing stopped to avoid duplicate records. "
                "Use a new collection name or explicitly remove "
                "the existing collection before re-indexing."
            )

        # 3. Load PDF documents
        logger.info("[STEP 1] Loading PDF documents")

        documents = load_all_documents(str(PDF_DIRECTORY))

        if not documents:
            raise ValueError("No PDF documents were loaded")

        logger.info("[SUCCESS] Loaded %d PDF pages",len(documents))

        # Add consistent metadata
        for document in documents:

            source = document.metadata.get("source", "")

            document.metadata["document_name"] = Path(
                source
            ).name

            # PyPDFLoader page is zero-based
            page_index = document.metadata.get("page")

            if page_index is not None:
                document.metadata["page_number"] = int(
                    page_index
                ) + 1

        # 4. Initialize embedding pipeline
        logger.info("[STEP 2] Initializing embedding pipeline")

        pipeline = EmbeddingPipeline(
            model_name=EMBEDDING_MODEL,
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP,
            qdrant_url=QDRANT_URL,
            collection_name=COLLECTION_NAME
        )

        # 5. Chunk documents
        logger.info("[STEP 3] Splitting documents into chunks")

        chunks = pipeline.chunk_documents(documents)

        if not chunks:
            raise ValueError("No document chunks were generated")

        logger.info("[SUCCESS] Generated %d chunks",len(chunks))

        # 6. Generate embeddings and store in Qdrant
        logger.info("[STEP 4] Generating embeddings and storing")

        pipeline.store_documents(chunks)

        # 7. Verify collection
        collection_info = qdrant.get_collection(
            COLLECTION_NAME
        )

        logger.info("========== INDEXING SUMMARY ==========")

        logger.info("PDF pages loaded : %d",len(documents))
        logger.info("Chunks generated : %d",len(chunks))
        logger.info("Qdrant collection: %s",COLLECTION_NAME)
        logger.info("Stored points    : %d",{collection_info.points_count})

        logger.info("[SUCCESS] Document indexing completed")

    finally:
        qdrant.close()


if __name__ == "__main__":
    index_documents()
