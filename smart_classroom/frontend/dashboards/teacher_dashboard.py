"""
Teacher Dashboard – unified assignment creation (manual + quiz),
student list, submissions view with AI evaluation results.
"""

import json
import streamlit as st
import pandas as pd
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from frontend.api_client import api_request, api_upload_file, api_download_file


# ─────────────────────── helpers ────────────────────────────────

def _bump(key: str):
    st.session_state[f"_fv_{key}"] = st.session_state.get(f"_fv_{key}", 0) + 1

def _fv(key: str) -> int:
    return st.session_state.get(f"_fv_{key}", 0)

def _flash(key: str):
    msg = st.session_state.pop(key, None)
    if msg:
        st.success(msg)


# ─────────────────────── assignment list ────────────────────────

def _render_submission_details(sub: dict):
    """Render a single student submission with marks, feedback, and answer."""
    name    = sub.get("student_name", "—")
    srn     = sub.get("srn_number", "—")
    marks   = float(sub.get("marks_obtained", 0))
    maxm    = int(sub.get("max_marks", 0)) or 1
    pct     = float(sub.get("percentage") or (marks / maxm * 100))
    grade   = sub.get("grade", "—")
    status  = sub.get("status", "submitted")
    fb      = sub.get("feedback", "Evaluation pending…")
    gc      = {"A": "#28a745", "B": "#17a2b8", "C": "#ffc107",
               "D": "#fd7e14", "F": "#dc3545"}.get(grade, "#6c757d")

    with st.container(border=True):
        c1, c2, c3, c4 = st.columns([3, 1, 1, 1])
        c1.markdown(f"**{name}** · `{srn}`")
        c2.markdown(f"**{marks:.1f}/{maxm}**")
        c3.markdown(
            f'<span style="color:{gc};font-weight:bold;font-size:1.1rem">{grade}</span>',
            unsafe_allow_html=True,
        )
        badge_color = "#28a745" if status == "evaluated" else "#6c757d"
        badge_lbl   = "✅ Evaluated" if status == "evaluated" else "⏳ Pending"
        c4.markdown(
            f'<span style="background:{badge_color};color:#fff;padding:2px 8px;'
            f'border-radius:10px;font-size:0.75rem">{badge_lbl}</span>',
            unsafe_allow_html=True,
        )

        st.progress(min(pct / 100, 1.0), text=f"{pct:.1f}%")

        with st.expander("📋 View Answer & Feedback"):
            ans = sub.get("answer_text", "")
            if ans:
                st.markdown("**Student's Answer:**")
                st.write(ans)

            quiz_ans_raw = sub.get("quiz_answers", "")
            if quiz_ans_raw:
                try:
                    quiz_ans = json.loads(quiz_ans_raw)
                    st.markdown("**Quiz Answers:**")
                    for i, a in enumerate(quiz_ans, 1):
                        st.write(f"Q{i}: {a}")
                except Exception:
                    pass

            st.markdown(f"**AI Feedback:** {fb}")

            strengths = sub.get("strengths", [])
            gaps      = sub.get("areas_for_improvement", [])
            if strengths or gaps:
                sc1, sc2 = st.columns(2)
                if strengths:
                    sc1.markdown("**✅ Strengths**")
                    for s in strengths:
                        sc1.markdown(f"- {s}")
                if gaps:
                    sc2.markdown("**🔧 Improve On**")
                    for g in gaps:
                        sc2.markdown(f"- {g}")

            qs = sub.get("questions", [])
            if qs:
                st.markdown("**Per-Question Breakdown**")
                for q in qs:
                    icon = "✅" if q.get("is_correct") else "❌"
                    with st.expander(f"{icon} Q{q.get('question_number','')}. {str(q.get('question',''))[:60]}"):
                        st.write(f"Student: {q.get('student_answer','')}")
                        st.write(f"Correct: {q.get('correct_answer','')}")
                        st.write(f"Score: {q.get('score',0)}/{q.get('max_score',1)}")
                        if q.get("feedback"):
                            st.info(q["feedback"])


