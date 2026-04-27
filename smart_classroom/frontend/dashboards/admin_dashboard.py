"""
Admin Dashboard – system overview, user management with academic fields, access control.
Forms reset automatically after successful creation.
"""

import streamlit as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent.parent))
from frontend.api_client import api_request

BRANCHES = ["B.Tech CSIT", "B.Tech CSSE", "B.Tech ISE", "B.Tech AIML"]
ACADEMIC_YEARS = ["2022 – 2026", "2023 – 2027", "2024 – 2028"]


def _form_version(key: str) -> int:
    """Return (and initialise) a version counter used to reset forms."""
    vk = f"_fv_{key}"
    if vk not in st.session_state:
        st.session_state[vk] = 0
    return st.session_state[vk]


def _bump_form_version(key: str):
    """Increment the version counter so the next render creates a fresh form."""
    vk = f"_fv_{key}"
    st.session_state[vk] = st.session_state.get(vk, 0) + 1


def render_admin_dashboard():
    st.markdown("## 🛡️ Admin Dashboard")

    data = api_request("dashboard/admin")
    if not data.get("success"):
        st.error(data.get("error", "Failed to load dashboard"))
        return

    stats = data.get("stats", {})

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("👥 Total Users", stats.get("total_users", 0))
    c2.metric("👨‍🎓 Students", stats.get("total_students", 0))
    c3.metric("👨‍🏫 Teachers", stats.get("total_teachers", 0))
    c4.metric("✅ Active", stats.get("active_users", 0))

    st.markdown("---")

    tab_manage, tab_add_student, tab_add_teacher = st.tabs(
        ["📋 Manage Users", "🎓 Add Student", "👨‍🏫 Add Teacher"]
    )

    with tab_manage:
        render_user_management()

    with tab_add_student:
        _show_flash("student_add_success")
        render_add_student()

    with tab_add_teacher:
        _show_flash("teacher_add_success")
        render_add_teacher()


# ──────────────────────── Flash messages ────────────────────────

def _show_flash(key: str):
    """Display and clear a one-shot success message stored in session_state."""
    msg = st.session_state.pop(key, None)
    if msg:
        st.success(msg)


# ──────────────────────── User Management ────────────────────────

def render_user_management():
    role_filter = st.selectbox("Filter by role", ["All", "student", "teacher", "admin"], key="um_filter")
    endpoint = "admin/users" if role_filter == "All" else f"admin/users?role={role_filter}"
    resp = api_request(endpoint)

    if not resp.get("success"):
        st.error(resp.get("error", "Failed to load users"))
        return

    users = resp.get("users", [])
    if not users:
        st.info("No users found.")
        return

    for user in users:
        uid = user["id"]
        is_student = user["role"] == "student"
        is_teacher = user["role"] == "teacher"

        cols = st.columns([3, 2, 1, 1, 1, 1])

        detail = f"**{user['name']}**  \n{user['email']}"
        if is_student and user.get("srn_number"):
            detail += f"  \nSRN: {user['srn_number']}"
        if is_teacher and user.get("teacher_id"):
            detail += f"  \nID: {user['teacher_id']}"
        cols[0].write(detail)

        role_info = user["role"].title()
        if user.get("branch"):
            role_info += f"\n{user['branch']}"
        if is_student and user.get("teacher_id"):
            role_info += f"\nTeacher: {user['teacher_id']}"
        cols[1].write(role_info)

        status_icon = "🟢" if user["status"] == "active" else "🔴"
        cols[2].write(f"{status_icon} {user['status']}")

        toggle_label = "Disable" if user["status"] == "active" else "Enable"
        if cols[3].button(toggle_label, key=f"toggle_{uid}"):
            r = api_request(f"admin/users/{uid}/toggle-status", method="PATCH")
            if r.get("success"):
                st.success(f"User {toggle_label.lower()}d.")
                st.rerun()
            else:
                st.error(r.get("error", "Failed"))

        if cols[4].button("✏️", key=f"edit_{uid}"):
            st.session_state[f"editing_{uid}"] = True

        if cols[5].button("🗑️", key=f"del_{uid}"):
            r = api_request(f"admin/users/{uid}", method="DELETE")
            if r.get("success"):
                st.success("User deleted.")
                st.rerun()
            else:
                st.error(r.get("error", "Failed"))

        if st.session_state.get(f"editing_{uid}"):
            with st.form(key=f"form_edit_{uid}"):
                new_name = st.text_input("Name", value=user["name"])
                new_email = st.text_input("Email", value=user["email"])
                new_role = st.selectbox(
                    "Role", ["student", "teacher", "admin"],
                    index=["student", "teacher", "admin"].index(user["role"]),
                )
                new_branch = st.selectbox(
                    "Branch", [""] + BRANCHES,
                    index=(BRANCHES.index(user["branch"]) + 1) if user.get("branch") in BRANCHES else 0,
                )
                new_year = st.selectbox(
                    "Academic Year", [""] + ACADEMIC_YEARS,
                    index=(ACADEMIC_YEARS.index(user["academic_year"]) + 1) if user.get("academic_year") in ACADEMIC_YEARS else 0,
                )
                new_pass = st.text_input("New password (leave blank to keep)", type="password")
                submitted = st.form_submit_button("Save Changes")

                if submitted:
                    payload = {"name": new_name, "email": new_email, "role": new_role}
                    if new_branch:
                        payload["branch"] = new_branch
                    if new_year:
                        payload["academic_year"] = new_year
                    if new_pass:
                        payload["password"] = new_pass
                    r = api_request(f"admin/users/{uid}", method="PUT", data=payload)
                    if r.get("success"):
                        st.success("Updated!")
                        st.session_state[f"editing_{uid}"] = False
                        st.rerun()
                    else:
                        st.error(r.get("error", "Update failed"))

        st.markdown("---")


