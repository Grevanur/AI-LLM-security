import os
from langchain_community.llms import Ollama
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS

try:
    from langchain.chains import create_retrieval_chain
    from langchain.chains.combine_documents import create_stuff_documents_chain
except ImportError:
    # Handle langchain v0.2+ namespace splits if pip resolves strangely downstream
    from langchain_classic.chains import create_retrieval_chain
    from langchain_classic.chains.combine_documents import create_stuff_documents_chain
    
from langchain_core.prompts import ChatPromptTemplate
from app.config import settings
from app.logger import get_logger
from ingestion.loader import ingest_logs

logger = get_logger(__name__)

# Strict prompt strictly adhering to offline constraints
system_prompt = (
    "Answer ONLY using the provided context.\n"
    "If the answer is not found, say:\n"
    "'I could not find relevant information in the logs.'\n\n"
    "Context: {context}"
)

class RAGPipeline:
    def __init__(self):
        self.vector_store = None
        self.retrieval_chain = None
        
        # Auto-initialize FAISS if not present
        if not os.path.exists(os.path.join(settings.INDEX_DIR, "index.faiss")):
            logger.info("FAISS index not found. Generating new index locally...")
            ingest_logs()
        
        self.initialize_chain()

    def initialize_chain(self):
        """Loads FAISS index and builds the LLM Langchain Retrieval Chain."""
        logger.info(f"Setting up HuggingFace embeddings ({settings.EMBEDDING_MODEL})")
        embeddings = HuggingFaceEmbeddings(model_name=settings.EMBEDDING_MODEL)

        try:
            self.vector_store = FAISS.load_local(
                settings.INDEX_DIR, 
                embeddings, 
                allow_dangerous_deserialization=True
            )
        except Exception as e:
            logger.error(f"Error loading FAISS index: {e}")
            raise e

        # Initialize local Ollama Model (Requires Ollama running on default :11434)
        logger.info(f"Connecting to local Ollama model '{settings.OLLAMA_MODEL}' at {settings.OLLAMA_BASE_URL}")
        llm = Ollama(
            model=settings.OLLAMA_MODEL, 
            base_url=settings.OLLAMA_BASE_URL,
            temperature=0 # Ensures strict factual outputs bounds
        )

        prompt = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            ("human", "{input}"),
        ])

        question_answer_chain = create_stuff_documents_chain(llm, prompt)
        self.retrieval_chain = create_retrieval_chain(
            self.vector_store.as_retriever(search_kwargs={"k": settings.DEFAULT_TOP_K}), 
            question_answer_chain
        )

    def query(self, user_question: str, top_k: int = None) -> dict:
        """
        Executes a user query against the local RAG pipeline.
        """
        if top_k is not None and top_k != settings.DEFAULT_TOP_K:
            logger.debug(f"Dynamic top_k override: {top_k}")
            temp_retrieval_chain = create_retrieval_chain(
                self.vector_store.as_retriever(search_kwargs={"k": top_k}), 
                self.retrieval_chain.combine_docs_chain
            )
            return temp_retrieval_chain.invoke({"input": user_question})
            
        return self.retrieval_chain.invoke({"input": user_question})

# Global instance for API utilization
rag_engine = None

def get_rag_engine() -> RAGPipeline:
    global rag_engine
    if rag_engine is None:
        logger.info("Bootstrapping complete local RAG pipeline")
        rag_engine = RAGPipeline()
    return rag_engine