def _render_assignments_tab(teacher_assignments: list):
    _flash("assign_saved")
    _flash("assign_deleted")

    st.markdown("### 📋 My Assignments")
    st.caption("All assignments below are automatically visible to your assigned students.")

    if not teacher_assignments:
        st.info("No assignments yet. Use the **➕ Create Assignment** tab to create one.")
        return

    for a in teacher_assignments:
        aid       = a["id"]
        title     = a.get("title", "Untitled")
        atype     = a.get("type", "manual")
        due       = a.get("due_date", "—")
        marks     = a.get("marks", 0)
        created   = a.get("created_at", "")[:10]
        badge_col = "#007bff" if atype == "quiz" else "#28a745"
        badge_lbl = "🧠 Quiz" if atype == "quiz" else "📝 Manual"

        with st.container(border=True):
            hcol, mcol, dcol, view_col, del_col = st.columns([3, 1, 2, 1, 1])

            with hcol:
                st.markdown(
                    f"**{title}** &nbsp;"
                    f'<span style="background:{badge_col};color:#fff;padding:2px 10px;'
                    f'border-radius:10px;font-size:0.78rem">{badge_lbl}</span>',
                    unsafe_allow_html=True,
                )
                if atype == "manual":
                    desc = a.get("description", "")
                    if desc:
                        st.caption(desc[:140] + ("…" if len(desc) > 140 else ""))
                else:
                    ref = a.get("notes_reference", "")
                    if ref:
                        st.caption(f"📖 Based on: {ref}")

            mcol.metric("Marks", f"{marks}")
            dcol.markdown(f"📅 Due `{due}`\n\n🕐 Posted `{created}`")

            # View Submissions toggle
            view_key = f"view_subs_{aid}"
            if view_col.button("👁️", key=f"btn_view_{aid}", help="View Submissions"):
                st.session_state[view_key] = not st.session_state.get(view_key, False)

            if del_col.button("🗑️", key=f"del_{aid}", help="Delete"):
                r = api_request(f"teacher/assignments/{aid}", method="DELETE")
                if r.get("success"):
                    st.session_state["assign_deleted"] = f'Deleted **"{title}"**.'
                else:
                    st.error(r.get("error", "Delete failed"))
                st.rerun()

        # ── Submissions panel (toggled) ──
        if st.session_state.get(f"view_subs_{aid}", False):
            subs_resp = api_request(f"teacher/assignments/{aid}/submissions")
            if subs_resp.get("success"):
                subs = subs_resp.get("submissions", [])
                total = subs_resp.get("total_marks", marks)
                st.markdown(
                    f"##### 📨 Submissions for **{title}** ({len(subs)} student(s))"
                )
                if not subs:
                    st.info("No submissions yet.")
                else:
                    # summary row
                    evaluated = [s for s in subs if s.get("status") == "evaluated"]
                    avg_marks = (
                        sum(s.get("marks_obtained", 0) for s in evaluated) / len(evaluated)
                        if evaluated else 0
                    )
                    sc1, sc2, sc3 = st.columns(3)
                    sc1.metric("Total Submissions", len(subs))
                    sc2.metric("Evaluated",         len(evaluated))
                    sc3.metric("Avg Marks",          f"{avg_marks:.1f}/{total}")
                    st.markdown("---")
                    for sub in subs:
                        _render_submission_details(sub)
            else:
                st.error(subs_resp.get("error", "Failed to load submissions."))


# ─────────────────────── create assignment tab ──────────────────

def _render_create_tab():
    _flash("assign_saved_form")

    st.markdown("### ➕ Create Assignment")

    assign_type = st.radio(
        "Assignment Type",
        options=["📝 Manual Assignment", "🧠 Quiz (Generated from Notes)"],
        horizontal=True,
        key="assign_type_radio_" + str(_fv("create")),
    )
    is_quiz = assign_type.startswith("🧠")

    st.markdown("---")

    if is_quiz:
        _render_quiz_form()
    else:
        _render_manual_form()


# ──── manual form ─────────────────────────────────────────────

def _render_manual_form():
    v = _fv("manual")
    with st.form(f"manual_form_{v}"):
        title       = st.text_input("Title *", placeholder="e.g. DBMS Lab Assignment 1")
        description = st.text_area(
            "Description / Instructions *",
            placeholder="Describe the task, submission format, deadline expectations…",
            height=130,
        )
        col1, col2 = st.columns(2)
        min_due    = date.today() + timedelta(days=1)
        due_date   = col1.date_input("Due Date *", value=min_due, min_value=min_due)
        marks      = col2.number_input("Marks *", min_value=1, max_value=500, value=10, step=1)

        submitted = st.form_submit_button("✅ Save Assignment", use_container_width=True)
        if submitted:
            if not title.strip():
                st.error("Title is required.")
            elif not description.strip():
                st.error("Description is required for manual assignments.")
            else:
                resp = api_request(
                    "teacher/assignments",
                    method="POST",
                    data={
                        "type":        "manual",
                        "title":       title.strip(),
                        "description": description.strip(),
                        "due_date":    str(due_date),
                        "marks":       int(marks),
                    },
                )
                if resp.get("success"):
                    msg = f'📝 Manual assignment **"{title}"** saved!'
                    st.session_state["assign_saved"]      = msg
                    st.session_state["assign_saved_form"] = msg
                    _bump("manual")
                    st.rerun()
                else:
                    st.error(resp.get("error", "Failed to save."))


