from typing import List
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_qdrant import QdrantVectorStore
from dp_ai_agent.logger import get_logger

logger =  get_logger("__name__")

class EmbeddingPipeline:

    def __init__(
        self,
        model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
        qdrant_url: str = "http://localhost:6333",
        collection_name: str = "dp-ai-vector-docs"
    ):

        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.collection_name = collection_name
        self.qdrant_url = qdrant_url

        # Initialize embedding model
        self.embeddings = HuggingFaceEmbeddings(
            model_name=model_name,
            model_kwargs={"device": "cpu"},
            encode_kwargs={
                "batch_size": 32,
                "normalize_embeddings": True
            }
        )

        logger.info("Loaded embedding model:%s", model_name)

    # Split documents
    def chunk_documents(self, documents: List[Document]) -> List[Document]:

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            separators=["\n\n", "\n", " ", ""]
        )

        chunks = splitter.split_documents(documents)

        logger.info("Created %d chunks",len(chunks))

        return chunks

    # Store vectors in Qdrant
    def store_documents(self, chunks: List[Document]):

        vector_store = QdrantVectorStore.from_documents(
            documents=chunks,
            embedding=self.embeddings,
            collection_name=self.collection_name,
            url=self.qdrant_url,
            distance="Cosine",
        )

        logger.info("[SUCCESS] Stored %d chunks in Qdrant",len(chunks))

        return vector_store

    # Connect to existing collection
    def get_vector_store(self):

        return QdrantVectorStore.from_existing_collection(
            embedding=self.embeddings,
            collection_name=self.collection_name,
            url=self.qdrant_url,
        )

    # Search documents
    def search(self, query: str, limit: int = 5):

        vector_store = self.get_vector_store()

        results = vector_store.similarity_search_with_score(
            query,
            k=limit
        )

        return results