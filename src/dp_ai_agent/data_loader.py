from pathlib import Path
from dotenv import load_dotenv
from langchain_community.document_loaders import  PyPDFLoader
from typing import List,Any

def load_all_documents(data_directory:str)-> List[Any]:
    """
    Load all documents from the data_directory and convert into the langchain document structure
    supported: pdf (later add for text,csv,excel,json etc)
    """
    # project root data folder
    data_path = Path(data_directory).resolve()
    print(f"\n[DEBUG]: Data path:{data_path}")
    documents=[]

    #pdf files
    pdf_files= list(data_path.glob('**/*.pdf'))
    print(f"\n[DEBUG] Total pdf found:{len(pdf_files)} PDF files {[str(f) for f in pdf_files]}")

    for pdf_file in pdf_files:
        print(f"\nLoading PDF file:{pdf_file}")
        try:
            # # load the PDF document
            loader = PyPDFLoader(str(pdf_file))
            docs = loader.load()
            print(f"\n[DEBUG] Loaded {len(docs)} from pdf file:{pdf_file}")
            documents.extend(docs)
        except Exception as e:
            print(f"\n[ERROR] Failed to load PDF {pdf_file}:{e}") 

    return documents