# ──── quiz form ───────────────────────────────────────────────

def _render_quiz_form():
    # Fetch available notes for topic dropdown
    notes_resp = api_request("notes")
    notes_list = notes_resp.get("notes", []) if notes_resp.get("success") else []
    note_titles = [n.get("title", "Untitled") for n in notes_list]

    # ── generation controls ──────────────────────────────────
    st.markdown("#### Step 1 — Configure Quiz")

    title = st.text_input(
        "Assignment Title *",
        placeholder="e.g. OS Quiz – Week 4",
        key="quiz_title_input",
    )

    if note_titles:
        selected_note = st.selectbox("Select Notes / Topic *", note_titles, key="quiz_note_sel")
        topic = selected_note
    else:
        st.warning("No notes found. Upload course materials first, or type a topic manually.")
        topic = st.text_input("Topic (manual entry)", placeholder="e.g. Operating Systems", key="quiz_topic_manual")
        selected_note = topic

    col1, col2, col3 = st.columns(3)
    num_q      = col1.slider("Number of Questions", 2, 20, 5, key="quiz_num_q")
    difficulty = col2.selectbox("Difficulty", ["easy", "medium", "hard"], key="quiz_diff")

    col3.markdown("<br>", unsafe_allow_html=True)
    generate_clicked = col3.button("⚡ Generate Quiz", use_container_width=True, key="gen_btn")

    if generate_clicked:
        if not topic.strip():
            st.error("Please select or enter a topic.")
        else:
            with st.spinner("Generating quiz questions…"):
                gen = api_request(
                    "generate_quiz",
                    method="POST",
                    data={
                        "topic":         topic,
                        "num_questions": num_q,
                        "difficulty":    difficulty,
                    },
                )
            if gen.get("success") or "quiz" in gen.get("data", gen):
                raw = gen.get("data", gen)
                q_list = raw.get("questions", raw.get("quiz", {}).get("questions", []))
                st.session_state["_preview_questions"]      = q_list
                st.session_state["_preview_topic"]          = topic
                st.session_state["_preview_selected_note"]  = selected_note
                st.session_state["_preview_title"]          = title
            else:
                st.error(gen.get("error", "Quiz generation failed. Try a different topic."))

    # ── preview + save ───────────────────────────────────────
    q_list = st.session_state.get("_preview_questions", [])
    if q_list:
        st.markdown("---")
        st.markdown("#### Step 2 — Preview & Edit Questions")
        st.caption(
            "Review the generated questions below. "
            "Edit any question text directly, then save as an assignment."
        )

        edited_questions = []
        for i, q in enumerate(q_list):
            with st.expander(f"Q{i+1}: {q.get('question', '')[:80]}…", expanded=(i == 0)):
                q_text    = st.text_area(f"Question {i+1}", value=q.get("question", ""), key=f"qtext_{i}")
                q_correct = st.text_input("Correct Answer", value=q.get("correct_answer", q.get("answer", "")), key=f"qans_{i}")
                q_options = q.get("options", [])
                if q_options:
                    joined    = " | ".join(q_options)
                    new_opts  = st.text_input("Options (pipe-separated)", value=joined, key=f"qopt_{i}")
                    q_options = [o.strip() for o in new_opts.split("|") if o.strip()]
                edited_questions.append({
                    "question":       q_text,
                    "correct_answer": q_correct,
                    "options":        q_options,
                    "points":         q.get("points", 1),
                })

        st.markdown("---")
        st.markdown("#### Step 3 — Set Details & Save")

        col1, col2 = st.columns(2)
        min_due   = date.today() + timedelta(days=1)
        due_date  = col1.date_input("Due Date *", value=min_due, min_value=min_due, key="quiz_due")
        marks     = col2.number_input("Marks *", min_value=1, max_value=500, value=10, step=1, key="quiz_marks")

        final_title = st.session_state.get("_preview_title", "") or title
        if not final_title:
            final_title = st.text_input("Assignment Title *", placeholder="e.g. OS Quiz", key="quiz_final_title")

        if st.button("💾 Save Quiz Assignment", use_container_width=True, key="save_quiz_btn"):
            if not final_title.strip():
                st.error("Title is required.")
            elif not edited_questions:
                st.error("No questions to save.")
            else:
                quiz_json = json.dumps(edited_questions)
                resp = api_request(
                    "teacher/assignments",
                    method="POST",
                    data={
                        "type":             "quiz",
                        "title":            final_title.strip(),
                        "description":      "",
                        "quiz_data":        quiz_json,
                        "notes_reference":  st.session_state.get("_preview_selected_note", ""),
                        "due_date":         str(due_date),
                        "marks":            int(marks),
                    },
                )
                if resp.get("success"):
                    msg = f'🧠 Quiz assignment **"{final_title}"** saved!'
                    st.session_state["assign_saved"]      = msg
                    st.session_state["assign_saved_form"] = msg
                    # clear preview state
                    for k in ["_preview_questions", "_preview_topic", "_preview_selected_note", "_preview_title"]:
                        st.session_state.pop(k, None)
                    _bump("create")
                    st.rerun()
                else:
                    st.error(resp.get("error", "Failed to save quiz assignment."))


