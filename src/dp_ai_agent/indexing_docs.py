from pathlib import Path
from dotenv import load_dotenv
from langchain_community.document_loaders import  PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

import os

BASE_DIR = Path(__file__).resolve().parents[2]
load_dotenv(BASE_DIR / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# print(Path(__file__).parent)

pdf_path = Path(__file__).parent / "documents/HOW-TO-EXPORT.pdf"

# # load the PDF document
loader = PyPDFLoader(pdf_path)

docs = loader.load()
# print("total documents:" ,docs[0])

#split the document into chunks
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=400,
)

chunks = text_splitter.split_documents(documents=docs)

print(chunks[10])
