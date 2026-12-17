from pathlib import Path
from dotenv import load_dotenv
from langchain_community.document_loaders import  PyPDFLoader
from typing import List,Any
from dp_ai_agent.logger import get_logger

logger = get_logger("__name__")

def load_all_documents(data_directory:str)-> List[Any]:
    """
    Load all documents from the data_directory and convert into the langchain document structure
    supported: pdf (later add for text,csv,excel,json etc)
    """
    # project root data folder
    data_path = Path(data_directory).resolve()
    logger.debug("Data path:%s",data_path)
    documents=[]

    #pdf files
    pdf_files= list(data_path.glob('**/*.pdf'))
    logger.debug("Data path:%s",data_path)
    logger.debug("Total PDF files found: %d | Files: %s",
                    len(pdf_files),
                    [str(f) for f in pdf_files]
                )

    for pdf_file in pdf_files:
        logger.info("Loading PDF file:%s",pdf_file)
        try:
            # # load the PDF document
            loader = PyPDFLoader(str(pdf_file))
            docs = loader.load()
            logger.debug("Loaded %d from pdf file:%s",len(docs),pdf_file)
            documents.extend(docs)
        except Exception as e:
            logger.exception("Failed to load PDF %s:%s", pdf_file,e) 

    return documents


