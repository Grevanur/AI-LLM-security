import os
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_community.vectorstores import FAISS
from langchain_classic.chains import create_retrieval_chain
from langchain_classic.chains.combine_documents import create_stuff_documents_chain
from langchain_core.prompts import ChatPromptTemplate
from app.config import settings
from app.logger import get_logger
from ingestion.loader import ingest_logs

logger = get_logger(__name__)

# Basic system prompt for the security assistant ensuring no hallucination
system_prompt = (
    "You are a specialized cybersecurity log analysis assistant.\n"
    "Use the following pieces of retrieved log context to answer the user's question.\n"
    "If the answer is not contained within the logs, or you don't know the answer, "
    "explicitly state that you don't know and do not guess or hallucinate.\n"
    "Summarize activity logically, highlighting suspicious behavior such as failed "
    "logins, repeated attempts, or strange access patterns.\n"
    "Keep responses concise and professional.\n\n"
    "Context: {context}"
)

class RAGPipeline:
    def __init__(self):
        self.vector_store = None
        self.retrieval_chain = None
        
        # Check if the FAISS index exists; if not, generate it
        if not os.path.exists(os.path.join(settings.INDEX_DIR, "index.faiss")):
            logger.info("FAISS index not found. Generating new index...")
            ingest_logs()
        
        self.initialize_chain()

    def initialize_chain(self):
        """Loads FAISS index and builds the LLM Langchain Retrieval Chain."""
        logger.info("Initializing vector embeddings and vector store")
        embeddings = OpenAIEmbeddings(
            model=settings.EMBEDDING_MODEL,
            openai_api_key=settings.OPENAI_API_KEY
        )

        try:
            self.vector_store = FAISS.load_local(
                settings.INDEX_DIR, 
                embeddings, 
                allow_dangerous_deserialization=True # required for FAISS local loading in recent versions
            )
        except Exception as e:
            logger.error(f"Error loading FAISS index: {e}")
            raise e

        logger.info("Setting up LangChain retrieval components")
        llm = ChatOpenAI(
            model=settings.CHAT_MODEL,
            temperature=0, # keep deterministic for security log analysis
            openai_api_key=settings.OPENAI_API_KEY
        )

        prompt = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            ("human", "{input}"),
        ])

        # Stuff documents chain takes list of docs and format them into prompt
        question_answer_chain = create_stuff_documents_chain(llm, prompt)
        
        # Build final retrieval chain linking retriever + final QA chain
        self.retrieval_chain = create_retrieval_chain(
            self.vector_store.as_retriever(search_kwargs={"k": settings.DEFAULT_TOP_K}), 
            question_answer_chain
        )

    def query(self, user_question: str, top_k: int = None) -> dict:
        """
        Executes a user query against the RAG pipeline.
        
        Optionally override the top_k value for config flexibility.
        """
        if top_k is not None and top_k != settings.DEFAULT_TOP_K:
            # Recreate chain with new retriever settings if top_k changed dynamically
            logger.debug(f"Dynamic top_k override: {top_k}")
            temp_retrieval_chain = create_retrieval_chain(
                self.vector_store.as_retriever(search_kwargs={"k": top_k}), 
                self.retrieval_chain.combine_docs_chain
            )
            return temp_retrieval_chain.invoke({"input": user_question})
            
        # Default run
        return self.retrieval_chain.invoke({"input": user_question})

# Global pipeline instance to be used by the FastAPI routes
rag_engine = None

def get_rag_engine() -> RAGPipeline:
    global rag_engine
    if rag_engine is None:
        logger.info("Bootstrapping complete RAG pipeline")
        rag_engine = RAGPipeline()
    return rag_engine
