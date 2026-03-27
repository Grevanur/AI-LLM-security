import os
from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_community.vectorstores import FAISS
from app.config import settings
from app.logger import get_logger

logger = get_logger(__name__)

def ingest_logs(file_path: str = settings.LOGS_FILE_PATH, index_dir: str = settings.INDEX_DIR):
    """
    Reads a text file, splits it into chunks, creates embeddings,
    and saves the FAISS index locally.
    """
    if not os.path.exists(file_path):
        logger.error(f"Log file not found at {file_path}")
        raise FileNotFoundError(f"Log file not found at {file_path}")

    logger.info(f"Loading document from {file_path}")
    loader = TextLoader(file_path)
    documents = loader.load()

    logger.info("Splitting documents into chunks")
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.CHUNK_SIZE,
        chunk_overlap=settings.CHUNK_OVERLAP,
    )
    docs = text_splitter.split_documents(documents)
    
    logger.info(f"Created {len(docs)} chunks. Initializing OpenAI embeddings...")
    embeddings = OpenAIEmbeddings(
        model=settings.EMBEDDING_MODEL,
        openai_api_key=settings.OPENAI_API_KEY
    )

    logger.info("Creating FAISS vector store")
    vector_store = FAISS.from_documents(docs, embeddings)

    logger.info(f"Saving FAISS index locally to {index_dir}")
    # Ensure directory exists
    os.makedirs(os.path.dirname(index_dir) if os.path.dirname(index_dir) else index_dir, exist_ok=True)
    vector_store.save_local(index_dir)
    
    logger.info("Ingestion complete!")
    return len(docs)

if __name__ == "__main__":
    # If run directly, run the ingestion manually
    ingest_logs()
