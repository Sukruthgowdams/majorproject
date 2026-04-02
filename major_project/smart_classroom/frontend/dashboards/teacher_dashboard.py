"""
Teacher Dashboard – shows only students assigned to this teacher, assignments, notes, quiz generator.
"""

import streamlit as st
import pandas as pd
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from frontend.api_client import api_request


def render_teacher_dashboard():
    st.markdown("## 📖 Teacher Dashboard")

    data = api_request("dashboard/teacher")
    if not data.get("success"):
        st.error(data.get("error", "Failed to load dashboard"))
        return

    stats = data.get("stats", {})
    teacher_id = data.get("teacher_id", "—")

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("🆔 Teacher ID", teacher_id or "—")
    col2.metric("👨‍🎓 My Students", stats.get("total_students", 0))
    col3.metric("📝 Assignments", stats.get("total_assignments", 0))
    col4.metric("📚 Notes", stats.get("total_notes", 0))

    tab_students, tab_assignments, tab_notes, tab_create = st.tabs(
        ["👨‍🎓 My Students", "📝 Assignments", "📚 Notes", "➕ Create Assignment"]
    )

    # ── My Students ──
    with tab_students:
        st.markdown("### Students Assigned to Me")

        students = data.get("student_list", [])
        if students:
            df = pd.DataFrame(students)
            display_cols = [c for c in ["name", "srn_number", "branch", "academic_year", "email"] if c in df.columns]
            col_config = {
                "name": st.column_config.TextColumn("Name"),
                "srn_number": st.column_config.TextColumn("SRN"),
                "branch": st.column_config.TextColumn("Branch"),
                "academic_year": st.column_config.TextColumn("Academic Year"),
                "email": st.column_config.TextColumn("Email"),
            }
            st.dataframe(
                df[display_cols],
                column_config=col_config,
                use_container_width=True,
                hide_index=True,
            )
            st.caption(f"Showing {len(students)} student(s)")
        else:
            st.info("No students are assigned to you yet.")

    # ── Assignments ──
    with tab_assignments:
        assignments = data.get("assignments", [])
        if assignments:
            for a in assignments:
                with st.expander(f"{a.get('topic', 'Quiz')} — {a.get('difficulty', '')}"):
                    st.write(f"**Points:** {a.get('total_points', '-')}  |  **Time:** {a.get('estimated_time', '-')} min")
        else:
            st.info("No assignments yet.")

    # ── Notes ──
    with tab_notes:
        notes = data.get("notes", [])
        if notes:
            for n in notes:
                with st.expander(n.get("title", "Untitled")):
                    st.write(n.get("summary", "No summary."))
        else:
            st.info("No notes yet.")

    # ── Create Quiz ──
    with tab_create:
        st.markdown("### Generate a new quiz")
        topic = st.text_input("Topic", placeholder="e.g. Python Data Structures")
        difficulty = st.selectbox("Difficulty", ["easy", "medium", "hard"])
        num_q = st.slider("Number of questions", 1, 20, 5)

        if st.button("Generate Quiz"):
            with st.spinner("Generating..."):
                resp = api_request(
                    "generate_quiz",
                    method="POST",
                    data={"topic": topic, "num_questions": num_q, "difficulty": difficulty},
                )
                if resp.get("success"):
                    st.success("Quiz generated!")
                    st.json(resp.get("data", resp))
                else:
                    st.error(resp.get("error", "Quiz generation failed"))
