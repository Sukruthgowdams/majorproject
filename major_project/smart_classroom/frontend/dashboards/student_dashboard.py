"""
Student Dashboard – academic profile (read-only), courses, assignments, notifications, AI tools.
"""

import streamlit as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from frontend.api_client import api_request


def render_student_dashboard():
    st.markdown("## 🎓 Student Dashboard")

    data = api_request("dashboard/student")
    if not data.get("success"):
        st.error(data.get("error", "Failed to load dashboard"))
        return

    tab_profile, tab_courses, tab_assignments, tab_notifications, tab_ai = st.tabs(
        ["👤 Academic Profile", "📚 Courses & Notes", "📝 Assignments", "🔔 Notifications", "🤖 AI Tools"]
    )

    # ── Academic Profile (read-only) ──
    with tab_profile:
        profile = data["profile"]
        st.markdown("### Student Details")

        col1, col2 = st.columns(2)
        with col1:
            st.markdown(f"**Name:** {profile['name']}")
            st.markdown(f"**SRN:** {profile.get('srn_number') or '—'}")
            st.markdown(f"**Branch:** {profile.get('branch') or '—'}")
        with col2:
            st.markdown(f"**Academic Year:** {profile.get('academic_year') or '—'}")
            st.markdown(f"**Email:** {profile['email']}")
            st.markdown(f"**Role:** {profile['role'].title()}")

        teacher_info = profile.get("assigned_teacher")
        if teacher_info:
            st.markdown(
                f"**Assigned Teacher:** {teacher_info.get('name', '—')} "
                f"({teacher_info.get('teacher_id', '—')})"
            )
        elif profile.get("teacher_id"):
            st.markdown(f"**Assigned Teacher ID:** {profile['teacher_id']}")

        st.info("Contact your administrator to update your academic details.")

    # ── Courses / Notes ──
    with tab_courses:
        notes = data.get("courses_notes", [])
        if notes:
            for n in notes:
                with st.expander(n.get("title", "Untitled Note")):
                    st.write(n.get("summary", "No summary available."))
        else:
            st.info("No course notes yet. Ask your teacher to upload materials.")

    # ── Assignments ──
    with tab_assignments:
        assignments = data.get("assignments", [])
        if assignments:
            for a in assignments:
                with st.expander(f"{a.get('topic', 'Quiz')} — {a.get('difficulty', 'N/A')}"):
                    st.write(f"**Points:** {a.get('total_points', '-')}  |  **Time:** {a.get('estimated_time', '-')} min")
        else:
            st.info("No assignments posted yet.")

    # ── Notifications ──
    with tab_notifications:
        for notif in data.get("notifications", []):
            if notif["type"] == "info":
                st.info(notif["message"])
            elif notif["type"] == "reminder":
                st.warning(notif["message"])
            else:
                st.write(notif["message"])

    # ── AI Tools ──
    with tab_ai:
        st.markdown("### 💬 Ask the AI Assistant")
        question = st.text_area("Type your question", placeholder="e.g. Explain the concept of inheritance in OOP")
        if st.button("Ask AI"):
            if question.strip():
                with st.spinner("Thinking..."):
                    resp = api_request("ask_ai", method="POST", data={"question": question})
                    if resp.get("success", True) and "answer" in resp.get("data", resp):
                        answer = resp.get("data", resp).get("answer", resp.get("answer", ""))
                        st.markdown(answer)
                    else:
                        st.warning(resp.get("error", "Could not get an answer."))
            else:
                st.warning("Please enter a question.")