# ─────────────────────── notes tab ──────────────────────────────

_NOTE_ICONS = {
    ".pdf": "📄", ".doc": "📝", ".docx": "📝",
    ".ppt": "📊", ".pptx": "📊", ".txt": "🗒️",
    ".png": "🖼️", ".jpg": "🖼️", ".jpeg": "🖼️",
    ".csv": "📋", ".xlsx": "📋",
}
_ALLOWED = ".pdf, .doc, .docx, .ppt, .pptx, .txt, .png, .jpg, .jpeg, .csv, .xlsx"


def _render_notes_tab():
    st.markdown("### 📚 Course Notes")
    st.caption("Upload files for your students. They can view and download them from their dashboard.")

    # ── Upload section ──────────────────────────────────────────
    with st.container(border=True):
        st.markdown("#### ⬆️ Upload New Note")
        uploaded = st.file_uploader(
            "Drag & drop or browse",
            type=["pdf", "doc", "docx", "ppt", "pptx", "txt",
                  "png", "jpg", "jpeg", "csv", "xlsx"],
            key=f"note_uploader_{st.session_state.get('_note_fv', 0)}",
            help=f"Supported: {_ALLOWED}  ·  Max 20 MB",
        )

        col_t, col_d = st.columns(2)
        note_title = col_t.text_input("Title (optional)", placeholder="e.g. DBMS Unit 1 Notes")
        note_desc  = col_d.text_input("Description (optional)", placeholder="e.g. Chapter 1-3 summary")

        if st.button("📤 Upload", key="btn_upload_note", type="primary",
                     use_container_width=True, disabled=uploaded is None):
            if uploaded:
                with st.spinner(f"Uploading **{uploaded.name}**…"):
                    result = api_upload_file(
                        "teacher/upload-notes",
                        file_bytes  = uploaded.read(),
                        file_name   = uploaded.name,
                        extra_fields= {"title": note_title, "description": note_desc},
                    )
                if result.get("success"):
                    st.success(
                        f"✅ **{result.get('title', uploaded.name)}** uploaded successfully! "
                        f"({result.get('icon','')} {Path(uploaded.name).suffix.upper()})"
                    )
                    # bump key to reset file uploader widget
                    st.session_state["_note_fv"] = st.session_state.get("_note_fv", 0) + 1
                    st.rerun()
                else:
                    st.error(f"❌ {result.get('error', 'Upload failed.')}")

    st.markdown("---")

    # ── Notes list ──────────────────────────────────────────────
    col_h, col_ref = st.columns([4, 1])
    col_h.markdown("#### 📋 My Uploaded Notes")
    if col_ref.button("🔄 Refresh", key="refresh_teacher_notes"):
        st.rerun()

    resp  = api_request("teacher/notes")
    notes = resp.get("notes", []) if resp.get("success") else []

    if not resp.get("success"):
        st.error(resp.get("error", "Could not load notes."))
        return

    if not notes:
        st.info("No notes uploaded yet. Use the form above to upload your first file.")
        return

    st.caption(f"{len(notes)} file(s) uploaded")

    for n in notes:
        nid       = n["id"]
        title     = n.get("title", "Untitled")
        ftype     = n.get("file_type", "")
        fname     = n.get("file_name", "")
        fsize_kb  = n.get("file_size_kb", 0)
        desc      = n.get("description", "")
        created   = n.get("created_at", "")[:10]
        icon      = _NOTE_ICONS.get(ftype.lower(), "📁")

        with st.container(border=True):
            c1, c2, c3, c4 = st.columns([4, 1, 1, 1])

            with c1:
                st.markdown(f"**{icon} {title}**")
                sub = []
                if fname:
                    sub.append(fname)
                if fsize_kb:
                    sub.append(f"{fsize_kb} KB")
                if created:
                    sub.append(f"Uploaded {created}")
                st.caption("  ·  ".join(sub))
                if desc:
                    st.markdown(
                        f'<div style="font-size:0.85rem;color:#555;">{desc}</div>',
                        unsafe_allow_html=True,
                    )

            c2.markdown(
                f'<div style="text-align:center;margin-top:6px;">'
                f'<span style="background:#e9ecef;padding:3px 10px;border-radius:8px;'
                f'font-size:0.8rem;font-weight:600">{ftype.upper()}</span></div>',
                unsafe_allow_html=True,
            )

            # Download button
            with c3:
                file_bytes = api_download_file(nid)
                if file_bytes:
                    st.download_button(
                        label     = "⬇️ Download",
                        data      = file_bytes,
                        file_name = fname or f"note{ftype}",
                        key       = f"dl_teacher_{nid}",
                        use_container_width=True,
                    )
                else:
                    st.caption("—")

            # Delete button
            with c4:
                del_key = f"confirm_del_{nid}"
                if st.session_state.get(del_key):
                    if st.button("✅ Confirm", key=f"do_del_{nid}",
                                 type="primary", use_container_width=True):
                        r = api_request(f"teacher/notes/{nid}", method="DELETE")
                        st.session_state.pop(del_key, None)
                        if r.get("success"):
                            st.success("Deleted.")
                        else:
                            st.error(r.get("error", "Delete failed."))
                        st.rerun()
                    if st.button("✗ Cancel", key=f"cancel_del_{nid}",
                                 use_container_width=True):
                        st.session_state.pop(del_key, None)
                        st.rerun()
                else:
                    if st.button("🗑️ Delete", key=f"del_{nid}",
                                 use_container_width=True):
                        st.session_state[del_key] = True
                        st.rerun()


