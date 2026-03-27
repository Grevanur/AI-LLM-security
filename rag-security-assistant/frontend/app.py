import streamlit as st
import requests

API_URL = "http://localhost:8000"

st.set_page_config(
    page_title="Local SecGPT",
    page_icon="🔒",
    layout="wide"
)

st.title("🔒 SecGPT: Offline Local Assistant")
st.markdown("A 100% free, localized SaaS-like tool to query your server and firewall logs using Natural Language with **Ollama** and **HuggingFace**.")

with st.sidebar:
    st.header("Settings")
    top_k = st.slider("Top K Retrieval (Chunks)", min_value=1, max_value=20, value=5)
    st.markdown("---")
    
    st.header("Append Local Logs")
    uploaded_file = st.file_uploader("Upload a text log file", type=["txt"])
    if st.button("Re-Index Logs"):
        if uploaded_file is not None:
            with st.spinner("Embedding natively with Sentence-Transformers..."):
                files = {"file": (uploaded_file.name, uploaded_file, "text/plain")}
                try:
                    res = requests.post(f"{API_URL}/upload-logs", files=files)
                    if res.status_code == 200:
                        st.success("File uploaded & embedded offline successfully!")
                    else:
                        st.error(f"Error: {res.text}")
                except Exception as e:
                    st.error(f"Backend offline: {e}")
        else:
            st.warning("Please select a log dump first.")

if "messages" not in st.session_state:
    st.session_state.messages = []

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if prompt := st.chat_input("Ask a question about local firewall activity..."):
    st.session_state.messages.append({"role": "user", "content": prompt})
    
    with st.chat_message("user"):
        st.markdown(prompt)
        
    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        
        try:
            with st.spinner("Ollama is thinking..."):
                response = requests.post(
                    f"{API_URL}/ask",
                    json={"query": prompt, "top_k": top_k}
                )
            
            if response.status_code == 200:
                data = response.json()
                answer = data.get("answer", "No response.")
                sources = data.get("sources", [])
                
                message_placeholder.markdown(answer)
                
                if sources:
                    with st.expander("Retrieved Context (Local Hits)"):
                        st.json([s["page_content"] for s in sources])
                        
                st.session_state.messages.append({"role": "assistant", "content": answer})
            else:
                st.error(f"Error {response.status_code}: {response.text}")
                
        except requests.exceptions.ConnectionError:
            st.error(f"Cannot connect to the Local API at {API_URL}.")
