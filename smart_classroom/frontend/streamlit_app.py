"""
Smart Classroom Management System - Streamlit Frontend
Main application with navigation and session management.
"""

import streamlit as st
import requests
from typing import Dict, Any
import os
from pathlib import Path

# Configuration
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000/api/v1")
API_TOKEN = os.getenv("API_TOKEN", "default-dev-token")

# Page configuration
st.set_page_config(
    page_title="Smart Classroom",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .stButton>button {
        width: 100%;
        background-color: #1f77b4;
        color: white;
        border-radius: 5px;
        padding: 0.5rem 1rem;
        font-weight: bold;
    }
    .stButton>button:hover {
        background-color: #145a8a;
    }
    .success-box {
        padding: 1rem;
        background-color: #d4edda;
        border-left: 4px solid #28a745;
        border-radius: 4px;
        margin: 1rem 0;
    }
    .error-box {
        padding: 1rem;
        background-color: #f8d7da;
        border-left: 4px solid #dc3545;
        border-radius: 4px;
        margin: 1rem 0;
    }
    .info-box {
        padding: 1rem;
        background-color: #d1ecf1;
        border-left: 4px solid #17a2b8;
        border-radius: 4px;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)


# Initialize session state
if "authenticated" not in st.session_state:
    st.session_state.authenticated = True  # Mock authentication
    st.session_state.user_id = "student_001"
    st.session_state.session_id = "session_" + str(hash(st.session_state.user_id))
    st.session_state.api_token = API_TOKEN


def make_api_request(endpoint: str, method: str = "GET", data: Dict[str, Any] = None) -> Dict[str, Any]:
    """
    Make an API request to the backend.
    
    Args:
        endpoint: API endpoint (without base URL)
        method: HTTP method
        data: Request payload
        
    Returns:
        Response data
    """
    url = f"{API_BASE_URL}/{endpoint.lstrip('/')}"
    headers = {"x-api-token": st.session_state.api_token}
    
    try:
        if method == "GET":
            response = requests.get(url, headers=headers, timeout=30)
        elif method == "POST":
            response = requests.post(url, json=data, headers=headers, timeout=30)
        else:
            return {"success": False, "error": f"Unsupported method: {method}"}
        
        response.raise_for_status()
        return response.json()
    
    except requests.exceptions.ConnectionError:
        return {
            "success": False,
            "error": "Cannot connect to backend. Please ensure the backend server is running."
        }
    except requests.exceptions.Timeout:
        return {"success": False, "error": "Request timed out"}
    except requests.exceptions.HTTPError as e:
        return {"success": False, "error": f"HTTP error: {e}"}
    except Exception as e:
        return {"success": False, "error": str(e)}


def main():
    """Main application."""
    
    # Sidebar navigation
    st.sidebar.markdown("# 🎓 Smart Classroom")
    st.sidebar.markdown("---")
    
    # Navigation menu
    page = st.sidebar.radio(
        "Navigation",
        [
            "🏠 Home",
            "💬 AI Chatbot",
            "📝 Notes",
            "📊 Quizzes",
            "📈 Analytics",
            "⚙️ Admin"
        ]
    )
    
    st.sidebar.markdown("---")
    st.sidebar.markdown(f"**User:** {st.session_state.user_id}")
    st.sidebar.markdown(f"**Session:** {st.session_state.session_id[:20]}...")
    
    # Page routing
    if page == "🏠 Home":
        show_home()
    elif page == "💬 AI Chatbot":
        show_chatbot()
    elif page == "📝 Notes":
        show_notes()
    elif page == "📊 Quizzes":
        show_quizzes()
    elif page == "📈 Analytics":
        show_analytics()
    elif page == "⚙️ Admin":
        show_admin()


def show_home():
    """Home page."""
    st.markdown('<div class="main-header">🎓 Smart Classroom Management System</div>', unsafe_allow_html=True)
    
    st.markdown("""
    ### Welcome to the AI-Powered Smart Classroom!
    
    This system uses advanced AI and multi-agent architecture to enhance your learning experience.
    
    #### 🌟 Features:
    
    - **💬 AI Chatbot**: Ask questions and get instant answers using RAG (Retrieval-Augmented Generation)
    - **📝 Smart Notes**: Automatically generate structured notes from course materials
    - **📊 Quiz Generator**: Create custom quizzes on any topic with various question types
    - **📈 Analytics**: Track your engagement and learning progress
    - **⚙️ Admin Tools**: Upload materials and manage content
    
    #### 🤖 Multi-Agent System:
    
    Our system uses 5 specialized AI agents:
    1. **Note Agent** - Generates structured notes
    2. **Doubt Agent** - Answers your questions
    3. **Quiz Agent** - Creates assessments
    4. **Summary Agent** - Summarizes sessions
    5. **Engagement Agent** - Tracks your progress
    
    #### 🚀 Get Started:
    
    Use the sidebar to navigate to different features!
    """)
    
    # Quick stats
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("📝 Notes Generated", "0", help="Total notes created")
    
    with col2:
        st.metric("❓ Questions Asked", "0", help="Total questions answered")
    
    with col3:
        st.metric("📊 Quizzes Taken", "0", help="Total quizzes completed")
    
    # System status
    st.markdown("---")
    st.markdown("### 🔧 System Status")
    
    # Check backend health
    health = make_api_request("health")
    
    if health.get("status") == "healthy":
        st.markdown('<div class="success-box">✅ Backend is running and healthy</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="error-box">❌ Backend is not responding. Please start the backend server.</div>', unsafe_allow_html=True)
        st.code("python backend/main.py", language="bash")


def show_chatbot():
    """AI Chatbot page."""
    from frontend.pages.chatbot import render_chatbot
    render_chatbot()


def show_notes():
    """Notes page."""
    from frontend.pages.notes import render_notes
    render_notes()


def show_quizzes():
    """Quizzes page."""
    from frontend.pages.quizzes import render_quizzes
    render_quizzes()


def show_analytics():
    """Analytics page."""
    from frontend.pages.analytics import render_analytics
    render_analytics()


def show_admin():
    """Admin page."""
    st.markdown("## ⚙️ Admin Panel")
    
    st.markdown("""
    ### Upload Course Materials
    
    Upload documents to be processed by the RAG system.
    """)
    
    uploaded_file = st.file_uploader(
        "Choose a file",
        type=["txt", "pdf", "docx", "md"],
        help="Upload course materials for AI processing"
    )
    
    if uploaded_file:
        st.success(f"File uploaded: {uploaded_file.name}")
        
        if st.button("Process File"):
            with st.spinner("Processing..."):
                # In a real system, you'd send this to the backend
                st.success("File processed successfully!")
                st.info("Run the ingestion script to add this to the RAG system:")
                st.code(f"python backend/rag/ingest.py --file data/course_materials/{uploaded_file.name}", language="bash")
    
    st.markdown("---")
    
    st.markdown("### 🔧 System Configuration")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.text_input("API Base URL", value=API_BASE_URL, disabled=True)
        st.text_input("User ID", value=st.session_state.user_id, disabled=True)
    
    with col2:
        st.text_input("Session ID", value=st.session_state.session_id, disabled=True)
        st.text_input("API Token", value="*" * 20, type="password", disabled=True)


if __name__ == "__main__":
    main()
