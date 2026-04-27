"""
Student Dashboard
=================
Fixed HTML rendering (no raw HTML in expander/widget labels),
clean card-based assignment UI, local session_state submission cache,
one-attempt lock, inline result display.
"""

from __future__ import annotations

import json
import streamlit as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from frontend.api_client import api_request, api_download_file, api_upload_file


# ─────────────────────────────────────────────────────────────
# Badge helpers — always rendered via st.markdown unsafe_allow_html
# NEVER placed inside st.expander() / st.button() labels
# ─────────────────────────────────────────────────────────────

def _badge(label: str, bg: str, text_color: str = "#fff") -> str:
    return (
        f'<span style="display:inline-block;background:{bg};color:{text_color};'
        f'padding:2px 10px;border-radius:12px;font-size:0.78rem;font-weight:600;">'
        f'{label}</span>'
    )


def _type_badge_html(atype: str) -> str:
    if atype == "quiz":
        return _badge("🧠 Quiz", "#0d6efd")
    return _badge("📝 Manual", "#198754")


def _status_badge_html(status: str | None) -> str:
    if status == "evaluated":
        return _badge("✅ Evaluated", "#198754")
    if status == "submitted":
        return _badge("⏳ Evaluating", "#0d6efd")
    return _badge("🔓 Pending", "#ffc107", "#000")


def _grade_box_html(grade: str, marks: float, maxm: int) -> str:
    colors = {"A": "#198754", "B": "#0d6efd", "C": "#ffc107",
              "D": "#fd7e14", "F": "#dc3545"}
    c = colors.get(grade.upper(), "#6c757d")
    return (
        f'<div style="text-align:center;background:{c}18;border:2px solid {c};'
        f'border-radius:10px;padding:10px 14px;">'
        f'<div style="font-size:2rem;font-weight:800;color:{c};line-height:1">{grade}</div>'
        f'<div style="font-size:0.82rem;color:{c};margin-top:4px">{marks:.1f} / {maxm}</div>'
        f'</div>'
    )


# ─────────────────────────────────────────────────────────────
# Submission state cache (in session_state, keyed by assignment_id)
# Loaded once per dashboard render, updated immediately after submit
# ─────────────────────────────────────────────────────────────

def _load_subs_cache() -> dict:
    """Return {assignment_id: submission_result_dict} from session or API."""
    if "subs_cache" not in st.session_state:
        resp = api_request("student/results")
        cache: dict = {}
        if resp.get("success"):
            for r in resp.get("results", []):
                cache[r["assignment_id"]] = r
        st.session_state["subs_cache"] = cache
    return st.session_state["subs_cache"]


def _refresh_subs_cache():
    """Force-refresh the submission cache from the API."""
    if "subs_cache" in st.session_state:
        del st.session_state["subs_cache"]


# ─────────────────────────────────────────────────────────────
# Result detail section (used in both Assignments & Results tabs)
# ─────────────────────────────────────────────────────────────