# ──────────────────────── Add Student ────────────────────────

def render_add_student():
    st.markdown("### Create a new Student account")
    st.caption("SRN is generated automatically based on the branch selected.")

    v = _form_version("student")

    branch = st.selectbox("Branch", BRANCHES, key=f"add_stu_branch_{v}")

    tresp = api_request(f"admin/users/teachers/by-branch?branch={branch}")
    teachers = tresp.get("teachers", []) if tresp.get("success") else []

    teacher_options = {f"{t['name']} ({t.get('teacher_id', '—')})": t.get("teacher_id") for t in teachers}

    if not teacher_options:
        st.warning(f"No teachers found for **{branch}**. Please add a teacher for this branch first.")
        return

    with st.form(f"add_student_form_{v}"):
        name = st.text_input("Full Name")
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")
        academic_year = st.selectbox("Academic Year", ACADEMIC_YEARS)
        selected_teacher_label = st.selectbox("Assign Teacher", list(teacher_options.keys()))
        submitted = st.form_submit_button("Create Student")

        if submitted:
            if not name or not email or not password:
                st.error("Full Name, Email, and Password are required.")
            else:
                resp = api_request(
                    "admin/users",
                    method="POST",
                    data={
                        "name": name,
                        "email": email,
                        "password": password,
                        "role": "student",
                        "branch": branch,
                        "academic_year": academic_year,
                        "teacher_id": teacher_options[selected_teacher_label],
                    },
                )
                if resp.get("success"):
                    generated_srn = resp.get("srn_number", "")
                    st.session_state["student_add_success"] = (
                        f"Student **{name}** created!  \n"
                        f"SRN: **{generated_srn}**  |  Teacher: **{selected_teacher_label}**"
                    )
                    _bump_form_version("student")
                    st.rerun()
                else:
                    st.error(resp.get("error", "Failed to create student"))


# ──────────────────────── Add Teacher ────────────────────────

def render_add_teacher():
    st.markdown("### Create a new Teacher account")
    st.caption("Teacher ID is generated automatically based on the branch selected.")

    v = _form_version("teacher")

    with st.form(f"add_teacher_form_{v}"):
        name = st.text_input("Full Name")
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")
        branch = st.selectbox("Branch", BRANCHES)
        submitted = st.form_submit_button("Create Teacher")

        if submitted:
            if not name or not email or not password:
                st.error("All fields are required.")
            else:
                resp = api_request(
                    "admin/users",
                    method="POST",
                    data={"name": name, "email": email, "password": password, "role": "teacher", "branch": branch},
                )
                if resp.get("success"):
                    generated_tid = resp.get("teacher_id", "")
                    st.session_state["teacher_add_success"] = (
                        f"Teacher **{name}** created!  \nTeacher ID: **{generated_tid}**"
                    )
                    _bump_form_version("teacher")
                    st.rerun()
                else:
                    st.error(resp.get("error", "Failed to create teacher"))
