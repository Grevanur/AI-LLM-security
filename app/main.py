import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List

from app.config import settings
from app.logger import get_logger
from rag.pipeline import get_rag_engine
from ingestion.loader import ingest_logs

logger = get_logger(__name__)

# System lifecycle
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting up FastAPI application...")
    # Initialize RAG Pipeline (which builds the FAISS index if missing)
    if not settings.OPENAI_API_KEY:
        logger.error("OPENAI_API_KEY is not set in the environment.")
    else:
        try:
            get_rag_engine()
        except Exception as e:
            logger.error(f"Failed to bootstrap RAG engine: {e}")
            raise e
    yield
    logger.info("Shutting down FastAPI application...")

app = FastAPI(title=settings.PROJECT_NAME, version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class QueryRequest(BaseModel):
    query: str
    top_k: Optional[int] = settings.DEFAULT_TOP_K

class DocumentInfo(BaseModel):
    page_content: str
    source: str

class QueryResponse(BaseModel):
    answer: str
    sources: List[DocumentInfo]
    
@app.get("/")
def read_root():
    return {"message": "Welcome to the SecGPT API. Use POST /ask to query the logs."}

@app.get("/health")
def health_check():
    return {"status": "ok", "app": settings.PROJECT_NAME}

@app.post("/ask", response_model=QueryResponse)
def ask_question(request: QueryRequest):
    """
    RAG Endpoint: Retrieves context and generates an LLM answer for a log query.
    """
    if not settings.OPENAI_API_KEY:
         raise HTTPException(status_code=500, detail="OPENAI_API_KEY is not configured on the server. Please set the environment variable and restart.")

    if not request.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty.")
        
    logger.info(f"Received query: '{request.query}' with top_k={request.top_k}")
    try:
        engine = get_rag_engine()
        result = engine.query(request.query, request.top_k)
        
        answer = result.get("answer", "No response generated.")
        source_documents = result.get("context", [])
        
        sources_info = []
        for doc in source_documents:
            # We truncate page_content slightly for API response size
            content = doc.page_content[:500] + "..." if len(doc.page_content) > 500 else doc.page_content
            sources_info.append(DocumentInfo(
                page_content=content,
                source=doc.metadata.get("source", "Unknown")
            ))
            
        return QueryResponse(answer=answer, sources=sources_info)
        
    except Exception as e:
        logger.error(f"Error processing query: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/upload-logs")
async def upload_new_logs(file: UploadFile = File(...)):
    """
    Bonus: Upload new log files dynamically, append to local txt, and re-ingest pipeline.
    """
    if not file.filename.endswith(".txt"):
        raise HTTPException(status_code=400, detail="Only .txt files are allowed.")
    
    try:
        content = await file.read()
        log_content = content.decode("utf-8")
        
        # Append to existing simple database
        with open(settings.LOGS_FILE_PATH, "a") as f:
            f.write("\n\n# -- Uploaded log -- \n")
            f.write(log_content)
            
        logger.info(f"Appended uploaded file '{file.filename}' to logs. Re-ingesting...")
        num_docs = ingest_logs()
        
        # Refresh the global engine
        global rag_engine
        import rag.pipeline as rag_module
        rag_module.rag_engine = rag_module.RAGPipeline()
        
        return {"status": "success", "message": f"Successfully ingested {num_docs} new chunks"}
        
    except Exception as e:
        logger.error(f"Error handling file upload: {e}")
        raise HTTPException(status_code=500, detail=str(e))