def _render_result_detail(result: dict):
    """Render full evaluation result inline inside a card."""
    marks    = float(result.get("marks_obtained", 0))
    maxm     = int(result.get("max_marks") or result.get("total_marks") or 0) or 1
    pct      = float(result.get("percentage") or round(marks / maxm * 100, 1))
    grade    = result.get("grade", "—")
    feedback = result.get("feedback") or result.get("overall_feedback") or "Evaluation pending…"
    strengths = result.get("strengths", [])
    gaps      = result.get("areas_for_improvement", [])
    questions = result.get("questions", [])
    status    = result.get("status", "submitted")

    # Score header
    hc, gc = st.columns([3, 1])
    with hc:
        st.markdown(
            f'<div style="background:#f8f9fa;border-radius:8px;padding:12px;">'
            f'<div style="font-size:1rem;color:#555;margin-bottom:4px">Score</div>'
            f'<div style="font-size:1.8rem;font-weight:800">{marks:.1f} <span style="color:#888;font-size:1rem">/ {maxm}</span></div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with gc:
        if grade != "—":
            st.markdown(_grade_box_html(grade, marks, maxm), unsafe_allow_html=True)

    st.progress(min(pct / 100, 1.0), text=f"{pct:.1f}%")

    if status == "submitted":
        st.info("⏳ AI evaluation is still running. Refresh in a few seconds.")
        return

    # Feedback
    st.markdown("**💬 AI Feedback**")
    st.markdown(
        f'<div style="background:#e9f5ec;border-left:4px solid #198754;'
        f'border-radius:4px;padding:10px 14px;margin-bottom:8px">{feedback}</div>',
        unsafe_allow_html=True,
    )

    # Strengths / Improvements
    if strengths or gaps:
        c1, c2 = st.columns(2)
        if strengths:
            c1.markdown("**✅ Strengths**")
            for s in strengths:
                c1.markdown(f"- {s}")
        if gaps:
            c2.markdown("**🔧 Areas to Improve**")
            for g in gaps:
                c2.markdown(f"- {g}")

    # Per-question (quiz only)
    if questions:
        st.markdown("---")
        st.markdown("**📋 Per-Question Breakdown**")
        for q in questions:
            icon = "✅" if q.get("is_correct") else "❌"
            qnum = q.get("question_number", "")
            qtxt = str(q.get("question", ""))[:80]
            with st.expander(f"{icon} Q{qnum}. {qtxt}"):
                col_a, col_b, col_c = st.columns([3, 3, 1])
                col_a.markdown(f"**Your answer**  \n{q.get('student_answer','—')}")
                col_b.markdown(f"**Correct answer**  \n{q.get('correct_answer','—')}")
                col_c.markdown(f"**Score**  \n{q.get('score',0)}/{q.get('max_score',1)}")
                if q.get("feedback"):
                    st.caption(q["feedback"])


# ─────────────────────────────────────────────────────────────
# Manual assignment submission UI
# ─────────────────────────────────────────────────────────────

def _render_manual_card(assignment: dict, sub: dict | None):
    aid   = assignment["id"]
    marks = assignment.get("marks", 0)
    desc  = assignment.get("description", "")

    if desc:
        st.markdown(
            f'<div style="background:#f8f9fa;border-radius:6px;padding:10px 14px;'
            f'margin-bottom:12px;font-size:0.92rem"><b>📄 Instructions</b><br>{desc}</div>',
            unsafe_allow_html=True,
        )

    # ── Already submitted ──────────────────────────────────
    if sub:
        st.markdown(
            '<div style="background:#d1e7dd;border-left:4px solid #198754;'
            'border-radius:4px;padding:10px 14px;margin-bottom:12px">'
            '✅ <b>You have already submitted this assignment.</b> '
            'Editing is not allowed.</div>',
            unsafe_allow_html=True,
        )

        # Show submitted answer read-only
        ans = sub.get("answer_text", "")
        if ans:
            st.markdown("**Your submitted answer** *(read-only)*")
            st.text_area("", value=ans, disabled=True, height=120,
                         key=f"ro_ans_{aid}", label_visibility="collapsed")

        st.markdown("---")
        _render_result_detail(sub)
        return

    # ── Pending: show input form ───────────────────────────
    ans_key = f"manual_ans_{aid}"
    answer  = st.text_area(
        f"✍️ Your Answer  *(max marks: {marks})*",
        height=180,
        placeholder="Write your detailed answer here…",
        key=ans_key,
    )

    char_count = len(answer)
    if char_count > 0:
        st.caption(f"{char_count} characters")

    col_sub, col_clr = st.columns([3, 1])
    with col_sub:
        if st.button("📤 Submit Assignment", key=f"btn_sub_{aid}",
                     type="primary", use_container_width=True):
            if not answer.strip():
                st.warning("⚠️ Please write your answer before submitting.")
            else:
                with st.spinner("Submitting… AI evaluation will start automatically."):
                    r = api_request(
                        "student/submit-assignment",
                        method="POST",
                        data={"assignment_id": aid, "answer_text": answer.strip()},
                    )
                if r.get("success"):
                    # Update cache locally → instant UI change without re-fetching
                    cache = st.session_state.get("subs_cache", {})
                    cache[aid] = {
                        "assignment_id": aid,
                        "assignment_title": assignment.get("title"),
                        "assignment_type": "manual",
                        "answer_text": answer.strip(),
                        "marks_obtained": 0,
                        "max_marks": marks,
                        "status": "submitted",
                        "feedback": "AI evaluation in progress…",
                        "grade": "—",
                        "percentage": 0,
                        "strengths": [],
                        "areas_for_improvement": [],
                        "questions": [],
                        "submitted_at": "",
                    }
                    st.session_state["subs_cache"] = cache
                    st.success("✅ Submitted successfully! Check the **Result** section below or **My Results** tab.")
                    st.rerun()
                else:
                    err = r.get("detail") or r.get("error", "Submission failed.")
                    st.error(f"❌ {err}")
    with col_clr:
        if st.button("🗑️ Clear", key=f"btn_clr_{aid}", use_container_width=True):
            if ans_key in st.session_state:
                del st.session_state[ans_key]
            st.rerun()


# ─────────────────────────────────────────────────────────────
# Quiz assignment submission UI
# ─────────────────────────────────────────────────────────────

def _render_quiz_card(assignment: dict, sub: dict | None):
    aid   = assignment["id"]
    marks = assignment.get("marks", 0)

    raw = assignment.get("quiz_data", "[]") or "[]"
    try:
        questions = json.loads(raw) if isinstance(raw, str) else raw
    except Exception:
        st.error("⚠️ Quiz data is corrupted. Please contact your teacher.")
        return

    if not questions:
        st.warning("No questions available for this quiz yet.")
        return

    # ── Already submitted ──────────────────────────────────
    if sub:
        st.markdown(
            '<div style="background:#d1e7dd;border-left:4px solid #198754;'
            'border-radius:4px;padding:10px 14px;margin-bottom:12px">'
            '✅ <b>You have already submitted this quiz.</b> '
            'Multiple attempts are not allowed.</div>',
            unsafe_allow_html=True,
        )

        # Show submitted answers read-only
        try:
            prev_ans = json.loads(sub.get("quiz_answers") or "[]")
        except Exception:
            prev_ans = []

        if prev_ans:
            with st.expander("📝 View your submitted answers (read-only)"):
                for i, (q, a) in enumerate(zip(questions, prev_ans), 1):
                    st.markdown(f"**Q{i}. {q.get('question','')}**")
                    st.markdown(
                        f'<div style="background:#f8f9fa;border-radius:4px;'
                        f'padding:6px 12px;margin-bottom:8px">Your answer: <b>{a}</b></div>',
                        unsafe_allow_html=True,
                    )

        st.markdown("---")
        _render_result_detail(sub)
        return

    # ── Pending: quiz attempt UI ───────────────────────────
    st.markdown(
        f'<div style="background:#e7f3ff;border-left:4px solid #0d6efd;'
        f'border-radius:4px;padding:10px 14px;margin-bottom:12px">'
        f'📋 <b>{len(questions)} question(s)</b> &nbsp;·&nbsp; '
        f'🏅 <b>{marks} marks</b> &nbsp;·&nbsp; '
        f'⚠️ <b>One attempt only</b></div>',
        unsafe_allow_html=True,
    )

    answers:  list[str] = []
    answered: list[bool] = []

    for i, q in enumerate(questions):
        qt      = q.get("question", "")
        options = q.get("options", [])
        key     = f"q_{aid}_{i}"
        pts     = q.get("points", 1)

        with st.container(border=True):
            st.markdown(f"**Q{i+1}.** {qt}  &nbsp; *(+{pts} pt)*")
            if options:
                sel = st.radio(
                    f"Select answer for Q{i+1}",
                    options,
                    key=key,
                    label_visibility="collapsed",
                    index=None,
                )
                answers.append(sel or "")
                answered.append(bool(sel))
            else:
                txt = st.text_area(
                    f"Answer for Q{i+1}",
                    height=80,
                    key=key,
                    label_visibility="collapsed",
                    placeholder="Type your answer…",
                )
                answers.append(txt)
                answered.append(bool(txt.strip()))

    all_done = all(answered)
    remaining = answered.count(False)

    if not all_done:
        st.warning(f"⚠️ {remaining} question(s) still unanswered.")

    st.markdown("---")
    if st.button(
        "📤 Submit Quiz",
        key=f"btn_sub_quiz_{aid}",
        type="primary",
        use_container_width=True,
        disabled=not all_done,
    ):
        with st.spinner("Submitting quiz… AI evaluation starting."):
            r = api_request(
                "student/submit-assignment",
                method="POST",
                data={"assignment_id": aid, "quiz_answers": answers},
            )
        if r.get("success"):
            cache = st.session_state.get("subs_cache", {})
            cache[aid] = {
                "assignment_id": aid,
                "assignment_title": assignment.get("title"),
                "assignment_type": "quiz",
                "quiz_answers": json.dumps(answers),
                "marks_obtained": 0,
                "max_marks": marks,
                "status": "submitted",
                "feedback": "AI evaluation in progress…",
                "grade": "—",
                "percentage": 0,
                "strengths": [],
                "areas_for_improvement": [],
                "questions": [],
                "submitted_at": "",
            }
            st.session_state["subs_cache"] = cache
            st.success("✅ Quiz submitted! Results will appear below once evaluation completes.")
            st.rerun()
        else:
            err = r.get("detail") or r.get("error", "Submission failed.")
            st.error(f"❌ {err}")


# ─────────────────────────────────────────────────────────────
# Single assignment card with expand/collapse toggle
# ─────────────────────────────────────────────────────────────

def _render_assignment_card(assignment: dict, subs_cache: dict):
    aid   = assignment["id"]
    title = assignment.get("title", "Untitled")
    atype = assignment.get("type", "manual")
    due   = assignment.get("due_date", "—")
    marks = assignment.get("marks", 0)
    sub   = subs_cache.get(aid)

    # Determine status from local cache (instant, no API call)
    status = sub.get("status") if sub else None

    # ── Card header (always visible) ──
    with st.container(border=True):
        top_l, top_r = st.columns([5, 2])

        with top_l:
            st.markdown(f"### {title}")
            # Badges rendered via st.markdown so HTML works correctly
            st.markdown(
                f"{_type_badge_html(atype)} &nbsp; {_status_badge_html(status)}",
                unsafe_allow_html=True,
            )
            st.caption(f"📅 Due: {due}  ·  🏅 {marks} marks")

        with top_r:
            expand_key = f"expand_{aid}"
            is_open    = st.session_state.get(expand_key, status is None)  # auto-open if pending

            btn_label = "🔼 Collapse" if is_open else "🔽 View Assignment"
            if st.button(btn_label, key=f"toggle_{aid}", use_container_width=True):
                st.session_state[expand_key] = not is_open
                st.rerun()

            # Quick result pill when evaluated
            if sub and sub.get("status") == "evaluated":
                mo = sub.get("marks_obtained", 0)
                mm = sub.get("max_marks", marks) or marks or 1
                st.markdown(
                    f'<div style="text-align:center;margin-top:6px;'
                    f'font-weight:700;font-size:1.1rem;">{mo:.1f} / {mm}</div>',
                    unsafe_allow_html=True,
                )

        # ── Expandable content ──
        if st.session_state.get(expand_key, status is None):
            st.markdown("---")
            if atype == "quiz":
                _render_quiz_card(assignment, sub)
            else:
                _render_manual_card(assignment, sub)


# ─────────────────────────────────────────────────────────────
# Assignments tab
# ─────────────────────────────────────────────────────────────

def _render_assignments_tab(assignments: list, assign_msg: str):
    st.markdown("### 📋 Your Assignments")
    st.caption("Each assignment can be attempted **once only**. AI evaluates your submission automatically.")

    if assign_msg and not assignments:
        st.warning(assign_msg)
        return
    if not assignments:
        st.info("No assignments from your teacher yet. Check back later.")
        return

    subs_cache = _load_subs_cache()

    # Stats row
    total    = len(assignments)
    done     = sum(1 for a in assignments if subs_cache.get(a["id"]))
    pending  = total - done
    evaluated = sum(1 for a in assignments
                    if subs_cache.get(a["id"], {}).get("status") == "evaluated")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("📋 Total",     total)
    m2.metric("🔓 Pending",   pending)
    m3.metric("⏳ Submitted", done - evaluated)
    m4.metric("✅ Evaluated", evaluated)

    st.markdown("---")

    # Refresh button
    if st.button("🔄 Refresh Status", key="refresh_subs"):
        _refresh_subs_cache()
        st.rerun()

    # Separate manual and quiz
    manual_list = [a for a in assignments if a.get("type", "manual") == "manual"]
    quiz_list   = [a for a in assignments if a.get("type") == "quiz"]

    if manual_list:
        st.markdown("#### 📝 Manual Assignments")
        for a in manual_list:
            _render_assignment_card(a, subs_cache)

    if quiz_list:
        st.markdown("#### 🧠 Quiz Assignments")
        for a in quiz_list:
            _render_assignment_card(a, subs_cache)


# ─────────────────────────────────────────────────────────────
# My Results tab
# ─────────────────────────────────────────────────────────────

def _render_results_tab():
    st.markdown("### 📊 My Results")

    if st.button("🔄 Refresh Results", key="refresh_results_tab"):
        _refresh_subs_cache()
        st.rerun()

    subs_cache = _load_subs_cache()
    results    = list(subs_cache.values())

    if not results:
        st.info("No submissions yet. Submit an assignment to see results here.")
        return

    # Summary metrics
    evaluated = [r for r in results if r.get("status") == "evaluated"]
    avg_pct   = (
        sum(float(r.get("percentage") or 0) for r in evaluated) / len(evaluated)
        if evaluated else 0
    )

    mc1, mc2, mc3 = st.columns(3)
    mc1.metric("Total Submitted", len(results))
    mc2.metric("Evaluated",       len(evaluated))
    mc3.metric("Average Score",   f"{avg_pct:.1f}%")

    st.markdown("---")

    for r in sorted(results, key=lambda x: x.get("submitted_at", ""), reverse=True):
        title  = r.get("assignment_title", "—")
        atype  = r.get("assignment_type") or r.get("assignment_type_label", "manual")
        marks  = float(r.get("marks_obtained", 0))
        maxm   = int(r.get("max_marks") or r.get("total_marks") or 0) or 1
        pct    = float(r.get("percentage") or round(marks / maxm * 100, 1))
        grade  = r.get("grade", "—")
        status = r.get("status", "submitted")
        sub_at = (r.get("submitted_at") or "")[:10]
        due    = r.get("due_date", "")

        with st.container(border=True):
            hl, hr = st.columns([4, 1])
            with hl:
                st.markdown(f"### {title}")
                st.markdown(
                    f"{_type_badge_html(atype)} &nbsp; {_status_badge_html(status)}",
                    unsafe_allow_html=True,
                )
                info_parts = []
                if due:
                    info_parts.append(f"Due: {due}")
                if sub_at:
                    info_parts.append(f"Submitted: {sub_at}")
                if info_parts:
                    st.caption("  ·  ".join(info_parts))
            with hr:
                if grade != "—":
                    st.markdown(_grade_box_html(grade, marks, maxm), unsafe_allow_html=True)

            st.progress(min(pct / 100, 1.0), text=f"{pct:.1f}%")

            with st.expander("📋 View Full Details"):
                _render_result_detail(r)


# ─────────────────────────────────────────────────────────────
# Student Course Notes tab
# ─────────────────────────────────────────────────────────────

_NOTE_ICONS = {
    ".pdf": "📄", ".doc": "📝", ".docx": "📝",
    ".ppt": "📊", ".pptx": "📊", ".txt": "🗒️",
    ".png": "🖼️", ".jpg": "🖼️", ".jpeg": "🖼️",
    ".csv": "📋", ".xlsx": "📋",
}


def _render_student_notes_tab():
    st.markdown("### 📚 Course Notes")
    st.caption("Notes uploaded by your teacher. Click Download to save to your device.")

    col_h, col_ref = st.columns([4, 1])
    if col_ref.button("🔄 Refresh", key="refresh_student_notes"):
        st.rerun()

    resp  = api_request("student/notes")
    notes = resp.get("notes", []) if resp.get("success") else []
    msg   = resp.get("message", "")

    if not resp.get("success"):
        st.error(resp.get("error", "Could not load notes."))
        return

    if msg:
        st.warning(msg)
        return

    if not notes:
        st.info("Your teacher hasn't uploaded any notes yet. Check back later.")
        return

    # File-type filter
    file_types = sorted({n.get("file_type", "").upper() for n in notes if n.get("file_type")})
    selected   = st.multiselect(
        "Filter by type", options=file_types,
        default=file_types, key="notes_filter",
        label_visibility="collapsed",
    )

    filtered = [n for n in notes if n.get("file_type", "").upper() in selected] if selected else notes
    st.caption(f"Showing {len(filtered)} of {len(notes)} file(s)")
    st.markdown("---")

    # Search
    search = st.text_input("🔍 Search notes", placeholder="Type to filter by title…",
                           key="notes_search", label_visibility="collapsed")
    if search:
        filtered = [n for n in filtered if search.lower() in n.get("title", "").lower()]

    for n in filtered:
        nid      = n["id"]
        title    = n.get("title", "Untitled")
        ftype    = n.get("file_type", "")
        fname    = n.get("file_name", "file")
        size_kb  = n.get("file_size_kb", 0)
        desc     = n.get("description", "")
        created  = n.get("created_at", "")[:10]
        icon     = _NOTE_ICONS.get(ftype.lower(), "📁")

        with st.container(border=True):
            left, right = st.columns([5, 1])

            with left:
                st.markdown(f"#### {icon} {title}")
                meta = []
                if ftype:
                    meta.append(
                        f'<span style="background:#e9ecef;padding:2px 8px;border-radius:6px;'
                        f'font-size:0.78rem;font-weight:600">{ftype.upper()}</span>'
                    )
                if size_kb:
                    meta.append(f'<span style="font-size:0.82rem;color:#666">{size_kb} KB</span>')
                if created:
                    meta.append(f'<span style="font-size:0.82rem;color:#666">Uploaded {created}</span>')
                if meta:
                    st.markdown(" &nbsp;·&nbsp; ".join(meta), unsafe_allow_html=True)
                if desc:
                    st.markdown(
                        f'<div style="margin-top:6px;font-size:0.88rem;color:#444;">{desc}</div>',
                        unsafe_allow_html=True,
                    )

            with right:
                file_bytes = api_download_file(nid)
                if file_bytes:
                    st.download_button(
                        label     = "⬇️ Download",
                        data      = file_bytes,
                        file_name = fname,
                        key       = f"dl_student_{nid}",
                        type      = "primary",
                        use_container_width=True,
                    )
                else:
                    st.caption("Unavailable")


# ─────────────────────────────────────────────────────────────
# AI Chat Assistant
# ─────────────────────────────────────────────────────────────

def _ai_bubble_css() -> str:
    return """
<style>
.user-bubble {
    background: #0d6efd; color: #fff;
    border-radius: 18px 18px 4px 18px;
    padding: 10px 16px; margin: 4px 0 4px 60px;
    max-width: 85%; word-wrap: break-word;
    font-size: 0.95rem;
}
.ai-bubble {
    background: #f1f3f5; color: #212529;
    border-radius: 18px 18px 18px 4px;
    padding: 10px 16px; margin: 4px 60px 4px 0;
    max-width: 85%; word-wrap: break-word;
    font-size: 0.95rem;
}
.msg-time { font-size: 0.7rem; color: #aaa; margin-top: 2px; }
</style>"""


def _ts(created_at: str) -> str:
    return (created_at or "")[:16].replace("T", " ")


def _new_chat() -> str:
    """Create a new chat via API and return chat_id."""
    r = api_request("ai/chats", method="POST")
    return r.get("chat_id", "") if r.get("success") else ""


def _load_messages(chat_id: str) -> list:
    r = api_request(f"ai/chats/{chat_id}")
    return r.get("messages", []) if r.get("success") else []


def _parse_ai_content(content: str) -> dict:
    """
    AI messages stored in DB are JSON with metadata.
    Legacy / error messages are plain strings.
    Always returns a dict with at least: answer, context_used, confidence,
    validation_warning, validation_note.
    """
    try:
        data = json.loads(content)
        if "answer" in data:
            return data
    except Exception:
        pass
    return {
        "answer": content,
        "context_used": None,
        "confidence": None,
        "validation_warning": False,
        "validation_note": "",
    }


def _render_ai_meta_badges(data: dict):
    """Render source + confidence badge row above the AI answer."""
    ctx  = data.get("context_used")
    conf = data.get("confidence", "")

    badges = []
    if ctx is True:
        badges.append(
            '<span style="background:#198754;color:#fff;padding:2px 10px;'
            'border-radius:10px;font-size:0.72rem;font-weight:700">📚 Context-Based</span>'
        )
    elif ctx is False:
        badges.append(
            '<span style="background:#6c757d;color:#fff;padding:2px 10px;'
            'border-radius:10px;font-size:0.72rem;font-weight:700">🌐 General Knowledge</span>'
        )

    conf_colors = {"high": "#198754", "medium": "#ffc107", "low": "#dc3545"}
    conf_dots   = {"high": "🟢", "medium": "🟡", "low": "🔴"}
    if conf and conf in conf_colors:
        badges.append(
            f'<span style="font-size:0.72rem;color:{conf_colors[conf]};font-weight:600">'
            f'{conf_dots[conf]} {conf.capitalize()} Confidence</span>'
        )

    if badges:
        st.markdown(
            ' &nbsp;·&nbsp; '.join(badges),
            unsafe_allow_html=True,
        )


def _send_message(chat_id: str, content: str, file_context: str = "") -> dict:
    r = api_request(
        f"ai/chats/{chat_id}/message",
        method="POST",
        data={"content": content, "file_context": file_context},
    )
    if r.get("success"):
        return {
            "response":           r.get("response", ""),
            "context_used":       r.get("context_used"),
            "confidence":         r.get("confidence", "medium"),
            "validation_warning": r.get("validation_warning", False),
            "validation_note":    r.get("validation_note", ""),
        }
    return {
        "response":           f"⚠️ Error: {r.get('error', 'Unknown error')}",
        "context_used":       None,
        "confidence":         None,
        "validation_warning": False,
        "validation_note":    "",
    }


def _transcribe_audio(audio_bytes: bytes, filename: str = "audio.wav") -> str:
    """Send audio to backend Whisper endpoint → return transcript."""
    r = api_upload_file("ai/transcribe", audio_bytes, filename)
    return r.get("transcript", "") if r.get("success") else ""


def _extract_file_context(uploaded_file) -> tuple[str, str]:
    """Extract text from an uploaded file. Returns (text, display_name)."""
    from pathlib import Path
    import tempfile, os
    suffix   = Path(uploaded_file.name).suffix.lower()
    name     = uploaded_file.name
    raw      = uploaded_file.read()

    # Write to temp file so text_extractor can process it
    try:
        from backend.utils.text_extractor import extract_text
        with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
            tmp.write(raw)
            tmp_path = tmp.name
        text = extract_text(tmp_path)
        os.unlink(tmp_path)
        return text[:8000], name  # cap at 8k chars for LLM context
    except Exception:
        if suffix == ".txt":
            return raw.decode("utf-8", errors="ignore")[:8000], name
        return "", name


def _render_chat_sidebar(col):
    """Left panel: chat list + New Chat button."""
    with col:
        st.markdown("### 💬 Chats")

        if st.button("➕ New Chat", key="btn_new_chat",
                     type="primary", use_container_width=True):
            cid = _new_chat()
            if cid:
                st.session_state["active_chat_id"]  = cid
                st.session_state["chat_messages"]   = []
                st.session_state.pop("chat_file_ctx", None)
                st.session_state.pop("chat_ctx_name", None)
            st.rerun()

        st.markdown("---")

        resp  = api_request("ai/chats")
        chats = resp.get("chats", []) if resp.get("success") else []

        if not chats:
            st.caption("No conversations yet.\nClick **New Chat** to start.")
            return

        active_id = st.session_state.get("active_chat_id")
        for c in chats:
            cid   = c["id"]
            title = c.get("title", "New Chat")[:32]
            ts    = c.get("created_at", "")[:10]
            is_active = cid == active_id

            btn_style = "primary" if is_active else "secondary"
            c1, c2 = st.columns([5, 1])
            if c1.button(
                f"{'▶ ' if is_active else ''}{title}",
                key=f"chat_sel_{cid}",
                use_container_width=True,
                type=btn_style,
            ):
                st.session_state["active_chat_id"] = cid
                st.session_state.pop("chat_messages", None)
                st.session_state.pop("chat_file_ctx", None)
                st.session_state.pop("chat_ctx_name", None)
                st.rerun()

            if c2.button("🗑", key=f"del_chat_{cid}", help="Delete"):
                api_request(f"ai/chats/{cid}", method="DELETE")
                if active_id == cid:
                    st.session_state.pop("active_chat_id", None)
                    st.session_state.pop("chat_messages", None)
                st.rerun()

            st.caption(f"  {ts}")


def _render_active_chat(col):
    """Right panel: message bubbles + input + tools."""
    with col:
        chat_id = st.session_state.get("active_chat_id")

        # ── Empty state ────────────────────────────────────
        if not chat_id:
            st.markdown(
                '<div style="text-align:center;padding:80px 20px;color:#888;">'
                '<div style="font-size:3rem">💬</div>'
                '<h3>Start a new conversation</h3>'
                '<p>Click <b>➕ New Chat</b> on the left to begin.</p>'
                '</div>',
                unsafe_allow_html=True,
            )
            return

        # ── Load messages (session cache) ─────────────────
        if "chat_messages" not in st.session_state:
            st.session_state["chat_messages"] = _load_messages(chat_id)

        msgs = st.session_state["chat_messages"]

        # ── Message area (scrollable) ─────────────────────
        st.markdown(_ai_bubble_css(), unsafe_allow_html=True)
        chat_box = st.container(height=420)
        with chat_box:
            if not msgs:
                st.markdown(
                    '<p style="color:#aaa;text-align:center;margin-top:60px">'
                    'No messages yet — ask anything below!</p>',
                    unsafe_allow_html=True,
                )
            for m in msgs:
                if m["sender"] == "user":
                    with st.chat_message("user"):
                        st.markdown(m["content"])
                        st.caption(_ts(m.get("created_at", "")))
                else:
                    ai_data = _parse_ai_content(m.get("content", ""))
                    with st.chat_message("assistant"):

                        # ── Source + confidence badges ──────────────────
                        if ai_data.get("context_used") is not None:
                            _render_ai_meta_badges(ai_data)

                        # ── Out-of-context warning (prepended, not from LLM) ──
                        if ai_data.get("context_used") is False:
                            st.markdown(
                                '<div style="background:#fff3cd;border-left:4px solid #ffc107;'
                                'border-radius:4px;padding:8px 14px;margin-bottom:6px;font-size:0.88rem">'
                                '⚠️ <b>This question is outside the provided course context.</b><br>'
                                'ℹ️ Answering based on general knowledge.'
                                '</div>',
                                unsafe_allow_html=True,
                            )

                        # ── The answer itself ───────────────────────────
                        st.markdown(ai_data["answer"])

                        # ── Validation / fact-check warning ────────────
                        if ai_data.get("validation_warning"):
                            note = ai_data.get("validation_note", "")
                            detail = f"  \n_{note}_" if note else ""
                            st.markdown(
                                '<div style="background:#f8d7da;border-left:4px solid #dc3545;'
                                'border-radius:4px;padding:8px 14px;margin-top:6px;font-size:0.85rem">'
                                '⚠️ Some parts of the provided notes may be inaccurate or outdated. '
                                'Verified information has been used where applicable.'
                                f'{detail}'
                                '</div>',
                                unsafe_allow_html=True,
                            )

                        st.caption(_ts(m.get("created_at", "")))

        # ── Tools row (file upload + voice) ───────────────
        with st.expander("🔧 Attach context / Voice input", expanded=False):
            tc1, tc2 = st.columns(2)

            # File upload
            with tc1:
                st.markdown("**📎 Upload document for context**")
                up = st.file_uploader(
                    "PDF, DOCX, PPTX, TXT",
                    type=["pdf", "docx", "doc", "pptx", "ppt", "txt"],
                    key=f"chat_file_up_{chat_id}",
                    label_visibility="collapsed",
                )
                if up:
                    with st.spinner("Extracting text…"):
                        ctx_text, ctx_name = _extract_file_context(up)
                    if ctx_text:
                        st.session_state["chat_file_ctx"]  = ctx_text
                        st.session_state["chat_ctx_name"]  = ctx_name
                        st.success(f"✅ Context loaded: **{ctx_name}** ({len(ctx_text)} chars)")
                    else:
                        st.warning("Could not extract text from this file.")

                if st.session_state.get("chat_file_ctx"):
                    st.info(
                        f"📎 Active context: **{st.session_state.get('chat_ctx_name','file')}**"
                        f"  ({len(st.session_state['chat_file_ctx'])} chars)"
                    )
                    if st.button("✗ Remove context", key=f"rm_ctx_{chat_id}"):
                        st.session_state.pop("chat_file_ctx", None)
                        st.session_state.pop("chat_ctx_name", None)
                        st.rerun()

            # Voice input
            with tc2:
                st.markdown("**🎤 Voice input**")
                try:
                    audio = st.audio_input("Record your question",
                                           key=f"audio_{chat_id}",
                                           label_visibility="collapsed")
                    if audio:
                        with st.spinner("Transcribing…"):
                            transcript = _transcribe_audio(
                                audio.read(), audio.name or "audio.wav"
                            )
                        if transcript:
                            st.session_state["voice_transcript"] = transcript
                            st.success(f"Transcribed: *\"{transcript[:80]}…\"*" if len(transcript) > 80 else f"Transcribed: *\"{transcript}\"*")
                        else:
                            st.warning("Transcription failed. Try speaking more clearly.")
                except AttributeError:
                    st.caption("Voice input requires Streamlit ≥ 1.31")

                if st.session_state.get("voice_transcript"):
                    vt = st.session_state["voice_transcript"]
                    st.markdown(f"**Transcript:** {vt}")
                    if st.button("📤 Send Voice Message", key=f"send_voice_{chat_id}",
                                 type="primary", use_container_width=True):
                        _do_send(chat_id, vt)
                        st.session_state.pop("voice_transcript", None)
                        st.rerun()

        # ── Chat input (always visible at bottom) ─────────
        prompt = st.chat_input(
            "Ask anything… (Enter to send)",
            key=f"chat_input_{chat_id}",
        )
        if prompt:
            _do_send(chat_id, prompt)
            st.rerun()


def _do_send(chat_id: str, content: str):
    """Append user message, call AI, append response (with metadata) — session cache."""
    import datetime

    file_ctx = st.session_state.get("chat_file_ctx", "")

    now = datetime.datetime.now().isoformat(timespec="seconds")
    st.session_state["chat_messages"].append(
        {"sender": "user", "content": content, "created_at": now}
    )

    with st.spinner("AI is thinking…"):
        result = _send_message(chat_id, content, file_ctx)

    # Store AI message as JSON so metadata survives session reloads
    ai_stored = json.dumps({
        "answer":             result["response"],
        "context_used":       result.get("context_used"),
        "confidence":         result.get("confidence"),
        "validation_warning": result.get("validation_warning", False),
        "validation_note":    result.get("validation_note", ""),
    }, ensure_ascii=False)

    now2 = datetime.datetime.now().isoformat(timespec="seconds")
    st.session_state["chat_messages"].append(
        {"sender": "ai", "content": ai_stored, "created_at": now2}
    )


def _render_ai_chat_tab():
    """Full AI chat interface with sidebar + active chat panel."""
    col_left, col_right = st.columns([1, 3], gap="medium")
    _render_chat_sidebar(col_left)
    _render_active_chat(col_right)


# ─────────────────────────────────────────────────────────────
# Main entry point
# ─────────────────────────────────────────────────────────────

def render_student_dashboard():
    st.markdown("## 🎓 Student Dashboard")

    data = api_request("dashboard/student")
    if not data.get("success"):
        st.error(data.get("error", "Failed to load dashboard."))
        return

    assign_resp = api_request("student/assignments")
    assignments = assign_resp.get("assignments", []) if assign_resp.get("success") else []
    assign_msg  = assign_resp.get("message", "")

    manual_cnt  = sum(1 for a in assignments if a.get("type", "manual") == "manual")
    quiz_cnt    = sum(1 for a in assignments if a.get("type") == "quiz")

    tab_assign, tab_results, tab_profile, tab_notes, tab_notif, tab_ai = st.tabs([
        f"📋 Assignments ({len(assignments)})",
        "📊 My Results",
        "👤 Profile",
        "📚 Notes",
        "🔔 Notifications",
        "🤖 AI Assistant",
    ])

    # ── Assignments ───────────────────────────────────────
    with tab_assign:
        _render_assignments_tab(assignments, assign_msg)

    # ── Results ──────────────────────────────────────────
    with tab_results:
        _render_results_tab()

    # ── Profile ──────────────────────────────────────────
    with tab_profile:
        profile = data["profile"]
        st.markdown("### 👤 Student Details")
        col1, col2 = st.columns(2)
        with col1:
            st.markdown(f"**Name:** {profile['name']}")
            st.markdown(f"**SRN:** {profile.get('srn_number') or '—'}")
            st.markdown(f"**Branch:** {profile.get('branch') or '—'}")
        with col2:
            st.markdown(f"**Academic Year:** {profile.get('academic_year') or '—'}")
            st.markdown(f"**Email:** {profile['email']}")
            st.markdown(f"**Role:** {profile['role'].title()}")

        ti = profile.get("assigned_teacher")
        if ti:
            st.markdown(f"**Assigned Teacher:** {ti.get('name','—')} ({ti.get('teacher_id','—')})")
        elif profile.get("teacher_id"):
            st.markdown(f"**Assigned Teacher ID:** {profile['teacher_id']}")

        if assignments:
            st.markdown("---")
            c1, c2, c3 = st.columns(3)
            c1.metric("📋 Total",   len(assignments))
            c2.metric("📝 Manual",  manual_cnt)
            c3.metric("🧠 Quizzes", quiz_cnt)

        st.info("Contact your administrator to update academic details.")

    # ── Notes ────────────────────────────────────────────
    with tab_notes:
        _render_student_notes_tab()

    # ── Notifications ────────────────────────────────────
    with tab_notif:
        notifs = list(data.get("notifications", []))
        if assignments:
            subs_cache = _load_subs_cache()
            pending_c  = sum(1 for a in assignments if not subs_cache.get(a["id"]))
            if pending_c:
                notifs = [{"type": "reminder",
                           "message": f"📋 You have {pending_c} assignment(s) still pending."}] + notifs
        if not notifs:
            st.info("No notifications.")
        for n in notifs:
            t = n.get("type", "info")
            if t == "reminder":
                st.warning(n["message"])
            elif t == "info":
                st.info(n["message"])
            else:
                st.write(n["message"])

    # ── AI Assistant ─────────────────────────────────────
    with tab_ai:
        _render_ai_chat_tab()
