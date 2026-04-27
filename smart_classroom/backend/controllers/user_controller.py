"""
Admin user-management routes + teacher/admin student-list endpoint.
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from typing import Dict, Any, Optional
from backend.models.schemas import CreateUserRequest, UpdateUserRequest
from backend.auth.auth_utils import hash_password
from backend.middleware.rbac import require_admin, require_teacher, RoleChecker
from backend.utils.sqlite_client import get_supabase_client

user_router = APIRouter(prefix="/admin/users", tags=["Admin – User Management"])

require_teacher_or_admin = RoleChecker(["teacher", "admin"])


# ──────────────── Student list (teachers + admins) ────────────────

@user_router.get("/students/list", tags=["Students"])
async def list_students(
    srn: Optional[str] = Query(None, description="Search by SRN (partial match)"),
    branch: Optional[str] = Query(None, description="Filter by branch"),
    academic_year: Optional[str] = Query(None, description="Filter by academic year"),
    current_user: Dict[str, Any] = Depends(require_teacher_or_admin),
):
    """List students with optional search/filter. Accessible by teachers and admins."""
    db = get_supabase_client()
    students = db.list_students(srn=srn, branch=branch, academic_year=academic_year)
    return {"success": True, "count": len(students), "students": students}


# ──────────────── Teachers by branch (for admin student form) ────────────────

@user_router.get("/teachers/by-branch", tags=["Teachers"])
async def list_teachers_by_branch(
    branch: str = Query(..., description="Branch to filter teachers"),
    current_user: Dict[str, Any] = Depends(require_admin),
):
    """List teachers for a specific branch. Used when assigning a teacher to a student."""
    db = get_supabase_client()
    teachers = db.list_teachers_by_branch(branch)
    return {"success": True, "count": len(teachers), "teachers": teachers}


# ──────────────── My Students (teacher-only) ────────────────

@user_router.get("/my-students", tags=["Teachers"])
async def my_students(current_user: Dict[str, Any] = Depends(require_teacher)):
    """List students assigned to the logged-in teacher."""
    db = get_supabase_client()
    tid = current_user.get("teacher_id")
    if not tid:
        return {"success": True, "count": 0, "students": []}
    students = db.list_students_by_teacher(tid)
    return {"success": True, "count": len(students), "students": students}


# ──────────────── Admin CRUD ────────────────

@user_router.get("")
async def list_users(role: Optional[str] = None, current_user: Dict[str, Any] = Depends(require_admin)):
    """List all users, optionally filtered by role."""
    db = get_supabase_client()
    users = db.list_users(role=role)
    return {"success": True, "count": len(users), "users": users}


@user_router.get("/{user_id}")
async def get_user(user_id: str, current_user: Dict[str, Any] = Depends(require_admin)):
    """Get a single user by ID."""
    db = get_supabase_client()
    user = db.get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return {"success": True, "user": user}


@user_router.post("")
async def create_user(request: CreateUserRequest, current_user: Dict[str, Any] = Depends(require_admin)):
    """Create a new student or teacher (admin-only). SRN/Teacher-ID auto-generated."""
    db = get_supabase_client()
    hashed = hash_password(request.password)

    srn_number = None
    teacher_id_generated = None
    assigned_teacher_id = None

    if request.role.value == "student":
        if not request.branch:
            raise HTTPException(status_code=400, detail="Branch is required for students")
        srn_number = db.generate_srn(request.branch)
        assigned_teacher_id = request.teacher_id
        # Validate teacher belongs to same branch
        if assigned_teacher_id:
            teacher = db.get_teacher_display(assigned_teacher_id)
            if not teacher:
                raise HTTPException(status_code=400, detail=f"Teacher {assigned_teacher_id} not found")
            if teacher.get("branch") != request.branch:
                raise HTTPException(
                    status_code=400,
                    detail=f"Teacher {assigned_teacher_id} is in branch {teacher.get('branch')}, "
                           f"but student branch is {request.branch}",
                )

    elif request.role.value == "teacher":
        if not request.branch:
            raise HTTPException(status_code=400, detail="Branch is required for teachers")
        teacher_id_generated = db.generate_teacher_id(request.branch)

    result = db.create_user(
        name=request.name,
        email=request.email,
        hashed_password=hashed,
        role=request.role.value,
        srn_number=srn_number,
        branch=request.branch,
        academic_year=request.academic_year,
        teacher_id=teacher_id_generated or assigned_teacher_id,
    )

    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error", "Failed to create user"))

    msg = f"{request.role.value.title()} created successfully"
    generated_id = srn_number or teacher_id_generated
    if generated_id:
        msg += f" (ID: {generated_id})"

    return {
        "success": True,
        "message": msg,
        "user_id": result["user_id"],
        "srn_number": srn_number,
        "teacher_id": teacher_id_generated,
    }


@user_router.put("/{user_id}")
async def update_user(user_id: str, request: UpdateUserRequest, current_user: Dict[str, Any] = Depends(require_admin)):
    """Update user details."""
    db = get_supabase_client()

    updates = request.model_dump(exclude_none=True)
    if "password" in updates:
        updates["password"] = hash_password(updates["password"])
    if "role" in updates:
        updates["role"] = updates["role"].value if hasattr(updates["role"], "value") else updates["role"]
    if "status" in updates:
        updates["status"] = updates["status"].value if hasattr(updates["status"], "value") else updates["status"]

    result = db.update_user(user_id, updates)
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error", "Failed to update user"))

    return result


@user_router.delete("/{user_id}")
async def delete_user(user_id: str, current_user: Dict[str, Any] = Depends(require_admin)):
    """Delete a user."""
    if user_id == current_user["id"]:
        raise HTTPException(status_code=400, detail="Cannot delete your own account")

    db = get_supabase_client()
    result = db.delete_user(user_id)
    if not result.get("success"):
        raise HTTPException(status_code=404, detail=result.get("error", "User not found"))

    return result


@user_router.patch("/{user_id}/toggle-status")
async def toggle_user_status(user_id: str, current_user: Dict[str, Any] = Depends(require_admin)):
    """Enable or disable a user's login access."""
    if user_id == current_user["id"]:
        raise HTTPException(status_code=400, detail="Cannot disable your own account")

    db = get_supabase_client()
    user = db.get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    new_status = "disabled" if user["status"] == "active" else "active"
    result = db.update_user(user_id, {"status": new_status})

    return {"success": True, "user_id": user_id, "new_status": new_status}