# ─────────────────────── main dashboard ─────────────────────────

def render_teacher_dashboard():
    st.markdown("## 📖 Teacher Dashboard")

    data = api_request("dashboard/teacher")
    if not data.get("success"):
        st.error(data.get("error", "Failed to load dashboard"))
        return

    stats      = data.get("stats", {})
    teacher_id = data.get("teacher_id", "—")

    assign_resp         = api_request("teacher/assignments")
    teacher_assignments = assign_resp.get("assignments", []) if assign_resp.get("success") else []

    manual_count = sum(1 for a in teacher_assignments if a.get("type") == "manual")
    quiz_count   = sum(1 for a in teacher_assignments if a.get("type") == "quiz")

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("🆔 Teacher ID",    teacher_id or "—")
    c2.metric("👨‍🎓 My Students",  stats.get("total_students", 0))
    c3.metric("📋 Assignments",    len(teacher_assignments))
    c4.metric("📝 Manual",         manual_count)
    c5.metric("🧠 Quizzes",        quiz_count)

    tab_students, tab_assignments, tab_create, tab_notes = st.tabs([
        "👨‍🎓 My Students",
        "📋 My Assignments",
        "➕ Create Assignment",
        "📚 Notes",
    ])

    with tab_students:
        st.markdown("### Students Assigned to Me")
        students = data.get("student_list", [])
        if students:
            df = pd.DataFrame(students)
            cols = [c for c in ["name", "srn_number", "branch", "academic_year", "email"] if c in df.columns]
            col_cfg = {
                "name":          st.column_config.TextColumn("Name"),
                "srn_number":    st.column_config.TextColumn("SRN"),
                "branch":        st.column_config.TextColumn("Branch"),
                "academic_year": st.column_config.TextColumn("Academic Year"),
                "email":         st.column_config.TextColumn("Email"),
            }
            st.dataframe(df[cols], column_config=col_cfg, use_container_width=True, hide_index=True)
            st.caption(f"Showing {len(students)} student(s)")
        else:
            st.info("No students are assigned to you yet.")

    with tab_assignments:
        _render_assignments_tab(teacher_assignments)

    with tab_create:
        _render_create_tab()

    with tab_notes:
        _render_notes_tab()
