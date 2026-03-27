import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Application details
    PROJECT_NAME: str = "Local RAG Security Assistant"
    
    # HuggingFace & Ollama Local Settings
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    OLLAMA_MODEL: str = "mistral"
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    
    # RAG Settings
    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 200
    DEFAULT_TOP_K: int = 5
    
    # Directories
    INDEX_DIR: str = "data/faiss_index"
    LOGS_FILE_PATH: str = "data/sample_logs.txt"

    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()
