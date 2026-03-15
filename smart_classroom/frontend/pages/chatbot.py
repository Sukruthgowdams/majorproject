"""
AI Chatbot page for Smart Classroom.
Provides RAG-based question answering with chat history.
"""

import streamlit as st
import requests
from datetime import datetime


def make_api_request(endpoint: str, method: str = "GET", data: dict = None):
    """Make API request to backend."""
    api_base = st.session_state.get("api_base_url", "http://localhost:8000/api/v1")
    api_token = st.session_state.get("api_token", "default-dev-token")
    
    url = f"{api_base}/{endpoint.lstrip('/')}"
    headers = {"x-api-token": api_token}
    
    try:
        if method == "POST":
            response = requests.post(url, json=data, headers=headers, timeout=120)
        else:
            response = requests.get(url, headers=headers, timeout=120)
        
        response.raise_for_status()
        return response.json()
    except Exception as e:
        return {"success": False, "error": str(e)}


def render_chatbot():
    """Render the chatbot page."""
    st.markdown("## 💬 AI Teaching Assistant")
    
    st.markdown("""
    Ask me anything about your course materials! I use advanced RAG (Retrieval-Augmented Generation) 
    to provide accurate answers based on uploaded content.
    """)
    
    # Initialize chat history
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    
    # Chat container
    chat_container = st.container()
    
    # Display chat history
    with chat_container:
        for message in st.session_state.chat_history:
            if message["role"] == "user":
                st.markdown(f"""
                <div style="background-color: #e3f2fd; color: #1a1a1a; padding: 1rem; border-radius: 10px; margin: 0.5rem 0;">
                    <strong>You:</strong> {message["content"]}
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div style="background-color: #f5f5f5; color: #1a1a1a; padding: 1rem; border-radius: 10px; margin: 0.5rem 0;">
                    <strong>AI Assistant:</strong> {message["content"]}
                </div>
                """, unsafe_allow_html=True)
                
                # Show sources if available
                if message.get("sources"):
                    with st.expander("📚 View Sources"):
                        for i, source in enumerate(message["sources"], 1):
                            st.markdown(f"**Source {i}:** {source[:200]}...")
    
    # Input area
    st.markdown("---")
    
    col1, col2 = st.columns([4, 1])
    
    with col1:
        question = st.text_input(
            "Ask a question:",
            placeholder="e.g., What is photosynthesis?",
            key="question_input"
        )
    
    with col2:
        st.markdown("<br>", unsafe_allow_html=True)
        ask_button = st.button("Ask", type="primary", use_container_width=True)
    
    # Handle question submission
    if ask_button and question:
        # Add user message to history
        st.session_state.chat_history.append({
            "role": "user",
            "content": question,
            "timestamp": datetime.now().isoformat()
        })
        
        # Show loading spinner
        with st.spinner("🤔 Thinking..."):
            # Make API request
            response = make_api_request(
                "ask_ai",
                method="POST",
                data={
                    "question": question,
                    "context": None,
                    "session_id": st.session_state.get("session_id", "default"),
                    "use_rag": True
                }
            )
            
            if response.get("success"):
                answer = response.get("data", {}).get("answer", "I couldn't generate an answer.")
                sources = response.get("sources", [])
                confidence = response.get("confidence", 0.0)
                
                # Add assistant message to history
                st.session_state.chat_history.append({
                    "role": "assistant",
                    "content": answer,
                    "sources": sources,
                    "confidence": confidence,
                    "timestamp": datetime.now().isoformat()
                })
            else:
                error_msg = response.get("error", "Unknown error occurred")
                st.session_state.chat_history.append({
                    "role": "assistant",
                    "content": f"❌ Error: {error_msg}",
                    "timestamp": datetime.now().isoformat()
                })
        
        # Rerun to update chat display
        st.rerun()
    
    # Clear chat button
    if st.session_state.chat_history:
        st.markdown("---")
        if st.button("🗑️ Clear Chat History"):
            st.session_state.chat_history = []
            st.rerun()
    
    # Sidebar with example questions
    with st.sidebar:
        st.markdown("### 💡 Example Questions")
        
        examples = [
            "What is machine learning?",
            "Explain the concept of neural networks",
            "What are the main types of algorithms?",
            "How does gradient descent work?",
            "What is the difference between supervised and unsupervised learning?"
        ]
        
        for example in examples:
            if st.button(example, key=f"example_{hash(example)}"):
                st.session_state.question_input = example
                st.rerun()
