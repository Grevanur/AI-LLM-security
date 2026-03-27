# LLM-Powered Security Assistant using Retrieval-Augmented Generation (RAG)

A full-stack, production-ready AI application that analyzes application, network, and firewall logs, empowering users to intuitively query system status using Natural Language.

## Architecture & Data Flow

This application is modularized to mimic a production AI system pipeline:

1. **Ingestion (`ingestion/loader.py`)**:
   Reads logs (`data/sample_logs.txt`) utilizing Langchain's TextLoader. It processes character splitting via `RecursiveCharacterTextSplitter` and embeds chunks using **OpenAI Embeddings**. Finally, vectors are dumped into a locally persisted index via **FAISS** (`data/faiss_index/`).

2. **RAG Core (`rag/pipeline.py`)**:
   Implements a retrieval architecture wrapping a LangChain document chain. It queries FAISS for top-k nearest embedded vectors and constructs a contextual prompt alongside the user's natural language input. Setting `temperature=0` explicitly anchors generation to factual log snippets, ensuring grounded metrics rather than AI hallucination. It automatically provisions the index if the database is missing upon API launch.

3. **Backend API (`app/main.py`)**:
   A modularized RESTful **FastAPI** server that intercepts frontend intent.
   - `POST /ask`: Triggers retrieval and returns structured answers coupled with verifiable log sources.
   - `POST /upload-logs`: (Bonus Feature) dynamically appends fresh textual logs and re-triggers FAISS ingestion incrementally without downtime.

4. **Frontend (`frontend/app.py`)**:
   A sleek user-facing interface engineered using **Streamlit**. Designed as a generic internal tooling/SaaS-like portal maintaining local conversational history and rendering the FAISS contextual references used for its answers natively beneath chats.

---

## 🚀 Running The Application Locally

### 1. Prerequisites
- Python 3.10+
- OpenAI API Key

### 2. Environment Setup
```bash
# Clone the repository and travel to root
cd AI-LLM

# Start a virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Export your keys
export OPENAI_API_KEY="sk-....."
```

### 3. Launching the Modules

The application utilizes decoupled boundaries.
First, run **FastAPI** in terminal 1:
```bash
# The index will automatically be built using data/sample_logs.txt internally!
uvicorn app.main:app --reload
```

Then, run the **Streamlit** user interface in terminal 2:
```bash
streamlit run frontend/app.py
```
> The web interface will bind to `http://localhost:8501`. Try asking about recent auth failures or firewall rejections to see the RAG logic in action!

---

## 🐳 Docker Deployment Strategy

The Docker configuration relies strictly on publishing the **Backend API**.
The UI can be distributed statically or containerized manually in supplementary architectures (like Docker Compose).

### Building

```bash
# Provide a tag
docker build -t secgpt-backend .
```

### Running Locally
```bash
docker run -e OPENAI_API_KEY="sk-..." -p 8000:8000 secgpt-backend
```

---

## ☁️ Azure Deployment Guide

You can smoothly deploy the Dockerized Python logic directly to **Azure App Services**, linking the container via **Azure Container Registry (ACR)**.

### Step 1: Push Image to Azure Container Registry (ACR)
Initialize Azure CLI and connect to your ACR:

```bash
# 1. Login to Azure
az login

# 2. Create an ACR (If you don't already have one)
RESOURCE_GROUP="my-rag-rg"
ACR_NAME="myragregistry"
az group create --name $RESOURCE_GROUP --location eastus
az acr create --resource-group $RESOURCE_GROUP --name $ACR_NAME --sku Basic

# 3. Login to your explicit ACR
az acr login --name $ACR_NAME

# 4. Tag the locally built container against your Azure namespace
docker tag secgpt-backend $ACR_NAME.azurecr.io/secgpt-backend:v1

# 5. Push!
docker push $ACR_NAME.azurecr.io/secgpt-backend:v1
```

### Step 2: Deploy to Azure App Service (Linux Web App)
You can directly spin up a container runtime serving the API dynamically.

```bash
# 1. Create App Service deployment plan referencing Linux
APP_PLAN="rag-app-plan"
az appservice plan create --name $APP_PLAN --resource-group $RESOURCE_GROUP --sku B1 --is-linux

# 2. Provision the Web App targeting your new ACR repository image
APP_NAME="secgpt-backend-api"
az webapp create --resource-group $RESOURCE_GROUP --plan $APP_PLAN --name $APP_NAME --deployment-container-image-name $ACR_NAME.azurecr.io/secgpt-backend:v1

# 3. CRITICAL: Inject your OpenAI key directly into the configuration module silently 
az webapp config appsettings set --resource-group $RESOURCE_GROUP --name $APP_NAME --settings OPENAI_API_KEY="sk-..." WEBSITES_PORT=8000

# 4. Ensure ACR pull configuration permits the App to read the registry
az webapp identity assign --resource-group $RESOURCE_GROUP --name $APP_NAME
```

The app configuration ensures FastAPIs automatically resolves against dynamic `$PORT` environments (handled by `WEBSITES_PORT=8000` mapped internally).

---
## Final Notes
- **Extensibility**: Want to add MongoDB or Postgres? Adjust the configuration inside `app/config.py`.
- **Modifying Vectors**: Adjust the ingestion text chunks overlapping ratios natively inside `ingestion/loader.py` based on how dense log outputs become.
