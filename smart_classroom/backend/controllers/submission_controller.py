"""
Submission controller – handles assignment submission, auto-evaluation, and result retrieval.

Endpoints
---------
POST  /student/submit-assignment          – submit + auto-evaluate (student only)
GET   /student/results                    – all results for logged-in student
GET   /teacher/assignments/{id}/submissions – teacher sees submissions for an assignment
"""

from __future__ import annotations

import json
from typing import Any, Dict

from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks

from backend.models.schemas import SubmitAssignmentRequest
from backend.middleware.rbac import require_student, require_teacher
from backend.utils.sqlite_client import get_supabase_client
from backend.agents.submission_evaluator import evaluate_submission

submission_router = APIRouter(tags=["Submissions"])


# ──────────────────────────────────────────────────────────────────
# Helper: run evaluation and persist results
# ──────────────────────────────────────────────────────────────────

def _run_evaluation(
    submission_id: str,
    assignment: Dict[str, Any],
    student_answer: str,
    quiz_answers_json: str | None,
) -> None:
    """Evaluate and write results back to DB (runs in background)."""
    db = get_supabase_client()

    # Fetch teacher notes for context
    notes = db.list_notes(limit=20)

    result = evaluate_submission(
        assignment       = assignment,
        student_answer   = student_answer,
        quiz_answers_json= quiz_answers_json,
        notes            = notes,
    )

    marks    = float(result.get("marks_obtained", 0))
    feedback = (
        result.get("feedback")
        or result.get("overall_feedback")
        or result.get("error", "Evaluation complete.")
    )
    # Store full evaluation JSON as feedback for rich display
    full_fb = json.dumps(result)

    db.update_submission_evaluation(
        submission_id       = submission_id,
        marks_obtained      = marks,
        evaluation_feedback = full_fb,
    )


# ──────────────────────────────────────────────────────────────────
# POST /student/submit-assignment
# ──────────────────────────────────────────────────────────────────

@submission_router.post("/student/submit-assignment")
async def submit_assignment(
    payload: SubmitAssignmentRequest,
    background_tasks: BackgroundTasks,
    current_user: Dict[str, Any] = Depends(require_student),
):
    """
    Submit an assignment. Enforces:
    - One attempt per student per assignment.
    - Student must be assigned to the teacher who created the assignment.
    Evaluation runs in the background immediately after saving.
    """
    student_id = current_user["id"]
    db         = get_supabase_client()

    # 1. Load the assignment
    assignment = db.get_teacher_assignment(payload.assignment_id)
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found.")

    # 2. RBAC – student must be mapped to this teacher
    student_teacher_id = current_user.get("teacher_id")
    if assignment.get("teacher_id") != student_teacher_id:
        raise HTTPException(
            status_code=403,
            detail="You are not assigned to the teacher who created this assignment.",
        )

    # 3. One-attempt guard
    existing = db.get_submission_by_student_assignment(student_id, payload.assignment_id)
    if existing:
        raise HTTPException(
            status_code=409,
            detail="You have already submitted this assignment. Multiple attempts are not allowed.",
        )

    # 4. Validate submission payload
    atype = assignment.get("type", "manual")
    if atype == "manual" and not (payload.answer_text or "").strip():
        raise HTTPException(status_code=422, detail="Answer text is required for manual assignments.")
    if atype == "quiz" and not payload.quiz_answers:
        raise HTTPException(status_code=422, detail="Quiz answers are required for quiz assignments.")

    # 5. Persist submission
    quiz_answers_json = json.dumps(payload.quiz_answers) if payload.quiz_answers else None
    result = db.create_submission(
        assignment_id   = payload.assignment_id,
        student_id      = student_id,
        teacher_id      = assignment["teacher_id"],
        assignment_type = atype,
        answer_text     = payload.answer_text or "",
        quiz_answers    = quiz_answers_json,
        max_marks       = int(assignment.get("marks", 0) or 0),
    )

    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error", "Submission failed."))

    submission_id = result["submission_id"]

    # 6. Kick off evaluation in the background
    background_tasks.add_task(
        _run_evaluation,
        submission_id    = submission_id,
        assignment       = assignment,
        student_answer   = payload.answer_text or "",
        quiz_answers_json= quiz_answers_json,
    )

    return {
        "success":       True,
        "message":       "Submission received. Evaluation is in progress.",
        "submission_id": submission_id,
        "status":        "submitted",
    }


