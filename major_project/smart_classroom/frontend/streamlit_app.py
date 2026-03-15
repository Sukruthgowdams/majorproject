"""
Smart Classroom Management System – Streamlit Frontend
Authentication, role-based dashboards, and RBAC enforcement.
"""

import sys
from pathlib import Path

_project_root = str(Path(__file__).parent.parent)
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

import streamlit as st
import os
import uuid
import json
import time

from frontend.api_client import api_request

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000/api/v1")

st.set_page_config(
    page_title="Smart Classroom",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem; font-weight: bold; color: #1f77b4;
        text-align: center; margin-bottom: 1.5rem;
    }
    .role-badge {
        display: inline-block; padding: 4px 12px; border-radius: 12px;
        font-size: 0.85rem; font-weight: 600; color: #fff;
    }
    .role-student  { background: #28a745; }
    .role-teacher  { background: #007bff; }
    .role-admin    { background: #dc3545; }
</style>
""", unsafe_allow_html=True)


# ─────────────── File-based persistent session store ───────────────
# Survives both page refreshes AND Streamlit server restarts.

_SESSION_FILE = Path(__file__).parent.parent / "data" / ".sessions.json"


def _read_store() -> dict:
    try:
        if _SESSION_FILE.exists():
            return json.loads(_SESSION_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        pass
    return {}


def _write_store(store: dict):
    _SESSION_FILE.parent.mkdir(parents=True, exist_ok=True)
    _SESSION_FILE.write_text(json.dumps(store), encoding="utf-8")


def _save_persistent_session(token: str, user: dict, role: str):
    """Persist session to disk and put the session ID in the URL."""
    store = _read_store()
    sid = uuid.uuid4().hex[:12]
    store[sid] = {
        "token": token,
        "user": user,
        "role": role,
        "created_at": time.time(),
    }
    _write_store(store)
    st.query_params["sid"] = sid


def _restore_persistent_session() -> bool:
    """Restore auth state from the file-backed session store. Returns True on success."""
    sid = st.query_params.get("sid")
    if not sid:
        return False

    store = _read_store()
    entry = store.get(sid)
    if not entry:
        st.query_params.clear()
        return False

    token = entry["token"]
    try:
        import jwt as pyjwt
        from backend.config.settings import settings

        payload = pyjwt.decode(
            token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm]
        )
        if payload.get("exp", 0) < time.time():
            store.pop(sid, None)
            _write_store(store)
            st.query_params.clear()
            return False
    except Exception:
        store.pop(sid, None)
        _write_store(store)
        st.query_params.clear()
        return False

    st.session_state.authenticated = True
    st.session_state.token = token
    st.session_state.user = entry["user"]
    st.session_state.role = entry["role"]
    return True


def _clear_persistent_session():
    """Remove session from disk and clear the URL parameter."""
    sid = st.query_params.get("sid")
    if sid:
        store = _read_store()
        store.pop(sid, None)
        _write_store(store)
    st.query_params.clear()


# ───────────────────────── Session helpers ─────────────────────────

def init_session():
    for key, default in [
        ("authenticated", False),
        ("token", None),
        ("user", None),
        ("role", None),
    ]:
        if key not in st.session_state:
            st.session_state[key] = default

    if not st.session_state.authenticated:
        _restore_persistent_session()


def logout():
    _clear_persistent_session()
    for key in ["authenticated", "token", "user", "role"]:
        st.session_state[key] = None
    st.session_state.authenticated = False
    st.rerun()


# ───────────────────────── Login page ─────────────────────────

def show_login():
    st.markdown('<div class="main-header">🎓 Smart Classroom</div>', unsafe_allow_html=True)
    st.markdown("<h3 style='text-align:center;'>Sign in to your account</h3>", unsafe_allow_html=True)

    col_l, col_c, col_r = st.columns([1, 2, 1])
    with col_c:
        role = st.selectbox("Login as", ["Student", "Teacher", "Admin"], index=0)
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")

        if st.button("Login", use_container_width=True):
            if not email or not password:
                st.error("Please enter both email and password.")
                return

            resp = api_request(
                "auth/login",
                method="POST",
                data={"email": email, "password": password, "role": role.lower()},
                auth=False,
            )

            if resp.get("success"):
                st.session_state.authenticated = True
                st.session_state.token = resp["token"]
                st.session_state.user = resp["user"]
                st.session_state.role = resp["user"]["role"]
                _save_persistent_session(resp["token"], resp["user"], resp["user"]["role"])
                st.success(resp.get("message", "Login successful!"))
                st.rerun()
            else:
                st.error(resp.get("error", "Login failed"))

        st.markdown("---")
        st.caption("Default admin credentials: **admin@system.com** / **admin123**")


# ───────────────────────── Sidebar ─────────────────────────

def render_sidebar():
    user = st.session_state.user
    role = user["role"]
    badge_cls = f"role-{role}"

    st.sidebar.markdown("# 🎓 Smart Classroom")
    st.sidebar.markdown(
        f'**{user["name"]}** <span class="role-badge {badge_cls}">{role.upper()}</span>',
        unsafe_allow_html=True,
    )
    st.sidebar.markdown(f'_{user["email"]}_')
    st.sidebar.markdown("---")

    if st.sidebar.button("🚪 Logout", use_container_width=True):
        logout()


# ───────────────────────── Route guard ─────────────────────────

def main():
    init_session()

    if not st.session_state.authenticated:
        show_login()
        return

    render_sidebar()

    role = st.session_state.role

    if role == "student":
        from frontend.dashboards.student_dashboard import render_student_dashboard
        render_student_dashboard()
    elif role == "teacher":
        from frontend.dashboards.teacher_dashboard import render_teacher_dashboard
        render_teacher_dashboard()
    elif role == "admin":
        from frontend.dashboards.admin_dashboard import render_admin_dashboard
        render_admin_dashboard()
    else:
        st.error("Unknown role. Please log in again.")
        logout()


if __name__ == "__main__":
    main()
