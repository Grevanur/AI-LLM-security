import streamlit as st
import requests
import json

# Minimal config for Backend
API_URL = "http://localhost:8000"

st.set_page_config(
    page_title="Security RAG Assistant",
    page_icon="🛡️",
    layout="wide"
)

st.title("🛡️ SecGPT: Log Analysis Assistant")
st.markdown("A simple SaaS-like tool to query your server, network, and application logs using Natural Language.")

# Sidebar Controls
with st.sidebar:
    st.header("Settings")
    top_k = st.slider("Top K Retrieval (Chunks)", min_value=1, max_value=20, value=5)
    st.markdown("---")
    
    st.header("Upload New Logs")
    uploaded_file = st.file_uploader("Upload a .txt log file to append to index", type=["txt"])
    if st.button("Ingest Log"):
        if uploaded_file is not None:
            with st.spinner("Uploading and indexing..."):
                files = {"file": (uploaded_file.name, uploaded_file, "text/plain")}
                try:
                    res = requests.post(f"{API_URL}/upload-logs", files=files)
                    if res.status_code == 200:
                        st.success("File uploaded & ingested successfully!")
                    else:
                        st.error(f"Error: {res.text}")
                except Exception as e:
                    st.error(f"Backend connection error: {e}")
        else:
            st.warning("Please select a file first.")

# Initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display chat history on app rerun
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Accept user input
if prompt := st.chat_input("Ask a question about the logs (e.g. 'Were there any failed SSH logins today?')"):
    # Add user message to chat history
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    # Display user message in chat message container
    with st.chat_message("user"):
        st.markdown(prompt)
        
    # Send request to FastAPI backend
    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        
        try:
            with st.spinner("Analyzing logs..."):
                response = requests.post(
                    f"{API_URL}/ask",
                    json={"query": prompt, "top_k": top_k}
                )
            
            if response.status_code == 200:
                data = response.json()
                answer = data.get("answer", "No response.")
                sources = data.get("sources", [])
                
                # Render answer
                message_placeholder.markdown(answer)
                
                # Render expandable sources for inspectability
                if sources:
                    with st.expander("View Retrieved Context (Source Logs)"):
                        st.json([s["page_content"] for s in sources])
                        
                # Save assistant response to history
                st.session_state.messages.append({"role": "assistant", "content": answer})
                
            else:
                st.error(f"Error {response.status_code}: {response.text}")
                
        except requests.exceptions.ConnectionError:
            st.error("Failed to connect to the backend API. Is FastAPI running on http://localhost:8000?")
