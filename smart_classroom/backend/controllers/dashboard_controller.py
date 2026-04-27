"""
Dashboard data routes.
Each dashboard endpoint is protected so only the correct role can access it.
"""

from fastapi import APIRouter, Depends
from typing import Dict, Any
from backend.middleware.rbac import require_student, require_teacher, require_admin
from backend.utils.sqlite_client import get_supabase_client

dashboard_router = APIRouter(prefix="/dashboard", tags=["Dashboards"])


# ────────────────────────── Student Dashboard ──────────────────────────

@dashboard_router.get("/student")
async def student_dashboard(current_user: Dict[str, Any] = Depends(require_student)):
    """Return data for the student dashboard, including academic details and assigned teacher."""
    db = get_supabase_client()
    notes = db.list_notes(limit=10)
    quizzes = db.list_assignments(limit=10)
    engagement = db.get_student_engagement(current_user["id"], limit=20)

    assigned_teacher = None
    tid = current_user.get("teacher_id")
    if tid:
        assigned_teacher = db.get_teacher_display(tid)

    return {
        "success": True,
        "user": current_user,
        "profile": {
            "name": current_user["name"],
            "email": current_user["email"],
            "role": current_user["role"],
            "srn_number": current_user.get("srn_number"),
            "branch": current_user.get("branch"),
            "academic_year": current_user.get("academic_year"),
            "teacher_id": tid,
            "assigned_teacher": assigned_teacher,
        },
        "courses_notes": notes,
        "assignments": quizzes,
        "recent_activity": engagement,
        "notifications": [
            {"type": "info", "message": "Welcome to Smart Classroom!"},
            {"type": "reminder", "message": "You have upcoming assignments to review."},
        ],
    }


# ────────────────────────── Teacher Dashboard ──────────────────────────

@dashboard_router.get("/teacher")
async def teacher_dashboard(current_user: Dict[str, Any] = Depends(require_teacher)):
    """Return data for the teacher dashboard — only students assigned to this teacher."""
    db = get_supabase_client()
    tid = current_user.get("teacher_id")

    my_students = db.list_students_by_teacher(tid) if tid else []
    quizzes = db.list_assignments(limit=20)
    notes = db.list_notes(limit=20)

    return {
        "success": True,
        "user": current_user,
        "teacher_id": tid,
        "student_list": my_students,
        "assignments": quizzes,
        "notes": notes,
        "stats": {
            "total_students": len(my_students),
            "total_assignments": len(quizzes),
            "total_notes": len(notes),
        },
    }


# ────────────────────────── Admin Dashboard ──────────────────────────

@dashboard_router.get("/admin")
async def admin_dashboard(current_user: Dict[str, Any] = Depends(require_admin)):
    """Return data for the admin dashboard."""
    db = get_supabase_client()
    all_users = db.list_users()
    students = [u for u in all_users if u["role"] == "student"]
    teachers = [u for u in all_users if u["role"] == "teacher"]
    admins = [u for u in all_users if u["role"] == "admin"]

    return {
        "success": True,
        "user": current_user,
        "stats": {
            "total_users": len(all_users),
            "total_students": len(students),
            "total_teachers": len(teachers),
            "total_admins": len(admins),
            "active_users": len([u for u in all_users if u["status"] == "active"]),
            "disabled_users": len([u for u in all_users if u["status"] == "disabled"]),
        },
        "recent_users": all_users[:10],
    }
