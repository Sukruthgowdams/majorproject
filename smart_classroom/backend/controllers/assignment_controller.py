"""
Assignment routes – unified teacher-created assignments (manual + quiz) with RBAC.

Endpoints
---------
POST   /teacher/assignments              – create manual or quiz assignment (teacher only)
GET    /teacher/assignments              – list own (teacher only)
DELETE /teacher/assignments/{id}         – delete own (teacher only)
GET    /student/assignments              – list by teacher mapping (student only)
GET    /admin/assignments                – list all (admin only)
"""

from fastapi import APIRouter, HTTPException, Depends
from typing import Any, Dict, List

from backend.models.schemas import TeacherAssignmentCreate, TeacherAssignment
from backend.middleware.rbac import require_teacher, require_student, require_admin
from backend.utils.sqlite_client import get_supabase_client

assignment_router = APIRouter(tags=["Assignments"])


# ──────────────────────── Teacher routes ────────────────────────

@assignment_router.post("/teacher/assignments", status_code=201)
async def create_assignment(
    payload: TeacherAssignmentCreate,
    current_user: Dict[str, Any] = Depends(require_teacher),
):
    """
    Create a manual or quiz assignment.
    teacher_id is always injected from the JWT — never accepted from the body.

    Validation:
    - Manual: description must be non-empty
    - Quiz:   quiz_data must be non-empty
    - Both:   due_date and marks are required
    """
    teacher_id = current_user.get("teacher_id")
    if not teacher_id:
        raise HTTPException(
            status_code=400,
            detail="Your account does not have a teacher ID. Contact the administrator.",
        )

    # Type-specific validation
    if payload.type.value == "manual" and not payload.description.strip():
        raise HTTPException(status_code=422, detail="Description is required for manual assignments.")
    if payload.type.value == "quiz" and not payload.quiz_data:
        raise HTTPException(status_code=422, detail="Quiz data is required for quiz assignments.")

    db = get_supabase_client()
    result = db.create_teacher_assignment(
        teacher_id=teacher_id,
        title=payload.title,
        assignment_type=payload.type.value,
        description=payload.description,
        quiz_data=payload.quiz_data,
        notes_reference=payload.notes_reference,
        due_date=payload.due_date,
        marks=payload.marks,
    )

    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error", "Failed to create assignment"))

    return {
        "success": True,
        "message": f"{payload.type.value.title()} assignment created successfully",
        "assignment_id": result["assignment_id"],
    }


@assignment_router.get("/teacher/assignments")
async def list_my_assignments(
    current_user: Dict[str, Any] = Depends(require_teacher),
):
    """List all assignments created by the logged-in teacher."""
    teacher_id = current_user.get("teacher_id")
    if not teacher_id:
        return {"success": True, "count": 0, "assignments": []}

    db = get_supabase_client()
    assignments = db.list_teacher_assignments(teacher_id)
    return {"success": True, "count": len(assignments), "assignments": assignments}


@assignment_router.delete("/teacher/assignments/{assignment_id}")
async def delete_assignment(
    assignment_id: str,
    current_user: Dict[str, Any] = Depends(require_teacher),
):
    """Delete an assignment. Teachers can only delete their own assignments."""
    teacher_id = current_user.get("teacher_id")
    if not teacher_id:
        raise HTTPException(status_code=400, detail="No teacher ID on account")

    db = get_supabase_client()
    result = db.delete_teacher_assignment(assignment_id, teacher_id)
    if not result.get("success"):
        raise HTTPException(status_code=404, detail=result.get("error", "Not found"))
    return result


# ──────────────────────── Student route ────────────────────────

@assignment_router.get("/student/assignments")
async def student_assignments(
    current_user: Dict[str, Any] = Depends(require_student),
):
    """
    Return assignments created by the student's assigned teacher.
    Uses student.teacher_id → teacher_assignments.teacher_id mapping.
    No manual linking required.
    """
    teacher_id = current_user.get("teacher_id")
    if not teacher_id:
        return {
            "success": True,
            "count": 0,
            "assignments": [],
            "message": "You are not assigned to a teacher yet.",
        }

    db = get_supabase_client()
    assignments = db.list_student_teacher_assignments(teacher_id)
    return {"success": True, "count": len(assignments), "assignments": assignments}


# ──────────────────────── Admin route ────────────────────────

@assignment_router.get("/admin/assignments")
async def admin_list_all_assignments(
    current_user: Dict[str, Any] = Depends(require_admin),
):
    """Admin view – returns every teacher assignment with teacher name."""
    db = get_supabase_client()
    assignments = db.list_all_teacher_assignments()
    return {"success": True, "count": len(assignments), "assignments": assignments}