# ──────────────────────────────────────────────────────────────────
# GET /student/results
# ──────────────────────────────────────────────────────────────────

@submission_router.get("/student/results")
async def student_results(
    current_user: Dict[str, Any] = Depends(require_student),
):
    """Return all submissions + evaluation results for the logged-in student."""
    db   = get_supabase_client()
    rows = db.list_student_submissions(current_user["id"])

    results = []
    for r in rows:
        fb_raw = r.get("evaluation_feedback") or "{}"
        try:
            fb = json.loads(fb_raw)
        except Exception:
            fb = {"feedback": fb_raw}

        results.append({
            "submission_id":    r["id"],
            "assignment_id":    r["assignment_id"],
            "assignment_title": r.get("assignment_title", "—"),
            "assignment_type":  r.get("assignment_type_label") or r.get("assignment_type", "—"),
            "marks_obtained":   r.get("marks_obtained", 0),
            "max_marks":        r.get("total_marks") or r.get("max_marks", 0),
            "percentage":       fb.get("percentage", 0),
            "grade":            fb.get("grade", "—"),
            "feedback":         fb.get("feedback") or fb.get("overall_feedback", "Pending evaluation…"),
            "strengths":        fb.get("strengths", []),
            "areas_for_improvement": fb.get("areas_for_improvement", []),
            "questions":        fb.get("questions", []),
            "status":           r.get("status", "submitted"),
            "submitted_at":     r.get("submitted_at", ""),
            "due_date":         r.get("due_date", ""),
        })

    return {"success": True, "count": len(results), "results": results}


# ──────────────────────────────────────────────────────────────────
# GET /teacher/assignments/{assignment_id}/submissions
# ──────────────────────────────────────────────────────────────────

@submission_router.get("/teacher/assignments/{assignment_id}/submissions")
async def teacher_view_submissions(
    assignment_id: str,
    current_user: Dict[str, Any] = Depends(require_teacher),
):
    """Return all student submissions for a specific assignment (teacher only)."""
    teacher_id = current_user.get("teacher_id")
    db         = get_supabase_client()

    assignment = db.get_teacher_assignment(assignment_id)
    if not assignment:
        raise HTTPException(status_code=404, detail="Assignment not found.")
    if assignment.get("teacher_id") != teacher_id:
        raise HTTPException(status_code=403, detail="This assignment does not belong to you.")

    rows = db.list_submissions_by_assignment(assignment_id)

    submissions = []
    for r in rows:
        fb_raw = r.get("evaluation_feedback") or "{}"
        try:
            fb = json.loads(fb_raw)
        except Exception:
            fb = {}

        submissions.append({
            "submission_id":   r["id"],
            "student_id":      r["student_id"],
            "student_name":    r.get("student_name", "—"),
            "srn_number":      r.get("srn_number", "—"),
            "branch":          r.get("branch", "—"),
            "student_email":   r.get("student_email", "—"),
            "marks_obtained":  r.get("marks_obtained", 0),
            "max_marks":       assignment.get("marks", 0),
            "percentage":      fb.get("percentage", 0),
            "grade":           fb.get("grade", "—"),
            "feedback":        fb.get("feedback") or fb.get("overall_feedback", "—"),
            "answer_text":     r.get("answer_text", ""),
            "quiz_answers":    r.get("quiz_answers", ""),
            "questions":       fb.get("questions", []),
            "strengths":       fb.get("strengths", []),
            "areas_for_improvement": fb.get("areas_for_improvement", []),
            "status":          r.get("status", "submitted"),
            "submitted_at":    r.get("submitted_at", ""),
        })

    return {
        "success":         True,
        "assignment_title": assignment.get("title", "—"),
        "assignment_type":  assignment.get("type", "manual"),
        "total_marks":      assignment.get("marks", 0),
        "count":            len(submissions),
        "submissions":      submissions,
    }
