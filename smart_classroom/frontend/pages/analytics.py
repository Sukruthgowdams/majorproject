"""
Analytics page for Smart Classroom.
Display engagement metrics and learning analytics.
"""

import streamlit as st
import requests
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, timedelta
import random


def make_api_request(endpoint: str, method: str = "GET", data: dict = None):
    """Make API request to backend."""
    api_base = st.session_state.get("api_base_url", "http://localhost:8000/api/v1")
    api_token = st.session_state.get("api_token", "default-dev-token")
    
    url = f"{api_base}/{endpoint.lstrip('/')}"
    headers = {"x-api-token": api_token}
    
    try:
        if method == "POST":
            response = requests.post(url, json=data, headers=headers, timeout=30)
        else:
            response = requests.get(url, headers=headers, timeout=30)
        
        response.raise_for_status()
        return response.json()
    except Exception as e:
        return {"success": False, "error": str(e)}


def render_analytics():
    """Render the analytics page."""
    st.markdown("## 📈 Learning Analytics")
    
    st.markdown("""
    Track your learning progress and engagement metrics.
    """)
    
    # Get student ID from session
    student_id = st.session_state.get("user_id", "student_001")
    
    # Fetch engagement data
    with st.spinner("Loading analytics..."):
        response = make_api_request(f"engagement/{student_id}")
    
    if response.get("success"):
        data = response.get("data", {})
        
        # Key Metrics
        st.markdown("### 📊 Overview")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric(
                "Engagement Score",
                f"{data.get('engagement_score', 0):.1f}",
                help="Overall engagement score (0-100)"
            )
        
        with col2:
            st.metric(
                "Total Events",
                data.get('total_events', 0),
                help="Total learning activities"
            )
        
        with col3:
            breakdown = data.get('breakdown', {})
            st.metric(
                "Questions Asked",
                breakdown.get('questions_asked', 0) if isinstance(breakdown, dict) else 0
            )
        
        with col4:
            st.metric(
                "Quizzes Taken",
                breakdown.get('quizzes_taken', 0) if isinstance(breakdown, dict) else 0
            )
        
        st.markdown("---")
        
        # Activity Breakdown
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### 📊 Activity Breakdown")
            
            if isinstance(breakdown, dict) and breakdown:
                # Create pie chart
                fig = go.Figure(data=[go.Pie(
                    labels=list(breakdown.keys()),
                    values=list(breakdown.values()),
                    hole=0.3
                )])
                
                fig.update_layout(
                    title="Activity Distribution",
                    height=400
                )
                
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No activity data available yet.")
        
        with col2:
            st.markdown("### 📈 Engagement Trend")
            
            # Generate sample trend data (in real app, this would come from backend)
            dates = [(datetime.now() - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(7, 0, -1)]
            scores = [random.randint(60, 90) for _ in range(7)]
            
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=dates,
                y=scores,
                mode='lines+markers',
                name='Engagement',
                line=dict(color='#1f77b4', width=3),
                marker=dict(size=8)
            ))
            
            fig.update_layout(
                title="7-Day Engagement Trend",
                xaxis_title="Date",
                yaxis_title="Score",
                height=400,
                yaxis=dict(range=[0, 100])
            )
            
            st.plotly_chart(fig, use_container_width=True)
        
        st.markdown("---")
        
        # Strengths and Areas for Improvement
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### ✨ Strengths")
            strengths = data.get('strengths', [])
            
            if strengths:
                for strength in strengths:
                    st.success(f"✅ {strength}")
            else:
                st.info("Keep engaging to identify your strengths!")
        
        with col2:
            st.markdown("### 🎯 Areas for Improvement")
            improvements = data.get('areas_for_improvement', [])
            
            if improvements:
                for improvement in improvements:
                    st.warning(f"📌 {improvement}")
            else:
                st.success("Great job! Keep up the good work!")
        
        # Recommendations
        st.markdown("---")
        st.markdown("### 💡 Personalized Recommendations")
        
        recommendations = data.get('recommendations', [])
        
        if recommendations:
            for i, rec in enumerate(recommendations, 1):
                st.info(f"{i}. {rec}")
        else:
            st.info("Continue your learning journey to receive personalized recommendations!")
        
        # Activity Timeline
        st.markdown("---")
        st.markdown("### 📅 Recent Activity")
        
        # This would come from actual engagement events in a real system
        st.info("Activity timeline will show your recent learning events here.")
    
    else:
        st.error(f"Error loading analytics: {response.get('error', 'Unknown error')}")
        
        # Show demo data
        st.markdown("---")
        st.markdown("### 📊 Demo Analytics")
        st.info("Connect to the backend to see your real analytics!")
        
        # Demo metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Engagement Score", "75.5")
        with col2:
            st.metric("Total Events", "42")
        with col3:
            st.metric("Questions Asked", "15")
        with col4:
            st.metric("Quizzes Taken", "8")
