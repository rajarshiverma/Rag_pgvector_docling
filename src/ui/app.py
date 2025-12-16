import streamlit as st
import sys
import os
import time

# Add src to path
sys.path.append(os.getcwd())

from src.llm.llm_client import LLMClient
from src.retriever.query import retrieve_similar_chunks

st.set_page_config(page_title="RAG Chatbot", page_icon="🤖", layout="wide")

st.title("🤖 RAG Chatbot")

# Sidebar Configuration
with st.sidebar:
    st.header("Configuration")
    
    # LLM Provider Selection (Mock for now, as config is env based)
    # Ideally we would update env vars or re-init client here
    st.info(f"Current Provider: **{os.getenv('LLM_PROVIDER', 'ollama')}**")
    
    st.divider()
    st.markdown("### Features")
    st.checkbox("Query Decomposition", value=True, disabled=True, help="Enabled by default in V2")
    st.checkbox("Multi-modal Support", value=True, disabled=True, help="Enabled by default in V2")

# Initialize Chat History
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display Chat History
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if "sources" in message:
            with st.expander("📚 Retrieved Sources"):
                for source in message["sources"]:
                    st.markdown(f"**Source:** {source['metadata'].get('source', 'Unknown')}")
                    st.markdown(f"**Score:** {source.get('score', 0):.4f}")
                    st.text(source['content'][:200] + "...")
                    st.divider()

# User Input
if prompt := st.chat_input("Ask a question..."):
    # Add user message to history
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Generate Response
    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        full_response = ""
        
        try:
            llm_client = LLMClient()
            
            # 1. Decompose & Retrieve (Simplified for UI for now)
            # We can use the same logic as CLI, but let's keep it simple first
            # Or better, let's use the decompose logic if we can
            
            with st.status("Thinking...", expanded=False) as status:
                st.write("🤔 Decomposing query...")
                sub_queries = llm_client.decompose_query(prompt)
                st.write(f"Decomposed into: {sub_queries}")
                
                st.write("🔍 Retrieving context...")
                # Concurrent retrieval (simplified here, doing sequential for safety in Streamlit thread)
                # Actually, let's just use the simple retrieve for now to ensure stability
                # or re-implement the concurrent logic here. 
                # Let's use simple retrieval for the first version of UI to avoid thread issues.
                # TODO: Port concurrent logic to a helper function shared by CLI and UI
                
                # Using simple retrieval for now to match Phase 5/6 logic, 
                # but we can upgrade to concurrent if needed.
                # Let's try to do it right:
                all_chunks = []
                for sq in sub_queries:
                    chunks = retrieve_similar_chunks(sq)
                    all_chunks.extend(chunks)
                
                # Deduplicate
                unique_chunks = {hash(c['content']): c for c in all_chunks}.values()
                all_chunks = list(unique_chunks)
                all_chunks.sort(key=lambda x: x.get('score', 0), reverse=True)
                
                status.update(label="Generating answer...", state="running")
            
            # 2. Generate
            for chunk in llm_client.generate_answer(prompt, all_chunks):
                full_response += chunk
                message_placeholder.markdown(full_response + "▌")
            
            message_placeholder.markdown(full_response)
            
            # 3. Save to history
            st.session_state.messages.append({
                "role": "assistant", 
                "content": full_response,
                "sources": all_chunks[:5] # Top 5
            })
            
            # 4. Show sources for this response immediately
            with st.expander("📚 Retrieved Sources"):
                for source in all_chunks[:5]:
                    st.markdown(f"**Source:** {source['metadata'].get('source', 'Unknown')}")
                    st.markdown(f"**Score:** {source.get('score', 0):.4f}")
                    st.text(source['content'][:200] + "...")
                    st.divider()
                    
        except Exception as e:
            st.error(f"Error: {e}")
