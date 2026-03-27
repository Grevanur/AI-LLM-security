import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Application details
    PROJECT_NAME: str = "LLM-Powered Security Assistant"
    API_V1_STR: str = "/api/v1"
    
    # OpenAI & Langchain Settings
    OPENAI_API_KEY: str = os.environ.get("OPENAI_API_KEY", "")
    EMBEDDING_MODEL: str = "text-embedding-3-small"
    CHAT_MODEL: str = "gpt-3.5-turbo"
    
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
