# 100% Local RAG Security Assistant

A full-stack, entirely free AI application designed to run on arbitrary consumer hardware. It reads and parses log directories without ever making network egress calls or relying on metered, paid APIs.

## 🗂️ How It Works (RAG in this System)

Retrieval-Augmented Generation (RAG) is a technique designed to grant Large Language Models specific memories or context without fine-tuning them.

In this pipeline:
1. **Logs to Vectors**: `ingestion/loader.py` chops `data/sample_logs.txt` into characters and converts them into numeric arrays via `HuggingFaceEmbeddings` running locally inside your machine's CPU/GPU.
2. **Database Storage**: These mathematical values are shoved into a tiny filesystem database managed by **FAISS**.
3. **Retrieval**: When a query hits `/ask`, FAISS grabs the top `K` most relevant arrays bridging the semantic gap between "SSH errors" and mathematical proximity.
4. **Generation**: We use a `system_prompt` wrapping `mistral` that strictly instructs the AI to *only* use the retrieved logs. It constructs the answer gracefully and securely offline.

## 🔧 Setup & Installation Commands

### 1. Install Ollama (The Brain)
You must install Ollama to serve the local inference model.
- Download it here: https://ollama.com/download
- Start the server (usually runs in the background automatically).
- **Download the default Mistral model**:
  ```bash
  ollama pull mistral
  ```

### 2. Prepare the Python Environment
```bash
# Enter the new folder
cd rag-security-assistant

# Create a clean virtual environment and install exactly the open-source pipeline
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. Run the Backend API (FastAPI)
The backend engine connects directly to Ollama running on your Mac's default port `:11434` and computes HuggingFace embeddings on boot.

```bash
source venv/bin/activate
chmod +x start.sh
./start.sh
```

### 4. Run the Frontend (Streamlit)
In a secondary terminal:
```bash
cd rag-security-assistant
source venv/bin/activate
streamlit run frontend/app.py
```

## ⚖️ Tradeoffs: Local Models vs API-Based (OpenAI)

Why run this setup instead of just pinging OpenAI?

### Pros of Local (This Repository)
- **100% Free**: Huggingface weights and Ollama run inside your RAM. You will not receive an `insufficient_quota` billing error.
- **Data Privacy**: Extremely sensitive infrastructure files (firewalls, kernel dumps, SSH access keys) never leave your laptop.

### Cons of Local
- **Performance Constraints**: Inference speeds are constrained linearly by your immediate GPU power/RAM configuration. OpenAI processes millions of compute transactions invisibly in seconds.
- **Hallucination Boundary**: Open-source 7B models (like `mistral:latest`) are very capable, but they struggle slightly more to comprehend highly-complex dense vector outputs compared to `GPT-4o`. We counter this by wrapping the agent inside a very restrictive deterministic prompt constraint.
